from typing import Any

from django.db.models import Prefetch, Q, QuerySet

from .exceptions import OrderNotFoundError
from .models import Order, OrderItem, OrderStatusHistory


def _orders_base_queryset() -> QuerySet[Order]:
    """Base queryset with eager prefetching of line items, products, variants, and history."""
    items_prefetch = Prefetch(
        "items",
        queryset=OrderItem.objects.select_related(
            "product",
            "variant",
            "inventory_reservation",
        ).order_by("created_at"),
    )
    history_prefetch = Prefetch(
        "status_history",
        queryset=OrderStatusHistory.objects.select_related("changed_by").order_by("-created_at"),
    )
    return Order.objects.select_related("user").prefetch_related(items_prefetch, history_prefetch)


def get_order_by_id(order_id: str, user: Any | None = None) -> Order:
    """Retrieve order by UUID with optional customer ownership validation."""
    qs = _orders_base_queryset()
    if user and not (user.is_staff or user.is_superuser):
        qs = qs.filter(user=user)

    try:
        return qs.get(id=order_id)
    except Order.DoesNotExist as err:
        raise OrderNotFoundError(f"Order '{order_id}' not found.") from err


def get_order_by_number(order_number: str, user: Any | None = None) -> Order:
    """Retrieve order by human-readable order number."""
    qs = _orders_base_queryset()
    if user and not (user.is_staff or user.is_superuser):
        qs = qs.filter(user=user)

    try:
        return qs.get(order_number=order_number)
    except Order.DoesNotExist as err:
        raise OrderNotFoundError(f"Order '{order_number}' not found.") from err


def list_customer_orders(user: Any) -> QuerySet[Order]:
    """List orders placed by a specific authenticated customer."""
    return _orders_base_queryset().filter(user=user).order_by("-created_at")


def list_admin_orders(
    status: str | None = None,
    search: str | None = None,
) -> QuerySet[Order]:
    """List all orders for store admins and managers with status & keyword filtering."""
    qs = _orders_base_queryset().order_by("-created_at")

    if status:
        qs = qs.filter(status=status)

    if search:
        query = search.strip()
        qs = qs.filter(
            Q(order_number__icontains=query)
            | Q(customer_email__icontains=query)
            | Q(customer_phone__icontains=query)
            | Q(items__product_name__icontains=query)
            | Q(items__product_sku__icontains=query)
        ).distinct()

    return qs


def get_order_status_history(order_id: str) -> QuerySet[OrderStatusHistory]:
    """Retrieve status change logs for an order."""
    return (
        OrderStatusHistory.objects.filter(order_id=order_id)
        .select_related("changed_by")
        .order_by("-created_at")
    )
