from rest_framework import serializers

from .models import Inventory, InventoryAuditLog, InventoryReservation


class InventorySerializer(serializers.ModelSerializer):
    variant_id = serializers.UUIDField(source="variant.id", read_only=True)
    variant_sku = serializers.CharField(source="variant.sku", read_only=True)
    variant_name = serializers.CharField(source="variant.name", read_only=True)
    product_id = serializers.UUIDField(source="variant.product.id", read_only=True)
    product_name = serializers.CharField(source="variant.product.name", read_only=True)
    product_slug = serializers.CharField(source="variant.product.slug", read_only=True)
    available_quantity = serializers.IntegerField(read_only=True)
    is_low_stock = serializers.BooleanField(read_only=True)
    is_in_stock = serializers.BooleanField(read_only=True)

    class Meta:
        model = Inventory
        fields = (
            "id",
            "variant_id",
            "variant_sku",
            "variant_name",
            "product_id",
            "product_name",
            "product_slug",
            "quantity",
            "reserved_quantity",
            "available_quantity",
            "low_stock_threshold",
            "is_trackable",
            "is_low_stock",
            "is_in_stock",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "reserved_quantity",
            "available_quantity",
            "is_low_stock",
            "is_in_stock",
            "created_at",
            "updated_at",
        )


class InventoryAuditLogSerializer(serializers.ModelSerializer):
    created_by_email = serializers.EmailField(
        source="created_by.email", read_only=True, default=None
    )

    class Meta:
        model = InventoryAuditLog
        fields = (
            "id",
            "change_type",
            "quantity_delta",
            "previous_quantity",
            "new_quantity",
            "previous_reserved",
            "new_reserved",
            "reason",
            "reference_id",
            "created_by_email",
            "created_at",
        )


class InventoryReservationSerializer(serializers.ModelSerializer):
    variant_sku = serializers.CharField(source="inventory.variant.sku", read_only=True)
    variant_id = serializers.UUIDField(source="inventory.variant.id", read_only=True)

    class Meta:
        model = InventoryReservation
        fields = (
            "id",
            "variant_id",
            "variant_sku",
            "quantity",
            "status",
            "reference_id",
            "expires_at",
            "created_at",
            "updated_at",
        )


class StockAdjustmentSerializer(serializers.Serializer):
    new_quantity = serializers.IntegerField(min_value=0, required=True)
    low_stock_threshold = serializers.IntegerField(min_value=0, required=False)
    is_trackable = serializers.BooleanField(required=False)
    reason = serializers.CharField(required=False, allow_blank=True, default="Manual adjustment")
    reference_id = serializers.CharField(required=False, allow_blank=True, default="")


class StockIncreaseDecreaseSerializer(serializers.Serializer):
    quantity = serializers.IntegerField(min_value=1, required=True)
    reason = serializers.CharField(required=False, allow_blank=True, default="")
    reference_id = serializers.CharField(required=False, allow_blank=True, default="")


class ReservationItemInputSerializer(serializers.Serializer):
    variant_id = serializers.UUIDField(required=True)
    quantity = serializers.IntegerField(min_value=1, required=True)


class BulkReservationInputSerializer(serializers.Serializer):
    items = ReservationItemInputSerializer(many=True, required=True, min_length=1)
    reference_id = serializers.CharField(required=False, allow_blank=True, default="")
