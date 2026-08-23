from django.conf import settings
from django.http import HttpResponse
from rest_framework import permissions, status
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.authorization.permissions import CanManageOrders
from apps.common.pagination import StandardResultsSetPagination

from .constants import DeliveryStatus
from .models import NotificationDelivery
from .selectors import (
    get_notification_by_id,
    get_template_by_id,
    get_user_unread_notification_count,
    list_admin_notifications,
    list_notification_templates,
    list_user_notifications,
)
from .serializers import (
    NotificationDeliverySerializer,
    NotificationDetailSerializer,
    NotificationListSerializer,
    NotificationTemplateSerializer,
    TemplateCreateOrUpdateSerializer,
)
from .services import (
    create_or_update_template,
    mark_all_notifications_as_read,
    mark_notification_as_read,
    send_notification_delivery,
)


class CustomerNotificationListView(APIView):
    """List in-app notifications for authenticated user with unread counter."""

    permission_classes = (permissions.IsAuthenticated,)
    pagination_class = StandardResultsSetPagination

    def get(self, request: Request) -> Response:
        unread_only = request.query_params.get("unread_only", "").lower() in ("true", "1")
        notifications = list_user_notifications(user=request.user, unread_only=unread_only)
        unread_count = get_user_unread_notification_count(user=request.user)

        paginator = self.pagination_class()
        page = paginator.paginate_queryset(notifications, request)
        serializer = NotificationListSerializer(page, many=True)

        response = paginator.get_paginated_response(serializer.data)
        response.data["unread_count"] = unread_count
        return response


class CustomerNotificationMarkReadView(APIView):
    """Mark specific customer in-app notification as read."""

    permission_classes = (permissions.IsAuthenticated,)

    def post(self, request: Request, notification_id: str) -> Response:
        notification = mark_notification_as_read(
            notification_id=str(notification_id), user=request.user
        )
        return Response(
            {
                "success": True,
                "message": "Notification marked as read.",
                "data": NotificationListSerializer(notification).data,
            },
            status=status.HTTP_200_OK,
        )


class CustomerNotificationMarkAllReadView(APIView):
    """Mark all in-app notifications as read for customer."""

    permission_classes = (permissions.IsAuthenticated,)

    def post(self, request: Request) -> Response:
        count = mark_all_notifications_as_read(user=request.user)
        return Response(
            {
                "success": True,
                "message": f"Marked {count} notifications as read.",
                "updated_count": count,
            },
            status=status.HTTP_200_OK,
        )


class AdminNotificationListView(APIView):
    """Admin endpoint to inspect all generated notifications across channels."""

    permission_classes = (CanManageOrders,)
    pagination_class = StandardResultsSetPagination

    def get(self, request: Request) -> Response:
        channel_param = request.query_params.get("channel")
        event_type_param = request.query_params.get("event_type")
        search_param = request.query_params.get("search")

        notifications = list_admin_notifications(
            channel=channel_param,
            event_type=event_type_param,
            search=search_param,
        )
        paginator = self.pagination_class()
        page = paginator.paginate_queryset(notifications, request)
        serializer = NotificationDetailSerializer(page, many=True)
        return paginator.get_paginated_response(serializer.data)


class AdminNotificationDetailView(APIView):
    """Admin endpoint to view full notification detail and delivery attempts."""

    permission_classes = (CanManageOrders,)

    def get(self, request: Request, notification_id: str) -> Response:
        notification = get_notification_by_id(notification_id=str(notification_id))
        serializer = NotificationDetailSerializer(notification)
        return Response({"success": True, "data": serializer.data})


class AdminTemplateListCreateView(APIView):
    """Admin endpoint to list and create/update notification message templates."""

    permission_classes = (CanManageOrders,)

    def get(self, request: Request) -> Response:
        event_type = request.query_params.get("event_type")
        channel = request.query_params.get("channel")
        templates = list_notification_templates(event_type=event_type, channel=channel)
        serializer = NotificationTemplateSerializer(templates, many=True)
        return Response({"success": True, "data": serializer.data})

    def post(self, request: Request) -> Response:
        serializer = TemplateCreateOrUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        template = create_or_update_template(
            event_type=data["event_type"],
            channel=data["channel"],
            title_template=data.get("title_template", ""),
            body_template=data["body_template"],
            is_active=data.get("is_active", True),
            whatsapp_template_name=data.get("whatsapp_template_name", ""),
            whatsapp_template_language=data.get("whatsapp_template_language", "en_US"),
            metadata=data.get("metadata", {}),
        )
        return Response(
            {
                "success": True,
                "message": "Template saved successfully.",
                "data": NotificationTemplateSerializer(template).data,
            },
            status=status.HTTP_201_CREATED,
        )


class AdminTemplateDetailView(APIView):
    """Admin endpoint to view and update specific notification template."""

    permission_classes = (CanManageOrders,)

    def get(self, request: Request, template_id: str) -> Response:
        template = get_template_by_id(template_id=str(template_id))
        return Response({"success": True, "data": NotificationTemplateSerializer(template).data})

    def patch(self, request: Request, template_id: str) -> Response:
        template = get_template_by_id(template_id=str(template_id))
        serializer = TemplateCreateOrUpdateSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        updated = create_or_update_template(
            event_type=data.get("event_type", template.event_type),
            channel=data.get("channel", template.channel),
            title_template=data.get("title_template", template.title_template),
            body_template=data.get("body_template", template.body_template),
            is_active=data.get("is_active", template.is_active),
            whatsapp_template_name=data.get(
                "whatsapp_template_name", template.whatsapp_template_name
            ),
            whatsapp_template_language=data.get(
                "whatsapp_template_language", template.whatsapp_template_language
            ),
            metadata=data.get("metadata", template.metadata),
        )
        return Response({"success": True, "data": NotificationTemplateSerializer(updated).data})


class AdminDeliveryRetryView(APIView):
    """Admin endpoint to manually retry a failed notification delivery."""

    permission_classes = (CanManageOrders,)

    def post(self, request: Request, delivery_id: str) -> Response:
        delivery = send_notification_delivery(delivery_id=str(delivery_id))
        return Response(
            {
                "success": True,
                "message": f"Delivery retried. Outcome status: {delivery.status}",
                "data": NotificationDeliverySerializer(delivery).data,
            },
            status=status.HTTP_200_OK,
        )


class WhatsAppWebhookView(APIView):
    """Meta WhatsApp Business Platform Webhook Handler."""

    permission_classes = (permissions.AllowAny,)

    def get(self, request: Request) -> HttpResponse:
        """Webhook verification challenge for Meta Developer App setup."""
        mode = request.query_params.get("hub.mode")
        token = request.query_params.get("hub.verify_token")
        challenge = request.query_params.get("hub.challenge")

        verify_token = getattr(settings, "WHATSAPP_VERIFY_TOKEN", "commerceforge_whatsapp_verify")

        if mode == "subscribe" and token == verify_token:
            return HttpResponse(challenge, status=200)
        return HttpResponse("Forbidden", status=403)

    def post(self, request: Request) -> Response:
        """Receive asynchronous delivery status updates (sent, delivered, read, failed)."""
        payload = request.data or {}
        entries = payload.get("entry", [])
        updated_count = 0

        for entry in entries:
            for change in entry.get("changes", []):
                value = change.get("value", {})
                for status_update in value.get("statuses", []):
                    msg_id = status_update.get("id")
                    status_name = status_update.get("status", "").lower()

                    if msg_id:
                        delivery = NotificationDelivery.objects.filter(
                            provider_message_id=msg_id
                        ).first()
                        if delivery:
                            if status_name == "delivered":
                                delivery.status = DeliveryStatus.DELIVERED
                            elif status_name == "read":
                                delivery.status = DeliveryStatus.READ
                            elif status_name == "failed":
                                delivery.status = DeliveryStatus.FAILED
                                delivery.error_message = str(status_update.get("errors", ""))
                            delivery.save(update_fields=["status", "error_message", "updated_at"])
                            updated_count += 1

        return Response(
            {"success": True, "processed_updates": updated_count}, status=status.HTTP_200_OK
        )
