from django.contrib import admin

from .models import Notification, NotificationDelivery, NotificationTemplate


class NotificationDeliveryInline(admin.TabularInline):
    model = NotificationDelivery
    extra = 0
    readonly_fields = (
        "provider",
        "status",
        "provider_message_id",
        "sent_at",
        "delivered_at",
        "retry_count",
        "max_retries",
        "error_message",
        "created_at",
    )


@admin.register(NotificationTemplate)
class NotificationTemplateAdmin(admin.ModelAdmin):
    list_display = ("event_type", "channel", "is_active", "whatsapp_template_name", "created_at")
    list_filter = ("event_type", "channel", "is_active")
    search_fields = ("event_type", "title_template", "body_template", "whatsapp_template_name")


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "event_type",
        "channel",
        "recipient",
        "recipient_email",
        "recipient_phone",
        "is_read",
        "created_at",
    )
    list_filter = ("event_type", "channel", "is_read", "created_at")
    search_fields = ("recipient_email", "recipient_phone", "subject", "message", "idempotency_key")
    inlines = [NotificationDeliveryInline]


@admin.register(NotificationDelivery)
class NotificationDeliveryAdmin(admin.ModelAdmin):
    list_display = (
        "notification",
        "provider",
        "status",
        "provider_message_id",
        "retry_count",
        "sent_at",
        "created_at",
    )
    list_filter = ("provider", "status", "created_at")
    search_fields = ("provider_message_id", "notification__recipient_email", "error_message")
