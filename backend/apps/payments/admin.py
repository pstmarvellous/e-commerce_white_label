from django.contrib import admin

from .models import Payment, WebhookEvent


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = (
        "reference",
        "order",
        "provider",
        "amount",
        "currency",
        "status",
        "paid_at",
        "created_at",
    )
    list_filter = ("provider", "status", "currency", "created_at")
    search_fields = ("reference", "idempotency_key", "order__order_number", "order__customer_email")
    readonly_fields = (
        "reference",
        "idempotency_key",
        "amount",
        "currency",
        "paid_at",
        "created_at",
        "updated_at",
    )


@admin.register(WebhookEvent)
class WebhookEventAdmin(admin.ModelAdmin):
    list_display = ("event_id", "provider", "event_type", "status", "created_at")
    list_filter = ("provider", "status", "event_type", "created_at")
    search_fields = ("event_id", "event_type", "processing_error")
    readonly_fields = [f.name for f in WebhookEvent._meta.fields]
