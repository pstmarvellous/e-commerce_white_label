from rest_framework import permissions, status
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.authorization.permissions import CanManageOrders
from apps.common.pagination import StandardResultsSetPagination
from apps.orders.selectors import get_order_by_id

from .constants import PaymentProviderName
from .selectors import list_admin_payments
from .serializers import (
    CODCollectionConfirmSerializer,
    PaymentDetailSerializer,
    PaymentInitializationSerializer,
    PaymentListSerializer,
    PaymentVerificationSerializer,
)
from .services import (
    confirm_cod_payment_collection,
    handle_provider_webhook,
    initialize_order_payment,
    verify_and_confirm_payment,
)


class PaymentInitializeView(APIView):
    """Initialize payment gateway checkout session for an order."""

    permission_classes = (permissions.AllowAny,)

    def post(self, request: Request) -> Response:
        serializer = PaymentInitializationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        order = get_order_by_id(order_id=str(data["order_id"]))

        payment, init_data = initialize_order_payment(
            order=order,
            provider_name=data["provider"],
            return_url=data.get("return_url", ""),
            idempotency_key=data.get("idempotency_key"),
        )

        return Response(
            {
                "success": True,
                "message": "Payment initialized successfully.",
                "data": {
                    "payment": PaymentDetailSerializer(payment).data,
                    "checkout_url": init_data.get("checkout_url"),
                    "client_secret": init_data.get("client_secret"),
                    "reference": init_data.get("reference"),
                },
            },
            status=status.HTTP_200_OK,
        )


class PaymentVerifyView(APIView):
    """Trigger authoritative server-to-server payment verification."""

    permission_classes = (permissions.AllowAny,)

    def post(self, request: Request) -> Response:
        serializer = PaymentVerificationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        payment = verify_and_confirm_payment(
            reference=data["reference"],
            provider_name=data.get("provider"),
        )

        return Response(
            {
                "success": True,
                "message": "Payment verified and order confirmed.",
                "data": PaymentDetailSerializer(payment).data,
            },
            status=status.HTTP_200_OK,
        )


class PaystackWebhookView(APIView):
    """Receive and process incoming Paystack webhook events with signature validation."""

    permission_classes = (permissions.AllowAny,)
    authentication_classes = ()

    def post(self, request: Request) -> Response:
        raw_body = request.body
        headers = request.META

        handle_provider_webhook(
            provider_name=PaymentProviderName.PAYSTACK,
            raw_body=raw_body,
            headers=headers,
        )
        return Response({"status": "ok"}, status=status.HTTP_200_OK)


class StripeWebhookView(APIView):
    """Receive and process incoming Stripe webhook events with signature validation."""

    permission_classes = (permissions.AllowAny,)
    authentication_classes = ()

    def post(self, request: Request) -> Response:
        raw_body = request.body
        headers = request.META

        handle_provider_webhook(
            provider_name=PaymentProviderName.STRIPE,
            raw_body=raw_body,
            headers=headers,
        )
        return Response({"received": True}, status=status.HTTP_200_OK)


class AdminCODConfirmView(APIView):
    """Admin endpoint to confirm cash collection for Cash on Delivery orders."""

    permission_classes = (CanManageOrders,)

    def post(self, request: Request) -> Response:
        serializer = CODCollectionConfirmSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        reference = serializer.validated_data["reference"]

        payment = confirm_cod_payment_collection(
            payment_or_reference=reference,
            user=request.user,
        )
        return Response(
            {
                "success": True,
                "message": "Cash collection confirmed successfully.",
                "data": PaymentDetailSerializer(payment).data,
            },
            status=status.HTTP_200_OK,
        )


class AdminPaymentListView(APIView):
    """Admin endpoint to list all payment transactions."""

    permission_classes = (CanManageOrders,)
    pagination_class = StandardResultsSetPagination

    def get(self, request: Request) -> Response:
        status_param = request.query_params.get("status")
        provider_param = request.query_params.get("provider")
        search_param = request.query_params.get("search")

        payments = list_admin_payments(
            status=status_param,
            provider=provider_param,
            search=search_param,
        )
        paginator = self.pagination_class()
        page = paginator.paginate_queryset(payments, request)
        serializer = PaymentListSerializer(page, many=True)
        return paginator.get_paginated_response(serializer.data)
