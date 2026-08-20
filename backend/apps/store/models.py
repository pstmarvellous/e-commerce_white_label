from django.db import models

from apps.common.models import TimeStampedModel


class Store(TimeStampedModel):
    """Core single-vendor store instance configuration."""

    name = models.CharField(max_length=255, default="CommerceForge Store")
    slug = models.SlugField(max_length=255, unique=True, default="default-store")
    description = models.TextField(
        blank=True, default="Your modern white-label e-commerce platform."
    )
    currency = models.CharField(max_length=3, default="USD")
    country = models.CharField(max_length=100, default="United States")
    timezone = models.CharField(max_length=50, default="UTC")

    support_email = models.EmailField(blank=True, default="support@example.com")
    support_phone = models.CharField(max_length=30, blank=True, default="+1-555-0199")
    whatsapp_number = models.CharField(max_length=30, blank=True, default="+1-555-0199")

    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Store"
        verbose_name_plural = "Stores"

    def __str__(self):
        return f"{self.name} ({self.currency})"


class StoreBranding(TimeStampedModel):
    """Visual theme and branding assets for the white-label storefront."""

    store = models.OneToOneField(Store, on_delete=models.CASCADE, related_name="branding")
    logo = models.ImageField(upload_to="branding/", blank=True, null=True)
    favicon = models.ImageField(upload_to="branding/", blank=True, null=True)
    primary_color = models.CharField(max_length=20, default="#0F172A")
    secondary_color = models.CharField(max_length=20, default="#64748B")
    accent_color = models.CharField(max_length=20, default="#3B82F6")
    font_family = models.CharField(max_length=100, default="Inter, sans-serif")
    homepage_configuration = models.JSONField(
        default=dict,
        blank=True,
        help_text="Dynamic banner sliders, grid layout configs, and curated featured sections.",
    )

    class Meta:
        verbose_name = "Store Branding"
        verbose_name_plural = "Store Brandings"

    def __str__(self):
        return f"Branding: {self.store.name}"


class StoreSettings(TimeStampedModel):
    """Storewide operational settings and feature flags."""

    store = models.OneToOneField(Store, on_delete=models.CASCADE, related_name="settings")

    # Payment Flags
    stripe_enabled = models.BooleanField(default=True)
    paystack_enabled = models.BooleanField(default=False)
    cash_on_delivery_enabled = models.BooleanField(default=True)

    # Operational & Module Flags
    delivery_tracking_enabled = models.BooleanField(default=True)
    refund_enabled = models.BooleanField(default=True)
    chatbot_enabled = models.BooleanField(default=True)
    recommendations_enabled = models.BooleanField(default=True)

    # Financial & Delivery Defaults
    tax_percentage = models.DecimalField(max_digits=5, decimal_places=2, default=0.00)
    free_shipping_threshold = models.DecimalField(max_digits=10, decimal_places=2, default=100.00)

    class Meta:
        verbose_name = "Store Settings"
        verbose_name_plural = "Store Settings"

    def __str__(self):
        return f"Settings: {self.store.name}"
