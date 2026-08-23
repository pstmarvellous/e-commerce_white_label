from django.contrib import admin

from .models import ChatMessage, ChatSession, SupportTicket


class ChatMessageInline(admin.TabularInline):
    model = ChatMessage
    extra = 0
    readonly_fields = ("role", "content", "name", "tool_call_id", "created_at")


@admin.register(ChatSession)
class ChatSessionAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "session_key", "customer_email", "status", "created_at")
    list_filter = ("status", "created_at")
    search_fields = ("session_key", "customer_email", "user__email")
    inlines = [ChatMessageInline]


@admin.register(ChatMessage)
class ChatMessageAdmin(admin.ModelAdmin):
    list_display = ("session", "role", "name", "created_at")
    list_filter = ("role", "created_at")
    search_fields = ("content", "session__session_key")


@admin.register(SupportTicket)
class SupportTicketAdmin(admin.ModelAdmin):
    list_display = (
        "ticket_number",
        "subject",
        "customer_email",
        "priority",
        "status",
        "assigned_to",
        "created_at",
    )
    list_filter = ("status", "priority", "created_at")
    search_fields = ("ticket_number", "subject", "customer_email", "description")
    readonly_fields = ("ticket_number", "created_at", "updated_at")
