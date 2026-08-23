from datetime import timedelta
from decimal import Decimal
from typing import Any

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from apps.orders.constants import OrderStatus
from apps.orders.models import Order
from apps.payments.constants import PaymentStatus
from apps.payments.models import Payment
from apps.payments.services import refund_order_payment

from .constants import (
    ALLOWED_REFUND_TRANSITIONS,
    DEFAULT_REFUND_WINDOW_DAYS,
    RefundReason,
    RefundStatus,
)
from .exceptions import (
    InvalidRefundStateTransitionError,
    RefundEligibilityError,
    RefundRequestNotFoundError,
)
from .models import RefundAuditLog, RefundRequest


def _get_refund_instance_locked(refund_request_or_id: Any) -> RefundRequest:
    """Fetch and lock RefundRequest row inside active atomic transaction."""
    if isinstance(refund_request_or_id, RefundRequest):
        return RefundRequest.objects.select_for_update().get(id=refund_request_or_id.id)
    identifier = str(refund_request_or_id)
    try:
        return RefundRequest.objects.select_for_update().get(id=identifier)
    except (RefundRequest.DoesNotExist, ValueError) as err:
        raise RefundRequestNotFoundError(f"Refund request '{identifier}' not found.") from err


def validate_refund_eligibility(
    *,
    order: Order,
    requested_amount: Decimal,
) -> tuple[bool, str, Payment | None]:
    """
    Validate configurable refund business rules:
    - Order state (must be confirmed, processing, shipped, or delivered)
    - Refund policy window (e.g. 30 days)
    - Payment existence and available refundable balance
    - Duplicate pending requests
    """
    if requested_amount <= Decimal("0.00"):
        return False, "Requested refund amount must be greater than zero.", None

    if order.status in {
        OrderStatus.CANCELLED,
        OrderStatus.FAILED,
        OrderStatus.PENDING,
        OrderStatus.PAYMENT_PENDING,
    }:
        return False, f"Order in status '{order.status}' is not eligible for a refund.", None

    # Check refund window
    refund_window_days = getattr(settings, "REFUND_WINDOW_DAYS", DEFAULT_REFUND_WINDOW_DAYS)
    cutoff_time = timezone.now() - timedelta(days=refund_window_days)
    reference_time = order.created_at
    if reference_time < cutoff_time:
        return False, f"Refund request window of {refund_window_days} days has expired.", None

    # Check for active pending refund request on the same order
    active_existing = RefundRequest.objects.filter(
        order=order,
        status__in=[
            RefundStatus.REQUESTED,
            RefundStatus.UNDER_REVIEW,
            RefundStatus.APPROVED,
            RefundStatus.PROCESSING,
        ],
    ).first()
    if active_existing:
        return False, "There is already an active refund request under review for this order.", None

    # Find successful payment record with refundable funds
    payment = (
        Payment.objects.filter(
            order=order,
            status__in=[PaymentStatus.SUCCEEDED, PaymentStatus.PARTIALLY_REFUNDED],
        )
        .order_by("-created_at")
        .first()
    )
    if not payment:
        return False, "No confirmed payment transaction found for this order.", None

    if requested_amount > payment.refundable_amount:
        return (
            False,
            f"Requested amount (${requested_amount}) exceeds remaining refundable amount (${payment.refundable_amount}).",
            payment,
        )

    return True, "", payment


@transaction.atomic
def create_refund_request(
    *,
    order: Order,
    requested_amount: Decimal,
    reason: str = RefundReason.OTHER,
    description: str = "",
    customer: Any | None = None,
) -> RefundRequest:
    """
    Validate eligibility and submit customer refund request.
    """
    is_eligible, err_msg, payment = validate_refund_eligibility(
        order=order,
        requested_amount=requested_amount,
    )
    if not is_eligible or not payment:
        raise RefundEligibilityError(err_msg)

    refund = RefundRequest.objects.create(
        order=order,
        customer=customer or order.user,
        payment=payment,
        reason=reason,
        description=description,
        requested_amount=requested_amount,
        status=RefundStatus.REQUESTED,
    )

    RefundAuditLog.objects.create(
        refund_request=refund,
        from_status="NONE",
        to_status=RefundStatus.REQUESTED,
        action="CUSTOMER_REQUESTED",
        notes=f"Customer requested ${requested_amount} refund. Reason: {reason}",
        performed_by=customer,
    )

    return refund


@transaction.atomic
def move_refund_to_under_review(
    *,
    refund_request_or_id: Any,
    admin_notes: str = "",
    user: Any | None = None,
) -> RefundRequest:
    """
    Staff / Admin marks refund request as undergoing internal review.
    """
    refund = _get_refund_instance_locked(refund_request_or_id)
    from_status = refund.status

    if from_status != RefundStatus.REQUESTED:
        raise InvalidRefundStateTransitionError(
            f"Cannot move refund in '{from_status}' status to '{RefundStatus.UNDER_REVIEW}'."
        )

    refund.status = RefundStatus.UNDER_REVIEW
    if admin_notes:
        refund.admin_notes = admin_notes
    refund.save(update_fields=["status", "admin_notes", "updated_at"])

    RefundAuditLog.objects.create(
        refund_request=refund,
        from_status=from_status,
        to_status=RefundStatus.UNDER_REVIEW,
        action="MOVED_TO_REVIEW",
        notes=admin_notes or "Refund request moved under review by staff.",
        performed_by=user,
    )

    return refund


@transaction.atomic
def approve_and_process_refund(
    *,
    refund_request_or_id: Any,
    approved_amount: Decimal | None = None,
    admin_notes: str = "",
    user: Any | None = None,
) -> RefundRequest:
    """
    Approve refund request and disburse funds through the provider-agnostic payment gateway service.
    """
    refund = _get_refund_instance_locked(refund_request_or_id)
    from_status = refund.status

    allowed_next = ALLOWED_REFUND_TRANSITIONS.get(from_status, set())
    if RefundStatus.APPROVED not in allowed_next and from_status not in {
        RefundStatus.APPROVED,
        RefundStatus.FAILED,
    }:
        raise InvalidRefundStateTransitionError(f"Cannot approve refund in '{from_status}' status.")

    amount_to_refund = approved_amount or refund.requested_amount
    if amount_to_refund <= Decimal("0.00"):
        raise RefundEligibilityError("Approved refund amount must be greater than zero.")

    payment = refund.payment
    if not payment:
        raise RefundEligibilityError("No payment transaction linked to this refund request.")

    if amount_to_refund > payment.refundable_amount:
        raise RefundEligibilityError(
            f"Approved amount (${amount_to_refund}) exceeds available refundable payment balance (${payment.refundable_amount})."
        )

    # 1. Update refund state to APPROVED / PROCESSING
    refund.status = RefundStatus.PROCESSING
    refund.approved_amount = amount_to_refund
    if admin_notes:
        refund.admin_notes = admin_notes
    refund.save(update_fields=["status", "approved_amount", "admin_notes", "updated_at"])

    # 2. Execute Payment Gateway Refund via payment services
    refund_order_payment(
        payment_or_id=payment,
        amount=amount_to_refund,
        reason=f"Approved Refund #{refund.id} ({refund.reason})",
        user=user,
    )

    # 3. Mark Refund as COMPLETED
    refund.status = RefundStatus.COMPLETED
    refund.resolved_at = timezone.now()
    refund.resolved_by = user
    refund.save(update_fields=["status", "resolved_at", "resolved_by", "updated_at"])

    # 4. Create Audit Log
    RefundAuditLog.objects.create(
        refund_request=refund,
        from_status=from_status,
        to_status=RefundStatus.COMPLETED,
        action="APPROVED_AND_DISBURSED",
        notes=f"Disbursed ${amount_to_refund} through payment provider {payment.provider}. {admin_notes}",
        performed_by=user,
    )

    return refund


@transaction.atomic
def reject_refund_request(
    *,
    refund_request_or_id: Any,
    rejection_reason: str,
    admin_notes: str = "",
    user: Any | None = None,
) -> RefundRequest:
    """
    Reject customer refund request with documented explanation.
    """
    refund = _get_refund_instance_locked(refund_request_or_id)
    from_status = refund.status

    allowed_next = ALLOWED_REFUND_TRANSITIONS.get(from_status, set())
    if RefundStatus.REJECTED not in allowed_next:
        raise InvalidRefundStateTransitionError(f"Cannot reject refund in '{from_status}' status.")

    refund.status = RefundStatus.REJECTED
    refund.rejection_reason = rejection_reason
    if admin_notes:
        refund.admin_notes = admin_notes
    refund.resolved_at = timezone.now()
    refund.resolved_by = user
    refund.save(
        update_fields=[
            "status",
            "rejection_reason",
            "admin_notes",
            "resolved_at",
            "resolved_by",
            "updated_at",
        ]
    )

    RefundAuditLog.objects.create(
        refund_request=refund,
        from_status=from_status,
        to_status=RefundStatus.REJECTED,
        action="REFUND_REJECTED",
        notes=f"Rejected: {rejection_reason}. {admin_notes}",
        performed_by=user,
    )

    return refund
