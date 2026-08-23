from django.contrib import admin

from .models import RefundAuditLog, RefundRequest


class RefundAuditLogInline(admin.TabularInline):
    model = RefundAuditLog
    extra = 0
    readonly_fields = ("from_status", "to_status", "action", "notes", "performed_by", "created_at")


@admin.register(RefundRequest)
class RefundRequestAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "order",
        "customer",
        "requested_amount",
        "approved_amount",
        "status",
        "reason",
        "resolved_at",
        "created_at",
    )
    list_filter = ("status", "reason", "created_at")
    search_fields = (
        "id",
        "order__order_number",
        "order__customer_email",
        "description",
        "rejection_reason",
        "admin_notes",
    )
    readonly_fields = ("requested_amount", "resolved_at", "created_at", "updated_at")
    inlines = [RefundAuditLogInline]


@admin.register(RefundAuditLog)
class RefundAuditLogAdmin(admin.ModelAdmin):
    list_display = (
        "refund_request",
        "action",
        "from_status",
        "to_status",
        "performed_by",
        "created_at",
    )
    list_filter = ("action", "created_at")
    search_fields = ("refund_request__order__order_number", "action", "notes")
