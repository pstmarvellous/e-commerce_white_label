from django.conf import settings
from django.db import models
from django.utils import timezone

from apps.common.models import TimeStampedModel
from apps.orders.models import Order

from .constants import DeliveryCarrier, ShipmentStatus


class Shipment(TimeStampedModel):
    """Physical shipment delivery tracking record for an order."""

    order = models.ForeignKey(
        Order,
        on_delete=models.CASCADE,
        related_name="shipments",
    )
    tracking_number = models.CharField(
        max_length=100,
        unique=True,
        db_index=True,
        help_text="Unique tracking identifier issued by carrier or system.",
    )
    carrier = models.CharField(
        max_length=50,
        choices=DeliveryCarrier.CHOICES,
        default=DeliveryCarrier.MANUAL,
        db_index=True,
    )
    status = models.CharField(
        max_length=30,
        choices=ShipmentStatus.CHOICES,
        default=ShipmentStatus.PENDING,
        db_index=True,
    )
    estimated_delivery_date = models.DateField(
        null=True,
        blank=True,
        help_text="Estimated date of parcel arrival.",
    )
    shipped_at = models.DateTimeField(
        null=True,
        blank=True,
        db_index=True,
    )
    delivered_at = models.DateTimeField(
        null=True,
        blank=True,
        db_index=True,
    )
    shipping_address_snapshot = models.JSONField(
        default=dict,
        blank=True,
        help_text="Frozen snapshot of destination shipping address.",
    )
    notes = models.TextField(blank=True)

    class Meta:
        verbose_name = "Shipment"
        verbose_name_plural = "Shipments"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"Shipment {self.tracking_number} [{self.carrier}] - {self.status} (Order {self.order.order_number})"

    @property
    def is_delivered(self) -> bool:
        return self.status == ShipmentStatus.DELIVERED

    @property
    def is_in_transit(self) -> bool:
        return self.status in {
            ShipmentStatus.PICKED_UP,
            ShipmentStatus.IN_TRANSIT,
            ShipmentStatus.OUT_FOR_DELIVERY,
        }


class DeliveryEvent(TimeStampedModel):
    """Audited event in the parcel checkpoint journey."""

    shipment = models.ForeignKey(
        Shipment,
        on_delete=models.CASCADE,
        related_name="events",
    )
    status = models.CharField(
        max_length=30,
        choices=ShipmentStatus.CHOICES,
        db_index=True,
    )
    location = models.CharField(
        max_length=255,
        blank=True,
        help_text="City, hub, or facility location (e.g. 'Central Distribution Hub, Seattle').",
    )
    description = models.TextField(
        blank=True,
        help_text="Human-readable milestone description.",
    )
    occurred_at = models.DateTimeField(
        default=timezone.now,
        db_index=True,
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="logged_delivery_events",
    )

    class Meta:
        verbose_name = "Delivery Event"
        verbose_name_plural = "Delivery Events"
        ordering = ["occurred_at", "created_at"]

    def __str__(self) -> str:
        return f"Event {self.status} at {self.location or 'Unknown'} ({self.occurred_at.strftime('%Y-%m-%d %H:%M')})"
