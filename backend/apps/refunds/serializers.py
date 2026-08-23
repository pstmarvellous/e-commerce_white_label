from rest_framework import serializers

from .constants import RefundReason
from .models import RefundAuditLog, RefundRequest


class RefundAuditLogSerializer(serializers.ModelSerializer):
    performed_by_email = serializers.EmailField(source="performed_by.email", read_only=True)

    class Meta:
        model = RefundAuditLog
        fields = (
            "id",
            "from_status",
            "to_status",
            "action",
            "notes",
            "performed_by_email",
            "created_at",
        )


class RefundRequestDetailSerializer(serializers.ModelSerializer):
    order_id = serializers.UUIDField(source="order.id", read_only=True)
    order_number = serializers.CharField(source="order.order_number", read_only=True)
    customer_email = serializers.CharField(source="order.customer_email", read_only=True)
    resolved_by_email = serializers.EmailField(source="resolved_by.email", read_only=True)
    audit_logs = RefundAuditLogSerializer(many=True, read_only=True)

    class Meta:
        model = RefundRequest
        fields = (
            "id",
            "order_id",
            "order_number",
            "customer_email",
            "payment_id",
            "reason",
            "description",
            "requested_amount",
            "approved_amount",
            "status",
            "admin_notes",
            "rejection_reason",
            "resolved_at",
            "resolved_by_email",
            "audit_logs",
            "created_at",
            "updated_at",
        )


class RefundRequestListSerializer(serializers.ModelSerializer):
    order_number = serializers.CharField(source="order.order_number", read_only=True)
    customer_email = serializers.CharField(source="order.customer_email", read_only=True)

    class Meta:
        model = RefundRequest
        fields = (
            "id",
            "order_number",
            "customer_email",
            "reason",
            "requested_amount",
            "approved_amount",
            "status",
            "resolved_at",
            "created_at",
        )


class RefundRequestCreateSerializer(serializers.Serializer):
    order_id = serializers.UUIDField(required=True)
    requested_amount = serializers.DecimalField(max_digits=12, decimal_places=2, required=True)
    reason = serializers.ChoiceField(choices=RefundReason.CHOICES, default=RefundReason.OTHER)
    description = serializers.CharField(required=False, allow_blank=True, default="")


class RefundApproveSerializer(serializers.Serializer):
    approved_amount = serializers.DecimalField(
        max_digits=12, decimal_places=2, required=False, allow_null=True, default=None
    )
    admin_notes = serializers.CharField(required=False, allow_blank=True, default="")


class RefundRejectSerializer(serializers.Serializer):
    rejection_reason = serializers.CharField(required=True, min_length=3)
    admin_notes = serializers.CharField(required=False, allow_blank=True, default="")


class RefundReviewSerializer(serializers.Serializer):
    admin_notes = serializers.CharField(required=False, allow_blank=True, default="")
