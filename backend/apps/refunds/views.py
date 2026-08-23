from rest_framework import permissions, status
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.authorization.permissions import CanManageOrders
from apps.common.pagination import StandardResultsSetPagination
from apps.orders.selectors import get_order_by_id

from .selectors import (
    get_refund_request_by_id,
    list_admin_refund_requests,
    list_customer_refund_requests,
)
from .serializers import (
    RefundApproveSerializer,
    RefundRejectSerializer,
    RefundRequestCreateSerializer,
    RefundRequestDetailSerializer,
    RefundRequestListSerializer,
    RefundReviewSerializer,
)
from .services import (
    approve_and_process_refund,
    create_refund_request,
    move_refund_to_under_review,
    reject_refund_request,
)


class CustomerRefundRequestCreateView(APIView):
    """Customer endpoint to initiate a return / refund request for an order."""

    permission_classes = (permissions.IsAuthenticated,)

    def post(self, request: Request) -> Response:
        serializer = RefundRequestCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        order = get_order_by_id(order_id=str(data["order_id"]), user=request.user)

        refund = create_refund_request(
            order=order,
            requested_amount=data["requested_amount"],
            reason=data.get("reason"),
            description=data.get("description", ""),
            customer=request.user,
        )

        full_refund = get_refund_request_by_id(refund_id=str(refund.id), user=request.user)
        return Response(
            {
                "success": True,
                "message": "Refund request submitted successfully.",
                "data": RefundRequestDetailSerializer(full_refund).data,
            },
            status=status.HTTP_201_CREATED,
        )


class CustomerRefundRequestListView(APIView):
    """List all refund requests submitted by the authenticated customer or submit a new one."""

    permission_classes = (permissions.IsAuthenticated,)
    pagination_class = StandardResultsSetPagination

    def get(self, request: Request) -> Response:
        status_param = request.query_params.get("status")
        refunds = list_customer_refund_requests(user=request.user, status=status_param)

        paginator = self.pagination_class()
        page = paginator.paginate_queryset(refunds, request)
        serializer = RefundRequestListSerializer(page, many=True)
        return paginator.get_paginated_response(serializer.data)

    def post(self, request: Request) -> Response:
        return CustomerRefundRequestCreateView().post(request)


class CustomerRefundRequestDetailView(APIView):
    """Retrieve detailed refund status and audit timeline for customer's request."""

    permission_classes = (permissions.IsAuthenticated,)

    def get(self, request: Request, refund_id: str) -> Response:
        refund = get_refund_request_by_id(refund_id=str(refund_id), user=request.user)
        serializer = RefundRequestDetailSerializer(refund)
        return Response({"success": True, "data": serializer.data})


class AdminRefundRequestListView(APIView):
    """Admin endpoint to list and search all refund requests across the store."""

    permission_classes = (CanManageOrders,)
    pagination_class = StandardResultsSetPagination

    def get(self, request: Request) -> Response:
        status_param = request.query_params.get("status")
        order_number_param = request.query_params.get("order_number")
        search_param = request.query_params.get("search")

        refunds = list_admin_refund_requests(
            status=status_param,
            order_number=order_number_param,
            search=search_param,
        )
        paginator = self.pagination_class()
        page = paginator.paginate_queryset(refunds, request)
        serializer = RefundRequestListSerializer(page, many=True)
        return paginator.get_paginated_response(serializer.data)


class AdminRefundRequestDetailView(APIView):
    """Admin endpoint to view full refund details, payment info, and complete audit trail."""

    permission_classes = (CanManageOrders,)

    def get(self, request: Request, refund_id: str) -> Response:
        refund = get_refund_request_by_id(refund_id=str(refund_id))
        serializer = RefundRequestDetailSerializer(refund)
        return Response({"success": True, "data": serializer.data})


class AdminRefundReviewView(APIView):
    """Admin endpoint to move a requested refund into UNDER_REVIEW."""

    permission_classes = (CanManageOrders,)

    def post(self, request: Request, refund_id: str) -> Response:
        serializer = RefundReviewSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        refund = move_refund_to_under_review(
            refund_request_or_id=str(refund_id),
            admin_notes=data.get("admin_notes", ""),
            user=request.user,
        )

        full_refund = get_refund_request_by_id(refund_id=str(refund.id))
        return Response(
            {
                "success": True,
                "message": "Refund request moved under review.",
                "data": RefundRequestDetailSerializer(full_refund).data,
            },
            status=status.HTTP_200_OK,
        )


class AdminRefundApproveView(APIView):
    """Admin endpoint to approve refund and automatically disburse payment through gateway."""

    permission_classes = (CanManageOrders,)

    def post(self, request: Request, refund_id: str) -> Response:
        serializer = RefundApproveSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        refund = approve_and_process_refund(
            refund_request_or_id=str(refund_id),
            approved_amount=data.get("approved_amount"),
            admin_notes=data.get("admin_notes", ""),
            user=request.user,
        )

        full_refund = get_refund_request_by_id(refund_id=str(refund.id))
        return Response(
            {
                "success": True,
                "message": f"Refund approved and ${refund.approved_amount} disbursed.",
                "data": RefundRequestDetailSerializer(full_refund).data,
            },
            status=status.HTTP_200_OK,
        )


class AdminRefundRejectView(APIView):
    """Admin endpoint to reject a refund request with explanation."""

    permission_classes = (CanManageOrders,)

    def post(self, request: Request, refund_id: str) -> Response:
        serializer = RefundRejectSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        refund = reject_refund_request(
            refund_request_or_id=str(refund_id),
            rejection_reason=data["rejection_reason"],
            admin_notes=data.get("admin_notes", ""),
            user=request.user,
        )

        full_refund = get_refund_request_by_id(refund_id=str(refund.id))
        return Response(
            {
                "success": True,
                "message": "Refund request rejected.",
                "data": RefundRequestDetailSerializer(full_refund).data,
            },
            status=status.HTTP_200_OK,
        )
