import uuid
from datetime import datetime
from typing import Any

from django.db import transaction

from apps.catalog.models import ProductVariant

from .constants import InventoryChangeType, ReservationStatus
from .exceptions import (
    InsufficientStockError,
    InvalidStockOperationError,
    InventoryNotFoundError,
    ReservationAlreadyProcessedError,
    ReservationNotFoundError,
)
from .models import Inventory, InventoryAuditLog, InventoryReservation


def _get_inventory_instance_locked(variant_or_inventory: Any) -> Inventory:
    """Helper to fetch and lock an Inventory row inside an active atomic transaction."""
    if isinstance(variant_or_inventory, Inventory):
        return Inventory.objects.select_for_update().get(id=variant_or_inventory.id)
    if isinstance(variant_or_inventory, ProductVariant):
        inventory, created = Inventory.objects.select_for_update().get_or_create(
            variant=variant_or_inventory,
            defaults={
                "quantity": 0,
                "reserved_quantity": 0,
                "low_stock_threshold": 5,
                "is_trackable": True,
            },
        )
        return inventory

    # UUID or string identifier
    identifier = str(variant_or_inventory)
    try:
        return Inventory.objects.select_for_update().get(id=identifier)
    except (Inventory.DoesNotExist, ValueError):
        try:
            return Inventory.objects.select_for_update().get(variant_id=identifier)
        except Inventory.DoesNotExist as err:
            variant = ProductVariant.objects.filter(id=identifier).first()
            if variant:
                inventory, _ = Inventory.objects.select_for_update().get_or_create(
                    variant=variant,
                    defaults={
                        "quantity": 0,
                        "reserved_quantity": 0,
                        "low_stock_threshold": 5,
                        "is_trackable": True,
                    },
                )
                return inventory
            raise InventoryNotFoundError(f"Inventory for '{identifier}' not found.") from err


def _create_audit_log(
    *,
    inventory: Inventory,
    change_type: str,
    quantity_delta: int,
    previous_quantity: int,
    new_quantity: int,
    previous_reserved: int,
    new_reserved: int,
    reason: str = "",
    reference_id: str = "",
    user: Any | None = None,
) -> InventoryAuditLog:
    """Create an immutable audit log entry for a stock mutation."""
    return InventoryAuditLog.objects.create(
        id=uuid.uuid4(),
        inventory=inventory,
        change_type=change_type,
        quantity_delta=quantity_delta,
        previous_quantity=previous_quantity,
        new_quantity=new_quantity,
        previous_reserved=previous_reserved,
        new_reserved=new_reserved,
        reason=reason,
        reference_id=reference_id,
        created_by=user,
    )


@transaction.atomic
def get_or_create_inventory(
    *,
    variant: ProductVariant,
    quantity: int = 0,
    low_stock_threshold: int = 5,
    is_trackable: bool = True,
    user: Any | None = None,
) -> Inventory:
    """Ensure an inventory tracking record exists for the given variant."""
    inventory, created = Inventory.objects.get_or_create(
        variant=variant,
        defaults={
            "quantity": quantity,
            "reserved_quantity": 0,
            "low_stock_threshold": low_stock_threshold,
            "is_trackable": is_trackable,
        },
    )
    if created:
        _create_audit_log(
            inventory=inventory,
            change_type=InventoryChangeType.INITIAL,
            quantity_delta=quantity,
            previous_quantity=0,
            new_quantity=quantity,
            previous_reserved=0,
            new_reserved=0,
            reason="Initial stock configuration",
            user=user,
        )
    return inventory


@transaction.atomic
def increase_stock(
    *,
    variant_or_inventory: Any,
    quantity: int,
    reason: str = "Stock replenishment",
    reference_id: str = "",
    user: Any | None = None,
) -> Inventory:
    """
    Increase physical on-hand stock with row-level locking and audit logging.
    """
    if quantity <= 0:
        raise InvalidStockOperationError("Quantity to increase must be greater than zero.")

    inventory = _get_inventory_instance_locked(variant_or_inventory)
    prev_qty = inventory.quantity
    prev_res = inventory.reserved_quantity

    inventory.quantity += quantity
    inventory.save(update_fields=["quantity", "updated_at"])

    _create_audit_log(
        inventory=inventory,
        change_type=InventoryChangeType.INCREASE,
        quantity_delta=quantity,
        previous_quantity=prev_qty,
        new_quantity=inventory.quantity,
        previous_reserved=prev_res,
        new_reserved=prev_res,
        reason=reason,
        reference_id=reference_id,
        user=user,
    )
    return inventory


@transaction.atomic
def decrease_stock(
    *,
    variant_or_inventory: Any,
    quantity: int,
    reason: str = "Stock reduction",
    reference_id: str = "",
    user: Any | None = None,
) -> Inventory:
    """
    Decrease physical on-hand stock with row-level locking and audit logging.
    """
    if quantity <= 0:
        raise InvalidStockOperationError("Quantity to decrease must be greater than zero.")

    inventory = _get_inventory_instance_locked(variant_or_inventory)
    prev_qty = inventory.quantity
    prev_res = inventory.reserved_quantity

    if inventory.is_trackable and inventory.available_quantity < quantity:
        raise InsufficientStockError(
            f"Insufficient available stock for variant {inventory.variant.sku}. "
            f"Requested: {quantity}, Available: {inventory.available_quantity}"
        )

    inventory.quantity -= quantity
    inventory.save(update_fields=["quantity", "updated_at"])

    _create_audit_log(
        inventory=inventory,
        change_type=InventoryChangeType.DECREASE,
        quantity_delta=-quantity,
        previous_quantity=prev_qty,
        new_quantity=inventory.quantity,
        previous_reserved=prev_res,
        new_reserved=prev_res,
        reason=reason,
        reference_id=reference_id,
        user=user,
    )
    return inventory


@transaction.atomic
def adjust_stock(
    *,
    variant_or_inventory: Any,
    new_quantity: int,
    low_stock_threshold: int | None = None,
    is_trackable: bool | None = None,
    reason: str = "Manual inventory adjustment",
    reference_id: str = "",
    user: Any | None = None,
) -> Inventory:
    """
    Direct manual adjustment of stock levels and thresholds by warehouse/store managers.
    """
    if new_quantity < 0:
        raise InvalidStockOperationError("Stock quantity cannot be negative.")

    inventory = _get_inventory_instance_locked(variant_or_inventory)
    prev_qty = inventory.quantity
    prev_res = inventory.reserved_quantity

    if new_quantity < prev_res:
        raise InvalidStockOperationError(
            f"Cannot adjust quantity to {new_quantity} because {prev_res} units are currently reserved in active checkouts."
        )

    delta = new_quantity - prev_qty
    inventory.quantity = new_quantity

    update_fields = ["quantity", "updated_at"]
    if low_stock_threshold is not None:
        inventory.low_stock_threshold = low_stock_threshold
        update_fields.append("low_stock_threshold")

    if is_trackable is not None:
        inventory.is_trackable = is_trackable
        update_fields.append("is_trackable")

    inventory.save(update_fields=update_fields)

    _create_audit_log(
        inventory=inventory,
        change_type=InventoryChangeType.ADJUSTMENT,
        quantity_delta=delta,
        previous_quantity=prev_qty,
        new_quantity=new_quantity,
        previous_reserved=prev_res,
        new_reserved=prev_res,
        reason=reason,
        reference_id=reference_id,
        user=user,
    )
    return inventory


@transaction.atomic
def reserve_stock(
    *,
    variant_or_inventory: Any,
    quantity: int,
    reference_id: str = "",
    expires_at: datetime | None = None,
    user: Any | None = None,
) -> InventoryReservation:
    """
    Reserve available stock for customer checkout.
    Uses row-level locking (select_for_update) to prevent race conditions and overselling.
    """
    if quantity <= 0:
        raise InvalidStockOperationError("Reservation quantity must be greater than zero.")

    inventory = _get_inventory_instance_locked(variant_or_inventory)
    prev_qty = inventory.quantity
    prev_res = inventory.reserved_quantity

    if inventory.is_trackable and inventory.available_quantity < quantity:
        raise InsufficientStockError(
            f"Insufficient stock for variant {inventory.variant.sku}. "
            f"Requested: {quantity}, Available: {inventory.available_quantity}"
        )

    inventory.reserved_quantity += quantity
    inventory.save(update_fields=["reserved_quantity", "updated_at"])

    reservation = InventoryReservation.objects.create(
        inventory=inventory,
        quantity=quantity,
        status=ReservationStatus.RESERVED,
        reference_id=reference_id,
        expires_at=expires_at,
    )

    _create_audit_log(
        inventory=inventory,
        change_type=InventoryChangeType.RESERVATION_HOLD,
        quantity_delta=0,
        previous_quantity=prev_qty,
        new_quantity=prev_qty,
        previous_reserved=prev_res,
        new_reserved=inventory.reserved_quantity,
        reason=f"Checkout reservation created (Reservation ID: {reservation.id})",
        reference_id=reference_id,
        user=user,
    )
    return reservation


@transaction.atomic
def bulk_reserve_stock(
    *,
    items: list[tuple[Any, int]],
    reference_id: str = "",
    expires_at: datetime | None = None,
    user: Any | None = None,
) -> list[InventoryReservation]:
    """
    Atomically reserve stock across multiple line items.
    Locks rows in deterministic sorted order (by UUID) to prevent database deadlocks.
    """
    if not items:
        return []

    # Map items to inventory IDs and sort to ensure deadlock-free lock acquisition order
    resolved_pairs = []
    for var_or_inv, qty in items:
        if qty <= 0:
            raise InvalidStockOperationError("All item quantities must be greater than zero.")
        inv_id = (
            var_or_inv.id
            if isinstance(var_or_inv, Inventory)
            else var_or_inv.inventory.id
            if hasattr(var_or_inv, "inventory")
            else str(var_or_inv)
        )
        resolved_pairs.append((str(inv_id), var_or_inv, qty))

    # Sort by ID to enforce lock ordering
    resolved_pairs.sort(key=lambda x: str(x[0]))

    locked_inventories = []
    # 1. Acquire all locks and validate availability
    for _inv_id, var_or_inv, qty in resolved_pairs:
        inventory = _get_inventory_instance_locked(var_or_inv)
        if inventory.is_trackable and inventory.available_quantity < qty:
            raise InsufficientStockError(
                f"Insufficient stock for variant {inventory.variant.sku}. "
                f"Requested: {qty}, Available: {inventory.available_quantity}"
            )
        locked_inventories.append((inventory, qty))

    # 2. Perform reservations
    reservations = []
    for inventory, qty in locked_inventories:
        prev_qty = inventory.quantity
        prev_res = inventory.reserved_quantity

        inventory.reserved_quantity += qty
        inventory.save(update_fields=["reserved_quantity", "updated_at"])

        res = InventoryReservation.objects.create(
            inventory=inventory,
            quantity=qty,
            status=ReservationStatus.RESERVED,
            reference_id=reference_id,
            expires_at=expires_at,
        )
        reservations.append(res)

        _create_audit_log(
            inventory=inventory,
            change_type=InventoryChangeType.RESERVATION_HOLD,
            quantity_delta=0,
            previous_quantity=prev_qty,
            new_quantity=prev_qty,
            previous_reserved=prev_res,
            new_reserved=inventory.reserved_quantity,
            reason=f"Bulk checkout reservation (Reservation ID: {res.id})",
            reference_id=reference_id,
            user=user,
        )

    return reservations


@transaction.atomic
def release_reservation(
    *,
    reservation_or_id: Any,
    reason: str = "Reservation released / cart abandoned",
    user: Any | None = None,
) -> InventoryReservation:
    """
    Release a held stock reservation back to available stock.
    """
    if isinstance(reservation_or_id, InventoryReservation):
        res_id = reservation_or_id.id
    else:
        res_id = str(reservation_or_id)

    try:
        reservation = InventoryReservation.objects.select_for_update().get(id=res_id)
    except InventoryReservation.DoesNotExist as err:
        raise ReservationNotFoundError(f"Reservation '{res_id}' not found.") from err

    if reservation.status != ReservationStatus.RESERVED:
        raise ReservationAlreadyProcessedError(
            f"Reservation is currently in '{reservation.status}' status and cannot be released."
        )

    inventory = Inventory.objects.select_for_update().get(id=reservation.inventory_id)
    prev_qty = inventory.quantity
    prev_res = inventory.reserved_quantity

    inventory.reserved_quantity = max(0, inventory.reserved_quantity - reservation.quantity)
    inventory.save(update_fields=["reserved_quantity", "updated_at"])

    reservation.status = ReservationStatus.RELEASED
    reservation.save(update_fields=["status", "updated_at"])

    _create_audit_log(
        inventory=inventory,
        change_type=InventoryChangeType.RESERVATION_RELEASE,
        quantity_delta=0,
        previous_quantity=prev_qty,
        new_quantity=prev_qty,
        previous_reserved=prev_res,
        new_reserved=inventory.reserved_quantity,
        reason=f"{reason} (Reservation ID: {reservation.id})",
        reference_id=reservation.reference_id,
        user=user,
    )
    return reservation


@transaction.atomic
def confirm_reservation(
    *,
    reservation_or_id: Any,
    reason: str = "Order payment confirmed",
    user: Any | None = None,
) -> InventoryReservation:
    """
    Confirm a reservation upon successful order payment.
    Deducts physical stock and clears reservation hold.
    """
    if isinstance(reservation_or_id, InventoryReservation):
        res_id = reservation_or_id.id
    else:
        res_id = str(reservation_or_id)

    try:
        reservation = InventoryReservation.objects.select_for_update().get(id=res_id)
    except InventoryReservation.DoesNotExist as err:
        raise ReservationNotFoundError(f"Reservation '{res_id}' not found.") from err

    if reservation.status != ReservationStatus.RESERVED:
        raise ReservationAlreadyProcessedError(
            f"Reservation is in '{reservation.status}' status and cannot be confirmed."
        )

    inventory = Inventory.objects.select_for_update().get(id=reservation.inventory_id)
    prev_qty = inventory.quantity
    prev_res = inventory.reserved_quantity

    inventory.quantity = max(0, inventory.quantity - reservation.quantity)
    inventory.reserved_quantity = max(0, inventory.reserved_quantity - reservation.quantity)
    inventory.save(update_fields=["quantity", "reserved_quantity", "updated_at"])

    reservation.status = ReservationStatus.CONFIRMED
    reservation.save(update_fields=["status", "updated_at"])

    _create_audit_log(
        inventory=inventory,
        change_type=InventoryChangeType.RESERVATION_CONFIRM,
        quantity_delta=-reservation.quantity,
        previous_quantity=prev_qty,
        new_quantity=inventory.quantity,
        previous_reserved=prev_res,
        new_reserved=inventory.reserved_quantity,
        reason=f"{reason} (Reservation ID: {reservation.id})",
        reference_id=reservation.reference_id,
        user=user,
    )
    return reservation
