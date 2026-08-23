import json
import uuid
from decimal import Decimal
from typing import Any

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from apps.orders.constants import OrderStatus
from apps.orders.models import Order
from apps.orders.services import transition_order_status

from .constants import PaymentProviderName, PaymentStatus, WebhookStatus
from .exceptions import (
    InvalidWebhookSignatureError,
    PaymentNotFoundError,
    PaymentValidationError,
)
from .models import Payment, WebhookEvent
from .providers.factory import get_payment_provider


def _get_payment_instance_locked(payment_or_reference: Any) -> Payment:
    """Helper to fetch and lock a Payment row inside an active atomic transaction."""
    if isinstance(payment_or_reference, Payment):
        return Payment.objects.select_for_update().get(id=payment_or_reference.id)
    identifier = str(payment_or_reference)
    try:
        return Payment.objects.select_for_update().get(reference=identifier)
    except Payment.DoesNotExist:
        try:
            return Payment.objects.select_for_update().get(id=identifier)
        except (Payment.DoesNotExist, ValueError, ValidationError) as err:
            raise PaymentNotFoundError(f"Payment '{identifier}' not found.") from err


@transaction.atomic
def initialize_order_payment(
    *,
    order: Order,
    provider_name: str,
    return_url: str = "",
    idempotency_key: str | None = None,
) -> tuple[Payment, dict[str, Any]]:
    """
    Initialize payment session with selected provider and persist Payment tracking record.
    """
    if order.status not in {OrderStatus.PENDING, OrderStatus.PAYMENT_PENDING}:
        raise PaymentValidationError(
            f"Cannot initialize payment for order in '{order.status}' status."
        )

    provider = get_payment_provider(provider_name)
    init_data = provider.initialize_payment(order=order, return_url=return_url)

    reference = init_data["reference"]
    key = idempotency_key or f"idem_{uuid.uuid4().hex[:16]}"

    payment, created = Payment.objects.get_or_create(
        reference=reference,
        defaults={
            "order": order,
            "provider": provider.provider_name,
            "idempotency_key": key,
            "amount": order.total_amount,
            "currency": order.currency or "USD",
            "status": PaymentStatus.PENDING,
            "provider_response": init_data.get("metadata", {}),
        },
    )

    if not created:
        payment.provider_response = init_data.get("metadata", {})
        payment.save(update_fields=["provider_response", "updated_at"])

    # Update order payment method & status if needed
    if order.status == OrderStatus.PENDING:
        order.status = OrderStatus.PAYMENT_PENDING
        order.payment_method = provider.provider_name
        order.save(update_fields=["status", "payment_method", "updated_at"])

    return payment, init_data


@transaction.atomic
def verify_and_confirm_payment(
    *,
    reference: str,
    provider_name: str | None = None,
) -> Payment:
    """
    Authoritative server-to-server payment verification.
    Validates exact amount, currency, and provider success status before advancing order state.
    """
    payment = _get_payment_instance_locked(reference)
    order = payment.order

    if payment.status == PaymentStatus.SUCCEEDED:
        return payment

    active_provider_name = provider_name or payment.provider
    provider = get_payment_provider(active_provider_name)

    # 1. Server-to-server verification
    verify_result = provider.verify_payment(
        reference=payment.reference,
        expected_amount=payment.amount,
        expected_currency=payment.currency,
    )

    # 2. Strict Security Validations (Never trust frontend assertions)
    if not verify_result.get("is_success"):
        payment.status = PaymentStatus.FAILED
        payment.error_message = str(verify_result.get("raw_response", {}))
        payment.save(update_fields=["status", "error_message", "updated_at"])
        raise PaymentValidationError("Provider verified that the transaction was not successful.")

    verified_amount = verify_result.get("amount")
    if verified_amount is not None and verified_amount != payment.amount:
        payment.status = PaymentStatus.FAILED
        payment.error_message = (
            f"Amount mismatch: Expected {payment.amount}, received {verified_amount}."
        )
        payment.save(update_fields=["status", "error_message", "updated_at"])
        raise PaymentValidationError(
            f"Payment amount mismatch. Expected: {payment.amount}, Verified: {verified_amount}"
        )

    verified_currency = verify_result.get("currency")
    if verified_currency and verified_currency.upper() != payment.currency.upper():
        payment.status = PaymentStatus.FAILED
        payment.error_message = (
            f"Currency mismatch: Expected {payment.currency}, received {verified_currency}."
        )
        payment.save(update_fields=["status", "error_message", "updated_at"])
        raise PaymentValidationError(
            f"Payment currency mismatch. Expected: {payment.currency}, Verified: {verified_currency}"
        )

    # 3. Transition Payment to SUCCEEDED
    payment.status = PaymentStatus.SUCCEEDED
    payment.paid_at = verify_result.get("paid_at") or timezone.now()
    payment.provider_response = verify_result.get("raw_response", {})
    payment.save(update_fields=["status", "paid_at", "provider_response", "updated_at"])

    # 4. Advance Order to PAYMENT_CONFIRMED (which automatically consumes inventory reservations)
    if order.status in {OrderStatus.PENDING, OrderStatus.PAYMENT_PENDING}:
        transition_order_status(
            order_or_id=order,
            to_status=OrderStatus.PAYMENT_CONFIRMED,
            reason=f"Payment verified via {payment.provider} ({payment.reference})",
        )

    return payment


@transaction.atomic
def handle_provider_webhook(
    *,
    provider_name: str,
    raw_body: bytes,
    headers: dict[str, Any],
) -> tuple[WebhookEvent, bool]:
    """
    Durable webhook ingestion with cryptographic signature validation and deduplication.
    """
    provider = get_payment_provider(provider_name)

    # 1. Verify Cryptographic Signature
    is_valid_sig = provider.verify_webhook_signature(raw_body=raw_body, headers=headers)
    if not is_valid_sig:
        raise InvalidWebhookSignatureError(
            f"Invalid cryptographic signature received on {provider_name} webhook."
        )

    try:
        payload = json.loads(raw_body.decode("utf-8")) if raw_body else {}
    except (json.JSONDecodeError, UnicodeDecodeError):
        payload = {}

    parsed = provider.parse_webhook_event(payload=payload, headers=headers)
    event_id = parsed.get("event_id") or f"{provider_name}_{uuid.uuid4().hex[:16]}"
    event_type = parsed.get("event_type", "unknown")

    # 2. Idempotent Deduplication
    existing_event = WebhookEvent.objects.filter(
        provider=provider.provider_name,
        event_id=event_id,
    ).first()

    if existing_event:
        # Event already processed
        return existing_event, False

    # 3. Record Durable Webhook Event
    event = WebhookEvent.objects.create(
        provider=provider.provider_name,
        event_id=event_id,
        event_type=event_type,
        payload=payload,
        status=WebhookStatus.RECEIVED,
    )

    # 4. Process Business State Mutation
    reference = parsed.get("reference")
    if parsed.get("is_successful") and reference:
        try:
            verify_and_confirm_payment(reference=reference, provider_name=provider.provider_name)
            event.status = WebhookStatus.PROCESSED
            event.save(update_fields=["status", "updated_at"])
        except Exception as exc:
            event.status = WebhookStatus.FAILED
            event.processing_error = str(exc)
            event.save(update_fields=["status", "processing_error", "updated_at"])
            raise
    else:
        event.status = WebhookStatus.PROCESSED
        event.save(update_fields=["status", "updated_at"])

    return event, True


@transaction.atomic
def confirm_cod_payment_collection(
    *,
    payment_or_reference: Any,
    user: Any | None = None,
) -> Payment:
    """
    Staff / Courier confirmation of physical cash collection for Cash on Delivery orders.
    """
    payment = _get_payment_instance_locked(payment_or_reference)
    if payment.provider != PaymentProviderName.CASH_ON_DELIVERY:
        raise PaymentValidationError(
            "This operation is only applicable to Cash on Delivery payments."
        )

    if payment.status == PaymentStatus.SUCCEEDED:
        return payment

    payment.status = PaymentStatus.SUCCEEDED
    payment.paid_at = timezone.now()
    payment.save(update_fields=["status", "paid_at", "updated_at"])

    order = payment.order
    if order.status in {
        OrderStatus.PENDING,
        OrderStatus.PAYMENT_PENDING,
        OrderStatus.PROCESSING,
        OrderStatus.PACKED,
        OrderStatus.SHIPPED,
        OrderStatus.OUT_FOR_DELIVERY,
    }:
        transition_order_status(
            order_or_id=order,
            to_status=OrderStatus.PAYMENT_CONFIRMED,
            reason="Cash collection confirmed by staff",
            user=user,
        )

    return payment


@transaction.atomic
def refund_order_payment(
    *,
    payment_or_id: Any,
    amount: Decimal | None = None,
    reason: str = "",
    user: Any | None = None,
) -> Payment:
    """
    Process full or partial refund for a succeeded payment through its provider.
    """
    payment = _get_payment_instance_locked(payment_or_id)

    if payment.status not in {PaymentStatus.SUCCEEDED, PaymentStatus.PARTIALLY_REFUNDED}:
        raise PaymentValidationError(
            "Only succeeded or partially refunded payments can be refunded."
        )

    refund_amount = amount or payment.refundable_amount
    if refund_amount <= 0:
        raise PaymentValidationError("Refund amount must be greater than zero.")

    if refund_amount > payment.refundable_amount:
        raise PaymentValidationError(
            f"Requested refund (${refund_amount}) exceeds remaining refundable amount (${payment.refundable_amount})."
        )

    provider = get_payment_provider(payment.provider)
    provider.refund_payment(payment=payment, amount=refund_amount, reason=reason)

    payment.refunded_amount += refund_amount
    if payment.refunded_amount >= payment.amount:
        payment.status = PaymentStatus.REFUNDED
    else:
        payment.status = PaymentStatus.PARTIALLY_REFUNDED

    payment.save(update_fields=["refunded_amount", "status", "updated_at"])
    return payment
