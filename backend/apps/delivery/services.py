from datetime import date
from typing import Any

from django.db import transaction
from django.utils import timezone

from apps.orders.constants import OrderStatus
from apps.orders.models import Order
from apps.orders.services import transition_order_status

from .constants import (
    ALLOWED_SHIPMENT_TRANSITIONS,
    DeliveryCarrier,
    ShipmentStatus,
)
from .exceptions import (
    InvalidShipmentStateTransitionError,
    ShipmentNotFoundError,
    ShipmentValidationError,
)
from .models import DeliveryEvent, Shipment
from .providers.factory import get_delivery_provider


def _get_shipment_instance_locked(shipment_or_id: Any) -> Shipment:
    """Fetch and lock Shipment row inside active atomic transaction."""
    if isinstance(shipment_or_id, Shipment):
        return Shipment.objects.select_for_update().get(id=shipment_or_id.id)
    identifier = str(shipment_or_id)
    try:
        return Shipment.objects.select_for_update().get(id=identifier)
    except (Shipment.DoesNotExist, ValueError):
        try:
            return Shipment.objects.select_for_update().get(tracking_number=identifier)
        except Shipment.DoesNotExist as err:
            raise ShipmentNotFoundError(f"Shipment '{identifier}' not found.") from err


@transaction.atomic
def create_shipment_for_order(
    *,
    order: Order,
    carrier: str = DeliveryCarrier.MANUAL,
    estimated_delivery_date: date | None = None,
    notes: str = "",
    user: Any | None = None,
) -> Shipment:
    """
    Generate tracking consignment and initial dispatch records for an order.
    """
    if order.status in {OrderStatus.CANCELLED, OrderStatus.DELIVERED}:
        raise ShipmentValidationError(
            f"Cannot create shipment for order in '{order.status}' status."
        )

    # Prevent duplicate active shipments for the same order
    existing = Shipment.objects.filter(
        order=order,
        status__in=[
            ShipmentStatus.PENDING,
            ShipmentStatus.PROCESSING,
            ShipmentStatus.PICKED_UP,
            ShipmentStatus.IN_TRANSIT,
            ShipmentStatus.OUT_FOR_DELIVERY,
        ],
    ).first()
    if existing:
        raise ShipmentValidationError(
            f"Order already has an active shipment with tracking number '{existing.tracking_number}'."
        )

    provider = get_delivery_provider(carrier)
    shipment_data = provider.create_shipment(order=order)

    tracking_num = shipment_data["tracking_number"]
    est_date = estimated_delivery_date or shipment_data.get("estimated_delivery_date")

    shipment = Shipment.objects.create(
        order=order,
        tracking_number=tracking_num,
        carrier=provider.carrier_name,
        status=ShipmentStatus.PENDING,
        estimated_delivery_date=est_date,
        shipping_address_snapshot=order.shipping_address_snapshot,
        notes=notes,
    )

    # Initial delivery timeline milestone
    DeliveryEvent.objects.create(
        shipment=shipment,
        status=ShipmentStatus.PENDING,
        location="Warehouse Fulfillment",
        description="Shipment label created and consignment initialized.",
        created_by=user,
    )

    return shipment


@transaction.atomic
def update_shipment_status(
    *,
    shipment_or_id: Any,
    status: str,
    location: str = "",
    description: str = "",
    user: Any | None = None,
) -> Shipment:
    """
    Validate status transition, append delivery event milestone, and synchronize order lifecycle.
    """
    shipment = _get_shipment_instance_locked(shipment_or_id)
    order = shipment.order
    current_status = shipment.status

    if status == current_status:
        # Same status -> just append checkpoint description if provided
        if location or description:
            DeliveryEvent.objects.create(
                shipment=shipment,
                status=status,
                location=location,
                description=description or f"Package location update: {location}",
                created_by=user,
            )
        return shipment

    allowed_next = ALLOWED_SHIPMENT_TRANSITIONS.get(current_status, set())
    if status not in allowed_next:
        raise InvalidShipmentStateTransitionError(
            f"Cannot transition shipment from '{current_status}' to '{status}'."
        )

    # Update shipment status and timestamps
    shipment.status = status
    update_fields = ["status", "updated_at"]

    if status in {ShipmentStatus.PICKED_UP, ShipmentStatus.IN_TRANSIT} and not shipment.shipped_at:
        shipment.shipped_at = timezone.now()
        update_fields.append("shipped_at")

    if status == ShipmentStatus.DELIVERED:
        shipment.delivered_at = timezone.now()
        update_fields.append("delivered_at")

    shipment.save(update_fields=update_fields)

    # Log delivery audit event
    default_desc = {
        ShipmentStatus.PROCESSING: "Package is being sorted at logistics facility.",
        ShipmentStatus.PICKED_UP: "Package picked up by courier carrier.",
        ShipmentStatus.IN_TRANSIT: "Package in transit to delivery destination.",
        ShipmentStatus.OUT_FOR_DELIVERY: "Courier out for final delivery attempt.",
        ShipmentStatus.DELIVERED: "Package successfully delivered to recipient.",
        ShipmentStatus.FAILED: "Delivery attempt failed.",
        ShipmentStatus.RETURNED: "Package returned to sender warehouse.",
    }.get(status, "Status updated.")

    DeliveryEvent.objects.create(
        shipment=shipment,
        status=status,
        location=location or "Dispatch Network",
        description=description or default_desc,
        created_by=user,
    )

    # Synchronize parent order state
    if status in {ShipmentStatus.PICKED_UP, ShipmentStatus.IN_TRANSIT}:
        if order.status in {
            OrderStatus.PAYMENT_CONFIRMED,
            OrderStatus.PROCESSING,
            OrderStatus.PACKED,
        }:
            transition_order_status(
                order_or_id=order,
                to_status=OrderStatus.SHIPPED,
                reason=f"Carrier dispatched shipment {shipment.tracking_number}",
                user=user,
            )
    elif status == ShipmentStatus.OUT_FOR_DELIVERY:
        if order.status == OrderStatus.SHIPPED:
            transition_order_status(
                order_or_id=order,
                to_status=OrderStatus.OUT_FOR_DELIVERY,
                reason="Courier out for delivery",
                user=user,
            )
    elif status == ShipmentStatus.DELIVERED:
        if order.status in {
            OrderStatus.SHIPPED,
            OrderStatus.OUT_FOR_DELIVERY,
            OrderStatus.PROCESSING,
            OrderStatus.PACKED,
        }:
            transition_order_status(
                order_or_id=order,
                to_status=OrderStatus.DELIVERED,
                reason=f"Delivered via {shipment.carrier} ({shipment.tracking_number})",
                user=user,
            )

    return shipment


@transaction.atomic
def add_delivery_checkpoint_event(
    *,
    shipment_or_id: Any,
    location: str,
    description: str,
    status: str | None = None,
    user: Any | None = None,
) -> DeliveryEvent:
    """
    Log an intermediate checkpoint event (e.g. transit facility scan).
    """
    shipment = _get_shipment_instance_locked(shipment_or_id)

    if status and status != shipment.status:
        update_shipment_status(
            shipment_or_id=shipment,
            status=status,
            location=location,
            description=description,
            user=user,
        )
        return shipment.events.last()  # type: ignore

    return DeliveryEvent.objects.create(
        shipment=shipment,
        status=shipment.status,
        location=location,
        description=description,
        created_by=user,
    )
