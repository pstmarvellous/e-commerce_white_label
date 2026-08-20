from django.contrib import admin

from .models import ProductViewEvent


@admin.register(ProductViewEvent)
class ProductViewEventAdmin(admin.ModelAdmin):
    list_display = ("product", "user", "session_id", "viewed_at", "created_at")
    list_filter = ("viewed_at", "created_at")
    search_fields = ("product__name", "user__email", "session_id")
    readonly_fields = ("product", "user", "session_id", "viewed_at", "created_at")
