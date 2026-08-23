import uuid
from decimal import Decimal
from typing import Any

from django.conf import settings
from django.utils import timezone

from apps.orders.models import Order

from ..constants import DEFAULT_COD_MAX_ORDER_AMOUNT, PaymentProviderName
from ..exceptions import PaymentNotEligibleError
from .base import BasePaymentProvider


class CashOnDeliveryProvider(BasePaymentProvider):
    """Cash on Delivery payment provider with regional and maximum amount eligibility."""

    @property
    def provider_name(self) -> str:
        return PaymentProviderName.CASH_ON_DELIVERY

    def get_max_order_amount(self) -> Decimal:
        return getattr(settings, "COD_MAX_ORDER_AMOUNT", DEFAULT_COD_MAX_ORDER_AMOUNT)

    def is_order_eligible(self, order: Order) -> tuple[bool, str]:
        max_amount = self.get_max_order_amount()
        if order.total_amount > max_amount:
            return (
                False,
                f"Order total (${order.total_amount}) exceeds maximum COD limit (${max_amount}).",
            )

        # Check allowed delivery regions if configured
        allowed_regions = getattr(settings, "COD_ALLOWED_REGIONS", None)
        if allowed_regions and isinstance(allowed_regions, (list, tuple, set)):
            addr = order.shipping_address_snapshot or {}
            state = addr.get("state_or_province", "").strip()
            country = addr.get("country", "").strip()
            if state not in allowed_regions and country not in allowed_regions:
                return False, f"Cash on delivery is not available in region '{state or country}'."

        return True, ""

    def initialize_payment(
        self,
        order: Order,
        return_url: str = "",
        callback_url: str = "",
    ) -> dict[str, Any]:
        eligible, reason = self.is_order_eligible(order)
        if not eligible:
            raise PaymentNotEligibleError(reason)

        reference = f"cod_{order.order_number}_{uuid.uuid4().hex[:6]}"
        return {
            "reference": reference,
            "checkout_url": "",
            "client_secret": "",
            "metadata": {
                "order_number": order.order_number,
                "amount_due": str(order.total_amount),
                "currency": order.currency,
                "payment_mode": "CASH_ON_DELIVERY",
            },
        }

    def verify_payment(
        self,
        reference: str,
        expected_amount: Decimal | None = None,
        expected_currency: str | None = None,
    ) -> dict[str, Any]:
        return {
            "is_success": True,
            "status": "pending_collection",
            "amount": expected_amount or Decimal("0.00"),
            "currency": expected_currency or "USD",
            "paid_at": None,
            "raw_response": {"reference": reference, "status": "pending_collection"},
        }

    def verify_webhook_signature(
        self,
        raw_body: bytes,
        headers: dict[str, Any],
    ) -> bool:
        # COD does not use external HTTP webhooks
        return False

    def parse_webhook_event(
        self,
        payload: dict[str, Any],
        headers: dict[str, Any],
    ) -> dict[str, Any]:
        return {}

    def refund_payment(
        self,
        payment: Any,
        amount: Decimal | None = None,
        reason: str = "",
    ) -> dict[str, Any]:
        refund_amount = amount or payment.amount
        refund_ref = f"cod_rf_{uuid.uuid4().hex[:8]}"
        return {
            "refund_reference": refund_ref,
            "amount": refund_amount,
            "status": "cash_refund_processed",
            "raw_response": {
                "refund_reference": refund_ref,
                "amount": str(refund_amount),
                "reason": reason,
                "processed_at": timezone.now().isoformat(),
            },
        }
