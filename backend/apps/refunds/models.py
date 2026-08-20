from django.conf import settings
from django.db import models

from apps.common.models import TimeStampedModel
from apps.orders.models import Order
from apps.payments.models import Payment

from .constants import RefundReason, RefundStatus


class RefundRequest(TimeStampedModel):
    """Customer return/refund request associated with an order and transaction."""

    order = models.ForeignKey(
        Order,
        on_delete=models.CASCADE,
        related_name="refund_requests",
    )
    customer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="refund_requests",
    )
    payment = models.ForeignKey(
        Payment,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="refund_requests",
    )
    reason = models.CharField(
        max_length=50,
        choices=RefundReason.CHOICES,
        default=RefundReason.OTHER,
        db_index=True,
    )
    description = models.TextField(
        blank=True,
        help_text="Detailed customer explanation of return / refund reason.",
    )
    requested_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        help_text="Amount requested for refund.",
    )
    approved_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Actual amount approved and disbursed by admin.",
    )
    status = models.CharField(
        max_length=30,
        choices=RefundStatus.CHOICES,
        default=RefundStatus.REQUESTED,
        db_index=True,
    )
    admin_notes = models.TextField(blank=True)
    rejection_reason = models.TextField(blank=True)
    resolved_at = models.DateTimeField(
        null=True,
        blank=True,
        db_index=True,
    )
    resolved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="resolved_refunds",
    )

    class Meta:
        verbose_name = "Refund Request"
        verbose_name_plural = "Refund Requests"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"Refund #{str(self.id)[:8]} - Order {self.order.order_number} (${self.requested_amount}) [{self.status}]"

    @property
    def is_resolved(self) -> bool:
        return self.status in {RefundStatus.COMPLETED, RefundStatus.REJECTED}


class RefundAuditLog(TimeStampedModel):
    """Immutable audit trail for all refund lifecycle reviews and financial decisions."""

    refund_request = models.ForeignKey(
        RefundRequest,
        on_delete=models.CASCADE,
        related_name="audit_logs",
    )
    from_status = models.CharField(max_length=30)
    to_status = models.CharField(max_length=30)
    action = models.CharField(max_length=100)
    notes = models.TextField(blank=True)
    performed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="performed_refund_audits",
    )

    class Meta:
        verbose_name = "Refund Audit Log"
        verbose_name_plural = "Refund Audit Logs"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"Audit {self.action}: {self.from_status} -> {self.to_status} at {self.created_at}"
