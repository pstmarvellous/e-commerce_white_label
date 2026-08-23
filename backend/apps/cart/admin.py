from django.contrib import admin

from .models import Cart, CartItem


class CartItemInline(admin.TabularInline):
    model = CartItem
    extra = 0
    readonly_fields = (
        "product",
        "variant",
        "quantity",
        "unit_price_snapshot",
        "live_line_total",
        "created_at",
    )

    @admin.display(description="Live Total")
    def live_line_total(self, obj: CartItem) -> str:
        return f"${obj.live_line_total:.2f}"


@admin.register(Cart)
class CartAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "guest_token", "is_active", "total_quantity", "created_at")
    list_filter = ("is_active",)
    search_fields = ("id", "user__email", "guest_token")
    readonly_fields = ("created_at", "updated_at")
    inlines = [CartItemInline]


@admin.register(CartItem)
class CartItemAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "cart",
        "product",
        "variant",
        "quantity",
        "unit_price_snapshot",
        "created_at",
    )
    search_fields = ("product__name", "variant__sku", "cart__id")
