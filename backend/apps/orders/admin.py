from django.contrib import admin

from .models import Order, OrderItem, OrderStatusHistory


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = (
        "product_name",
        "product_sku",
        "variant_name",
        "variant_sku",
        "unit_price",
        "quantity",
        "line_total",
        "inventory_reservation",
        "created_at",
    )


class OrderStatusHistoryInline(admin.TabularInline):
    model = OrderStatusHistory
    extra = 0
    readonly_fields = ("from_status", "to_status", "reason", "changed_by", "created_at")


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = (
        "order_number",
        "customer_email",
        "status",
        "total_amount",
        "payment_method",
        "delivery_option",
        "created_at",
    )
    list_filter = ("status", "payment_method", "delivery_option", "created_at")
    search_fields = (
        "order_number",
        "customer_email",
        "customer_phone",
        "shipping_address_snapshot",
    )
    readonly_fields = (
        "order_number",
        "subtotal",
        "shipping_cost",
        "tax_amount",
        "discount_amount",
        "total_amount",
        "created_at",
        "updated_at",
    )
    inlines = [OrderItemInline, OrderStatusHistoryInline]


@admin.register(OrderItem)
class OrderItemAdmin(admin.ModelAdmin):
    list_display = ("order", "product_name", "variant_sku", "quantity", "unit_price", "line_total")
    search_fields = ("order__order_number", "product_name", "product_sku", "variant_sku")


@admin.register(OrderStatusHistory)
class OrderStatusHistoryAdmin(admin.ModelAdmin):
    list_display = ("order", "from_status", "to_status", "reason", "changed_by", "created_at")
    list_filter = ("from_status", "to_status")
    search_fields = ("order__order_number", "reason")
