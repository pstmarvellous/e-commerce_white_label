
from django.db.models import Q, QuerySet

from .exceptions import PaymentNotFoundError
from .models import Payment, WebhookEvent


def get_payment_by_reference(reference: str) -> Payment:
    """Retrieve payment by unique reference."""
    try:
        return (
            Payment.objects.select_related("order", "order__user")
            .get(reference=reference)
        )
    except Payment.DoesNotExist as err:
        raise PaymentNotFoundError(f"Payment with reference '{reference}' not found.") from err


def get_payment_by_id(payment_id: str) -> Payment:
    """Retrieve payment by UUID."""
    try:
        return (
            Payment.objects.select_related("order", "order__user")
            .get(id=payment_id)
        )
    except Payment.DoesNotExist as err:
        raise PaymentNotFoundError(f"Payment '{payment_id}' not found.") from err


def list_order_payments(order_id: str) -> QuerySet[Payment]:
    """Retrieve all payment records associated with an order."""
    return (
        Payment.objects.filter(order_id=order_id)
        .select_related("order")
        .order_by("-created_at")
    )


def list_admin_payments(
    status: str | None = None,
    provider: str | None = None,
    search: str | None = None,
) -> QuerySet[Payment]:
    """List payments for administrators with status, provider, and search filtering."""
    qs = Payment.objects.select_related("order", "order__user").order_by("-created_at")

    if status:
        qs = qs.filter(status=status)

    if provider:
        qs = qs.filter(provider=provider)

    if search:
        query = search.strip()
        qs = qs.filter(
            Q(reference__icontains=query)
            | Q(order__order_number__icontains=query)
            | Q(order__customer_email__icontains=query)
        )

    return qs


def get_webhook_event(provider: str, event_id: str) -> WebhookEvent | None:
    """Retrieve recorded webhook event by provider and event identifier."""
    return WebhookEvent.objects.filter(provider=provider, event_id=event_id).first()
