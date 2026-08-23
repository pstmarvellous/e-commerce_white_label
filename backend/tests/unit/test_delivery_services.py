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
from apps.delivery.constants import DeliveryCarrier, ShipmentStatus
from apps.delivery.exceptions import (
    InvalidShipmentStateTransitionError,
    ShipmentValidationError,
)
from apps.delivery.providers.factory import get_delivery_provider
from apps.delivery.providers.manual import ManualDeliveryProvider
from apps.delivery.services import (
    add_delivery_checkpoint_event,
    create_shipment_for_order,
    update_shipment_status,
)
from apps.inventory.services import get_or_create_inventory
from apps.orders.constants import OrderStatus
from apps.orders.services import create_checkout_order, transition_order_status


@pytest.fixture
def delivery_setup(db):
    user, _, _ = register_user(email="shipper@example.com", password="ShipperPassword123!")
    cat = create_category(name="Apparel")
    prod = create_product(
        name="Winter Jacket",
        sku="WJ-01",
        base_price=Decimal("150.00"),
        category_id=str(cat.id),
        status=ProductStatus.ACTIVE,
    )
    attr = create_attribute(name="Size", code="size")
    val_l = create_attribute_value(attribute=attr, value="L")
    var = create_product_variant(
        product=prod,
        sku="WJ-01-L",
        base_price=Decimal("150.00"),
        attribute_value_ids=[str(val_l.id)],
    )
    get_or_create_inventory(variant=var, quantity=10)

    cart, _ = get_or_create_cart(user=user)
    add_to_cart(cart=cart, product_id=str(prod.id), variant_id=str(var.id), quantity=1)

    order = create_checkout_order(
        cart=cart,
        customer_email="shipper@example.com",
        shipping_address={
            "full_name": "Shipper Person",
            "phone_number": "+1234567890",
            "street_address_1": "100 Delivery Lane",
            "city": "Chicago",
            "state_or_province": "IL",
            "postal_code": "60601",
            "country": "United States",
        },
        user=user,
    )
    # Move order to confirmed state
    transition_order_status(order_or_id=order, to_status=OrderStatus.PAYMENT_CONFIRMED)
    return {"user": user, "order": order, "product": prod, "variant": var}


@pytest.mark.django_db
def test_manual_provider_factory_and_tracking_number():
    provider = get_delivery_provider(DeliveryCarrier.MANUAL)
    assert isinstance(provider, ManualDeliveryProvider)

    trk1 = provider.generate_tracking_number()
    trk2 = provider.generate_tracking_number()
    assert trk1.startswith("TRK-")
    assert trk1 != trk2


@pytest.mark.django_db
def test_create_shipment_success_and_initial_event(delivery_setup):
    order = delivery_setup["order"]
    user = delivery_setup["user"]

    shipment = create_shipment_for_order(
        order=order,
        carrier=DeliveryCarrier.MANUAL,
        notes="Fragile parcel",
        user=user,
    )
    assert shipment.order == order
    assert shipment.status == ShipmentStatus.PENDING
    assert shipment.tracking_number.startswith("TRK-")
    assert shipment.events.count() == 1

    event = shipment.events.first()
    assert event.status == ShipmentStatus.PENDING
    assert "Warehouse Fulfillment" in event.location


@pytest.mark.django_db
def test_create_duplicate_active_shipment_rejected(delivery_setup):
    order = delivery_setup["order"]
    create_shipment_for_order(order=order)

    # Attempting to create second active shipment for same order must fail
    with pytest.raises(ShipmentValidationError):
        create_shipment_for_order(order=order)


@pytest.mark.django_db
def test_shipment_transitions_and_order_synchronization(delivery_setup):
    order = delivery_setup["order"]
    user = delivery_setup["user"]
    shipment = create_shipment_for_order(order=order, user=user)

    # 1. Processing
    s1 = update_shipment_status(
        shipment_or_id=shipment, status=ShipmentStatus.PROCESSING, user=user
    )
    assert s1.status == ShipmentStatus.PROCESSING

    # 2. Picked up
    s2 = update_shipment_status(shipment_or_id=shipment, status=ShipmentStatus.PICKED_UP, user=user)
    assert s2.status == ShipmentStatus.PICKED_UP
    assert s2.shipped_at is not None

    # Order synchronized to SHIPPED
    order.refresh_from_db()
    assert order.status == OrderStatus.SHIPPED

    # 3. In Transit
    s3 = update_shipment_status(
        shipment_or_id=shipment, status=ShipmentStatus.IN_TRANSIT, location="Hub 4", user=user
    )
    assert s3.status == ShipmentStatus.IN_TRANSIT

    # 4. Out for Delivery
    s4 = update_shipment_status(
        shipment_or_id=shipment,
        status=ShipmentStatus.OUT_FOR_DELIVERY,
        location="Chicago Local Van",
        user=user,
    )
    assert s4.status == ShipmentStatus.OUT_FOR_DELIVERY

    order.refresh_from_db()
    assert order.status == OrderStatus.OUT_FOR_DELIVERY

    # 5. Delivered
    s5 = update_shipment_status(
        shipment_or_id=shipment,
        status=ShipmentStatus.DELIVERED,
        location="Customer Front Door",
        user=user,
    )
    assert s5.status == ShipmentStatus.DELIVERED
    assert s5.delivered_at is not None

    order.refresh_from_db()
    assert order.status == OrderStatus.DELIVERED


@pytest.mark.django_db
def test_invalid_shipment_state_transition_rejected(delivery_setup):
    order = delivery_setup["order"]
    shipment = create_shipment_for_order(order=order)

    # Cannot jump directly from PENDING to DELIVERED
    with pytest.raises(InvalidShipmentStateTransitionError):
        update_shipment_status(shipment_or_id=shipment, status=ShipmentStatus.DELIVERED)


@pytest.mark.django_db
def test_add_checkpoint_event_logging(delivery_setup):
    order = delivery_setup["order"]
    user = delivery_setup["user"]
    shipment = create_shipment_for_order(order=order, user=user)

    update_shipment_status(shipment_or_id=shipment, status=ShipmentStatus.IN_TRANSIT)

    event = add_delivery_checkpoint_event(
        shipment_or_id=shipment,
        location="Sorting Facility Dallas",
        description="Scanned at distribution conveyor belt",
        user=user,
    )
    assert event.location == "Sorting Facility Dallas"
    assert shipment.events.count() == 3
