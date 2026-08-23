from decimal import Decimal

import pytest

from apps.accounts.services import register_user
from apps.cart.services import add_to_cart, get_or_create_cart
from apps.catalog.constants import ProductStatus
from apps.catalog.services import (
    create_attribute,
    create_attribute_value,
    create_category,
    create_product,
    create_product_variant,
)
from apps.inventory.constants import ReservationStatus
from apps.inventory.exceptions import InsufficientStockError
from apps.inventory.models import InventoryReservation
from apps.inventory.services import get_or_create_inventory
from apps.orders.constants import DeliveryOption, OrderStatus, PaymentMethod
from apps.orders.exceptions import (
    InvalidOrderStateTransitionError,
)
from apps.orders.selectors import list_customer_orders
from apps.orders.services import (
    cancel_order,
    create_checkout_order,
    transition_order_status,
)


@pytest.fixture
def checkout_setup(db):
    user, _, _ = register_user(email="buyer@example.com", password="BuyerPassword123!")
    cat = create_category(name="Footwear")
    prod = create_product(
        name="Trail Running Shoes",
        sku="TRS-100",
        base_price=Decimal("120.00"),
        category_id=str(cat.id),
        status=ProductStatus.ACTIVE,
    )
    attr = create_attribute(name="Size", code="size")
    val_10 = create_attribute_value(attribute=attr, value="10")
    val_11 = create_attribute_value(attribute=attr, value="11")

    var_10 = create_product_variant(
        product=prod,
        sku="TRS-100-10",
        base_price=Decimal("120.00"),
        attribute_value_ids=[str(val_10.id)],
    )
    var_11 = create_product_variant(
        product=prod,
        sku="TRS-100-11",
        base_price=Decimal("130.00"),
        attribute_value_ids=[str(val_11.id)],
    )

    inv_10 = get_or_create_inventory(variant=var_10, quantity=10)
    inv_11 = get_or_create_inventory(variant=var_11, quantity=3)

    return {
        "user": user,
        "product": prod,
        "var_10": var_10,
        "var_11": var_11,
        "inv_10": inv_10,
        "inv_11": inv_11,
    }


@pytest.fixture
def sample_shipping_address():
    return {
        "full_name": "John Doe",
        "phone_number": "+1234567890",
        "street_address_1": "123 Main Street",
        "street_address_2": "Apt 4B",
        "city": "Metropolis",
        "state_or_province": "NY",
        "postal_code": "10001",
        "country": "United States",
    }


@pytest.mark.django_db
def test_successful_checkout_and_reservation(checkout_setup, sample_shipping_address):
    user = checkout_setup["user"]
    prod = checkout_setup["product"]
    var_10 = checkout_setup["var_10"]
    inv_10 = checkout_setup["inv_10"]

    cart, _ = get_or_create_cart(user=user)
    add_to_cart(cart=cart, product_id=str(prod.id), variant_id=str(var_10.id), quantity=2)

    order = create_checkout_order(
        cart=cart,
        customer_email="buyer@example.com",
        customer_phone="+1234567890",
        shipping_address=sample_shipping_address,
        delivery_option=DeliveryOption.STANDARD,
        payment_method=PaymentMethod.CARD,
        user=user,
    )

    # 1. Verify Order fields and totals
    assert order.order_number.startswith("ORD-")
    assert order.user == user
    assert order.status == OrderStatus.PAYMENT_PENDING
    assert order.subtotal == Decimal("240.00")
    assert order.shipping_cost == Decimal("5.00")
    assert order.total_amount == Decimal("245.00")

    # 2. Verify OrderItem and snapshot
    assert order.items.count() == 1
    item = order.items.first()
    assert item.product_name == "Trail Running Shoes"
    assert item.variant_sku == "TRS-100-10"
    assert item.unit_price == Decimal("120.00")
    assert item.quantity == 2
    assert item.line_total == Decimal("240.00")
    assert len(item.variant_attributes_snapshot) == 1
    assert item.variant_attributes_snapshot[0]["value"] == "10"

    # 3. Verify Inventory reservation created
    inv_10.refresh_from_db()
    assert inv_10.quantity == 10
    assert inv_10.reserved_quantity == 2
    assert inv_10.available_quantity == 8
    assert item.inventory_reservation is not None
    assert item.inventory_reservation.status == ReservationStatus.RESERVED

    # 4. Verify cart was deactivated
    cart.refresh_from_db()
    assert cart.is_active is False


@pytest.mark.django_db
def test_checkout_price_recalculation_and_snapshots(checkout_setup, sample_shipping_address):
    user = checkout_setup["user"]
    prod = checkout_setup["product"]
    var_10 = checkout_setup["var_10"]

    cart, _ = get_or_create_cart(user=user)
    add_to_cart(cart=cart, product_id=str(prod.id), variant_id=str(var_10.id), quantity=1)

    # Change catalog price before checkout from $120 to $150
    var_10.base_price = Decimal("150.00")
    var_10.save()

    order = create_checkout_order(
        cart=cart,
        customer_email="buyer@example.com",
        shipping_address=sample_shipping_address,
        delivery_option=DeliveryOption.EXPRESS,
        user=user,
    )

    # Check recalculated price is used
    assert order.subtotal == Decimal("150.00")
    assert order.shipping_cost == Decimal("15.00")
    assert order.total_amount == Decimal("165.00")
    item = order.items.first()
    assert item.unit_price == Decimal("150.00")

    # Modify catalog product again after order placed -> order snapshot remains immutable!
    prod.name = "Modified Running Shoes"
    prod.save()
    var_10.base_price = Decimal("200.00")
    var_10.save()

    item.refresh_from_db()
    assert item.product_name == "Trail Running Shoes"
    assert item.unit_price == Decimal("150.00")


@pytest.mark.django_db
def test_checkout_fails_atomically_on_insufficient_stock(checkout_setup, sample_shipping_address):
    user = checkout_setup["user"]
    prod = checkout_setup["product"]
    var_11 = checkout_setup["var_11"]  # Only 3 in stock

    cart, _ = get_or_create_cart(user=user)
    # Add 2 items
    add_to_cart(cart=cart, product_id=str(prod.id), variant_id=str(var_11.id), quantity=2)

    # In a separate transaction, another user buys 2 items -> available stock becomes 1
    inv_11 = checkout_setup["inv_11"]
    inv_11.quantity = 1
    inv_11.save()

    # Checkout should fail because cart requested 2, but only 1 is available
    with pytest.raises(InsufficientStockError):
        create_checkout_order(
            cart=cart,
            customer_email="buyer@example.com",
            shipping_address=sample_shipping_address,
            user=user,
        )

    # Verify atomic rollback: no Order or Reservations created for this attempt
    assert list_customer_orders(user=user).count() == 0
    assert InventoryReservation.objects.filter(reference_id__startswith="ORD-").count() == 0


@pytest.mark.django_db
def test_order_state_transitions_and_payment_confirmation(checkout_setup, sample_shipping_address):
    user = checkout_setup["user"]
    prod = checkout_setup["product"]
    var_10 = checkout_setup["var_10"]
    inv_10 = checkout_setup["inv_10"]

    cart, _ = get_or_create_cart(user=user)
    add_to_cart(cart=cart, product_id=str(prod.id), variant_id=str(var_10.id), quantity=2)
    order = create_checkout_order(
        cart=cart,
        customer_email="buyer@example.com",
        shipping_address=sample_shipping_address,
        user=user,
    )
    assert order.status == OrderStatus.PAYMENT_PENDING

    # 1. Transition to PAYMENT_CONFIRMED
    confirmed_order = transition_order_status(
        order_or_id=order,
        to_status=OrderStatus.PAYMENT_CONFIRMED,
        reason="Credit card payment settled",
    )
    assert confirmed_order.status == OrderStatus.PAYMENT_CONFIRMED

    # Verify inventory was consumed upon payment confirmation
    inv_10.refresh_from_db()
    assert inv_10.quantity == 8  # Consumed 2 physical units
    assert inv_10.reserved_quantity == 0
    item = confirmed_order.items.first()
    assert item.inventory_reservation.status == ReservationStatus.CONFIRMED

    # 2. Advance through fulfillment pipeline
    processing_order = transition_order_status(order_or_id=order, to_status=OrderStatus.PROCESSING)
    assert processing_order.status == OrderStatus.PROCESSING

    packed_order = transition_order_status(order_or_id=order, to_status=OrderStatus.PACKED)
    assert packed_order.status == OrderStatus.PACKED

    shipped_order = transition_order_status(order_or_id=order, to_status=OrderStatus.SHIPPED)
    assert shipped_order.status == OrderStatus.SHIPPED

    delivered_order = transition_order_status(order_or_id=order, to_status=OrderStatus.DELIVERED)
    assert delivered_order.status == OrderStatus.DELIVERED

    # 3. Invalid transition from terminal state DELIVERED raises error
    with pytest.raises(InvalidOrderStateTransitionError):
        transition_order_status(order_or_id=delivered_order, to_status=OrderStatus.PROCESSING)


@pytest.mark.django_db
def test_order_cancellation_releases_pending_reservations(checkout_setup, sample_shipping_address):
    user = checkout_setup["user"]
    prod = checkout_setup["product"]
    var_10 = checkout_setup["var_10"]
    inv_10 = checkout_setup["inv_10"]

    cart, _ = get_or_create_cart(user=user)
    add_to_cart(cart=cart, product_id=str(prod.id), variant_id=str(var_10.id), quantity=3)
    order = create_checkout_order(
        cart=cart,
        customer_email="buyer@example.com",
        shipping_address=sample_shipping_address,
        user=user,
    )
    inv_10.refresh_from_db()
    assert inv_10.reserved_quantity == 3

    # Customer cancels unpaid order
    cancelled = cancel_order(order_or_id=order, reason="Found better price elsewhere", user=user)
    assert cancelled.status == OrderStatus.CANCELLED
    assert cancelled.cancellation_reason == "Found better price elsewhere"

    # Verify reservation was released
    inv_10.refresh_from_db()
    assert inv_10.quantity == 10
    assert inv_10.reserved_quantity == 0
    assert inv_10.available_quantity == 10


@pytest.mark.django_db
def test_order_cancellation_restocks_confirmed_orders(checkout_setup, sample_shipping_address):
    user = checkout_setup["user"]
    prod = checkout_setup["product"]
    var_10 = checkout_setup["var_10"]
    inv_10 = checkout_setup["inv_10"]

    cart, _ = get_or_create_cart(user=user)
    add_to_cart(cart=cart, product_id=str(prod.id), variant_id=str(var_10.id), quantity=4)
    order = create_checkout_order(
        cart=cart,
        customer_email="buyer@example.com",
        shipping_address=sample_shipping_address,
        user=user,
    )
    # Payment confirmed -> stock consumed: physical quantity becomes 6
    transition_order_status(order_or_id=order, to_status=OrderStatus.PAYMENT_CONFIRMED)
    inv_10.refresh_from_db()
    assert inv_10.quantity == 6

    # Admin cancels order in PROCESSING state -> physical stock restocked back to 10
    transition_order_status(order_or_id=order, to_status=OrderStatus.PROCESSING)
    cancelled = cancel_order(order_or_id=order, reason="Customer requested refund before packing")
    assert cancelled.status == OrderStatus.CANCELLED

    inv_10.refresh_from_db()
    assert inv_10.quantity == 10
    assert inv_10.available_quantity == 10
