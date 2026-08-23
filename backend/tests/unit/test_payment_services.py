import hashlib
import hmac
import json
import time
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
from apps.inventory.services import get_or_create_inventory
from apps.orders.constants import OrderStatus
from apps.orders.services import create_checkout_order
from apps.payments.constants import (
    PaymentProviderName,
    PaymentStatus,
    WebhookStatus,
)
from apps.payments.exceptions import (
    InvalidWebhookSignatureError,
    PaymentNotEligibleError,
    PaymentValidationError,
)
from apps.payments.providers.factory import get_payment_provider
from apps.payments.providers.paystack import PaystackProvider
from apps.payments.providers.stripe import StripeProvider
from apps.payments.services import (
    confirm_cod_payment_collection,
    handle_provider_webhook,
    initialize_order_payment,
    refund_order_payment,
    verify_and_confirm_payment,
)


@pytest.fixture
def payment_test_setup(db):
    user, _, _ = register_user(email="payer@example.com", password="PayerPassword123!")
    cat = create_category(name="Gadgets")
    prod = create_product(
        name="Wireless Headphones",
        sku="WH-01",
        base_price=Decimal("100.00"),
        category_id=str(cat.id),
        status=ProductStatus.ACTIVE,
    )
    attr = create_attribute(name="Color", code="color")
    val_black = create_attribute_value(attribute=attr, value="Black")
    var = create_product_variant(
        product=prod,
        sku="WH-01-BLK",
        base_price=Decimal("100.00"),
        attribute_value_ids=[str(val_black.id)],
    )
    get_or_create_inventory(variant=var, quantity=10)

    cart, _ = get_or_create_cart(user=user)
    add_to_cart(cart=cart, product_id=str(prod.id), variant_id=str(var.id), quantity=1)

    order = create_checkout_order(
        cart=cart,
        customer_email="payer@example.com",
        shipping_address={
            "full_name": "Test Payer",
            "phone_number": "+1234567890",
            "street_address_1": "100 Tech Blvd",
            "city": "Silicon Valley",
            "state_or_province": "CA",
            "postal_code": "94016",
            "country": "United States",
        },
        delivery_option="STANDARD",
        user=user,
    )
    return {"user": user, "order": order, "product": prod, "variant": var}


@pytest.mark.django_db
def test_provider_factory_resolution():
    paystack = get_payment_provider(PaymentProviderName.PAYSTACK)
    assert isinstance(paystack, PaystackProvider)

    stripe = get_payment_provider(PaymentProviderName.STRIPE)
    assert isinstance(stripe, StripeProvider)


@pytest.mark.django_db
def test_paystack_initialization_and_verification(payment_test_setup):
    order = payment_test_setup["order"]

    # 1. Initialize Paystack payment
    payment, init_data = initialize_order_payment(
        order=order,
        provider_name=PaymentProviderName.PAYSTACK,
        return_url="https://store.example.com/checkout/callback",
    )
    assert payment.provider == PaymentProviderName.PAYSTACK
    assert payment.status == PaymentStatus.PENDING
    assert payment.amount == Decimal("105.00")  # 100 + 5 shipping
    assert "reference" in init_data
    assert init_data["checkout_url"].startswith("https://checkout.paystack.com/")

    # 2. Server-to-server verification
    verified_payment = verify_and_confirm_payment(reference=payment.reference)
    assert verified_payment.status == PaymentStatus.SUCCEEDED
    assert verified_payment.paid_at is not None

    # Order advanced to PAYMENT_CONFIRMED
    order.refresh_from_db()
    assert order.status == OrderStatus.PAYMENT_CONFIRMED


@pytest.mark.django_db
def test_stripe_initialization_and_signature_validation(payment_test_setup):
    order = payment_test_setup["order"]

    payment, init_data = initialize_order_payment(
        order=order,
        provider_name=PaymentProviderName.STRIPE,
    )
    assert payment.provider == PaymentProviderName.STRIPE
    assert init_data["reference"].startswith("pi_")
    assert "client_secret" in init_data

    # Test Stripe signature verification helper
    provider: StripeProvider = get_payment_provider(PaymentProviderName.STRIPE)  # type: ignore
    raw_body = b'{"id": "evt_test", "type": "payment_intent.succeeded"}'
    ts = str(int(time.time()))
    secret = provider._get_webhook_secret().encode("utf-8")
    sig = hmac.new(secret, f"{ts}.".encode() + raw_body, hashlib.sha256).hexdigest()
    header_val = f"t={ts},v1={sig}"

    assert (
        provider.verify_webhook_signature(
            raw_body=raw_body, headers={"stripe-signature": header_val}
        )
        is True
    )
    assert (
        provider.verify_webhook_signature(
            raw_body=raw_body, headers={"stripe-signature": "t=123,v1=bad_sig"}
        )
        is False
    )


@pytest.mark.django_db
def test_paystack_webhook_signature_and_event_handling(payment_test_setup):
    order = payment_test_setup["order"]
    payment, _ = initialize_order_payment(order=order, provider_name=PaymentProviderName.PAYSTACK)

    provider: PaystackProvider = get_payment_provider(PaymentProviderName.PAYSTACK)  # type: ignore
    payload = {
        "event": "charge.success",
        "data": {
            "id": 998877,
            "reference": payment.reference,
            "amount": int(payment.amount * 100),
            "currency": "USD",
            "status": "success",
        },
    }
    raw_body = json.dumps(payload).encode("utf-8")
    secret = provider._get_secret_key().encode("utf-8")
    signature = hmac.new(secret, raw_body, hashlib.sha512).hexdigest()

    # 1. Invalid signature raises error
    with pytest.raises(InvalidWebhookSignatureError):
        handle_provider_webhook(
            provider_name=PaymentProviderName.PAYSTACK,
            raw_body=raw_body,
            headers={"x-paystack-signature": "invalid_sig_abc"},
        )

    # 2. Valid webhook processes successfully
    event, is_new = handle_provider_webhook(
        provider_name=PaymentProviderName.PAYSTACK,
        raw_body=raw_body,
        headers={"x-paystack-signature": signature},
    )
    assert is_new is True
    assert event.status == WebhookStatus.PROCESSED

    payment.refresh_from_db()
    assert payment.status == PaymentStatus.SUCCEEDED

    # 3. Duplicate webhook returns idempotently without re-triggering
    event_dup, is_new_dup = handle_provider_webhook(
        provider_name=PaymentProviderName.PAYSTACK,
        raw_body=raw_body,
        headers={"x-paystack-signature": signature},
    )
    assert is_new_dup is False
    assert event_dup.id == event.id


@pytest.mark.django_db
def test_verification_security_checks_amount_and_currency_mismatch(payment_test_setup):
    order = payment_test_setup["order"]
    payment, _ = initialize_order_payment(order=order, provider_name=PaymentProviderName.PAYSTACK)

    # Test failure on corrupted verification amount
    class TamperedProvider(PaystackProvider):
        def verify_payment(self, reference, expected_amount=None, expected_currency=None):
            return {
                "is_success": True,
                "status": "success",
                "amount": Decimal("10.00"),  # Tampered: expected 105.00
                "currency": "USD",
                "paid_at": None,
                "raw_response": {},
            }

    # Inject tampered provider into registry for this test
    from apps.payments.providers import factory

    factory._PROVIDER_REGISTRY[PaymentProviderName.PAYSTACK] = TamperedProvider

    try:
        with pytest.raises(PaymentValidationError) as exc_info:
            verify_and_confirm_payment(reference=payment.reference)
        assert "Payment amount mismatch" in str(exc_info.value)
    finally:
        factory._PROVIDER_REGISTRY[PaymentProviderName.PAYSTACK] = PaystackProvider


@pytest.mark.django_db
def test_cash_on_delivery_flow_and_confirmation(payment_test_setup):
    order = payment_test_setup["order"]

    # 1. Initialize COD
    payment, init_data = initialize_order_payment(
        order=order,
        provider_name=PaymentProviderName.CASH_ON_DELIVERY,
    )
    assert payment.provider == PaymentProviderName.CASH_ON_DELIVERY
    assert payment.status == PaymentStatus.PENDING

    # 2. Staff confirms cash collection
    confirmed_payment = confirm_cod_payment_collection(payment_or_reference=payment)
    assert confirmed_payment.status == PaymentStatus.SUCCEEDED

    order.refresh_from_db()
    assert order.status == OrderStatus.PAYMENT_CONFIRMED


@pytest.mark.django_db
def test_cod_exceeding_max_amount_rejected(payment_test_setup):
    order = payment_test_setup["order"]
    order.total_amount = Decimal("9999.00")  # Exceeds max COD limit
    order.save()

    with pytest.raises(PaymentNotEligibleError):
        initialize_order_payment(order=order, provider_name=PaymentProviderName.CASH_ON_DELIVERY)


@pytest.mark.django_db
def test_payment_refund_flow(payment_test_setup):
    order = payment_test_setup["order"]
    payment, _ = initialize_order_payment(order=order, provider_name=PaymentProviderName.STRIPE)
    verify_and_confirm_payment(reference=payment.reference)
    payment.refresh_from_db()
    assert payment.status == PaymentStatus.SUCCEEDED

    # 1. Partial refund of $50.00
    p1 = refund_order_payment(
        payment_or_id=payment, amount=Decimal("50.00"), reason="Customer requested partial return"
    )
    assert p1.status == PaymentStatus.PARTIALLY_REFUNDED
    assert p1.refunded_amount == Decimal("50.00")
    assert p1.refundable_amount == Decimal("55.00")

    # 2. Remaining refund of $55.00
    p2 = refund_order_payment(
        payment_or_id=payment, amount=Decimal("55.00"), reason="Return finalized"
    )
    assert p2.status == PaymentStatus.REFUNDED
    assert p2.refunded_amount == Decimal("105.00")
    assert p2.refundable_amount == Decimal("0.00")
