from django.conf import settings
from django.db import models

from apps.common.models import TimeStampedModel

from .constants import (
    ChatRole,
    ChatSessionStatus,
    TicketPriority,
    TicketStatus,
)


class ChatSession(TimeStampedModel):
    """Customer chat conversation session with optional user association."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="chat_sessions",
    )
    session_key = models.CharField(
        max_length=255,
        db_index=True,
        help_text="Unique client-side session identifier or browser token.",
    )
    customer_email = models.EmailField(blank=True)
    status = models.CharField(
        max_length=30,
        choices=ChatSessionStatus.CHOICES,
        default=ChatSessionStatus.ACTIVE,
        db_index=True,
    )
    metadata = models.JSONField(
        default=dict,
        blank=True,
        help_text="Session state, extracted user entities, or context notes.",
    )

    class Meta:
        verbose_name = "Chat Session"
        verbose_name_plural = "Chat Sessions"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        owner = self.user.email if self.user else (self.customer_email or self.session_key[:8])
        return f"ChatSession {self.id} ({owner}) [{self.status}]"


class ChatMessage(TimeStampedModel):
    """Individual conversational turns (User, Assistant, System, or Tool Execution result)."""

    session = models.ForeignKey(
        ChatSession,
        on_delete=models.CASCADE,
        related_name="messages",
    )
    role = models.CharField(
        max_length=20,
        choices=ChatRole.CHOICES,
        db_index=True,
    )
    content = models.TextField(blank=True)
    tool_calls = models.JSONField(
        default=list,
        blank=True,
        help_text="Structured tool invocations requested by LLM.",
    )
    tool_call_id = models.CharField(
        max_length=100,
        blank=True,
        help_text="Reference ID correlating tool call with its execution output.",
    )
    name = models.CharField(
        max_length=100,
        blank=True,
        help_text="Tool name when role is TOOL.",
    )

    class Meta:
        verbose_name = "Chat Message"
        verbose_name_plural = "Chat Messages"
        ordering = ["created_at"]

    def __str__(self) -> str:
        return f"Message [{self.role}]: {self.content[:40]}..."


class SupportTicket(TimeStampedModel):
    """Customer care ticket generated upon human handoff escalation."""

    ticket_number = models.CharField(
        max_length=50,
        unique=True,
        db_index=True,
    )
    session = models.ForeignKey(
        ChatSession,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="support_tickets",
    )
    customer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="support_tickets",
    )
    customer_email = models.EmailField()
    customer_name = models.CharField(max_length=255, blank=True)
    subject = models.CharField(max_length=255)
    description = models.TextField()
    priority = models.CharField(
        max_length=20,
        choices=TicketPriority.CHOICES,
        default=TicketPriority.MEDIUM,
        db_index=True,
    )
    status = models.CharField(
        max_length=20,
        choices=TicketStatus.CHOICES,
        default=TicketStatus.OPEN,
        db_index=True,
    )
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="assigned_tickets",
    )
    resolution_notes = models.TextField(blank=True)
    resolved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = "Support Ticket"
        verbose_name_plural = "Support Tickets"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"Ticket {self.ticket_number}: {self.subject} [{self.status}]"
