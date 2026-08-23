import uuid
from typing import Any

from django.db import transaction

from apps.catalog.constants import ProductStatus
from apps.catalog.selectors import get_product_by_id, get_variant_by_id

from .exceptions import (
    InvalidCartOperationError,
    InvalidVariantForProductError,
    ItemUnavailableError,
)
from .models import Cart, CartItem
from .selectors import get_cart_item_by_id, get_cart_summary


@transaction.atomic
def get_or_create_cart(
    *,
    user: Any | None = None,
    guest_token: str | None = None,
) -> tuple[Cart, bool]:
    """
    Retrieve or create an active cart for an authenticated user or guest session.
    """
    if user and user.is_authenticated:
        cart = Cart.objects.filter(user=user, is_active=True).first()
        if cart:
            return cart, False
        cart = Cart.objects.create(user=user, guest_token=None, is_active=True)
        return cart, True

    if guest_token:
        try:
            token_uuid = uuid.UUID(str(guest_token))
            cart = Cart.objects.filter(guest_token=token_uuid, is_active=True).first()
            if cart:
                return cart, False
            cart = Cart.objects.create(user=None, guest_token=token_uuid, is_active=True)
            return cart, True
        except (ValueError, TypeError):
            pass

    new_token = uuid.uuid4()
    cart = Cart.objects.create(user=None, guest_token=new_token, is_active=True)
    return cart, True


@transaction.atomic
def add_to_cart(
    *,
    cart: Cart,
    product_id: str,
    variant_id: str | None = None,
    quantity: int = 1,
    auto_check_inventory: bool = True,
) -> CartItem:
    """
    Add a product or variant item to the cart, or increment quantity if already present.
    """
    if quantity <= 0:
        raise InvalidCartOperationError("Quantity to add must be greater than zero.")

    if not cart.is_active:
        raise InvalidCartOperationError("Cannot add items to an inactive cart.")

    product = get_product_by_id(product_id=product_id)
    if product.status != ProductStatus.ACTIVE:
        raise ItemUnavailableError(
            f"Product '{product.name}' is currently unavailable for purchase."
        )

    variant = None
    if variant_id:
        variant = get_variant_by_id(variant_id=variant_id)
        if str(variant.product_id) != str(product.id):
            raise InvalidVariantForProductError(
                f"Variant '{variant.sku}' does not belong to product '{product.name}'."
            )
        if not variant.is_active:
            raise ItemUnavailableError(
                f"Variant '{variant.sku}' is inactive and cannot be purchased."
            )
    else:
        if product.variants.filter(is_active=True).exists():
            raise InvalidCartOperationError(
                f"Product '{product.name}' has selectable variants. Please specify a variant_id."
            )

    item, created = CartItem.objects.get_or_create(
        cart=cart,
        product=product,
        variant=variant,
        defaults={
            "quantity": quantity,
            "unit_price_snapshot": variant.effective_price if variant else product.effective_price,
        },
    )

    new_quantity = quantity if created else item.quantity + quantity

    if auto_check_inventory and variant and hasattr(variant, "inventory") and variant.inventory:
        inv = variant.inventory
        if inv.is_trackable and inv.available_quantity < new_quantity:
            raise ItemUnavailableError(
                f"Insufficient stock for {variant.sku}. Requested: {new_quantity}, Available: {inv.available_quantity}"
            )

    if not created:
        item.quantity = new_quantity
        item.unit_price_snapshot = variant.effective_price if variant else product.effective_price
        item.save(update_fields=["quantity", "unit_price_snapshot", "updated_at"])

    return item


@transaction.atomic
def update_cart_item_quantity(
    *,
    cart: Cart,
    item_id: str,
    quantity: int,
    auto_check_inventory: bool = True,
) -> CartItem | None:
    """
    Update item quantity in cart. If quantity <= 0, the item is removed.
    """
    item = get_cart_item_by_id(cart=cart, item_id=item_id)

    if quantity <= 0:
        item.delete()
        return None

    variant = item.variant
    if auto_check_inventory and variant and hasattr(variant, "inventory") and variant.inventory:
        inv = variant.inventory
        if inv.is_trackable and inv.available_quantity < quantity:
            raise ItemUnavailableError(
                f"Insufficient stock for {variant.sku}. Requested: {quantity}, Available: {inv.available_quantity}"
            )

    item.quantity = quantity
    item.unit_price_snapshot = item.live_unit_price
    item.save(update_fields=["quantity", "unit_price_snapshot", "updated_at"])
    return item


@transaction.atomic
def remove_from_cart(*, cart: Cart, item_id: str) -> None:
    """Remove a specific item from the cart."""
    item = get_cart_item_by_id(cart=cart, item_id=item_id)
    item.delete()


@transaction.atomic
def clear_cart(*, cart: Cart) -> None:
    """Remove all items from the cart."""
    cart.items.all().delete()


@transaction.atomic
def merge_guest_cart_into_user_cart(
    *,
    guest_token: str,
    user: Any,
) -> Cart:
    """
    Merge guest cart items into authenticated customer cart upon login.
    Duplicate items sum quantities together.
    """
    user_cart, _ = get_or_create_cart(user=user)

    try:
        token_uuid = uuid.UUID(str(guest_token))
    except (ValueError, TypeError):
        return user_cart

    guest_cart = Cart.objects.filter(guest_token=token_uuid, is_active=True).first()
    if not guest_cart or guest_cart.id == user_cart.id:
        return user_cart

    for guest_item in guest_cart.items.all():
        existing_user_item = user_cart.items.filter(
            product_id=guest_item.product_id,
            variant_id=guest_item.variant_id,
        ).first()

        if existing_user_item:
            existing_user_item.quantity += guest_item.quantity
            existing_user_item.unit_price_snapshot = existing_user_item.live_unit_price
            existing_user_item.save(update_fields=["quantity", "unit_price_snapshot", "updated_at"])
            guest_item.delete()
        else:
            guest_item.cart = user_cart
            guest_item.unit_price_snapshot = guest_item.live_unit_price
            guest_item.save(update_fields=["cart", "unit_price_snapshot", "updated_at"])

    guest_cart.is_active = False
    guest_cart.save(update_fields=["is_active", "updated_at"])

    return user_cart


def validate_cart(*, cart: Cart) -> dict:
    """
    Full live validation of cart for checkout readiness.
    Verifies availability, status, and recalculates totals with authoritative prices.
    """
    summary = get_cart_summary(cart=cart)
    errors = []

    if summary["total_items_count"] == 0:
        errors.append("Cart is empty.")

    for item in summary["items"]:
        if not item["is_active"]:
            errors.append(f"Product '{item['product_name']}' is no longer available for purchase.")
        elif not item["is_in_stock"]:
            errors.append(
                f"Insufficient stock for '{item['product_name']} ({item['variant_sku'] or 'Default'})'. "
                f"Requested: {item['quantity']}, Available: {item['available_stock'] or 0}"
            )

    return {
        "is_valid": len(errors) == 0,
        "errors": errors,
        "summary": summary,
    }
