from django.urls import path

from .views import (
    AdminRefundApproveView,
    AdminRefundRejectView,
    AdminRefundRequestDetailView,
    AdminRefundRequestListView,
    AdminRefundReviewView,
    CustomerRefundRequestCreateView,
    CustomerRefundRequestDetailView,
    CustomerRefundRequestListView,
)

urlpatterns = [
    # Customer Endpoints
    path("requests/", CustomerRefundRequestListView.as_view(), name="customer-refund-list"),
    path(
        "requests/create/", CustomerRefundRequestCreateView.as_view(), name="customer-refund-create"
    ),
    path(
        "requests/<uuid:refund_id>/",
        CustomerRefundRequestDetailView.as_view(),
        name="customer-refund-detail",
    ),
    path(
        "customer/requests/",
        CustomerRefundRequestListView.as_view(),
        name="customer-refund-list-alt",
    ),
    path(
        "customer/requests/create/",
        CustomerRefundRequestCreateView.as_view(),
        name="customer-refund-create-alt",
    ),
    path(
        "customer/requests/<uuid:refund_id>/",
        CustomerRefundRequestDetailView.as_view(),
        name="customer-refund-detail-alt",
    ),
    # Admin Endpoints
    path("admin/requests/", AdminRefundRequestListView.as_view(), name="admin-refund-list"),
    path(
        "admin/requests/<uuid:refund_id>/",
        AdminRefundRequestDetailView.as_view(),
        name="admin-refund-detail",
    ),
    path(
        "admin/requests/<uuid:refund_id>/review/",
        AdminRefundReviewView.as_view(),
        name="admin-refund-review",
    ),
    path(
        "admin/requests/<uuid:refund_id>/approve/",
        AdminRefundApproveView.as_view(),
        name="admin-refund-approve",
    ),
    path(
        "admin/requests/<uuid:refund_id>/reject/",
        AdminRefundRejectView.as_view(),
        name="admin-refund-reject",
    ),
]
