from rest_framework import serializers

from .constants import DEFAULT_MAX_CART_ITEM_QUANTITY


class AddToCartSerializer(serializers.Serializer):
    product_id = serializers.UUIDField(required=True)
    variant_id = serializers.UUIDField(required=False, allow_null=True, default=None)
    quantity = serializers.IntegerField(
        required=False,
        default=1,
        min_value=1,
        max_value=DEFAULT_MAX_CART_ITEM_QUANTITY,
    )


class UpdateCartItemSerializer(serializers.Serializer):
    quantity = serializers.IntegerField(
        required=True,
        min_value=0,
        max_value=DEFAULT_MAX_CART_ITEM_QUANTITY,
    )


class MergeCartSerializer(serializers.Serializer):
    guest_token = serializers.UUIDField(required=True)


class CartItemAttributeSerializer(serializers.Serializer):
    attribute_name = serializers.CharField()
    attribute_code = serializers.CharField()
    value = serializers.CharField()
    display_value = serializers.CharField()


class CartItemDetailSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    product_id = serializers.UUIDField()
    product_name = serializers.CharField()
    product_slug = serializers.CharField()
    product_sku = serializers.CharField()
    variant_id = serializers.UUIDField(allow_null=True)
    variant_sku = serializers.CharField(allow_null=True)
    variant_name = serializers.CharField(allow_null=True)
    variant_attributes = CartItemAttributeSerializer(many=True)
    quantity = serializers.IntegerField()
    unit_price_snapshot = serializers.DecimalField(max_digits=12, decimal_places=2, allow_null=True)
    live_unit_price = serializers.DecimalField(max_digits=12, decimal_places=2)
    live_line_total = serializers.DecimalField(max_digits=12, decimal_places=2)
    price_changed = serializers.BooleanField()
    is_in_stock = serializers.BooleanField()
    available_stock = serializers.IntegerField(allow_null=True)
    is_active = serializers.BooleanField()
    image_url = serializers.CharField(allow_null=True)
    created_at = serializers.DateTimeField()
    updated_at = serializers.DateTimeField()


class CartSummarySerializer(serializers.Serializer):
    cart_id = serializers.UUIDField()
    guest_token = serializers.UUIDField(allow_null=True)
    is_guest = serializers.BooleanField()
    is_active = serializers.BooleanField()
    total_items_count = serializers.IntegerField()
    total_quantity = serializers.IntegerField()
    subtotal = serializers.DecimalField(max_digits=12, decimal_places=2)
    currency = serializers.CharField()
    has_unavailable_items = serializers.BooleanField()
    has_price_changes = serializers.BooleanField()
    items = CartItemDetailSerializer(many=True)


class CartValidationResponseSerializer(serializers.Serializer):
    is_valid = serializers.BooleanField()
    errors = serializers.ListField(child=serializers.CharField())
    summary = CartSummarySerializer()
