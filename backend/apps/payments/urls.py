from django.urls import path

from .views import (
    AdminCODConfirmView,
    AdminPaymentListView,
    PaymentInitializeView,
    PaymentVerifyView,
    PaystackWebhookView,
    StripeWebhookView,
)

urlpatterns = [
    # Customer / Storefront Endpoints
    path("initialize/", PaymentInitializeView.as_view(), name="payment-initialize"),
    path("verify/", PaymentVerifyView.as_view(), name="payment-verify"),

    # Provider Webhooks
    path("webhooks/paystack/", PaystackWebhookView.as_view(), name="webhook-paystack"),
    path("webhooks/stripe/", StripeWebhookView.as_view(), name="webhook-stripe"),

    # Admin Endpoints
    path("admin/", AdminPaymentListView.as_view(), name="admin-payment-list"),
    path("admin/cod/confirm/", AdminCODConfirmView.as_view(), name="admin-cod-confirm"),
]
