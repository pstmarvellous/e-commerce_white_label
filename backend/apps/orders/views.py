from rest_framework import permissions, status
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.authorization.permissions import CanManageOrders
from apps.cart.selectors import get_active_cart
from apps.common.pagination import StandardResultsSetPagination

from .exceptions import CheckoutValidationError, OrderNotFoundError
from .selectors import (
    get_order_by_id,
    get_order_by_number,
    list_admin_orders,
    list_customer_orders,
)
from .serializers import (
    CheckoutInputSerializer,
    OrderCancelSerializer,
    OrderDetailSerializer,
    OrderListSerializer,
    OrderStatusTransitionSerializer,
)
from .services import (
    cancel_order,
    create_checkout_order,
    transition_order_status,
)


class CheckoutView(APIView):
    """Initiate checkout and convert active cart into an immutable order with reserved inventory."""

    permission_classes = (permissions.AllowAny,)

    def post(self, request: Request) -> Response:
        serializer = CheckoutInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        # Resolve cart from request payload, headers, or authenticated user
        cart = None
        if data.get("cart_id"):
            cart = get_active_cart(cart_id=str(data["cart_id"]))
        elif data.get("guest_token"):
            cart = get_active_cart(guest_token=str(data["guest_token"]))
        elif request.headers.get("X-Guest-Cart-Token"):
            cart = get_active_cart(guest_token=request.headers.get("X-Guest-Cart-Token"))
        elif request.user and request.user.is_authenticated:
            cart = get_active_cart(user=request.user)

        if not cart:
            raise CheckoutValidationError("Active shopping cart could not be resolved.")

        order = create_checkout_order(
            cart=cart,
            customer_email=data["customer_email"],
            customer_phone=data.get("customer_phone", ""),
            shipping_address=data["shipping_address"],
            billing_address=data.get("billing_address"),
            delivery_option=data.get("delivery_option"),
            payment_method=data.get("payment_method"),
            notes=data.get("notes", ""),
            user=request.user if (request.user and request.user.is_authenticated) else None,
        )

        full_order = get_order_by_id(order_id=str(order.id))
        return Response(
            {
                "success": True,
                "message": "Order created successfully.",
                "data": OrderDetailSerializer(full_order).data,
            },
            status=status.HTTP_201_CREATED,
        )


class CustomerOrderListView(APIView):
    """List orders belonging to the authenticated customer."""

    permission_classes = (permissions.IsAuthenticated,)
    pagination_class = StandardResultsSetPagination

    def get(self, request: Request) -> Response:
        orders = list_customer_orders(user=request.user)
        paginator = self.pagination_class()
        page = paginator.paginate_queryset(orders, request)
        serializer = OrderListSerializer(page, many=True)
        return paginator.get_paginated_response(serializer.data)


class CustomerOrderDetailView(APIView):
    """Retrieve customer's order by UUID or order number."""

    permission_classes = (permissions.IsAuthenticated,)

    def get(self, request: Request, identifier: str) -> Response:
        try:
            order = get_order_by_id(order_id=str(identifier), user=request.user)
        except OrderNotFoundError:
            order = get_order_by_number(order_number=str(identifier), user=request.user)

        serializer = OrderDetailSerializer(order)
        return Response({"success": True, "data": serializer.data})


class CustomerOrderCancelView(APIView):
    """Customer-initiated order cancellation for pending/unfulfilled orders."""

    permission_classes = (permissions.IsAuthenticated,)

    def post(self, request: Request, identifier: str) -> Response:
        serializer = OrderCancelSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            order = get_order_by_id(order_id=str(identifier), user=request.user)
        except OrderNotFoundError:
            order = get_order_by_number(order_number=str(identifier), user=request.user)

        cancelled = cancel_order(
            order_or_id=order,
            reason=serializer.validated_data["reason"],
            user=request.user,
        )
        full_order = get_order_by_id(order_id=str(cancelled.id))
        return Response(
            {
                "success": True,
                "message": "Order has been cancelled successfully.",
                "data": OrderDetailSerializer(full_order).data,
            },
            status=status.HTTP_200_OK,
        )


class AdminOrderListView(APIView):
    """Admin endpoint to list all orders across the store with filtering and search."""

    permission_classes = (CanManageOrders,)
    pagination_class = StandardResultsSetPagination

    def get(self, request: Request) -> Response:
        status_param = request.query_params.get("status")
        search_param = request.query_params.get("search")

        orders = list_admin_orders(status=status_param, search=search_param)
        paginator = self.pagination_class()
        page = paginator.paginate_queryset(orders, request)
        serializer = OrderListSerializer(page, many=True)
        return paginator.get_paginated_response(serializer.data)


class AdminOrderDetailView(APIView):
    """Admin endpoint to retrieve full details, items, and status history for an order."""

    permission_classes = (CanManageOrders,)

    def get(self, request: Request, order_id: str) -> Response:
        order = get_order_by_id(order_id=str(order_id))
        serializer = OrderDetailSerializer(order)
        return Response({"success": True, "data": serializer.data})


class AdminOrderStatusTransitionView(APIView):
    """Admin endpoint to execute valid state machine status transitions."""

    permission_classes = (CanManageOrders,)

    def post(self, request: Request, order_id: str) -> Response:
        serializer = OrderStatusTransitionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        order = transition_order_status(
            order_or_id=str(order_id),
            to_status=data["to_status"],
            reason=data.get("reason", "Admin status change"),
            user=request.user,
        )
        full_order = get_order_by_id(order_id=str(order.id))
        return Response(
            {
                "success": True,
                "message": f"Order status updated to {order.status}.",
                "data": OrderDetailSerializer(full_order).data,
            },
            status=status.HTTP_200_OK,
        )


class AdminOrderCancelView(APIView):
    """Admin endpoint to cancel an order with automatic inventory restocking."""

    permission_classes = (CanManageOrders,)

    def post(self, request: Request, order_id: str) -> Response:
        serializer = OrderCancelSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        order = cancel_order(
            order_or_id=str(order_id),
            reason=serializer.validated_data["reason"],
            user=request.user,
        )
        full_order = get_order_by_id(order_id=str(order.id))
        return Response(
            {
                "success": True,
                "message": "Order cancelled by administrator.",
                "data": OrderDetailSerializer(full_order).data,
            },
            status=status.HTTP_200_OK,
        )
