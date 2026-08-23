from django.urls import path

from .views import (
    AdminOrderCancelView,
    AdminOrderDetailView,
    AdminOrderListView,
    AdminOrderStatusTransitionView,
    CheckoutView,
    CustomerOrderCancelView,
    CustomerOrderDetailView,
    CustomerOrderListView,
)

urlpatterns = [
    # Admin Endpoints (Defined first to prevent dynamic parameter masking)
    path("admin/", AdminOrderListView.as_view(), name="admin-order-list-root"),
    path("admin/list/", AdminOrderListView.as_view(), name="admin-order-list"),
    path("admin/<uuid:order_id>/", AdminOrderDetailView.as_view(), name="admin-order-detail"),
    path(
        "admin/<uuid:order_id>/transition/",
        AdminOrderStatusTransitionView.as_view(),
        name="admin-order-transition",
    ),
    path(
        "admin/<uuid:order_id>/cancel/", AdminOrderCancelView.as_view(), name="admin-order-cancel"
    ),
    # Storefront / Customer Endpoints
    path("checkout/", CheckoutView.as_view(), name="order-checkout"),
    path("customer/", CustomerOrderListView.as_view(), name="customer-order-list-alt"),
    path("", CustomerOrderListView.as_view(), name="customer-order-list"),
    path("<str:identifier>/", CustomerOrderDetailView.as_view(), name="customer-order-detail"),
    path(
        "<str:identifier>/cancel/", CustomerOrderCancelView.as_view(), name="customer-order-cancel"
    ),
]
