from django.conf import settings
from django.db import models
from django.utils import timezone

from apps.catalog.models import Product
from apps.common.models import TimeStampedModel


class ProductViewEvent(TimeStampedModel):
    """Interaction log recording individual product views for analytics and recently-viewed feeds."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        related_name="product_views",
    )
    session_id = models.CharField(
        max_length=255,
        blank=True,
        db_index=True,
        help_text="Anonymous visitor session identifier or guest token.",
    )
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name="view_events",
    )
    viewed_at = models.DateTimeField(
        default=timezone.now,
        db_index=True,
    )

    class Meta:
        verbose_name = "Product View Event"
        verbose_name_plural = "Product View Events"
        ordering = ["-viewed_at"]
        indexes = [
            models.Index(fields=["user", "-viewed_at"]),
            models.Index(fields=["session_id", "-viewed_at"]),
            models.Index(fields=["product", "-viewed_at"]),
        ]

    def __str__(self) -> str:
        viewer = self.user.email if self.user else f"Session {self.session_id[:8]}"
        return f"{viewer} viewed {self.product.name} at {self.viewed_at}"
