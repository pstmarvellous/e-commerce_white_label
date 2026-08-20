from decimal import Decimal

from django.db import models

from apps.common.models import TimeStampedModel
from apps.orders.models import Order

from .constants import PaymentProviderName, PaymentStatus, WebhookStatus


class Payment(TimeStampedModel):
    """Payment transaction record associated with an order."""

    order = models.ForeignKey(
        Order,
        on_delete=models.CASCADE,
        related_name="payments",
    )
    provider = models.CharField(
        max_length=50,
        choices=PaymentProviderName.CHOICES,
        db_index=True,
    )
    reference = models.CharField(
        max_length=255,
        unique=True,
        db_index=True,
        help_text="Unique transaction reference or provider payment intent ID.",
    )
    idempotency_key = models.CharField(
        max_length=255,
        unique=True,
        null=True,
        blank=True,
        db_index=True,
        help_text="Client or provider idempotency key preventing duplicate payment processing.",
    )
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    currency = models.CharField(max_length=3, default="USD")
    status = models.CharField(
        max_length=30,
        choices=PaymentStatus.CHOICES,
        default=PaymentStatus.PENDING,
        db_index=True,
    )
    provider_response = models.JSONField(
        default=dict,
        blank=True,
        help_text="Raw or parsed provider response metadata.",
    )
    paid_at = models.DateTimeField(
        null=True,
        blank=True,
        db_index=True,
    )
    refunded_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0.00"),
    )
    error_message = models.TextField(blank=True)

    class Meta:
        verbose_name = "Payment"
        verbose_name_plural = "Payments"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"Payment {self.reference} [{self.provider}] - {self.status} (${self.amount} {self.currency})"

    @property
    def is_successful(self) -> bool:
        return self.status == PaymentStatus.SUCCEEDED

    @property
    def refundable_amount(self) -> Decimal:
        return max(Decimal("0.00"), self.amount - self.refunded_amount)


class WebhookEvent(TimeStampedModel):
    """Durable audit trail for all incoming provider webhooks with idempotency tracking."""

    provider = models.CharField(
        max_length=50,
        choices=PaymentProviderName.CHOICES,
        db_index=True,
    )
    event_id = models.CharField(
        max_length=255,
        db_index=True,
        help_text="Provider's unique event identifier for deduplication.",
    )
    event_type = models.CharField(
        max_length=100,
        db_index=True,
    )
    payload = models.JSONField(
        default=dict,
        help_text="Raw JSON payload received from payment provider webhook.",
    )
    status = models.CharField(
        max_length=30,
        choices=WebhookStatus.CHOICES,
        default=WebhookStatus.RECEIVED,
        db_index=True,
    )
    processing_error = models.TextField(blank=True)

    class Meta:
        verbose_name = "Webhook Event"
        verbose_name_plural = "Webhook Events"
        unique_together = ("provider", "event_id")
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"Webhook [{self.provider}] {self.event_type} ({self.event_id}) - {self.status}"
