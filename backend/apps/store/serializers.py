from rest_framework import serializers

from .models import Store, StoreBranding, StoreSettings


class StoreBrandingSerializer(serializers.ModelSerializer):
    class Meta:
        model = StoreBranding
        fields = (
            "logo",
            "favicon",
            "primary_color",
            "secondary_color",
            "accent_color",
            "font_family",
            "homepage_configuration",
        )


class StoreSettingsSerializer(serializers.ModelSerializer):
    class Meta:
        model = StoreSettings
        fields = (
            "stripe_enabled",
            "paystack_enabled",
            "cash_on_delivery_enabled",
            "delivery_tracking_enabled",
            "refund_enabled",
            "chatbot_enabled",
            "recommendations_enabled",
            "tax_percentage",
            "free_shipping_threshold",
        )


class StoreAdminSerializer(serializers.ModelSerializer):
    branding = StoreBrandingSerializer(read_only=True)
    settings = StoreSettingsSerializer(read_only=True)

    class Meta:
        model = Store
        fields = (
            "id",
            "name",
            "slug",
            "description",
            "currency",
            "country",
            "timezone",
            "support_email",
            "support_phone",
            "whatsapp_number",
            "is_active",
            "branding",
            "settings",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "slug", "created_at", "updated_at")


class StoreAdminUpdateSerializer(serializers.Serializer):
    # Store attributes
    name = serializers.CharField(required=False, max_length=255)
    description = serializers.CharField(required=False, allow_blank=True)
    currency = serializers.CharField(required=False, max_length=3)
    country = serializers.CharField(required=False, max_length=100)
    timezone = serializers.CharField(required=False, max_length=50)
    support_email = serializers.EmailField(required=False)
    support_phone = serializers.CharField(required=False, max_length=30)
    whatsapp_number = serializers.CharField(required=False, max_length=30)

    # Branding attributes
    primary_color = serializers.CharField(required=False, max_length=20)
    secondary_color = serializers.CharField(required=False, max_length=20)
    accent_color = serializers.CharField(required=False, max_length=20)
    font_family = serializers.CharField(required=False, max_length=100)
    homepage_configuration = serializers.DictField(required=False)

    # Feature flag attributes
    stripe_enabled = serializers.BooleanField(required=False)
    paystack_enabled = serializers.BooleanField(required=False)
    cash_on_delivery_enabled = serializers.BooleanField(required=False)
    delivery_tracking_enabled = serializers.BooleanField(required=False)
    refund_enabled = serializers.BooleanField(required=False)
    chatbot_enabled = serializers.BooleanField(required=False)
    recommendations_enabled = serializers.BooleanField(required=False)
    tax_percentage = serializers.DecimalField(required=False, max_digits=5, decimal_places=2)
    free_shipping_threshold = serializers.DecimalField(
        required=False, max_digits=10, decimal_places=2
    )
