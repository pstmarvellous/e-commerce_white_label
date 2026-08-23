from rest_framework import serializers

from .constants import PaymentProviderName
from .models import Payment


class PaymentInitializationSerializer(serializers.Serializer):
    order_id = serializers.UUIDField(required=True)
    provider = serializers.ChoiceField(choices=PaymentProviderName.CHOICES, required=True)
    return_url = serializers.CharField(max_length=500, required=False, allow_blank=True, default="")
    idempotency_key = serializers.CharField(
        max_length=255, required=False, allow_blank=True, default=None
    )


class PaymentVerificationSerializer(serializers.Serializer):
    reference = serializers.CharField(max_length=255, required=True)
    provider = serializers.ChoiceField(
        choices=PaymentProviderName.CHOICES, required=False, allow_null=True, default=None
    )


class PaymentDetailSerializer(serializers.ModelSerializer):
    order_id = serializers.UUIDField(source="order.id", read_only=True)
    order_number = serializers.CharField(source="order.order_number", read_only=True)
    is_successful = serializers.BooleanField(read_only=True)
    refundable_amount = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)

    class Meta:
        model = Payment
        fields = (
            "id",
            "order_id",
            "order_number",
            "provider",
            "reference",
            "idempotency_key",
            "amount",
            "currency",
            "status",
            "provider_response",
            "paid_at",
            "refunded_amount",
            "is_successful",
            "refundable_amount",
            "error_message",
            "created_at",
            "updated_at",
        )


class PaymentListSerializer(serializers.ModelSerializer):
    order_number = serializers.CharField(source="order.order_number", read_only=True)
    customer_email = serializers.CharField(source="order.customer_email", read_only=True)

    class Meta:
        model = Payment
        fields = (
            "id",
            "order_number",
            "customer_email",
            "provider",
            "reference",
            "amount",
            "currency",
            "status",
            "paid_at",
            "created_at",
        )


class CODCollectionConfirmSerializer(serializers.Serializer):
    reference = serializers.CharField(max_length=255, required=True)


class RefundPaymentSerializer(serializers.Serializer):
    amount = serializers.DecimalField(
        max_digits=12, decimal_places=2, required=False, allow_null=True, default=None
    )
    reason = serializers.CharField(required=True, min_length=3)
