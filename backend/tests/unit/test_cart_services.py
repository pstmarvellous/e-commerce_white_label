from decimal import Decimal

import pytest

from apps.accounts.services import register_user
from apps.cart.exceptions import (
    InvalidCartOperationError,
    InvalidVariantForProductError,
    ItemUnavailableError,
)
from apps.cart.selectors import get_cart_summary
from apps.cart.services import (
    add_to_cart,
    clear_cart,
    get_or_create_cart,
    merge_guest_cart_into_user_cart,
    remove_from_cart,
    update_cart_item_quantity,
    validate_cart,
)
from apps.catalog.constants import ProductStatus
from apps.catalog.services import (
    create_attribute,
    create_attribute_value,
    create_category,
    create_product,
    create_product_variant,
)
from apps.inventory.services import get_or_create_inventory


@pytest.fixture
def catalog_setup(db):
    cat = create_category(name="Apparel")
    simple_prod = create_product(
        name="Tote Bag",
        sku="TB-01",
        base_price=Decimal("20.00"),
        category_id=str(cat.id),
        status=ProductStatus.ACTIVE,
    )

    variant_prod = create_product(
        name="Cotton T-Shirt",
        sku="TS-01",
        base_price=Decimal("30.00"),
        category_id=str(cat.id),
        status=ProductStatus.ACTIVE,
    )
    attr = create_attribute(name="Size", code="size")
    val_m = create_attribute_value(attribute=attr, value="M")
    val_l = create_attribute_value(attribute=attr, value="L")

    var_m = create_product_variant(
        product=variant_prod,
        sku="TS-01-M",
        base_price=Decimal("30.00"),
        attribute_value_ids=[str(val_m.id)],
    )
    var_l = create_product_variant(
        product=variant_prod,
        sku="TS-01-L",
        base_price=Decimal("35.00"),
        attribute_value_ids=[str(val_l.id)],
    )

    get_or_create_inventory(variant=var_m, quantity=10)
    get_or_create_inventory(variant=var_l, quantity=2)

    return {
        "category": cat,
        "simple_prod": simple_prod,
        "variant_prod": variant_prod,
        "var_m": var_m,
        "var_l": var_l,
    }


@pytest.fixture
def user_customer(db):
    user, _, _ = register_user(
        email="cartuser@example.com",
        password="CartPassword123!",
    )
    return user


@pytest.mark.django_db
def test_guest_cart_and_authenticated_cart_creation(user_customer):
    # Guest Cart
    guest_cart, created = get_or_create_cart()
    assert created is True
    assert guest_cart.is_guest is True
    assert guest_cart.guest_token is not None

    # Retrieve existing guest cart with token
    same_guest_cart, created_again = get_or_create_cart(guest_token=str(guest_cart.guest_token))
    assert created_again is False
    assert same_guest_cart.id == guest_cart.id

    # Authenticated User Cart
    user_cart, u_created = get_or_create_cart(user=user_customer)
    assert u_created is True
    assert user_cart.is_guest is False
    assert user_cart.user == user_customer

    # Retrieve existing user cart
    same_user_cart, u_created_again = get_or_create_cart(user=user_customer)
    assert u_created_again is False
    assert same_user_cart.id == user_cart.id


@pytest.mark.django_db
def test_add_items_and_duplicate_increment(catalog_setup):
    cart, _ = get_or_create_cart()
    simple_prod = catalog_setup["simple_prod"]
    variant_prod = catalog_setup["variant_prod"]
    var_m = catalog_setup["var_m"]

    # 1. Add simple product
    item1 = add_to_cart(cart=cart, product_id=str(simple_prod.id), quantity=2)
    assert item1.quantity == 2
    assert item1.live_line_total == Decimal("40.00")

    # 2. Add product variant
    item2 = add_to_cart(
        cart=cart, product_id=str(variant_prod.id), variant_id=str(var_m.id), quantity=1
    )
    assert item2.quantity == 1
    assert item2.live_line_total == Decimal("30.00")

    # 3. Add existing item again -> increments quantity
    item2_again = add_to_cart(
        cart=cart, product_id=str(variant_prod.id), variant_id=str(var_m.id), quantity=2
    )
    assert item2_again.id == item2.id
    assert item2_again.quantity == 3
    assert item2_again.live_line_total == Decimal("90.00")

    summary = get_cart_summary(cart)
    assert summary["total_quantity"] == 5
    assert summary["subtotal"] == Decimal("130.00")


@pytest.mark.django_db
def test_add_item_validation_errors(catalog_setup):
    cart, _ = get_or_create_cart()
    simple_prod = catalog_setup["simple_prod"]
    variant_prod = catalog_setup["variant_prod"]
    var_m = catalog_setup["var_m"]
    var_l = catalog_setup["var_l"]

    # Product has variants but no variant_id passed
    with pytest.raises(InvalidCartOperationError):
        add_to_cart(cart=cart, product_id=str(variant_prod.id))

    # Variant does not belong to product
    with pytest.raises(InvalidVariantForProductError):
        add_to_cart(cart=cart, product_id=str(simple_prod.id), variant_id=str(var_m.id))

    # Exceeds available inventory (var_l only has 2 in stock)
    with pytest.raises(ItemUnavailableError):
        add_to_cart(
            cart=cart, product_id=str(variant_prod.id), variant_id=str(var_l.id), quantity=5
        )


@pytest.mark.django_db
def test_update_quantity_and_remove(catalog_setup):
    cart, _ = get_or_create_cart()
    simple_prod = catalog_setup["simple_prod"]
    item = add_to_cart(cart=cart, product_id=str(simple_prod.id), quantity=2)

    # Update quantity to 4
    updated = update_cart_item_quantity(cart=cart, item_id=str(item.id), quantity=4)
    assert updated.quantity == 4
    assert updated.live_line_total == Decimal("80.00")

    # Update quantity to 0 removes item
    res = update_cart_item_quantity(cart=cart, item_id=str(item.id), quantity=0)
    assert res is None
    assert cart.items.count() == 0

    # Add item and test explicit remove & clear
    item2 = add_to_cart(cart=cart, product_id=str(simple_prod.id), quantity=1)
    remove_from_cart(cart=cart, item_id=str(item2.id))
    assert cart.items.count() == 0

    add_to_cart(cart=cart, product_id=str(simple_prod.id), quantity=3)
    clear_cart(cart=cart)
    assert cart.items.count() == 0


@pytest.mark.django_db
def test_cart_merge_on_login(catalog_setup, user_customer):
    simple_prod = catalog_setup["simple_prod"]
    variant_prod = catalog_setup["variant_prod"]
    var_m = catalog_setup["var_m"]
    var_l = catalog_setup["var_l"]

    # 1. Guest Cart has 2x simple_prod and 1x var_m
    guest_cart, _ = get_or_create_cart()
    add_to_cart(cart=guest_cart, product_id=str(simple_prod.id), quantity=2)
    add_to_cart(
        cart=guest_cart, product_id=str(variant_prod.id), variant_id=str(var_m.id), quantity=1
    )

    # 2. Existing User Cart has 1x simple_prod and 2x var_l
    user_cart, _ = get_or_create_cart(user=user_customer)
    add_to_cart(cart=user_cart, product_id=str(simple_prod.id), quantity=1)
    add_to_cart(
        cart=user_cart, product_id=str(variant_prod.id), variant_id=str(var_l.id), quantity=2
    )

    # 3. Merge guest cart into user cart
    merged = merge_guest_cart_into_user_cart(
        guest_token=str(guest_cart.guest_token),
        user=user_customer,
    )

    # Verify:
    # simple_prod quantity summed: 2 + 1 = 3
    # var_m transferred: 1
    # var_l preserved: 2
    summary = get_cart_summary(merged)
    assert summary["total_items_count"] == 3
    assert summary["total_quantity"] == 6

    # Guest cart is deactivated
    guest_cart.refresh_from_db()
    assert guest_cart.is_active is False


@pytest.mark.django_db
def test_cart_live_price_and_validation(catalog_setup):
    cart, _ = get_or_create_cart()
    variant_prod = catalog_setup["variant_prod"]
    var_m = catalog_setup["var_m"]

    # Add item with price $30.00
    item = add_to_cart(
        cart=cart, product_id=str(variant_prod.id), variant_id=str(var_m.id), quantity=2
    )
    assert item.unit_price_snapshot == Decimal("30.00")

    # Change product price in catalog to $45.00
    var_m.base_price = Decimal("45.00")
    var_m.save()

    # Live summary detects price change and computes subtotal at $90.00
    summary = get_cart_summary(cart)
    assert summary["subtotal"] == Decimal("90.00")
    assert summary["has_price_changes"] is True
    assert summary["items"][0]["price_changed"] is True

    # Cart validation succeeds
    validation = validate_cart(cart=cart)
    assert validation["is_valid"] is True
    assert len(validation["errors"]) == 0

    # Deactivate product -> validation fails
    variant_prod.status = ProductStatus.ARCHIVED
    variant_prod.save()

    validation_after = validate_cart(cart=cart)
    assert validation_after["is_valid"] is False
    assert len(validation_after["errors"]) == 1
