from rest_framework import serializers

from .constants import DeliveryCarrier, ShipmentStatus
from .models import DeliveryEvent, Shipment


class DeliveryEventSerializer(serializers.ModelSerializer):
    created_by_email = serializers.EmailField(source="created_by.email", read_only=True)

    class Meta:
        model = DeliveryEvent
        fields = (
            "id",
            "status",
            "location",
            "description",
            "occurred_at",
            "created_by_email",
        )


class ShipmentDetailSerializer(serializers.ModelSerializer):
    order_id = serializers.UUIDField(source="order.id", read_only=True)
    order_number = serializers.CharField(source="order.order_number", read_only=True)
    customer_email = serializers.CharField(source="order.customer_email", read_only=True)
    is_delivered = serializers.BooleanField(read_only=True)
    is_in_transit = serializers.BooleanField(read_only=True)
    events = DeliveryEventSerializer(many=True, read_only=True)

    class Meta:
        model = Shipment
        fields = (
            "id",
            "order_id",
            "order_number",
            "customer_email",
            "tracking_number",
            "carrier",
            "status",
            "estimated_delivery_date",
            "shipped_at",
            "delivered_at",
            "shipping_address_snapshot",
            "notes",
            "is_delivered",
            "is_in_transit",
            "events",
            "created_at",
            "updated_at",
        )


class ShipmentTimelineSerializer(serializers.ModelSerializer):
    order_number = serializers.CharField(source="order.order_number", read_only=True)
    events = DeliveryEventSerializer(many=True, read_only=True)

    class Meta:
        model = Shipment
        fields = (
            "tracking_number",
            "order_number",
            "carrier",
            "status",
            "estimated_delivery_date",
            "shipped_at",
            "delivered_at",
            "events",
        )


class ShipmentListSerializer(serializers.ModelSerializer):
    order_number = serializers.CharField(source="order.order_number", read_only=True)
    customer_email = serializers.CharField(source="order.customer_email", read_only=True)

    class Meta:
        model = Shipment
        fields = (
            "id",
            "order_number",
            "customer_email",
            "tracking_number",
            "carrier",
            "status",
            "estimated_delivery_date",
            "shipped_at",
            "delivered_at",
            "created_at",
        )


class ShipmentCreateSerializer(serializers.Serializer):
    order_id = serializers.UUIDField(required=True)
    carrier = serializers.ChoiceField(
        choices=DeliveryCarrier.CHOICES, default=DeliveryCarrier.MANUAL
    )
    estimated_delivery_date = serializers.DateField(required=False, allow_null=True, default=None)
    notes = serializers.CharField(required=False, allow_blank=True, default="")


class ShipmentStatusUpdateSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=ShipmentStatus.CHOICES, required=True)
    location = serializers.CharField(max_length=255, required=False, allow_blank=True, default="")
    description = serializers.CharField(required=False, allow_blank=True, default="")


class DeliveryEventCreateSerializer(serializers.Serializer):
    location = serializers.CharField(max_length=255, required=True)
    description = serializers.CharField(required=True)
    status = serializers.ChoiceField(
        choices=ShipmentStatus.CHOICES, required=False, allow_null=True, default=None
    )
