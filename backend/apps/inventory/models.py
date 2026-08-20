from django.conf import settings
from django.db import models

from apps.catalog.models import ProductVariant
from apps.common.models import TimeStampedModel

from .constants import InventoryChangeType, ReservationStatus


class Inventory(TimeStampedModel):
    """Inventory tracking record associated with a single ProductVariant."""

    variant = models.OneToOneField(
        ProductVariant,
        on_delete=models.CASCADE,
        related_name="inventory",
    )
    quantity = models.PositiveIntegerField(
        default=0,
        help_text="Physical on-hand quantity in the warehouse/store.",
    )
    reserved_quantity = models.PositiveIntegerField(
        default=0,
        help_text="Quantity currently reserved in active customer checkout carts or pending orders.",
    )
    low_stock_threshold = models.PositiveIntegerField(
        default=5,
        help_text="Threshold below which a low-stock alert is triggered.",
    )
    is_trackable = models.BooleanField(
        default=True,
        help_text="Whether stock levels are strictly tracked and capped.",
    )

    class Meta:
        verbose_name = "Inventory"
        verbose_name_plural = "Inventories"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"Inventory for {self.variant.sku} (Available: {self.available_quantity})"

    @property
    def available_quantity(self) -> int:
        """Available quantity = physical quantity - reserved quantity."""
        if not self.is_trackable:
            return 999999
        available = self.quantity - self.reserved_quantity
        return max(0, available)

    @property
    def is_low_stock(self) -> bool:
        """Determines if available stock is at or below the configured low stock threshold."""
        if not self.is_trackable:
            return False
        return self.available_quantity <= self.low_stock_threshold

    @property
    def is_in_stock(self) -> bool:
        """Determines whether there is at least one unit available for purchase."""
        if not self.is_trackable:
            return True
        return self.available_quantity > 0


class InventoryReservation(TimeStampedModel):
    """Temporary stock hold created during customer checkout before payment confirmation."""

    inventory = models.ForeignKey(
        Inventory,
        on_delete=models.CASCADE,
        related_name="reservations",
    )
    quantity = models.PositiveIntegerField()
    status = models.CharField(
        max_length=20,
        choices=ReservationStatus.CHOICES,
        default=ReservationStatus.RESERVED,
        db_index=True,
    )
    reference_id = models.CharField(
        max_length=255,
        blank=True,
        db_index=True,
        help_text="Identifier of the associated cart, checkout session, or order.",
    )
    expires_at = models.DateTimeField(
        null=True,
        blank=True,
        db_index=True,
        help_text="Timestamp when an unconfirmed reservation expires and stock is released.",
    )

    class Meta:
        verbose_name = "Inventory Reservation"
        verbose_name_plural = "Inventory Reservations"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"Reservation {self.id}: {self.quantity} of {self.inventory.variant.sku} [{self.status}]"


class InventoryAuditLog(models.Model):
    """Immutable audit log tracking all inventory mutations."""

    id = models.UUIDField(primary_key=True, editable=False)
    inventory = models.ForeignKey(
        Inventory,
        on_delete=models.CASCADE,
        related_name="audit_logs",
    )
    change_type = models.CharField(
        max_length=30,
        choices=InventoryChangeType.CHOICES,
        db_index=True,
    )
    quantity_delta = models.IntegerField(
        help_text="Change in physical quantity (+/-).",
    )
    previous_quantity = models.IntegerField()
    new_quantity = models.IntegerField()
    previous_reserved = models.IntegerField()
    new_reserved = models.IntegerField()
    reason = models.TextField(blank=True)
    reference_id = models.CharField(max_length=255, blank=True, db_index=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="inventory_audit_logs",
    )
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        verbose_name = "Inventory Audit Log"
        verbose_name_plural = "Inventory Audit Logs"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"AuditLog [{self.change_type}] {self.inventory.variant.sku}: delta={self.quantity_delta}"
