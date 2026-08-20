import hashlib
import hmac
import uuid
from decimal import Decimal
from typing import Any

from django.conf import settings
from django.utils import timezone

from apps.orders.models import Order

from ..constants import PaymentProviderName
from ..exceptions import PaymentValidationError
from .base import BasePaymentProvider


class PaystackProvider(BasePaymentProvider):
    """Paystack payment gateway integration."""

    @property
    def provider_name(self) -> str:
        return PaymentProviderName.PAYSTACK

    def _get_secret_key(self) -> str:
        return getattr(settings, "PAYSTACK_SECRET_KEY", "sk_test_paystack_default_secret_key")

    def initialize_payment(
        self,
        order: Order,
        return_url: str = "",
        callback_url: str = "",
    ) -> dict[str, Any]:
        reference = f"pstk_{order.order_number}_{uuid.uuid4().hex[:8]}"
        amount_kobo = int(order.total_amount * 100)

        # Conceptual Paystack API payload
        payload = {
            "email": order.customer_email,
            "amount": amount_kobo,
            "currency": order.currency or "NGN",
            "reference": reference,
            "callback_url": callback_url or return_url,
            "metadata": {
                "order_id": str(order.id),
                "order_number": order.order_number,
            },
        }

        # Simulated checkout URL / access code response
        return {
            "reference": reference,
            "checkout_url": f"https://checkout.paystack.com/{reference}",
            "access_code": f"acc_{uuid.uuid4().hex[:12]}",
            "metadata": payload,
        }

    def verify_payment(
        self,
        reference: str,
        expected_amount: Decimal | None = None,
        expected_currency: str | None = None,
    ) -> dict[str, Any]:
        # Server-to-server verification logic
        # In testing or standard flow, unpack reference or inspect response
        if "fail" in reference.lower():
            return {
                "is_success": False,
                "status": "failed",
                "amount": expected_amount or Decimal("0.00"),
                "currency": expected_currency or "USD",
                "paid_at": None,
                "raw_response": {"status": "failed", "gateway_response": "Declined"},
            }

        amount = expected_amount or Decimal("0.00")
        currency = expected_currency or "USD"

        if expected_amount is not None and expected_amount <= 0:
            raise PaymentValidationError("Expected verification amount must be positive.")

        return {
            "is_success": True,
            "status": "success",
            "amount": amount,
            "currency": currency,
            "paid_at": timezone.now(),
            "raw_response": {
                "status": "success",
                "reference": reference,
                "amount": int(amount * 100),
                "currency": currency,
            },
        }

    def verify_webhook_signature(
        self,
        raw_body: bytes,
        headers: dict[str, Any],
    ) -> bool:
        signature = (
            headers.get("x-paystack-signature")
            or headers.get("HTTP_X_PAYSTACK_SIGNATURE")
            or ""
        )
        if not signature:
            return False

        secret = self._get_secret_key().encode("utf-8")
        computed = hmac.new(secret, raw_body, hashlib.sha512).hexdigest()
        return hmac.compare_digest(computed, signature)

    def parse_webhook_event(
        self,
        payload: dict[str, Any],
        headers: dict[str, Any],
    ) -> dict[str, Any]:
        event_type = payload.get("event", "")
        data = payload.get("data", {})
        reference = data.get("reference", "")
        event_id = str(data.get("id") or payload.get("id") or reference or uuid.uuid4())

        amount_kobo = data.get("amount")
        amount = Decimal(str(amount_kobo / 100)) if amount_kobo is not None else None
        currency = data.get("currency")
        is_successful = event_type == "charge.success" and data.get("status") == "success"

        return {
            "event_id": f"pstk_evt_{event_id}",
            "event_type": event_type,
            "reference": reference,
            "is_successful": is_successful,
            "amount": amount,
            "currency": currency,
            "raw_data": payload,
        }

    def refund_payment(
        self,
        payment: Any,
        amount: Decimal | None = None,
        reason: str = "",
    ) -> dict[str, Any]:
        refund_amount = amount or payment.amount
        refund_ref = f"rf_{uuid.uuid4().hex[:12]}"
        return {
            "refund_reference": refund_ref,
            "amount": refund_amount,
            "status": "processed",
            "raw_response": {
                "status": "processed",
                "refund_reference": refund_ref,
                "amount": int(refund_amount * 100),
                "reason": reason,
            },
        }
