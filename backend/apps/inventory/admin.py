from django.contrib import admin

from .models import Inventory, InventoryAuditLog, InventoryReservation


class InventoryReservationInline(admin.TabularInline):
    model = InventoryReservation
    extra = 0
    readonly_fields = ("quantity", "status", "reference_id", "expires_at", "created_at")


class InventoryAuditLogInline(admin.TabularInline):
    model = InventoryAuditLog
    extra = 0
    readonly_fields = (
        "change_type",
        "quantity_delta",
        "previous_quantity",
        "new_quantity",
        "previous_reserved",
        "new_reserved",
        "reason",
        "reference_id",
        "created_by",
        "created_at",
    )


@admin.register(Inventory)
class InventoryAdmin(admin.ModelAdmin):
    list_display = (
        "variant",
        "quantity",
        "reserved_quantity",
        "available_quantity_display",
        "low_stock_threshold",
        "is_trackable",
        "is_low_stock_display",
        "created_at",
    )
    list_filter = ("is_trackable",)
    search_fields = ("variant__sku", "variant__name", "variant__product__name")
    readonly_fields = ("created_at", "updated_at")
    inlines = [InventoryReservationInline, InventoryAuditLogInline]

    @admin.display(description="Available")
    def available_quantity_display(self, obj: Inventory) -> int:
        return obj.available_quantity

    @admin.display(description="Low Stock?", boolean=True)
    def is_low_stock_display(self, obj: Inventory) -> bool:
        return obj.is_low_stock


@admin.register(InventoryReservation)
class InventoryReservationAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "inventory",
        "quantity",
        "status",
        "reference_id",
        "expires_at",
        "created_at",
    )
    list_filter = ("status",)
    search_fields = ("id", "reference_id", "inventory__variant__sku")


@admin.register(InventoryAuditLog)
class InventoryAuditLogAdmin(admin.ModelAdmin):
    list_display = (
        "inventory",
        "change_type",
        "quantity_delta",
        "previous_quantity",
        "new_quantity",
        "previous_reserved",
        "new_reserved",
        "created_by",
        "created_at",
    )
    list_filter = ("change_type",)
    search_fields = ("inventory__variant__sku", "reason", "reference_id")
    readonly_fields = [f.name for f in InventoryAuditLog._meta.fields]
