from django.urls import path

from .views import (
    CartDetailView,
    CartItemDetailView,
    CartItemsView,
    CartMergeView,
    CartValidateView,
)

urlpatterns = [
    path("", CartDetailView.as_view(), name="cart-detail"),
    path("items/", CartItemsView.as_view(), name="cart-items"),
    path("items/<uuid:item_id>/", CartItemDetailView.as_view(), name="cart-item-detail"),
    path("merge/", CartMergeView.as_view(), name="cart-merge"),
    path("validate/", CartValidateView.as_view(), name="cart-validate"),
]
