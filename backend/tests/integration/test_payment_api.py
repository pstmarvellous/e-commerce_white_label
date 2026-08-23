import hashlib
import hmac
import json
import time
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
from apps.orders.services import create_checkout_order
from apps.payments.constants import PaymentProviderName, PaymentStatus
from apps.payments.providers.factory import get_payment_provider
from apps.payments.providers.paystack import PaystackProvider
from apps.payments.providers.stripe import StripeProvider


@pytest.fixture
def auth_roles():
    sync_default_roles_and_permissions()


@pytest.fixture
def store_admin_user(auth_roles):
    user, _, _ = register_user(email="storeadmin_pay@example.com", password="AdminPassword123!")
    assign_role_to_user(user=user, role_code=RoleCode.STORE_ADMIN)
    return user


@pytest.fixture
def customer_user(auth_roles):
    user, _, _ = register_user(email="customer_pay@example.com", password="CustomerPassword123!")
    assign_role_to_user(user=user, role_code=RoleCode.CUSTOMER)
    return user


@pytest.fixture
def payment_api_setup(db):
    cat = create_category(name="Clothing")
    prod = create_product(
        name="Linen Shirt",
        sku="LS-10",
        base_price=Decimal("60.00"),
        category_id=str(cat.id),
        status=ProductStatus.ACTIVE,
    )
    attr = create_attribute(name="Size", code="size")
    val_m = create_attribute_value(attribute=attr, value="M")
    var_m = create_product_variant(
        product=prod,
        sku="LS-10-M",
        base_price=Decimal("60.00"),
        attribute_value_ids=[str(val_m.id)],
    )
    get_or_create_inventory(variant=var_m, quantity=15)
    return {"product": prod, "variant": var_m}


@pytest.fixture
def sample_order(payment_api_setup, customer_user):
    prod = payment_api_setup["product"]
    var_m = payment_api_setup["variant"]

    cart, _ = get_or_create_cart(user=customer_user)
    add_to_cart(cart=cart, product_id=str(prod.id), variant_id=str(var_m.id), quantity=1)

    order = create_checkout_order(
        cart=cart,
        customer_email=customer_user.email,
        shipping_address={
            "full_name": "Customer Pay",
            "phone_number": "+1234567890",
            "street_address_1": "100 Pine St",
            "city": "Seattle",
            "state_or_province": "WA",
            "postal_code": "98101",
            "country": "United States",
        },
        delivery_option="STANDARD",
        user=customer_user,
    )
    return order


@pytest.mark.django_db
def test_payment_initialize_and_verify_endpoints(customer_user, sample_order):
    client = APIClient()
    client.force_authenticate(user=customer_user)

    # 1. Initialize payment endpoint
    init_res = client.post(
        "/api/v1/payments/initialize/",
        {
            "order_id": str(sample_order.id),
            "provider": PaymentProviderName.STRIPE,
            "return_url": "https://store.example.com/checkout/complete",
        },
        format="json",
    )
    assert init_res.status_code == status.HTTP_200_OK
    init_data = init_res.json()["data"]
    reference = init_data["reference"]
    assert reference.startswith("pi_")

    # 2. Verify payment endpoint
    verify_res = client.post(
        "/api/v1/payments/verify/",
        {"reference": reference, "provider": PaymentProviderName.STRIPE},
        format="json",
    )
    assert verify_res.status_code == status.HTTP_200_OK
    assert verify_res.json()["data"]["status"] == PaymentStatus.SUCCEEDED

    sample_order.refresh_from_db()
    assert sample_order.status == OrderStatus.PAYMENT_CONFIRMED


@pytest.mark.django_db
def test_paystack_webhook_endpoint(sample_order):
    client = APIClient()

    # Initialize payment first
    init_res = client.post(
        "/api/v1/payments/initialize/",
        {
            "order_id": str(sample_order.id),
            "provider": PaymentProviderName.PAYSTACK,
        },
        format="json",
    )
    reference = init_res.json()["data"]["reference"]

    # Construct webhook payload
    provider: PaystackProvider = get_payment_provider(PaymentProviderName.PAYSTACK)  # type: ignore
    payload = {
        "event": "charge.success",
        "data": {
            "id": 1234567,
            "reference": reference,
            "amount": int(sample_order.total_amount * 100),
            "currency": "USD",
            "status": "success",
        },
    }
    raw_body = json.dumps(payload).encode("utf-8")
    sig = hmac.new(provider._get_secret_key().encode("utf-8"), raw_body, hashlib.sha512).hexdigest()

    # Post webhook
    wh_res = client.post(
        "/api/v1/payments/webhooks/paystack/",
        data=raw_body,
        content_type="application/json",
        HTTP_X_PAYSTACK_SIGNATURE=sig,
    )
    assert wh_res.status_code == status.HTTP_200_OK
    assert wh_res.json() == {"status": "ok"}

    sample_order.refresh_from_db()
    assert sample_order.status == OrderStatus.PAYMENT_CONFIRMED


@pytest.mark.django_db
def test_stripe_webhook_endpoint(sample_order):
    client = APIClient()
    init_res = client.post(
        "/api/v1/payments/initialize/",
        {
            "order_id": str(sample_order.id),
            "provider": PaymentProviderName.STRIPE,
        },
        format="json",
    )
    reference = init_res.json()["data"]["reference"]

    provider: StripeProvider = get_payment_provider(PaymentProviderName.STRIPE)  # type: ignore
    payload = {
        "id": "evt_stripe_123",
        "type": "payment_intent.succeeded",
        "data": {
            "object": {
                "id": reference,
                "amount_received": int(sample_order.total_amount * 100),
                "currency": "usd",
                "status": "succeeded",
            }
        },
    }
    raw_body = json.dumps(payload).encode("utf-8")
    ts = str(int(time.time()))
    secret = provider._get_webhook_secret().encode("utf-8")
    sig = hmac.new(secret, f"{ts}.".encode() + raw_body, hashlib.sha256).hexdigest()

    wh_res = client.post(
        "/api/v1/payments/webhooks/stripe/",
        data=raw_body,
        content_type="application/json",
        HTTP_STRIPE_SIGNATURE=f"t={ts},v1={sig}",
    )
    assert wh_res.status_code == status.HTTP_200_OK
    assert wh_res.json() == {"received": True}

    sample_order.refresh_from_db()
    assert sample_order.status == OrderStatus.PAYMENT_CONFIRMED


@pytest.mark.django_db
def test_admin_cod_confirmation_and_payment_list(store_admin_user, sample_order):
    client = APIClient()

    # Initialize COD payment
    init_res = client.post(
        "/api/v1/payments/initialize/",
        {
            "order_id": str(sample_order.id),
            "provider": PaymentProviderName.CASH_ON_DELIVERY,
        },
        format="json",
    )
    reference = init_res.json()["data"]["reference"]

    # Admin confirms COD payment collection
    admin_client = APIClient()
    admin_client.force_authenticate(user=store_admin_user)

    cod_res = admin_client.post(
        "/api/v1/payments/admin/cod/confirm/",
        {"reference": reference},
        format="json",
    )
    assert cod_res.status_code == status.HTTP_200_OK
    assert cod_res.json()["data"]["status"] == PaymentStatus.SUCCEEDED

    sample_order.refresh_from_db()
    assert sample_order.status == OrderStatus.PAYMENT_CONFIRMED

    # Admin lists all payments
    list_res = admin_client.get("/api/v1/payments/admin/")
    assert list_res.status_code == status.HTTP_200_OK
    assert list_res.json()["data"]["count"] == 1
