from decimal import Decimal
from typing import Any

from django.db.models import Prefetch

from apps.catalog.constants import ProductStatus
from apps.catalog.models import ProductImage, VariantAttributeValue

from .exceptions import CartItemNotFoundError
from .models import Cart, CartItem


def get_active_cart(
    *,
    user: Any | None = None,
    guest_token: str | None = None,
    cart_id: str | None = None,
) -> Cart | None:
    """
    Retrieve an active cart for an authenticated user, a guest token, or explicit cart UUID.
    Eagerly loads all items, variants, attributes, images, and inventory to prevent N+1 queries.
    """
    items_prefetch = Prefetch(
        "items",
        queryset=CartItem.objects.select_related(
            "product",
            "variant",
            "variant__inventory",
        )
        .prefetch_related(
            Prefetch(
                "product__images",
                queryset=ProductImage.objects.order_by("position"),
            ),
            Prefetch(
                "variant__attribute_values",
                queryset=VariantAttributeValue.objects.select_related(
                    "attribute_value", "attribute_value__attribute"
                ),
            ),
        )
        .order_by("created_at"),
    )

    qs = Cart.objects.filter(is_active=True).prefetch_related(items_prefetch)

    if cart_id:
        return qs.filter(id=cart_id).first()

    if user and user.is_authenticated:
        return qs.filter(user=user).first()

    if guest_token:
        try:
            return qs.filter(guest_token=guest_token).first()
        except ValueError:
            return None

    return None


def get_cart_item_by_id(*, cart: Cart, item_id: str) -> CartItem:
    """Retrieve a single item from a specific cart."""
    try:
        return cart.items.select_related("product", "variant", "variant__inventory").get(id=item_id)
    except CartItem.DoesNotExist as err:
        raise CartItemNotFoundError(f"Cart item '{item_id}' not found in this cart.") from err


def get_cart_summary(cart: Cart) -> dict:
    """
    Computes live totals, non-authoritative price comparisons,
    and stock availability for the given cart.
    """
    items_data = []
    subtotal = Decimal("0.00")
    total_quantity = 0
    has_unavailable_items = False
    has_price_changes = False

    for item in cart.items.all():
        product = item.product
        variant = item.variant

        # 1. Active status validation
        is_product_active = product.status == ProductStatus.ACTIVE
        is_variant_active = variant.is_active if variant else True
        is_item_active = is_product_active and is_variant_active

        # 2. Live Price
        live_unit_price = item.live_unit_price
        line_total = live_unit_price * item.quantity
        subtotal += line_total
        total_quantity += item.quantity

        # Check for price changes since snapshot was captured
        price_changed = False
        if item.unit_price_snapshot is not None and item.unit_price_snapshot != live_unit_price:
            price_changed = True
            has_price_changes = True

        # 3. Live Inventory Check
        available_stock = None
        is_in_stock = True
        if variant and hasattr(variant, "inventory") and variant.inventory:
            inv = variant.inventory
            if inv.is_trackable:
                available_stock = inv.available_quantity
                if available_stock < item.quantity:
                    is_in_stock = False
                    has_unavailable_items = True

        if not is_item_active:
            is_in_stock = False
            has_unavailable_items = True

        # 4. Primary Image URL
        primary_img = product.images.filter(is_primary=True).first() or product.images.first()
        image_url = primary_img.image.url if (primary_img and primary_img.image) else None

        # 5. Variant Attributes Display
        variant_attributes = []
        if variant:
            for vav in variant.attribute_values.all():
                val = vav.attribute_value
                variant_attributes.append(
                    {
                        "attribute_name": val.attribute.name,
                        "attribute_code": val.attribute.code,
                        "value": val.value,
                        "display_value": val.display_value or val.value,
                    }
                )

        items_data.append(
            {
                "id": item.id,
                "product_id": product.id,
                "product_name": product.name,
                "product_slug": product.slug,
                "product_sku": product.sku,
                "variant_id": variant.id if variant else None,
                "variant_sku": variant.sku if variant else None,
                "variant_name": variant.name if variant else None,
                "variant_attributes": variant_attributes,
                "quantity": item.quantity,
                "unit_price_snapshot": item.unit_price_snapshot,
                "live_unit_price": live_unit_price,
                "live_line_total": line_total,
                "price_changed": price_changed,
                "is_in_stock": is_in_stock,
                "available_stock": available_stock,
                "is_active": is_item_active,
                "image_url": image_url,
                "created_at": item.created_at,
                "updated_at": item.updated_at,
            }
        )

    return {
        "cart_id": cart.id,
        "guest_token": cart.guest_token,
        "is_guest": cart.is_guest,
        "is_active": cart.is_active,
        "total_items_count": len(items_data),
        "total_quantity": total_quantity,
        "subtotal": subtotal,
        "currency": "USD",
        "has_unavailable_items": has_unavailable_items,
        "has_price_changes": has_price_changes,
        "items": items_data,
    }
