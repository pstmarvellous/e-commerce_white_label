from django.contrib.auth import get_user_model
from rest_framework import permissions, status
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.authorization.permissions import CanManageOrders
from apps.common.pagination import StandardResultsSetPagination

from .selectors import (
    get_chat_session_by_id,
    get_support_ticket_by_id,
    list_session_messages,
    list_support_tickets,
)
from .serializers import (
    ChatEscalateSerializer,
    ChatMessageSerializer,
    ChatSendMessageSerializer,
    ChatSessionCreateSerializer,
    ChatSessionSerializer,
    SupportTicketSerializer,
    SupportTicketUpdateSerializer,
)
from .services import (
    create_support_ticket_from_session,
    get_or_create_chat_session,
    process_user_message,
    update_support_ticket,
)

User = get_user_model()


class ChatSessionCreateOrResumeView(APIView):
    """Initialize or resume an active conversational customer care session."""

    permission_classes = (permissions.AllowAny,)

    def post(self, request: Request) -> Response:
        serializer = ChatSessionCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        session = get_or_create_chat_session(
            session_key=data.get("session_key", ""),
            user=request.user if request.user.is_authenticated else None,
            customer_email=data.get("customer_email", ""),
        )

        return Response(
            {
                "success": True,
                "session": ChatSessionSerializer(session).data,
            },
            status=status.HTTP_200_OK,
        )


class ChatMessageListView(APIView):
    """Retrieve message history for a specific chat session."""

    permission_classes = (permissions.AllowAny,)

    def get(self, request: Request, session_id: str) -> Response:
        session = get_chat_session_by_id(
            session_id=str(session_id),
            user=request.user if request.user.is_authenticated else None,
        )
        messages = list_session_messages(session=session)
        serializer = ChatMessageSerializer(messages, many=True)
        return Response({"success": True, "messages": serializer.data}, status=status.HTTP_200_OK)


class ChatSendMessageView(APIView):
    """Submit customer message and trigger tool-calling AI agent response cycle."""

    permission_classes = (permissions.AllowAny,)

    def post(self, request: Request, session_id: str) -> Response:
        session = get_chat_session_by_id(
            session_id=str(session_id),
            user=request.user if request.user.is_authenticated else None,
        )
        serializer = ChatSendMessageSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        assistant_msg = process_user_message(
            session=session,
            user_message_text=serializer.validated_data["content"],
            user=request.user if request.user.is_authenticated else None,
        )

        return Response(
            {
                "success": True,
                "reply": ChatMessageSerializer(assistant_msg).data,
            },
            status=status.HTTP_200_OK,
        )


class ChatEscalateView(APIView):
    """Explicitly escalate chat session to human customer care queue."""

    permission_classes = (permissions.AllowAny,)

    def post(self, request: Request, session_id: str) -> Response:
        session = get_chat_session_by_id(
            session_id=str(session_id),
            user=request.user if request.user.is_authenticated else None,
        )
        serializer = ChatEscalateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        ticket = create_support_ticket_from_session(
            session=session,
            subject=data["subject"],
            description=data["description"],
            priority=data.get("priority"),
            user=request.user if request.user.is_authenticated else None,
        )

        return Response(
            {
                "success": True,
                "message": f"Support ticket {ticket.ticket_number} created.",
                "ticket": SupportTicketSerializer(ticket).data,
            },
            status=status.HTTP_201_CREATED,
        )


class AdminSupportTicketListView(APIView):
    """Admin endpoint to list and search customer care support tickets."""

    permission_classes = (CanManageOrders,)
    pagination_class = StandardResultsSetPagination

    def get(self, request: Request) -> Response:
        status_param = request.query_params.get("status")
        priority_param = request.query_params.get("priority")
        search_param = request.query_params.get("search")

        tickets = list_support_tickets(
            status=status_param,
            priority=priority_param,
            search=search_param,
        )
        paginator = self.pagination_class()
        page = paginator.paginate_queryset(tickets, request)
        serializer = SupportTicketSerializer(page, many=True)
        return paginator.get_paginated_response(serializer.data)


class AdminSupportTicketDetailView(APIView):
    """Admin endpoint to view and update customer care ticket resolution."""

    permission_classes = (CanManageOrders,)

    def get(self, request: Request, ticket_id: str) -> Response:
        ticket = get_support_ticket_by_id(ticket_id=str(ticket_id))
        return Response({"success": True, "ticket": SupportTicketSerializer(ticket).data})

    def patch(self, request: Request, ticket_id: str) -> Response:
        serializer = SupportTicketUpdateSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        assigned_agent = None
        if "assigned_to_id" in data:
            agent_id = data["assigned_to_id"]
            if agent_id:
                assigned_agent = User.objects.filter(id=agent_id).first()

        updated_ticket = update_support_ticket(
            ticket_or_id=str(ticket_id),
            status=data.get("status"),
            priority=data.get("priority"),
            assigned_to=assigned_agent,
            resolution_notes=data.get("resolution_notes", ""),
        )

        return Response(
            {
                "success": True,
                "message": "Support ticket updated.",
                "ticket": SupportTicketSerializer(updated_ticket).data,
            },
            status=status.HTTP_200_OK,
        )
