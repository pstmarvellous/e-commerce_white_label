import uuid
from decimal import Decimal

from django.conf import settings
from django.db import models

from apps.catalog.models import Product, ProductVariant
from apps.common.models import TimeStampedModel


class Cart(TimeStampedModel):
    """Shopping cart entity supporting both guest tokens and authenticated customers."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="carts",
    )
    guest_token = models.UUIDField(
        default=uuid.uuid4,
        null=True,
        blank=True,
        unique=True,
        db_index=True,
        help_text="Unique client token for unauthenticated guest cart sessions.",
    )
    is_active = models.BooleanField(
        default=True,
        db_index=True,
        help_text="Active carts can receive items. Deactivated upon order placement or cart merge.",
    )

    class Meta:
        verbose_name = "Cart"
        verbose_name_plural = "Carts"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        owner = self.user.email if self.user else f"Guest ({self.guest_token})"
        return f"Cart {self.id} for {owner} [{'Active' if self.is_active else 'Inactive'}]"

    @property
    def is_guest(self) -> bool:
        return self.user is None

    @property
    def total_quantity(self) -> int:
        return sum(item.quantity for item in self.items.all())

    @property
    def is_empty(self) -> bool:
        return not self.items.exists()


class CartItem(TimeStampedModel):
    """Individual product / variant line item in a shopping cart."""

    cart = models.ForeignKey(
        Cart,
        on_delete=models.CASCADE,
        related_name="items",
    )
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name="cart_items",
    )
    variant = models.ForeignKey(
        ProductVariant,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="cart_items",
    )
    quantity = models.PositiveIntegerField(default=1)
    unit_price_snapshot = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Preview price snapshot when added to cart. Non-authoritative.",
    )

    class Meta:
        verbose_name = "Cart Item"
        verbose_name_plural = "Cart Items"
        unique_together = ("cart", "product", "variant")
        ordering = ["created_at"]

    def __str__(self) -> str:
        var_label = f" ({self.variant.sku})" if self.variant else ""
        return f"{self.quantity}x {self.product.name}{var_label}"

    @property
    def live_unit_price(self) -> Decimal:
        """Resolves live authoritative price from the variant or product."""
        if self.variant:
            return self.variant.effective_price
        return self.product.effective_price

    @property
    def live_line_total(self) -> Decimal:
        """Live total = live unit price * quantity."""
        return self.live_unit_price * self.quantity
