from django.contrib import admin

from .models import DeliveryEvent, Shipment


class DeliveryEventInline(admin.TabularInline):
    model = DeliveryEvent
    extra = 0
    readonly_fields = ("status", "location", "description", "occurred_at", "created_by")


@admin.register(Shipment)
class ShipmentAdmin(admin.ModelAdmin):
    list_display = (
        "tracking_number",
        "order",
        "carrier",
        "status",
        "estimated_delivery_date",
        "shipped_at",
        "delivered_at",
        "created_at",
    )
    list_filter = ("carrier", "status", "created_at")
    search_fields = ("tracking_number", "order__order_number", "order__customer_email", "notes")
    readonly_fields = ("tracking_number", "shipped_at", "delivered_at", "created_at", "updated_at")
    inlines = [DeliveryEventInline]


@admin.register(DeliveryEvent)
class DeliveryEventAdmin(admin.ModelAdmin):
    list_display = ("shipment", "status", "location", "occurred_at", "created_by")
    list_filter = ("status", "occurred_at")
    search_fields = ("shipment__tracking_number", "location", "description")
