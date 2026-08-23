from rest_framework import serializers

from .constants import DeliveryOption, OrderStatus, PaymentMethod
from .models import Order, OrderItem, OrderStatusHistory


class AddressInputSerializer(serializers.Serializer):
    full_name = serializers.CharField(max_length=255, required=True)
    phone_number = serializers.CharField(max_length=30, required=True)
    street_address_1 = serializers.CharField(max_length=255, required=True)
    street_address_2 = serializers.CharField(
        max_length=255, required=False, allow_blank=True, default=""
    )
    city = serializers.CharField(max_length=100, required=True)
    state_or_province = serializers.CharField(max_length=100, required=True)
    postal_code = serializers.CharField(max_length=20, required=True)
    country = serializers.CharField(max_length=100, required=True)


class CheckoutInputSerializer(serializers.Serializer):
    cart_id = serializers.UUIDField(required=False, allow_null=True, default=None)
    guest_token = serializers.UUIDField(required=False, allow_null=True, default=None)
    customer_email = serializers.EmailField(required=True)
    customer_phone = serializers.CharField(
        max_length=30, required=False, allow_blank=True, default=""
    )
    shipping_address = AddressInputSerializer(required=True)
    billing_address = AddressInputSerializer(required=False, allow_null=True, default=None)
    delivery_option = serializers.ChoiceField(
        choices=DeliveryOption.CHOICES,
        default=DeliveryOption.STANDARD,
        required=False,
    )
    payment_method = serializers.ChoiceField(
        choices=PaymentMethod.CHOICES,
        default=PaymentMethod.CARD,
        required=False,
    )
    notes = serializers.CharField(required=False, allow_blank=True, default="")


class OrderItemDetailSerializer(serializers.ModelSerializer):
    class Meta:
        model = OrderItem
        fields = (
            "id",
            "product",
            "variant",
            "product_name",
            "product_sku",
            "variant_name",
            "variant_sku",
            "variant_attributes_snapshot",
            "unit_price",
            "quantity",
            "line_total",
            "created_at",
        )


class OrderStatusHistorySerializer(serializers.ModelSerializer):
    changed_by_email = serializers.EmailField(
        source="changed_by.email", read_only=True, default=None
    )

    class Meta:
        model = OrderStatusHistory
        fields = (
            "id",
            "from_status",
            "to_status",
            "reason",
            "changed_by_email",
            "created_at",
        )


class OrderDetailSerializer(serializers.ModelSerializer):
    items = OrderItemDetailSerializer(many=True, read_only=True)
    status_history = OrderStatusHistorySerializer(many=True, read_only=True)
    is_paid = serializers.BooleanField(read_only=True)
    is_cancellable_by_customer = serializers.BooleanField(read_only=True)
    total_quantity = serializers.IntegerField(read_only=True)

    class Meta:
        model = Order
        fields = (
            "id",
            "order_number",
            "customer_email",
            "customer_phone",
            "status",
            "currency",
            "subtotal",
            "shipping_cost",
            "tax_amount",
            "discount_amount",
            "total_amount",
            "payment_method",
            "delivery_option",
            "shipping_address_snapshot",
            "billing_address_snapshot",
            "notes",
            "cancellation_reason",
            "is_paid",
            "is_cancellable_by_customer",
            "total_quantity",
            "items",
            "status_history",
            "created_at",
            "updated_at",
        )


class OrderListSerializer(serializers.ModelSerializer):
    total_quantity = serializers.IntegerField(read_only=True)
    is_paid = serializers.BooleanField(read_only=True)

    class Meta:
        model = Order
        fields = (
            "id",
            "order_number",
            "customer_email",
            "status",
            "currency",
            "total_amount",
            "total_quantity",
            "payment_method",
            "delivery_option",
            "is_paid",
            "created_at",
        )


class OrderStatusTransitionSerializer(serializers.Serializer):
    to_status = serializers.ChoiceField(choices=OrderStatus.CHOICES, required=True)
    reason = serializers.CharField(required=False, allow_blank=True, default="")


class OrderCancelSerializer(serializers.Serializer):
    reason = serializers.CharField(required=True, min_length=3)
