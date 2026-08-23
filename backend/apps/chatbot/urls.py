from django.urls import path

from .views import (
    AdminSupportTicketDetailView,
    AdminSupportTicketListView,
    ChatEscalateView,
    ChatMessageListView,
    ChatSendMessageView,
    ChatSessionCreateOrResumeView,
)

urlpatterns = [
    # Customer Conversational Endpoints
    path("sessions/", ChatSessionCreateOrResumeView.as_view(), name="chat-session-create"),
    path(
        "sessions/<uuid:session_id>/messages/",
        ChatMessageListView.as_view(),
        name="chat-message-list",
    ),
    path(
        "sessions/<uuid:session_id>/messages/send/",
        ChatSendMessageView.as_view(),
        name="chat-message-send",
    ),
    path("sessions/<uuid:session_id>/escalate/", ChatEscalateView.as_view(), name="chat-escalate"),
    # Admin Support Ticket Queue
    path("admin/tickets/", AdminSupportTicketListView.as_view(), name="admin-support-ticket-list"),
    path(
        "admin/tickets/<uuid:ticket_id>/",
        AdminSupportTicketDetailView.as_view(),
        name="admin-support-ticket-detail",
    ),
]
