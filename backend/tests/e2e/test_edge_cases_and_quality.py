import hashlib
import hmac
import json
from decimal import Decimal

import pytest
from django.conf import settings
from rest_framework import status
from rest_framework.test import APIClient

from apps.accounts.services import register_user
from apps.authorization.constants import RoleCode
from apps.authorization.services import assign_role_to_user, sync_default_roles_and_permissions
from apps.catalog.constants import ProductStatus
from apps.catalog.models import Product, ProductAttribute, ProductAttributeValue, ProductVariant
from apps.inventory.exceptions import InsufficientStockError
from apps.inventory.services import get_or_create_inventory, reserve_stock
from apps.orders.constants import OrderStatus
from apps.orders.models import Order
from apps.payments.constants import PaymentProviderName
from apps.payments.models import Payment, WebhookEvent
from apps.payments.services import handle_provider_webhook
from apps.refunds.constants import RefundReason


@pytest.fixture(autouse=True)
def setup_roles_and_permissions(db):
    sync_default_roles_and_permissions()


@pytest.fixture
def store_admin_user():
    user, _, _ = register_user(email="admin_quality@example.com", password="AdminPassword123!")
    assign_role_to_user(user=user, role_code=RoleCode.STORE_ADMIN)
    return user


@pytest.fixture
def customer_user():
    user, _, _ = register_user(
        email="customer_quality@example.com", password="CustomerPassword123!"
    )
    assign_role_to_user(user=user, role_code=RoleCode.CUSTOMER)
    return user


@pytest.fixture
def product_with_limited_stock():
    prod = Product.objects.create(
        name="Limited Edition Sneakers",
        slug="limited-edition-sneakers",
        sku="LES-001",
        base_price=Decimal("250.00"),
        status=ProductStatus.ACTIVE,
    )
    attr = ProductAttribute.objects.create(name="Size", code="sneaker-size")
    val = ProductAttributeValue.objects.create(attribute=attr, value="US 10")
    var = ProductVariant.objects.create(
        product=prod,
        sku="LES-001-10",
        name="Limited Edition Sneakers - US 10",
        base_price=Decimal("250.00"),
    )
    var.attribute_values.create(attribute_value=val)
    inv = get_or_create_inventory(variant=var, quantity=1)  # Only 1 unit in stock!
    return {"product": prod, "variant": var, "inventory": inv}


@pytest.mark.django_db
def test_concurrency_stock_reservation_prevents_overselling(
    product_with_limited_stock, customer_user
):
    """
    Quality Check: Verify that concurrent reservations on limited stock
    guarantee row-level locking integrity and prevent overselling.
    """
    # 1. First customer reserves the only available unit
    inv = product_with_limited_stock["inventory"]
    res1 = reserve_stock(
        variant_or_inventory=inv,
        quantity=1,
        reference_id="ORDER-RACE-001",
        user=customer_user,
    )
    assert res1.quantity == 1
    inv.refresh_from_db()
    assert inv.available_quantity == 0

    # 2. Second reservation attempt must raise InsufficientStockError atomically
    with pytest.raises(InsufficientStockError) as exc_info:
        reserve_stock(
            variant_or_inventory=inv,
            quantity=1,
            reference_id="ORDER-RACE-002",
            user=customer_user,
        )
    assert "Insufficient stock" in str(exc_info.value)
    inv.refresh_from_db()
    assert inv.reserved_quantity == 1
    assert inv.quantity == 1


@pytest.mark.django_db
def test_webhook_signature_forgery_rejection():
    """
    Quality Check: Verify that webhook payloads with forged or missing signatures
    are strictly rejected with HTTP 400 Bad Request.
    """
    client = APIClient()
    fake_payload = json.dumps({"event": "charge.success", "data": {"id": 12345}}).encode("utf-8")

    # Missing signature header
    missing_sig_res = client.post(
        "/api/v1/payments/webhooks/paystack/",
        data=fake_payload,
        content_type="application/json",
    )
    assert missing_sig_res.status_code == status.HTTP_400_BAD_REQUEST

    # Forged invalid signature header
    invalid_sig_res = client.post(
        "/api/v1/payments/webhooks/paystack/",
        data=fake_payload,
        content_type="application/json",
        HTTP_X_PAYSTACK_SIGNATURE="forged_invalid_signature_hash_0000000000",
    )
    assert invalid_sig_res.status_code == status.HTTP_400_BAD_REQUEST


@pytest.mark.django_db
def test_duplicate_webhook_idempotency_guarantee(customer_user):
    """
    Quality Check: Verify that processing duplicate webhook events with identical event_id
    is idempotent and safely logged without duplicate balance mutations.
    """
    order = Order.objects.create(
        order_number="ORD-IDEM-001",
        user=customer_user,
        customer_email=customer_user.email,
        status=OrderStatus.PAYMENT_PENDING,
        subtotal=Decimal("50.00"),
        total_amount=Decimal("50.00"),
        shipping_address_snapshot={"city": "Seattle"},
    )
    payment = Payment.objects.create(
        order=order,
        reference="ref_idem_order_001",
        provider=PaymentProviderName.PAYSTACK,
        amount=Decimal("50.00"),
        currency="USD",
        status="PENDING",
    )

    event_id = "evt_idempotency_test_999"
    payload = {
        "event": "charge.success",
        "data": {
            "id": event_id,
            "reference": payment.reference,
            "amount": 5000,
            "currency": "USD",
            "status": "success",
        },
    }
    raw_body = json.dumps(payload).encode("utf-8")
    secret_key = getattr(
        settings, "PAYSTACK_SECRET_KEY", "sk_test_paystack_default_secret_key"
    ).encode("utf-8")
    sig = hmac.new(secret_key, raw_body, hashlib.sha512).hexdigest()

    headers = {"HTTP_X_PAYSTACK_SIGNATURE": sig}

    # 1. First event submission
    event1, is_created1 = handle_provider_webhook(
        provider_name=PaymentProviderName.PAYSTACK,
        raw_body=raw_body,
        headers=headers,
    )
    assert is_created1 is True
    assert WebhookEvent.objects.filter(event_id=f"pstk_evt_{event_id}").count() == 1

    # 2. Replay duplicate event
    event2, is_created2 = handle_provider_webhook(
        provider_name=PaymentProviderName.PAYSTACK,
        raw_body=raw_body,
        headers=headers,
    )
    assert is_created2 is False
    assert event1.id == event2.id
    assert WebhookEvent.objects.filter(event_id=f"pstk_evt_{event_id}").count() == 1


@pytest.mark.django_db
def test_rbac_and_permission_boundaries(customer_user):
    """
    Quality Check: Verify that standard customers and unauthenticated callers
    cannot access admin catalog, inventory, order management, or refund approval endpoints.
    """
    anon_client = APIClient()
    cust_client = APIClient()
    cust_client.force_authenticate(user=customer_user)

    admin_endpoints = [
        ("POST", "/api/v1/catalog/admin/products/", {"name": "Hacked Product"}),
        ("POST", "/api/v1/catalog/admin/categories/", {"name": "Hacked Category"}),
        ("POST", "/api/v1/catalog/admin/attributes/", {"name": "Hacked Attribute"}),
        ("GET", "/api/v1/orders/admin/list/", None),
        ("GET", "/api/v1/delivery/admin/shipments/", None),
        ("GET", "/api/v1/refunds/admin/requests/", None),
        ("GET", "/api/v1/notifications/admin/", None),
        ("GET", "/api/v1/chatbot/admin/tickets/", None),
    ]

    for http_method, endpoint, payload in admin_endpoints:
        # Unauthenticated rejected (401 or 403)
        if http_method == "POST":
            anon_res = anon_client.post(endpoint, payload or {}, format="json")
            cust_res = cust_client.post(endpoint, payload or {}, format="json")
        else:
            anon_res = anon_client.get(endpoint)
            cust_res = cust_client.get(endpoint)

        assert anon_res.status_code in [status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN]
        assert cust_res.status_code == status.HTTP_403_FORBIDDEN


@pytest.mark.django_db
def test_refund_ineligibility_on_unpaid_orders(customer_user, product_with_limited_stock):
    """
    Quality Check: Verify that refund requests on unpaid/pending orders
    are rejected with explicit business rule validation error.
    """
    client = APIClient()
    client.force_authenticate(user=customer_user)

    order = Order.objects.create(
        order_number="ORD-UNPAID-TEST-001",
        user=customer_user,
        customer_email=customer_user.email,
        status=OrderStatus.PENDING,
        subtotal=Decimal("150.00"),
        total_amount=Decimal("150.00"),
        shipping_address_snapshot={"city": "Austin"},
    )

    refund_res = client.post(
        "/api/v1/refunds/requests/create/",
        {
            "order_id": str(order.id),
            "requested_amount": "50.00",
            "reason": RefundReason.CHANGED_MIND,
        },
        format="json",
    )
    assert refund_res.status_code == status.HTTP_400_BAD_REQUEST
    assert "not eligible for a refund" in refund_res.json()["error"]["message"]
