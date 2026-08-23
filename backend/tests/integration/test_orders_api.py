import uuid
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
from apps.inventory.services import get_or_create_inventory
from apps.orders.constants import OrderStatus


@pytest.fixture
def auth_roles():
    sync_default_roles_and_permissions()


@pytest.fixture
def store_admin_user(auth_roles):
    user, _, _ = register_user(
        email="storeadmin_orders@example.com", password="StoreAdminPassword123!"
    )
    assign_role_to_user(user=user, role_code=RoleCode.STORE_ADMIN)
    return user


@pytest.fixture
def customer_user(auth_roles):
    user, _, _ = register_user(email="customer_orders@example.com", password="CustomerPassword123!")
    assign_role_to_user(user=user, role_code=RoleCode.CUSTOMER)
    return user


@pytest.fixture
def order_api_setup(db):
    cat = create_category(name="Accessories")
    prod = create_product(
        name="Leather Belt",
        sku="LB-01",
        base_price=Decimal("45.00"),
        category_id=str(cat.id),
        status=ProductStatus.ACTIVE,
    )
    attr = create_attribute(name="Size", code="size")
    val_m = create_attribute_value(attribute=attr, value="M")
    var_m = create_product_variant(
        product=prod,
        sku="LB-01-M",
        base_price=Decimal("45.00"),
        attribute_value_ids=[str(val_m.id)],
    )
    get_or_create_inventory(variant=var_m, quantity=20)
    return {"product": prod, "variant": var_m}


@pytest.fixture
def shipping_payload():
    return {
        "full_name": "Alice Wonderland",
        "phone_number": "+1987654321",
        "street_address_1": "456 Elm Street",
        "city": "Wonderland",
        "state_or_province": "CA",
        "postal_code": "90210",
        "country": "United States",
    }


@pytest.mark.django_db
def test_guest_and_customer_checkout_api(customer_user, order_api_setup, shipping_payload):
    client = APIClient()
    prod = order_api_setup["product"]
    var_m = order_api_setup["variant"]

    # 1. Guest checkout workflow
    guest_token = str(uuid.uuid4())
    guest_cart, _ = get_or_create_cart(guest_token=guest_token)
    add_to_cart(cart=guest_cart, product_id=str(prod.id), variant_id=str(var_m.id), quantity=1)

    checkout_res = client.post(
        "/api/v1/orders/checkout/",
        {
            "cart_id": str(guest_cart.id),
            "customer_email": "guestbuyer@example.com",
            "shipping_address": shipping_payload,
            "delivery_option": "STANDARD",
            "payment_method": "CARD",
        },
        format="json",
    )
    assert checkout_res.status_code == status.HTTP_201_CREATED
    order_data = checkout_res.json()["data"]
    assert order_data["order_number"].startswith("ORD-")
    assert order_data["total_amount"] == "50.00"  # 45.00 + 5.00 shipping

    # 2. Authenticated customer checkout workflow
    client.force_authenticate(user=customer_user)
    cust_cart, _ = get_or_create_cart(user=customer_user)
    add_to_cart(cart=cust_cart, product_id=str(prod.id), variant_id=str(var_m.id), quantity=2)

    cust_checkout_res = client.post(
        "/api/v1/orders/checkout/",
        {
            "customer_email": customer_user.email,
            "shipping_address": shipping_payload,
            "delivery_option": "EXPRESS",
            "payment_method": "CARD",
        },
        format="json",
    )
    assert cust_checkout_res.status_code == status.HTTP_201_CREATED
    cust_order_data = cust_checkout_res.json()["data"]
    order_id = cust_order_data["id"]

    # 3. Customer order list
    list_res = client.get("/api/v1/orders/")
    assert list_res.status_code == status.HTTP_200_OK
    assert list_res.json()["data"]["count"] == 1

    # 4. Customer order detail
    detail_res = client.get(f"/api/v1/orders/{order_id}/")
    assert detail_res.status_code == status.HTTP_200_OK
    assert detail_res.json()["data"]["total_amount"] == "105.00"  # 90.00 + 15.00 shipping

    # 5. Customer cancel order
    cancel_res = client.post(
        f"/api/v1/orders/{order_id}/cancel/",
        {"reason": "Changed my mind"},
        format="json",
    )
    assert cancel_res.status_code == status.HTTP_200_OK
    assert cancel_res.json()["data"]["status"] == OrderStatus.CANCELLED


@pytest.mark.django_db
def test_admin_order_management_and_transitions(
    store_admin_user, customer_user, order_api_setup, shipping_payload
):
    client = APIClient()
    prod = order_api_setup["product"]
    var_m = order_api_setup["variant"]

    # Customer creates an order
    cust_cart, _ = get_or_create_cart(user=customer_user)
    add_to_cart(cart=cust_cart, product_id=str(prod.id), variant_id=str(var_m.id), quantity=1)

    client.force_authenticate(user=customer_user)
    checkout_res = client.post(
        "/api/v1/orders/checkout/",
        {
            "customer_email": customer_user.email,
            "shipping_address": shipping_payload,
        },
        format="json",
    )
    order_id = checkout_res.json()["data"]["id"]

    # Admin actions
    admin_client = APIClient()
    admin_client.force_authenticate(user=store_admin_user)

    # 1. Admin lists orders
    admin_list = admin_client.get("/api/v1/orders/admin/list/")
    assert admin_list.status_code == status.HTTP_200_OK
    assert admin_list.json()["data"]["count"] == 1

    # 2. Admin advances order state to PAYMENT_CONFIRMED
    transition_res = admin_client.post(
        f"/api/v1/orders/admin/{order_id}/transition/",
        {"to_status": OrderStatus.PAYMENT_CONFIRMED, "reason": "Verified bank transfer"},
        format="json",
    )
    assert transition_res.status_code == status.HTTP_200_OK
    assert transition_res.json()["data"]["status"] == OrderStatus.PAYMENT_CONFIRMED
    assert transition_res.json()["data"]["is_paid"] is True

    # 3. Admin advances to PROCESSING
    proc_res = admin_client.post(
        f"/api/v1/orders/admin/{order_id}/transition/",
        {"to_status": OrderStatus.PROCESSING, "reason": "Sent to warehouse fulfillment"},
        format="json",
    )
    assert proc_res.status_code == status.HTTP_200_OK
    assert proc_res.json()["data"]["status"] == OrderStatus.PROCESSING


@pytest.mark.django_db
def test_admin_orders_authorization_protection(customer_user):
    client = APIClient()

    # Unauthenticated request rejected
    unauth = client.get("/api/v1/orders/admin/list/")
    assert unauth.status_code in [status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN]

    # Customer role forbidden from admin endpoints
    client.force_authenticate(user=customer_user)
    cust_forbidden = client.get("/api/v1/orders/admin/list/")
    assert cust_forbidden.status_code == status.HTTP_403_FORBIDDEN
