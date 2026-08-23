from django.urls import path

from .views import (
    AdminDeliveryEventCreateView,
    AdminShipmentCreateView,
    AdminShipmentDetailView,
    AdminShipmentListView,
    AdminShipmentStatusUpdateView,
    CustomerOrderShipmentView,
    CustomerTrackingView,
)

urlpatterns = [
    # Customer / Public Tracking
    path(
        "tracking/<str:tracking_number>/", CustomerTrackingView.as_view(), name="customer-tracking"
    ),
    path(
        "orders/<uuid:order_id>/",
        CustomerOrderShipmentView.as_view(),
        name="customer-order-shipment",
    ),
    # Admin Management
    path("admin/shipments/", AdminShipmentListView.as_view(), name="admin-shipment-list"),
    path(
        "admin/shipments/create/", AdminShipmentCreateView.as_view(), name="admin-shipment-create"
    ),
    path(
        "admin/shipments/<uuid:shipment_id>/",
        AdminShipmentDetailView.as_view(),
        name="admin-shipment-detail",
    ),
    path(
        "admin/shipments/<uuid:shipment_id>/status/",
        AdminShipmentStatusUpdateView.as_view(),
        name="admin-shipment-status-update",
    ),
    path(
        "admin/shipments/<uuid:shipment_id>/events/",
        AdminDeliveryEventCreateView.as_view(),
        name="admin-shipment-events-create",
    ),
    path(
        "admin/shipments/<uuid:shipment_id>/event/",
        AdminDeliveryEventCreateView.as_view(),
        name="admin-shipment-event-create",
    ),
]
