from django.urls import path

from .views import (
    AdminDeliveryRetryView,
    AdminNotificationDetailView,
    AdminNotificationListView,
    AdminTemplateDetailView,
    AdminTemplateListCreateView,
    CustomerNotificationListView,
    CustomerNotificationMarkAllReadView,
    CustomerNotificationMarkReadView,
    WhatsAppWebhookView,
)

urlpatterns = [
    # Customer In-App Endpoints
    path("", CustomerNotificationListView.as_view(), name="customer-notification-list"),
    path(
        "<uuid:notification_id>/read/",
        CustomerNotificationMarkReadView.as_view(),
        name="customer-notification-read",
    ),
    path(
        "read-all/",
        CustomerNotificationMarkAllReadView.as_view(),
        name="customer-notification-read-all",
    ),
    # Admin Notifications & Delivery Tracking Endpoints
    path("admin/", AdminNotificationListView.as_view(), name="admin-notification-list"),
    path(
        "admin/<uuid:notification_id>/",
        AdminNotificationDetailView.as_view(),
        name="admin-notification-detail",
    ),
    path(
        "admin/deliveries/<uuid:delivery_id>/retry/",
        AdminDeliveryRetryView.as_view(),
        name="admin-delivery-retry",
    ),
    # Admin Templates Management
    path(
        "admin/templates/", AdminTemplateListCreateView.as_view(), name="admin-template-list-create"
    ),
    path(
        "admin/templates/<uuid:template_id>/",
        AdminTemplateDetailView.as_view(),
        name="admin-template-detail",
    ),
    # WhatsApp Webhook
    path("whatsapp/webhook/", WhatsAppWebhookView.as_view(), name="whatsapp-webhook"),
]
