from django.db.models import F, Q, QuerySet

from .exceptions import InventoryNotFoundError, ReservationNotFoundError
from .models import Inventory, InventoryAuditLog, InventoryReservation


def get_inventory_for_variant(variant_id: str) -> Inventory:
    """Retrieve inventory record for a product variant."""
    try:
        return Inventory.objects.select_related("variant", "variant__product").get(
            variant_id=variant_id
        )
    except Inventory.DoesNotExist as err:
        from apps.catalog.models import ProductVariant

        variant = ProductVariant.objects.filter(id=variant_id).first()
        if variant:
            inv, _ = Inventory.objects.get_or_create(
                variant=variant,
                defaults={
                    "quantity": 0,
                    "reserved_quantity": 0,
                    "low_stock_threshold": 5,
                    "is_trackable": True,
                },
            )
            return inv
        raise InventoryNotFoundError(
            f"Inventory record for variant '{variant_id}' not found."
        ) from err


def get_inventory_by_id(inventory_id: str) -> Inventory:
    """Retrieve inventory record by UUID."""
    try:
        return Inventory.objects.select_related("variant", "variant__product").get(id=inventory_id)
    except Inventory.DoesNotExist as err:
        raise InventoryNotFoundError(
            f"Inventory record with ID '{inventory_id}' not found."
        ) from err


def list_inventories(
    is_low_stock: bool | None = None,
    search: str | None = None,
) -> QuerySet[Inventory]:
    """List inventory records with variant/product preloaded and optional filters."""
    qs = (
        Inventory.objects.all()
        .select_related("variant", "variant__product")
        .order_by("variant__product__name", "variant__sku")
    )

    if is_low_stock is True:
        qs = qs.filter(
            is_trackable=True,
            quantity__lte=F("reserved_quantity") + F("low_stock_threshold"),
        )
    elif is_low_stock is False:
        qs = qs.filter(
            Q(is_trackable=False)
            | Q(quantity__gt=F("reserved_quantity") + F("low_stock_threshold"))
        )

    if search:
        query = search.strip()
        qs = qs.filter(
            Q(variant__sku__icontains=query)
            | Q(variant__name__icontains=query)
            | Q(variant__product__name__icontains=query)
            | Q(variant__product__sku__icontains=query)
        )

    return qs


def list_low_stock_inventories() -> QuerySet[Inventory]:
    """Retrieve all trackable inventory items currently at or below their low stock threshold."""
    return list_inventories(is_low_stock=True)


def get_reservation_by_id(reservation_id: str) -> InventoryReservation:
    """Retrieve reservation record by UUID."""
    try:
        return InventoryReservation.objects.select_related("inventory", "inventory__variant").get(
            id=reservation_id
        )
    except InventoryReservation.DoesNotExist as err:
        raise ReservationNotFoundError(f"Reservation '{reservation_id}' not found.") from err


def list_reservations(
    reference_id: str | None = None,
    status: str | None = None,
) -> QuerySet[InventoryReservation]:
    """List reservations filtered by reference_id or status."""
    qs = InventoryReservation.objects.all().select_related("inventory", "inventory__variant")
    if reference_id:
        qs = qs.filter(reference_id=reference_id)
    if status:
        qs = qs.filter(status=status)
    return qs.order_by("-created_at")


def list_inventory_audit_logs(inventory_id: str) -> QuerySet[InventoryAuditLog]:
    """Retrieve all audit logs for an inventory record."""
    return (
        InventoryAuditLog.objects.filter(inventory_id=inventory_id)
        .select_related("created_by")
        .order_by("-created_at")
    )
