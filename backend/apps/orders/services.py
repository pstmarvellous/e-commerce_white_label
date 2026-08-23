import secrets
from collections.abc import Callable
from decimal import Decimal
from typing import Any

from django.db import transaction
from django.utils import timezone

from apps.cart.models import Cart
from apps.cart.selectors import get_active_cart
from apps.catalog.constants import ProductStatus
from apps.inventory.constants import ReservationStatus
from apps.inventory.services import (
    bulk_reserve_stock,
    confirm_reservation,
    increase_stock,
    release_reservation,
)

from .constants import (
    ALLOWED_STATUS_TRANSITIONS,
    CUSTOMER_CANCELLABLE_STATUSES,
    DeliveryOption,
    OrderStatus,
    PaymentMethod,
)
from .exceptions import (
    CheckoutValidationError,
    InvalidOrderStateTransitionError,
    OrderCancellationError,
    OrderNotFoundError,
)
from .models import Order, OrderItem, OrderStatusHistory


def _generate_order_number() -> str:
    """Generate a collision-resistant human-readable order number (e.g. ORD-20260820-A1B2C3)."""
    date_str = timezone.now().strftime("%Y%m%d")
    random_suffix = secrets.token_hex(3).upper()
    return f"ORD-{date_str}-{random_suffix}"


def _get_order_instance_locked(order_or_id: Any) -> Order:
    """Helper to fetch and lock an Order row inside an active atomic transaction."""
    if isinstance(order_or_id, Order):
        return Order.objects.select_for_update().get(id=order_or_id.id)
    order_id = str(order_or_id)
    try:
        return Order.objects.select_for_update().get(id=order_id)
    except (Order.DoesNotExist, ValueError):
        try:
            return Order.objects.select_for_update().get(order_number=order_id)
        except Order.DoesNotExist as err:
            raise OrderNotFoundError(f"Order '{order_id}' not found.") from err


@transaction.atomic
def create_checkout_order(
    *,
    cart: Cart,
    customer_email: str,
    shipping_address: dict,
    customer_phone: str = "",
    billing_address: dict | None = None,
    delivery_option: str = DeliveryOption.STANDARD,
    payment_method: str = PaymentMethod.CARD,
    notes: str = "",
    user: Any | None = None,
    post_commit_callback: Callable[[Order], None] | None = None,
) -> Order:
    """
    Transactional checkout workflow:
    1. Validates cart and line items.
    2. Recalculates live prices & validates active status.
    3. Reserves stock atomically across all line items (deadlock-free).
    4. Creates immutable Order and OrderItem historical snapshots.
    5. Dispatches post-commit events.
    6. Deactivates cart.
    """
    # 1. Validate Cart
    cart = get_active_cart(cart_id=str(cart.id)) or cart
    items = list(cart.items.all())
    if not items:
        raise CheckoutValidationError("Cannot checkout with an empty cart.")

    # 2. Recalculate Live Prices and Build Reservation List
    subtotal = Decimal("0.00")
    items_to_reserve = []
    validated_items_payload = []

    for item in items:
        product = item.product
        variant = item.variant

        if product.status != ProductStatus.ACTIVE:
            raise CheckoutValidationError(
                f"Product '{product.name}' is no longer available for purchase."
            )
        if variant and not variant.is_active:
            raise CheckoutValidationError(
                f"Variant '{variant.sku}' is no longer available for purchase."
            )

        live_price = item.live_unit_price
        line_total = live_price * item.quantity
        subtotal += line_total

        # Build attribute snapshot
        attributes_snapshot = []
        if variant:
            for vav in variant.attribute_values.all():
                val = vav.attribute_value
                attributes_snapshot.append(
                    {
                        "attribute_name": val.attribute.name,
                        "attribute_code": val.attribute.code,
                        "value": val.value,
                        "display_value": val.display_value or val.value,
                    }
                )

        validated_items_payload.append(
            {
                "cart_item": item,
                "product": product,
                "variant": variant,
                "product_name": product.name,
                "product_sku": product.sku,
                "variant_name": variant.name if variant else "",
                "variant_sku": variant.sku if variant else "",
                "attributes_snapshot": attributes_snapshot,
                "unit_price": live_price,
                "quantity": item.quantity,
                "line_total": line_total,
            }
        )

        if (
            variant
            and hasattr(variant, "inventory")
            and variant.inventory
            and variant.inventory.is_trackable
        ):
            items_to_reserve.append((variant.inventory, item.quantity))

    # 3. Calculate Delivery & Taxes
    shipping_rate_str = DeliveryOption.DELIVERY_RATES.get(delivery_option, "5.00")
    shipping_cost = Decimal(shipping_rate_str)
    tax_amount = Decimal("0.00")
    discount_amount = Decimal("0.00")
    total_amount = subtotal + shipping_cost + tax_amount - discount_amount

    order_number = _generate_order_number()

    # 4. Reserve Inventory (Atomic & Pessimistic Lock)
    reservations = []
    if items_to_reserve:
        reservations = bulk_reserve_stock(
            items=items_to_reserve,
            reference_id=order_number,
            user=user,
        )

    # Map reservations back to variants
    reservation_by_variant_id = {res.inventory.variant_id: res for res in reservations}

    # 5. Create Order
    order = Order.objects.create(
        order_number=order_number,
        user=user if (user and user.is_authenticated) else None,
        customer_email=customer_email.strip().lower(),
        customer_phone=customer_phone.strip(),
        status=OrderStatus.PAYMENT_PENDING
        if payment_method == PaymentMethod.CARD
        else OrderStatus.PENDING,
        currency="USD",
        subtotal=subtotal,
        shipping_cost=shipping_cost,
        tax_amount=tax_amount,
        discount_amount=discount_amount,
        total_amount=total_amount,
        payment_method=payment_method,
        delivery_option=delivery_option,
        shipping_address_snapshot=shipping_address,
        billing_address_snapshot=billing_address or shipping_address,
        notes=notes,
    )

    # 6. Create Immutable Order Items
    for line in validated_items_payload:
        variant = line["variant"]
        res = reservation_by_variant_id.get(variant.id) if variant else None
        OrderItem.objects.create(
            order=order,
            product=line["product"],
            variant=variant,
            product_name=line["product_name"],
            product_sku=line["product_sku"],
            variant_name=line["variant_name"],
            variant_sku=line["variant_sku"],
            variant_attributes_snapshot=line["attributes_snapshot"],
            unit_price=line["unit_price"],
            quantity=line["quantity"],
            line_total=line["line_total"],
            inventory_reservation=res,
        )

    # 7. Initial Status Log
    OrderStatusHistory.objects.create(
        order=order,
        from_status="",
        to_status=order.status,
        reason="Order created via checkout",
        changed_by=user if (user and user.is_authenticated) else None,
    )

    # 8. Deactivate Cart
    cart.is_active = False
    cart.save(update_fields=["is_active", "updated_at"])

    # 9. Post-Commit Hook Pattern
    def on_commit_handler():
        if post_commit_callback:
            post_commit_callback(order)

    transaction.on_commit(on_commit_handler)

    return order


@transaction.atomic
def transition_order_status(
    *,
    order_or_id: Any,
    to_status: str,
    reason: str = "",
    user: Any | None = None,
    post_commit_callback: Callable[[Order], None] | None = None,
) -> Order:
    """
    Validate and execute state machine status transition for an order.
    """
    order = _get_order_instance_locked(order_or_id)
    from_status = order.status

    if to_status not in ALLOWED_STATUS_TRANSITIONS.get(from_status, set()):
        raise InvalidOrderStateTransitionError(from_status=from_status, to_status=to_status)

    # If transitioning to PAYMENT_CONFIRMED, consume stock for all reserved order items
    if to_status == OrderStatus.PAYMENT_CONFIRMED:
        for item in order.items.select_related("inventory_reservation").all():
            if (
                item.inventory_reservation
                and item.inventory_reservation.status == ReservationStatus.RESERVED
            ):
                confirm_reservation(
                    reservation_or_id=item.inventory_reservation,
                    reason=f"Payment confirmed for order {order.order_number}",
                    user=user,
                )

    order.status = to_status
    order.save(update_fields=["status", "updated_at"])

    OrderStatusHistory.objects.create(
        order=order,
        from_status=from_status,
        to_status=to_status,
        reason=reason,
        changed_by=user if (user and user.is_authenticated) else None,
    )

    def on_commit_handler():
        if post_commit_callback:
            post_commit_callback(order)

    transaction.on_commit(on_commit_handler)
    return order


@transaction.atomic
def cancel_order(
    *,
    order_or_id: Any,
    reason: str,
    user: Any | None = None,
    post_commit_callback: Callable[[Order], None] | None = None,
) -> Order:
    """
    Cancel an order and handle inventory reservation release or restocking.
    """
    order = _get_order_instance_locked(order_or_id)
    from_status = order.status

    # Customer authorization check
    if user and not (user.is_staff or user.is_superuser):
        if str(order.user_id) != str(user.id):
            raise OrderNotFoundError("Order not found.")
        if from_status not in CUSTOMER_CANCELLABLE_STATUSES:
            raise OrderCancellationError(
                f"Orders in '{from_status}' status can no longer be cancelled by the customer. "
                "Please contact support for returns."
            )

    if from_status in {OrderStatus.CANCELLED, OrderStatus.DELIVERED, OrderStatus.FAILED}:
        raise OrderCancellationError(f"Order is in '{from_status}' state and cannot be cancelled.")

    # 1. Release or Restock Inventory
    if from_status in {OrderStatus.PENDING, OrderStatus.PAYMENT_PENDING}:
        # Stock was only reserved, release holds
        for item in order.items.select_related("inventory_reservation").all():
            if (
                item.inventory_reservation
                and item.inventory_reservation.status == ReservationStatus.RESERVED
            ):
                release_reservation(
                    reservation_or_id=item.inventory_reservation,
                    reason=f"Order {order.order_number} cancelled: {reason}",
                    user=user,
                )
    else:
        # Stock was consumed upon payment confirmation -> Restock physical inventory
        for item in order.items.select_related("variant", "variant__inventory").all():
            if item.variant and hasattr(item.variant, "inventory") and item.variant.inventory:
                increase_stock(
                    variant_or_inventory=item.variant.inventory,
                    quantity=item.quantity,
                    reason=f"Restock from cancelled order {order.order_number}: {reason}",
                    reference_id=order.order_number,
                    user=user,
                )

    order.status = OrderStatus.CANCELLED
    order.cancellation_reason = reason
    order.save(update_fields=["status", "cancellation_reason", "updated_at"])

    OrderStatusHistory.objects.create(
        order=order,
        from_status=from_status,
        to_status=OrderStatus.CANCELLED,
        reason=f"Order cancelled: {reason}",
        changed_by=user if (user and user.is_authenticated) else None,
    )

    def on_commit_handler():
        if post_commit_callback:
            post_commit_callback(order)

    transaction.on_commit(on_commit_handler)
    return order
