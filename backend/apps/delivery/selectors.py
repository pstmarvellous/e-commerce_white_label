from typing import Any

from django.db.models import Prefetch, Q, QuerySet

from .exceptions import ShipmentNotFoundError
from .models import DeliveryEvent, Shipment


def _shipment_base_queryset() -> QuerySet[Shipment]:
    events_prefetch = Prefetch(
        "events",
        queryset=DeliveryEvent.objects.select_related("created_by").order_by(
            "occurred_at", "created_at"
        ),
    )
    return Shipment.objects.select_related("order", "order__user").prefetch_related(events_prefetch)


def get_shipment_by_tracking_number(
    tracking_number: str,
    user: Any | None = None,
) -> Shipment:
    """Retrieve shipment by tracking number with optional customer ownership validation."""
    qs = _shipment_base_queryset()
    if user and not (user.is_staff or user.is_superuser):
        qs = qs.filter(order__user=user)

    try:
        return qs.get(tracking_number=tracking_number.strip())
    except Shipment.DoesNotExist as err:
        raise ShipmentNotFoundError(
            f"Shipment with tracking number '{tracking_number}' not found."
        ) from err


def get_shipment_by_id(
    shipment_id: str,
    user: Any | None = None,
) -> Shipment:
    """Retrieve shipment by UUID."""
    qs = _shipment_base_queryset()
    if user and not (user.is_staff or user.is_superuser):
        qs = qs.filter(order__user=user)

    try:
        return qs.get(id=shipment_id)
    except (Shipment.DoesNotExist, ValueError) as err:
        raise ShipmentNotFoundError(f"Shipment '{shipment_id}' not found.") from err


def get_order_shipment(
    order_id: str,
    user: Any | None = None,
) -> Shipment | None:
    """Retrieve the primary shipment for an order."""
    qs = _shipment_base_queryset()
    if user and not (user.is_staff or user.is_superuser):
        qs = qs.filter(order__user=user)

    return qs.filter(order_id=order_id).first()


def list_admin_shipments(
    status: str | None = None,
    carrier: str | None = None,
    search: str | None = None,
) -> QuerySet[Shipment]:
    """List all shipments for administrators with filtering."""
    qs = _shipment_base_queryset().order_by("-created_at")

    if status:
        qs = qs.filter(status=status)

    if carrier:
        qs = qs.filter(carrier=carrier)

    if search:
        query = search.strip()
        qs = qs.filter(
            Q(tracking_number__icontains=query)
            | Q(order__order_number__icontains=query)
            | Q(order__customer_email__icontains=query)
        )

    return qs
