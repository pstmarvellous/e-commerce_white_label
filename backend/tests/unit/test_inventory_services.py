from decimal import Decimal

import pytest

from apps.catalog.constants import ProductStatus
from apps.catalog.services import (
    create_attribute,
    create_attribute_value,
    create_category,
    create_product,
    create_product_variant,
)
from apps.inventory.constants import InventoryChangeType, ReservationStatus
from apps.inventory.exceptions import (
    InsufficientStockError,
    ReservationAlreadyProcessedError,
)
from apps.inventory.models import InventoryReservation
from apps.inventory.selectors import (
    list_inventory_audit_logs,
    list_low_stock_inventories,
)
from apps.inventory.services import (
    adjust_stock,
    bulk_reserve_stock,
    confirm_reservation,
    decrease_stock,
    get_or_create_inventory,
    increase_stock,
    release_reservation,
    reserve_stock,
)


@pytest.fixture
def sample_variant(db):
    cat = create_category(name="Footwear")
    prod = create_product(
        name="Running Shoes",
        sku="SH-001",
        base_price=Decimal("120.00"),
        category_id=str(cat.id),
        status=ProductStatus.ACTIVE,
    )
    attr = create_attribute(name="Size", code="size")
    val = create_attribute_value(attribute=attr, value="10.5")
    variant = create_product_variant(
        product=prod,
        sku="SH-001-105",
        attribute_value_ids=[str(val.id)],
    )
    return variant


@pytest.mark.django_db
def test_inventory_creation_and_defaults(sample_variant):
    inv = get_or_create_inventory(variant=sample_variant, quantity=50, low_stock_threshold=10)
    assert inv.quantity == 50
    assert inv.reserved_quantity == 0
    assert inv.available_quantity == 50
    assert inv.low_stock_threshold == 10
    assert inv.is_trackable is True
    assert inv.is_low_stock is False
    assert inv.is_in_stock is True

    # Audit log created
    logs = list_inventory_audit_logs(inventory_id=str(inv.id))
    assert logs.count() == 1
    assert logs.first().change_type == InventoryChangeType.INITIAL


@pytest.mark.django_db
def test_stock_increase_and_decrease(sample_variant):
    inv = get_or_create_inventory(variant=sample_variant, quantity=20)

    # Increase stock
    updated = increase_stock(
        variant_or_inventory=inv,
        quantity=30,
        reason="Warehouse replenishment",
    )
    assert updated.quantity == 50
    assert updated.available_quantity == 50

    # Decrease stock
    decreased = decrease_stock(
        variant_or_inventory=inv,
        quantity=15,
        reason="Damaged item write-off",
    )
    assert decreased.quantity == 35
    assert decreased.available_quantity == 35

    # Cannot decrease more than available stock
    with pytest.raises(InsufficientStockError):
        decrease_stock(variant_or_inventory=inv, quantity=100)


@pytest.mark.django_db
def test_stock_adjustment_and_thresholds(sample_variant):
    inv = get_or_create_inventory(variant=sample_variant, quantity=20, low_stock_threshold=5)

    # Adjust stock to 4 (triggering low stock)
    adjusted = adjust_stock(
        variant_or_inventory=inv,
        new_quantity=4,
        low_stock_threshold=5,
        reason="Cycle count adjustment",
    )
    assert adjusted.quantity == 4
    assert adjusted.available_quantity == 4
    assert adjusted.is_low_stock is True

    # Selector returns low stock item
    low_stock_items = list(list_low_stock_inventories())
    assert len(low_stock_items) == 1
    assert low_stock_items[0].id == inv.id


@pytest.mark.django_db
def test_reservation_lifecycle_and_available_stock(sample_variant):
    inv = get_or_create_inventory(variant=sample_variant, quantity=10)
    assert inv.available_quantity == 10

    # 1. Reserve 3 units for customer checkout
    res1 = reserve_stock(
        variant_or_inventory=inv,
        quantity=3,
        reference_id="CART-1001",
    )
    inv.refresh_from_db()
    assert inv.quantity == 10
    assert inv.reserved_quantity == 3
    assert inv.available_quantity == 7
    assert res1.status == ReservationStatus.RESERVED

    # 2. Reserve 5 more units
    res2 = reserve_stock(
        variant_or_inventory=inv,
        quantity=5,
        reference_id="CART-1002",
    )
    inv.refresh_from_db()
    assert inv.available_quantity == 2

    # 3. Attempting to reserve 3 more units fails because only 2 are available
    with pytest.raises(InsufficientStockError):
        reserve_stock(variant_or_inventory=inv, quantity=3, reference_id="CART-1003")

    # 4. Release res1 (Cart-1001 abandoned) -> available stock increases back to 5
    released = release_reservation(reservation_or_id=res1, reason="Customer cancelled checkout")
    assert released.status == ReservationStatus.RELEASED
    inv.refresh_from_db()
    assert inv.quantity == 10
    assert inv.reserved_quantity == 5
    assert inv.available_quantity == 5

    # 5. Confirm res2 (Cart-1002 paid) -> physical stock consumed
    confirmed = confirm_reservation(reservation_or_id=res2, reason="Order ORD-99 paid")
    assert confirmed.status == ReservationStatus.CONFIRMED
    inv.refresh_from_db()
    assert inv.quantity == 5
    assert inv.reserved_quantity == 0
    assert inv.available_quantity == 5


@pytest.mark.django_db
def test_already_processed_reservation_cannot_be_modified(sample_variant):
    inv = get_or_create_inventory(variant=sample_variant, quantity=10)
    res = reserve_stock(variant_or_inventory=inv, quantity=2)

    confirm_reservation(reservation_or_id=res)

    # Trying to release an already confirmed reservation fails
    with pytest.raises(ReservationAlreadyProcessedError):
        release_reservation(reservation_or_id=res)

    # Trying to confirm again fails
    with pytest.raises(ReservationAlreadyProcessedError):
        confirm_reservation(reservation_or_id=res)


@pytest.mark.django_db
def test_bulk_reservation_atomic_rollback(sample_variant):
    cat = create_category(name="Tech")
    prod = create_product(
        name="Cable", sku="CBL-01", base_price=Decimal("10.00"), category_id=str(cat.id)
    )
    attr = create_attribute(name="Length", code="length")
    val = create_attribute_value(attribute=attr, value="1m")
    variant2 = create_product_variant(
        product=prod, sku="CBL-01-1M", attribute_value_ids=[str(val.id)]
    )

    inv1 = get_or_create_inventory(variant=sample_variant, quantity=5)
    inv2 = get_or_create_inventory(variant=variant2, quantity=2)

    # Bulk reservation where item 2 has insufficient stock (requested 5, available 2)
    with pytest.raises(InsufficientStockError):
        bulk_reserve_stock(
            items=[(inv1, 2), (inv2, 5)],
            reference_id="ORDER-FAIL",
        )

    # Verify atomic rollback: inv1 was NOT reserved
    inv1.refresh_from_db()
    inv2.refresh_from_db()
    assert inv1.reserved_quantity == 0
    assert inv2.reserved_quantity == 0
    assert InventoryReservation.objects.filter(reference_id="ORDER-FAIL").count() == 0


@pytest.mark.django_db
def test_consecutive_and_concurrent_reservation_limits(sample_variant):
    """
    Verify that multiple reservation requests correctly decrement available stock
    and strictly block overselling once available stock is depleted.
    """
    inv = get_or_create_inventory(variant=sample_variant, quantity=5)
    variant_id = str(sample_variant.id)

    successful_reservations = []
    failed_attempts = 0

    # Attempt 10 reservations of 1 unit each on 5 available units
    for i in range(10):
        try:
            res = reserve_stock(
                variant_or_inventory=variant_id,
                quantity=1,
                reference_id=f"CHECKOUT-{i}",
            )
            successful_reservations.append(res.id)
        except InsufficientStockError:
            failed_attempts += 1

    inv.refresh_from_db()
    assert len(successful_reservations) == 5
    assert failed_attempts == 5
    assert inv.quantity == 5
    assert inv.reserved_quantity == 5
    assert inv.available_quantity == 0
    assert inv.is_in_stock is False
