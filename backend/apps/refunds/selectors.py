from typing import Any

from django.db.models import Prefetch, Q, QuerySet

from .exceptions import RefundRequestNotFoundError
from .models import RefundAuditLog, RefundRequest


def _refund_base_queryset() -> QuerySet[RefundRequest]:
    logs_prefetch = Prefetch(
        "audit_logs",
        queryset=RefundAuditLog.objects.select_related("performed_by").order_by("-created_at"),
    )
    return RefundRequest.objects.select_related(
        "order",
        "order__user",
        "customer",
        "payment",
        "resolved_by",
    ).prefetch_related(logs_prefetch)


def get_refund_request_by_id(
    refund_id: str,
    user: Any | None = None,
) -> RefundRequest:
    """Retrieve refund request by UUID with optional customer ownership validation."""
    qs = _refund_base_queryset()
    if user and not (user.is_staff or user.is_superuser):
        qs = qs.filter(Q(customer=user) | Q(order__user=user))

    try:
        return qs.get(id=refund_id)
    except (RefundRequest.DoesNotExist, ValueError) as err:
        raise RefundRequestNotFoundError(f"Refund request '{refund_id}' not found.") from err


def list_customer_refund_requests(user: Any, status: str | None = None) -> QuerySet[RefundRequest]:
    """List refund requests submitted by the authenticated customer with optional status filtering."""
    qs = (
        _refund_base_queryset()
        .filter(Q(customer=user) | Q(order__user=user))
        .order_by("-created_at")
    )
    if status:
        qs = qs.filter(status=status)
    return qs


def list_admin_refund_requests(
    status: str | None = None,
    order_number: str | None = None,
    search: str | None = None,
) -> QuerySet[RefundRequest]:
    """List all refund requests across the store for administrators with filtering."""
    qs = _refund_base_queryset().order_by("-created_at")

    if status:
        qs = qs.filter(status=status)

    if order_number:
        qs = qs.filter(order__order_number__icontains=order_number.strip())

    if search:
        query = search.strip()
        qs = qs.filter(
            Q(order__order_number__icontains=query)
            | Q(order__customer_email__icontains=query)
            | Q(description__icontains=query)
            | Q(rejection_reason__icontains=query)
        )

    return qs


def get_order_active_refund_request(order_id: str) -> RefundRequest | None:
    """Return active pending or processing refund request for an order if one exists."""
    return RefundRequest.objects.filter(
        order_id=order_id,
        status__in=["REQUESTED", "UNDER_REVIEW", "APPROVED", "PROCESSING"],
    ).first()
