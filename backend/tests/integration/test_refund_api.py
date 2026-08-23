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
from apps.orders.services import create_checkout_order, transition_order_status
from apps.payments.constants import PaymentProviderName, PaymentStatus
from apps.payments.models import Payment
from apps.refunds.constants import RefundReason, RefundStatus


@pytest.fixture
def auth_roles():
    sync_default_roles_and_permissions()


@pytest.fixture
def store_admin_user(auth_roles):
    user, _, _ = register_user(email="admin_refund_api@example.com", password="AdminPassword123!")
    assign_role_to_user(user=user, role_code=RoleCode.STORE_ADMIN)
    return user


@pytest.fixture
def customer_user(auth_roles):
    user, _, _ = register_user(email="cust_refund_api@example.com", password="CustomerPassword123!")
    assign_role_to_user(user=user, role_code=RoleCode.CUSTOMER)
    return user


@pytest.fixture
def other_customer_user(auth_roles):
    user, _, _ = register_user(email="other_refund_api@example.com", password="OtherPassword123!")
    assign_role_to_user(user=user, role_code=RoleCode.CUSTOMER)
    return user


@pytest.fixture
def refundable_order(db, customer_user):
    cat = create_category(name="Dresses")
    prod = create_product(
        name="Summer Floral Dress",
        sku="SFD-01",
        base_price=Decimal("95.00"),
        category_id=str(cat.id),
        status=ProductStatus.ACTIVE,
    )
    attr = create_attribute(name="Size", code="size")
    val_s = create_attribute_value(attribute=attr, value="S")
    var = create_product_variant(
        product=prod,
        sku="SFD-01-S",
        base_price=Decimal("95.00"),
        attribute_value_ids=[str(val_s.id)],
    )
    get_or_create_inventory(variant=var, quantity=15)

    cart, _ = get_or_create_cart(user=customer_user)
    add_to_cart(cart=cart, product_id=str(prod.id), variant_id=str(var.id), quantity=1)

    order = create_checkout_order(
        cart=cart,
        customer_email=customer_user.email,
        shipping_address={
            "full_name": "Dress Buyer",
            "phone_number": "+1234567890",
            "street_address_1": "100 Fashion Ave",
            "city": "New York",
            "state_or_province": "NY",
            "postal_code": "10001",
            "country": "United States",
        },
        delivery_option="STANDARD",
        user=customer_user,
    )
    transition_order_status(order_or_id=order, to_status=OrderStatus.PAYMENT_CONFIRMED)

    payment = Payment.objects.create(
        order=order,
        provider=PaymentProviderName.STRIPE,
        reference="pi_dress_order_95",
        amount=order.total_amount,  # 100.00 (95 + 5)
        currency="USD",
        status=PaymentStatus.SUCCEEDED,
    )
    return {"order": order, "payment": payment}


@pytest.mark.django_db
def test_customer_refund_request_api_workflow(customer_user, other_customer_user, refundable_order):
    order = refundable_order["order"]
    client = APIClient()
    client.force_authenticate(user=customer_user)

    # 1. Customer creates refund request
    create_res = client.post(
        "/api/v1/refunds/requests/create/",
        {
            "order_id": str(order.id),
            "requested_amount": "100.00",
            "reason": RefundReason.DEFECTIVE_ITEM,
            "description": "Seam tore upon arrival",
        },
        format="json",
    )
    assert create_res.status_code == status.HTTP_201_CREATED
    refund_id = create_res.json()["data"]["id"]

    # 2. Customer lists own refund requests
    list_res = client.get("/api/v1/refunds/requests/")
    assert list_res.status_code == status.HTTP_200_OK
    assert list_res.json()["data"]["count"] == 1

    # 3. Customer views refund detail
    detail_res = client.get(f"/api/v1/refunds/requests/{refund_id}/")
    assert detail_res.status_code == status.HTTP_200_OK
    assert detail_res.json()["data"]["requested_amount"] == "100.00"
    assert detail_res.json()["data"]["status"] == RefundStatus.REQUESTED

    # 4. Other customer cannot access this refund request
    other_client = APIClient()
    other_client.force_authenticate(user=other_customer_user)
    unauthorized_res = other_client.get(f"/api/v1/refunds/requests/{refund_id}/")
    assert unauthorized_res.status_code == status.HTTP_404_NOT_FOUND


@pytest.mark.django_db
def test_admin_refund_review_and_approval_workflow(
    store_admin_user, customer_user, refundable_order
):
    order = refundable_order["order"]
    client = APIClient()
    client.force_authenticate(user=customer_user)

    create_res = client.post(
        "/api/v1/refunds/requests/create/",
        {
            "order_id": str(order.id),
            "requested_amount": "100.00",
            "reason": RefundReason.WRONG_ITEM_SENT,
        },
        format="json",
    )
    refund_id = create_res.json()["data"]["id"]

    # Admin workflows
    admin_client = APIClient()
    admin_client.force_authenticate(user=store_admin_user)

    # 1. Admin lists refund requests
    admin_list = admin_client.get("/api/v1/refunds/admin/requests/")
    assert admin_list.status_code == status.HTTP_200_OK
    assert admin_list.json()["data"]["count"] == 1

    # 2. Admin moves to review
    review_res = admin_client.post(
        f"/api/v1/refunds/admin/requests/{refund_id}/review/",
        {"admin_notes": "Return package received and verified"},
        format="json",
    )
    assert review_res.status_code == status.HTTP_200_OK
    assert review_res.json()["data"]["status"] == RefundStatus.UNDER_REVIEW

    # 3. Admin approves and disburses refund
    approve_res = admin_client.post(
        f"/api/v1/refunds/admin/requests/{refund_id}/approve/",
        {"approved_amount": "100.00", "admin_notes": "Full refund authorized"},
        format="json",
    )
    assert approve_res.status_code == status.HTTP_200_OK
    assert approve_res.json()["data"]["status"] == RefundStatus.COMPLETED
    assert approve_res.json()["data"]["approved_amount"] == "100.00"


@pytest.mark.django_db
def test_admin_refund_rejection_workflow(store_admin_user, customer_user, refundable_order):
    order = refundable_order["order"]
    client = APIClient()
    client.force_authenticate(user=customer_user)

    create_res = client.post(
        "/api/v1/refunds/requests/create/",
        {
            "order_id": str(order.id),
            "requested_amount": "50.00",
            "reason": RefundReason.CHANGED_MIND,
        },
        format="json",
    )
    refund_id = create_res.json()["data"]["id"]

    admin_client = APIClient()
    admin_client.force_authenticate(user=store_admin_user)

    reject_res = admin_client.post(
        f"/api/v1/refunds/admin/requests/{refund_id}/reject/",
        {
            "rejection_reason": "Final sale item not eligible for buyer remorse returns",
            "admin_notes": "Clearance catalog item policy applied",
        },
        format="json",
    )
    assert reject_res.status_code == status.HTTP_200_OK
    assert reject_res.json()["data"]["status"] == RefundStatus.REJECTED
    assert (
        reject_res.json()["data"]["rejection_reason"]
        == "Final sale item not eligible for buyer remorse returns"
    )


@pytest.mark.django_db
def test_refund_api_authorization_protection(customer_user):
    client = APIClient()

    # Unauthenticated rejected
    unauth = client.get("/api/v1/refunds/admin/requests/")
    assert unauth.status_code in [status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN]

    # Customer role forbidden from admin endpoints
    client.force_authenticate(user=customer_user)
    cust_forbidden = client.get("/api/v1/refunds/admin/requests/")
    assert cust_forbidden.status_code == status.HTTP_403_FORBIDDEN
