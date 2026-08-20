from rest_framework import permissions, status
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from .constants import GUEST_CART_PARAM
from .models import Cart
from .selectors import get_active_cart, get_cart_summary
from .serializers import (
    AddToCartSerializer,
    CartSummarySerializer,
    CartValidationResponseSerializer,
    MergeCartSerializer,
    UpdateCartItemSerializer,
)
from .services import (
    add_to_cart,
    clear_cart,
    get_or_create_cart,
    merge_guest_cart_into_user_cart,
    remove_from_cart,
    update_cart_item_quantity,
    validate_cart,
)


def _resolve_cart(request: Request) -> Cart:
    """Helper to resolve or create the active cart from the request context."""
    if request.user and request.user.is_authenticated:
        cart, _ = get_or_create_cart(user=request.user)
        return cart

    guest_token = (
        request.headers.get("X-Guest-Cart-Token")
        or request.query_params.get(GUEST_CART_PARAM)
        or (request.data.get("guest_token") if isinstance(request.data, dict) else None)
    )
    cart, _ = get_or_create_cart(guest_token=guest_token)
    return cart


class CartDetailView(APIView):
    """Retrieve or clear current shopping cart."""

    permission_classes = (permissions.AllowAny,)

    def get(self, request: Request) -> Response:
        cart = _resolve_cart(request)
        cart = get_active_cart(cart_id=str(cart.id)) or cart
        summary = get_cart_summary(cart)
        return Response(
            {
                "success": True,
                "data": CartSummarySerializer(summary).data,
            },
            status=status.HTTP_200_OK,
        )

    def delete(self, request: Request) -> Response:
        cart = _resolve_cart(request)
        clear_cart(cart=cart)
        cart = get_active_cart(cart_id=str(cart.id)) or cart
        summary = get_cart_summary(cart)
        return Response(
            {
                "success": True,
                "message": "Cart cleared successfully.",
                "data": CartSummarySerializer(summary).data,
            },
            status=status.HTTP_200_OK,
        )


class CartItemsView(APIView):
    """Add product/variant item to the cart."""

    permission_classes = (permissions.AllowAny,)

    def post(self, request: Request) -> Response:
        serializer = AddToCartSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        cart = _resolve_cart(request)
        add_to_cart(
            cart=cart,
            product_id=str(data["product_id"]),
            variant_id=str(data["variant_id"]) if data.get("variant_id") else None,
            quantity=data.get("quantity", 1),
        )

        cart = get_active_cart(cart_id=str(cart.id)) or cart
        summary = get_cart_summary(cart)
        return Response(
            {
                "success": True,
                "message": "Item added to cart.",
                "data": CartSummarySerializer(summary).data,
            },
            status=status.HTTP_200_OK,
        )


class CartItemDetailView(APIView):
    """Update item quantity or remove single item from cart."""

    permission_classes = (permissions.AllowAny,)

    def patch(self, request: Request, item_id: str) -> Response:
        serializer = UpdateCartItemSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        quantity = serializer.validated_data["quantity"]

        cart = _resolve_cart(request)
        update_cart_item_quantity(cart=cart, item_id=str(item_id), quantity=quantity)

        cart = get_active_cart(cart_id=str(cart.id)) or cart
        summary = get_cart_summary(cart)
        return Response(
            {
                "success": True,
                "message": "Cart item updated.",
                "data": CartSummarySerializer(summary).data,
            },
            status=status.HTTP_200_OK,
        )

    def delete(self, request: Request, item_id: str) -> Response:
        cart = _resolve_cart(request)
        remove_from_cart(cart=cart, item_id=str(item_id))

        cart = get_active_cart(cart_id=str(cart.id)) or cart
        summary = get_cart_summary(cart)
        return Response(
            {
                "success": True,
                "message": "Cart item removed.",
                "data": CartSummarySerializer(summary).data,
            },
            status=status.HTTP_200_OK,
        )


class CartMergeView(APIView):
    """Merge a guest cart into the logged-in customer's cart."""

    permission_classes = (permissions.IsAuthenticated,)

    def post(self, request: Request) -> Response:
        serializer = MergeCartSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        guest_token = serializer.validated_data["guest_token"]

        merged_cart = merge_guest_cart_into_user_cart(
            guest_token=str(guest_token),
            user=request.user,
        )

        cart = get_active_cart(cart_id=str(merged_cart.id)) or merged_cart
        summary = get_cart_summary(cart)
        return Response(
            {
                "success": True,
                "message": "Guest cart successfully merged into user cart.",
                "data": CartSummarySerializer(summary).data,
            },
            status=status.HTTP_200_OK,
        )


class CartValidateView(APIView):
    """Perform live validation of items, prices, and stock availability."""

    permission_classes = (permissions.AllowAny,)

    def get(self, request: Request) -> Response:
        cart = _resolve_cart(request)
        cart = get_active_cart(cart_id=str(cart.id)) or cart
        validation_result = validate_cart(cart=cart)
        return Response(
            {
                "success": True,
                "data": CartValidationResponseSerializer(validation_result).data,
            },
            status=status.HTTP_200_OK,
        )
