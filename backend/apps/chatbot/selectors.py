from typing import Any

from django.db.models import Q, QuerySet

from .exceptions import ChatSessionNotFoundError, SupportTicketNotFoundError
from .models import ChatMessage, ChatSession, SupportTicket


def get_chat_session_by_id(
    session_id: str,
    user: Any | None = None,
) -> ChatSession:
    """Retrieve chat session with optional ownership validation."""
    qs = ChatSession.objects.select_related("user").prefetch_related("messages", "support_tickets")
    if user and not (user.is_staff or user.is_superuser):
        qs = qs.filter(Q(user=user) | Q(customer_email=user.email))

    try:
        return qs.get(id=session_id)
    except (ChatSession.DoesNotExist, ValueError) as err:
        raise ChatSessionNotFoundError(f"Chat session '{session_id}' not found.") from err


def list_session_messages(session: ChatSession) -> QuerySet[ChatMessage]:
    """List chronological messages in a chat session."""
    return ChatMessage.objects.filter(session=session).order_by("created_at")


def get_support_ticket_by_id(ticket_id: str) -> SupportTicket:
    """Retrieve support ticket by UUID."""
    try:
        return (
            SupportTicket.objects.select_related("session", "customer", "assigned_to")
            .prefetch_related("session__messages")
            .get(id=ticket_id)
        )
    except (SupportTicket.DoesNotExist, ValueError) as err:
        raise SupportTicketNotFoundError(f"Support ticket '{ticket_id}' not found.") from err


def list_support_tickets(
    status: str | None = None,
    priority: str | None = None,
    search: str | None = None,
) -> QuerySet[SupportTicket]:
    """List support tickets for customer care agents with filtering."""
    qs = SupportTicket.objects.select_related("session", "customer", "assigned_to").order_by(
        "-created_at"
    )

    if status:
        qs = qs.filter(status=status)

    if priority:
        qs = qs.filter(priority=priority)

    if search:
        query = search.strip()
        qs = qs.filter(
            Q(ticket_number__icontains=query)
            | Q(subject__icontains=query)
            | Q(description__icontains=query)
            | Q(customer_email__icontains=query)
            | Q(customer_name__icontains=query)
        )

    return qs
