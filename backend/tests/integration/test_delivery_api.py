from decimal import Decimal

import pytest
from rest_framework import status
from rest_framework.test import APIClient

from apps.accounts.services import register_user
from apps.authorization.constants import RoleCode
from apps.authorization.services import assign_role_to_user, sync_default_roles_and_permissions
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
from apps.delivery.services import create_shipment_for_order
from apps.inventory.services import get_or_create_inventory
from apps.orders.constants import OrderStatus
from apps.orders.services import create_checkout_order, transition_order_status


@pytest.fixture
def auth_roles():
    sync_default_roles_and_permissions()


@pytest.fixture
def store_admin_user(auth_roles):
    user, _, _ = register_user(email="storeadmin_deliv@example.com", password="AdminPassword123!")
    assign_role_to_user(user=user, role_code=RoleCode.STORE_ADMIN)
    return user


@pytest.fixture
def customer_user(auth_roles):
    user, _, _ = register_user(email="customer_deliv@example.com", password="CustomerPassword123!")
    assign_role_to_user(user=user, role_code=RoleCode.CUSTOMER)
    return user


@pytest.fixture
def other_customer_user(auth_roles):
    user, _, _ = register_user(email="other_deliv@example.com", password="OtherPassword123!")
    assign_role_to_user(user=user, role_code=RoleCode.CUSTOMER)
    return user


@pytest.fixture
def sample_confirmed_order(db, customer_user):
    cat = create_category(name="Footwear")
    prod = create_product(
        name="Running Shoes",
        sku="RS-99",
        base_price=Decimal("80.00"),
        category_id=str(cat.id),
        status=ProductStatus.ACTIVE,
    )
    attr = create_attribute(name="Size", code="size")
    val_9 = create_attribute_value(attribute=attr, value="9")
    var = create_product_variant(
        product=prod,
        sku="RS-99-9",
        base_price=Decimal("80.00"),
        attribute_value_ids=[str(val_9.id)],
    )
    get_or_create_inventory(variant=var, quantity=20)

    cart, _ = get_or_create_cart(user=customer_user)
    add_to_cart(cart=cart, product_id=str(prod.id), variant_id=str(var.id), quantity=1)

    order = create_checkout_order(
        cart=cart,
        customer_email=customer_user.email,
        shipping_address={
            "full_name": "Customer Receiver",
            "phone_number": "+1234567890",
            "street_address_1": "555 Market St",
            "city": "San Francisco",
            "state_or_province": "CA",
            "postal_code": "94105",
            "country": "United States",
        },
        user=customer_user,
    )
    transition_order_status(order_or_id=order, to_status=OrderStatus.PAYMENT_CONFIRMED)
    return order


@pytest.mark.django_db
def test_public_tracking_and_customer_order_shipment_api(
    customer_user, other_customer_user, sample_confirmed_order
):
    shipment = create_shipment_for_order(
        order=sample_confirmed_order,
        carrier=DeliveryCarrier.MANUAL,
        notes="Handle with care",
    )
    tracking_num = shipment.tracking_number

    client = APIClient()

    # 1. Public tracking by tracking number (AllowAny)
    track_res = client.get(f"/api/v1/delivery/tracking/{tracking_num}/")
    assert track_res.status_code == status.HTTP_200_OK
    data = track_res.json()["data"]
    assert data["tracking_number"] == tracking_num
    assert data["status"] == ShipmentStatus.PENDING
    assert len(data["events"]) == 1

    # 2. Customer order shipment detail (Authenticated as owner)
    client.force_authenticate(user=customer_user)
    order_shipment_res = client.get(f"/api/v1/delivery/orders/{sample_confirmed_order.id}/")
    assert order_shipment_res.status_code == status.HTTP_200_OK
    assert order_shipment_res.json()["data"]["tracking_number"] == tracking_num

    # 3. Customer ownership protection: other customer cannot access this shipment
    client.force_authenticate(user=other_customer_user)
    forbidden_res = client.get(f"/api/v1/delivery/orders/{sample_confirmed_order.id}/")
    assert forbidden_res.status_code == status.HTTP_404_NOT_FOUND


@pytest.mark.django_db
def test_admin_shipment_management_lifecycle(store_admin_user, sample_confirmed_order):
    admin_client = APIClient()
    admin_client.force_authenticate(user=store_admin_user)

    # 1. Admin creates shipment
    create_res = admin_client.post(
        "/api/v1/delivery/admin/shipments/create/",
        {
            "order_id": str(sample_confirmed_order.id),
            "carrier": DeliveryCarrier.MANUAL,
            "notes": "Express delivery dispatch",
        },
        format="json",
    )
    assert create_res.status_code == status.HTTP_201_CREATED
    shipment_id = create_res.json()["data"]["id"]
    tracking_number = create_res.json()["data"]["tracking_number"]
    assert tracking_number.startswith("TRK-")

    # 2. Admin lists shipments
    list_res = admin_client.get("/api/v1/delivery/admin/shipments/")
    assert list_res.status_code == status.HTTP_200_OK
    assert list_res.json()["data"]["count"] == 1

    # 3. Admin updates status to PICKED_UP
    status_res = admin_client.post(
        f"/api/v1/delivery/admin/shipments/{shipment_id}/status/",
        {
            "status": ShipmentStatus.PICKED_UP,
            "location": "Central Warehouse Dock 3",
            "description": "Courier loaded parcel onto truck",
        },
        format="json",
    )
    assert status_res.status_code == status.HTTP_200_OK
    assert status_res.json()["data"]["status"] == ShipmentStatus.PICKED_UP

    # 4. Admin logs checkpoint event
    event_res = admin_client.post(
        f"/api/v1/delivery/admin/shipments/{shipment_id}/events/",
        {
            "location": "Regional Sorting Hub",
            "description": "Parcel scanned through automatic sorting line",
        },
        format="json",
    )
    assert event_res.status_code == status.HTTP_201_CREATED

    # 5. Check detail view reflects all events
    detail_res = admin_client.get(f"/api/v1/delivery/admin/shipments/{shipment_id}/")
    assert detail_res.status_code == status.HTTP_200_OK
    assert len(detail_res.json()["data"]["events"]) == 3


@pytest.mark.django_db
def test_admin_delivery_authorization_protection(customer_user):
    client = APIClient()

    # Unauthenticated request
    unauth = client.get("/api/v1/delivery/admin/shipments/")
    assert unauth.status_code in [status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN]

    # Customer role forbidden from admin endpoints
    client.force_authenticate(user=customer_user)
    forbidden = client.get("/api/v1/delivery/admin/shipments/")
    assert forbidden.status_code == status.HTTP_403_FORBIDDEN
