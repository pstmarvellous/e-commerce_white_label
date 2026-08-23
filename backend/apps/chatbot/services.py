import json
import uuid
from typing import Any

from django.db import transaction
from django.utils import timezone

from .constants import (
    ChatRole,
    ChatSessionStatus,
    TicketPriority,
    TicketStatus,
)
from .exceptions import SupportTicketNotFoundError
from .models import ChatMessage, ChatSession, SupportTicket
from .providers.factory import get_llm_provider
from .tools.executor import execute_tool
from .tools.registry import CHATBOT_TOOL_DEFINITIONS


def _generate_ticket_number() -> str:
    today_str = timezone.now().strftime("%Y%m%d")
    random_suffix = uuid.uuid4().hex[:4].upper()
    return f"TKT-{today_str}-{random_suffix}"


@transaction.atomic
def get_or_create_chat_session(
    *,
    session_key: str,
    user: Any | None = None,
    customer_email: str = "",
) -> ChatSession:
    """Initialize or resume a chat conversation session."""
    session = None
    if user and user.is_authenticated:
        session = (
            ChatSession.objects.filter(user=user, status=ChatSessionStatus.ACTIVE)
            .order_by("-created_at")
            .first()
        )

    if not session and session_key:
        session = (
            ChatSession.objects.filter(session_key=session_key, status=ChatSessionStatus.ACTIVE)
            .order_by("-created_at")
            .first()
        )

    if not session:
        session = ChatSession.objects.create(
            user=user if (user and user.is_authenticated) else None,
            session_key=session_key or uuid.uuid4().hex,
            customer_email=customer_email
            or (user.email if (user and user.is_authenticated) else ""),
            status=ChatSessionStatus.ACTIVE,
        )
    return session


@transaction.atomic
def process_user_message(
    *,
    session: ChatSession,
    user_message_text: str,
    user: Any | None = None,
) -> ChatMessage:
    """
    Append user message to session, process through tool-calling AI provider,
    execute approved tools safely, and append assistant response.
    """
    if session.status == ChatSessionStatus.CLOSED:
        session.status = ChatSessionStatus.ACTIVE
        session.save(update_fields=["status", "updated_at"])

    # 1. Store incoming User message
    ChatMessage.objects.create(
        session=session,
        role=ChatRole.USER,
        content=user_message_text,
    )

    # 2. Build history for LLM
    history_records = ChatMessage.objects.filter(session=session).order_by("created_at")
    llm_messages = []
    for msg in history_records:
        entry: dict[str, Any] = {
            "role": msg.role.lower(),
            "content": msg.content,
        }
        if msg.name:
            entry["name"] = msg.name
        if msg.tool_call_id:
            entry["tool_call_id"] = msg.tool_call_id
        if msg.tool_calls:
            entry["tool_calls"] = msg.tool_calls
        llm_messages.append(entry)

    # 3. Request LLM completion
    provider = get_llm_provider()
    response = provider.generate_response(messages=llm_messages, tools=CHATBOT_TOOL_DEFINITIONS)

    # 4. Handle Tool Calls if requested
    if response.tool_calls:
        # Record Assistant message with tool calls
        tool_call_dicts = [
            {
                "id": tc.id,
                "type": "function",
                "function": {"name": tc.name, "arguments": json.dumps(tc.arguments)},
            }
            for tc in response.tool_calls
        ]
        ChatMessage.objects.create(
            session=session,
            role=ChatRole.ASSISTANT,
            content=response.content,
            tool_calls=tool_call_dicts,
        )

        for tc in response.tool_calls:
            tool_result = execute_tool(
                tool_name=tc.name,
                arguments=tc.arguments,
                user=user or session.user,
                session=session,
            )

            # Record Tool output
            ChatMessage.objects.create(
                session=session,
                role=ChatRole.TOOL,
                content=json.dumps(tool_result),
                tool_call_id=tc.id,
                name=tc.name,
            )

        # 5. Get final assistant synthesis after tool execution
        updated_history = ChatMessage.objects.filter(session=session).order_by("created_at")
        updated_llm_messages = [
            {
                "role": m.role.lower(),
                "content": m.content,
                "name": m.name,
                "tool_call_id": m.tool_call_id,
            }
            for m in updated_history
        ]

        final_response = provider.generate_response(
            messages=updated_llm_messages,
            tools=CHATBOT_TOOL_DEFINITIONS,
        )

        final_assistant_msg = ChatMessage.objects.create(
            session=session,
            role=ChatRole.ASSISTANT,
            content=final_response.content or "I have processed your request.",
        )
        return final_assistant_msg

    # Direct response without tool invocation
    assistant_msg = ChatMessage.objects.create(
        session=session,
        role=ChatRole.ASSISTANT,
        content=response.content,
    )
    return assistant_msg


@transaction.atomic
def create_support_ticket_from_session(
    *,
    session: ChatSession,
    subject: str,
    description: str,
    priority: str = TicketPriority.MEDIUM,
    customer_name: str = "",
    customer_email: str = "",
    user: Any | None = None,
) -> SupportTicket:
    """Create a support ticket escalating conversation to human customer care queue."""
    email = (
        customer_email
        or session.customer_email
        or (user.email if user else "guest@commerceforge.local")
    )
    name = customer_name or (f"{user.first_name} {user.last_name}".strip() if user else "Customer")

    ticket = SupportTicket.objects.create(
        ticket_number=_generate_ticket_number(),
        session=session,
        customer=user if (user and user.is_authenticated) else session.user,
        customer_email=email,
        customer_name=name,
        subject=subject,
        description=description,
        priority=priority,
        status=TicketStatus.OPEN,
    )

    session.status = ChatSessionStatus.HANDED_OFF_TO_HUMAN
    session.save(update_fields=["status", "updated_at"])
    return ticket


@transaction.atomic
def update_support_ticket(
    *,
    ticket_or_id: Any,
    status: str | None = None,
    priority: str | None = None,
    assigned_to: Any | None = None,
    resolution_notes: str = "",
) -> SupportTicket:
    """Update support ticket status, assigned agent, or resolution notes."""
    if isinstance(ticket_or_id, SupportTicket):
        ticket = ticket_or_id
    else:
        try:
            ticket = SupportTicket.objects.select_for_update().get(id=str(ticket_or_id))
        except (SupportTicket.DoesNotExist, ValueError) as err:
            raise SupportTicketNotFoundError(f"Support ticket '{ticket_or_id}' not found.") from err

    update_fields = ["updated_at"]

    if status:
        ticket.status = status
        update_fields.append("status")
        if status in {TicketStatus.RESOLVED, TicketStatus.CLOSED} and not ticket.resolved_at:
            ticket.resolved_at = timezone.now()
            update_fields.append("resolved_at")

    if priority:
        ticket.priority = priority
        update_fields.append("priority")

    if assigned_to is not None:
        ticket.assigned_to = assigned_to
        update_fields.append("assigned_to")

    if resolution_notes:
        ticket.resolution_notes = resolution_notes
        update_fields.append("resolution_notes")

    ticket.save(update_fields=update_fields)
    return ticket
