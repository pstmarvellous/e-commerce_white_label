from django.urls import path

from .views import (
    AdminInventoryAdjustStockView,
    AdminInventoryAuditLogListView,
    AdminInventoryDecreaseStockView,
    AdminInventoryDetailView,
    AdminInventoryIncreaseStockView,
    AdminInventoryListView,
    AdminLowStockListView,
)

urlpatterns = [
    # Admin Inventory Endpoints
    path("admin/", AdminInventoryListView.as_view(), name="admin-inventory-list"),
    path("admin/low-stock/", AdminLowStockListView.as_view(), name="admin-inventory-low-stock"),
    path(
        "admin/<uuid:variant_id>/",
        AdminInventoryDetailView.as_view(),
        name="admin-inventory-detail",
    ),
    path(
        "admin/<uuid:variant_id>/adjust/",
        AdminInventoryAdjustStockView.as_view(),
        name="admin-inventory-adjust",
    ),
    path(
        "admin/<uuid:variant_id>/increase/",
        AdminInventoryIncreaseStockView.as_view(),
        name="admin-inventory-increase",
    ),
    path(
        "admin/<uuid:variant_id>/decrease/",
        AdminInventoryDecreaseStockView.as_view(),
        name="admin-inventory-decrease",
    ),
    path(
        "admin/<uuid:variant_id>/logs/",
        AdminInventoryAuditLogListView.as_view(),
        name="admin-inventory-logs",
    ),
]
