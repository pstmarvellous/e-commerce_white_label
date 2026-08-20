import uuid
from decimal import Decimal

from django.conf import settings
from django.db import models

from apps.catalog.models import Product, ProductVariant
from apps.common.models import TimeStampedModel
from apps.inventory.models import InventoryReservation

from .constants import (
    CUSTOMER_CANCELLABLE_STATUSES,
    DeliveryOption,
    OrderStatus,
    PaymentMethod,
)


class Order(TimeStampedModel):
    """Primary Order entity preserving immutable snapshots of prices, addresses, and delivery."""

    order_number = models.CharField(
        max_length=64,
        unique=True,
        db_index=True,
        help_text="Customer-facing human-readable unique order identifier.",
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="orders",
    )
    customer_email = models.EmailField(db_index=True)
    customer_phone = models.CharField(max_length=30, blank=True)
    status = models.CharField(
        max_length=30,
        choices=OrderStatus.CHOICES,
        default=OrderStatus.PENDING,
        db_index=True,
    )
    currency = models.CharField(max_length=3, default="USD")
    subtotal = models.DecimalField(max_digits=12, decimal_places=2)
    shipping_cost = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    tax_amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    discount_amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    total_amount = models.DecimalField(max_digits=12, decimal_places=2)

    payment_method = models.CharField(
        max_length=50,
        choices=PaymentMethod.CHOICES,
        default=PaymentMethod.CARD,
    )
    delivery_option = models.CharField(
        max_length=50,
        choices=DeliveryOption.CHOICES,
        default=DeliveryOption.STANDARD,
    )

    shipping_address_snapshot = models.JSONField(
        default=dict,
        help_text="Immutable JSON snapshot of customer shipping address at checkout.",
    )
    billing_address_snapshot = models.JSONField(
        default=dict,
        blank=True,
        help_text="Immutable JSON snapshot of customer billing address at checkout.",
    )

    notes = models.TextField(blank=True)
    cancellation_reason = models.TextField(blank=True)

    class Meta:
        verbose_name = "Order"
        verbose_name_plural = "Orders"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"Order {self.order_number} [{self.status}] - {self.customer_email}"

    @property
    def is_paid(self) -> bool:
        return self.status in {
            OrderStatus.PAYMENT_CONFIRMED,
            OrderStatus.PROCESSING,
            OrderStatus.PACKED,
            OrderStatus.SHIPPED,
            OrderStatus.OUT_FOR_DELIVERY,
            OrderStatus.DELIVERED,
        }

    @property
    def is_cancellable_by_customer(self) -> bool:
        return self.status in CUSTOMER_CANCELLABLE_STATUSES

    @property
    def total_quantity(self) -> int:
        return sum(item.quantity for item in self.items.all())


class OrderItem(TimeStampedModel):
    """Immutable snapshot of an ordered line item."""

    order = models.ForeignKey(
        Order,
        on_delete=models.CASCADE,
        related_name="items",
    )
    product = models.ForeignKey(
        Product,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="order_items",
    )
    variant = models.ForeignKey(
        ProductVariant,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="order_items",
    )

    # Immutable historical snapshots
    product_name = models.CharField(max_length=255)
    product_sku = models.CharField(max_length=100)
    variant_name = models.CharField(max_length=255, blank=True)
    variant_sku = models.CharField(max_length=100, blank=True)
    variant_attributes_snapshot = models.JSONField(default=list, blank=True)
    unit_price = models.DecimalField(max_digits=12, decimal_places=2)
    quantity = models.PositiveIntegerField(default=1)
    line_total = models.DecimalField(max_digits=12, decimal_places=2)

    inventory_reservation = models.ForeignKey(
        InventoryReservation,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="order_items",
    )

    class Meta:
        verbose_name = "Order Item"
        verbose_name_plural = "Order Items"
        ordering = ["created_at"]

    def __str__(self) -> str:
        var_str = f" ({self.variant_sku})" if self.variant_sku else ""
        return f"{self.quantity}x {self.product_name}{var_str} - ${self.line_total:.2f}"


class OrderStatusHistory(models.Model):
    """Audit log of order status transitions."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    order = models.ForeignKey(
        Order,
        on_delete=models.CASCADE,
        related_name="status_history",
    )
    from_status = models.CharField(max_length=30)
    to_status = models.CharField(max_length=30)
    reason = models.TextField(blank=True)
    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="order_status_changes",
    )
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        verbose_name = "Order Status History"
        verbose_name_plural = "Order Status Histories"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"Order {self.order.order_number}: {self.from_status} -> {self.to_status}"
