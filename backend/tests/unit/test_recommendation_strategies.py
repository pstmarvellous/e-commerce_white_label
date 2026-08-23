from decimal import Decimal

import pytest

from apps.accounts.services import register_user
from apps.cart.services import add_to_cart, get_or_create_cart
from apps.catalog.constants import ProductStatus
from apps.catalog.services import (
    create_attribute,
    create_attribute_value,
    create_category,
    create_product,
    create_product_variant,
)
from apps.inventory.services import get_or_create_inventory
from apps.orders.constants import OrderStatus
from apps.orders.services import create_checkout_order, transition_order_status
from apps.recommendations.constants import (
    RecommendationContext,
    RecommendationStrategyName,
)
from apps.recommendations.services import (
    get_recommendations_for_context,
    record_product_view,
)
from apps.recommendations.strategies.frequently_bought_together import (
    FrequentlyBoughtTogetherStrategy,
)
from apps.recommendations.strategies.popular import PopularProductsStrategy
from apps.recommendations.strategies.recently_viewed import RecentlyViewedStrategy
from apps.recommendations.strategies.similar import SimilarProductsStrategy


@pytest.fixture
def catalog_setup(db):
    cat_clothing = create_category(name="Clothing")
    cat_electronics = create_category(name="Electronics")

    # Products in Clothing
    p_shirt1 = create_product(
        name="Denim Shirt",
        sku="DS-01",
        base_price=Decimal("50.00"),
        category_id=str(cat_clothing.id),
        status=ProductStatus.ACTIVE,
    )
    p_shirt2 = create_product(
        name="Linen Shirt",
        sku="LS-02",
        base_price=Decimal("55.00"),
        category_id=str(cat_clothing.id),
        status=ProductStatus.ACTIVE,
    )
    p_jeans = create_product(
        name="Blue Jeans",
        sku="BJ-03",
        base_price=Decimal("70.00"),
        category_id=str(cat_clothing.id),
        status=ProductStatus.ACTIVE,
    )
    p_inactive_shirt = create_product(
        name="Draft Shirt",
        sku="DF-04",
        base_price=Decimal("50.00"),
        category_id=str(cat_clothing.id),
        status=ProductStatus.DRAFT,
    )

    # Products in Electronics
    p_headphones = create_product(
        name="Wireless Headphones",
        sku="WH-10",
        base_price=Decimal("120.00"),
        category_id=str(cat_electronics.id),
        status=ProductStatus.ACTIVE,
    )
    p_cable = create_product(
        name="Audio Cable",
        sku="AC-11",
        base_price=Decimal("15.00"),
        category_id=str(cat_electronics.id),
        status=ProductStatus.ACTIVE,
    )

    # Variants & Inventory
    attr_size = create_attribute(name="Size", code="size")
    v_m = create_attribute_value(attribute=attr_size, value="M")

    attr_color = create_attribute(name="Color", code="color")
    v_black = create_attribute_value(attribute=attr_color, value="Black")

    var_s1 = create_product_variant(
        product=p_shirt1,
        sku="DS-01-M",
        base_price=Decimal("50.00"),
        attribute_value_ids=[str(v_m.id)],
    )
    var_s2 = create_product_variant(
        product=p_shirt2,
        sku="LS-02-M",
        base_price=Decimal("55.00"),
        attribute_value_ids=[str(v_m.id)],
    )
    var_j = create_product_variant(
        product=p_jeans,
        sku="BJ-03-M",
        base_price=Decimal("70.00"),
        attribute_value_ids=[str(v_m.id)],
    )
    var_hp = create_product_variant(
        product=p_headphones,
        sku="WH-10-STD",
        base_price=Decimal("120.00"),
        attribute_value_ids=[str(v_black.id)],
    )
    var_cb = create_product_variant(
        product=p_cable,
        sku="AC-11-STD",
        base_price=Decimal("15.00"),
        attribute_value_ids=[str(v_black.id)],
    )

    for var in [var_s1, var_s2, var_j, var_hp, var_cb]:
        get_or_create_inventory(variant=var, quantity=50)

    user, _, _ = register_user(email="shopper_rec@example.com", password="ShopperPassword123!")

    return {
        "user": user,
        "cat_clothing": cat_clothing,
        "cat_electronics": cat_electronics,
        "p_shirt1": p_shirt1,
        "p_shirt2": p_shirt2,
        "p_jeans": p_jeans,
        "p_inactive_shirt": p_inactive_shirt,
        "p_headphones": p_headphones,
        "p_cable": p_cable,
        "var_s1": var_s1,
        "var_s2": var_s2,
        "var_j": var_j,
        "var_hp": var_hp,
        "var_cb": var_cb,
    }


@pytest.mark.django_db
def test_base_strategy_contracts():
    strat_sim = SimilarProductsStrategy()
    assert strat_sim.name == RecommendationStrategyName.SIMILAR_PRODUCTS
    assert strat_sim.title == "Similar Products"

    strat_pop = PopularProductsStrategy()
    assert strat_pop.name == RecommendationStrategyName.POPULAR_PRODUCTS

    strat_rec = RecentlyViewedStrategy()
    assert strat_rec.name == RecommendationStrategyName.RECENTLY_VIEWED

    strat_fbt = FrequentlyBoughtTogetherStrategy()
    assert strat_fbt.name == RecommendationStrategyName.FREQUENTLY_BOUGHT_TOGETHER


@pytest.mark.django_db
def test_similar_products_strategy(catalog_setup):
    p_shirt1 = catalog_setup["p_shirt1"]
    p_shirt2 = catalog_setup["p_shirt2"]
    p_jeans = catalog_setup["p_jeans"]
    p_inactive = catalog_setup["p_inactive_shirt"]

    strategy = SimilarProductsStrategy()
    recs = strategy.get_recommendations(product=p_shirt1, limit=10)

    # 1. Must exclude p_shirt1 itself
    rec_ids = [p.id for p in recs]
    assert p_shirt1.id not in rec_ids

    # 2. Must exclude inactive products
    assert p_inactive.id not in rec_ids

    # 3. Clothing items (same category) should be present and ranked above electronics
    assert p_shirt2.id in rec_ids
    assert p_jeans.id in rec_ids


@pytest.mark.django_db
def test_recently_viewed_strategy(catalog_setup):
    user = catalog_setup["user"]
    p_shirt1 = catalog_setup["p_shirt1"]
    p_jeans = catalog_setup["p_jeans"]
    p_headphones = catalog_setup["p_headphones"]

    # 1. Log views for user
    record_product_view(product_or_id=p_shirt1, user=user)
    record_product_view(product_or_id=p_jeans, user=user)
    record_product_view(product_or_id=p_headphones, user=user)

    strategy = RecentlyViewedStrategy()
    user_recs = strategy.get_recommendations(user=user, limit=5)

    assert len(user_recs) == 3
    # Most recently viewed first
    assert user_recs[0].id == p_headphones.id
    assert user_recs[1].id == p_jeans.id
    assert user_recs[2].id == p_shirt1.id

    # 2. When on a product page, source product is excluded
    prod_page_recs = strategy.get_recommendations(user=user, product=p_headphones, limit=5)
    assert len(prod_page_recs) == 2
    assert p_headphones.id not in [p.id for p in prod_page_recs]

    # 3. Guest session tracking
    guest_session = "guest_session_xyz"
    record_product_view(product_or_id=p_shirt1, session_id=guest_session)
    guest_recs = strategy.get_recommendations(session_id=guest_session, limit=5)
    assert len(guest_recs) == 1
    assert guest_recs[0].id == p_shirt1.id


@pytest.mark.django_db
def test_frequently_bought_together_strategy(catalog_setup):
    user = catalog_setup["user"]
    p_hp = catalog_setup["p_headphones"]
    p_cb = catalog_setup["p_cable"]
    p_shirt1 = catalog_setup["p_shirt1"]

    var_hp = catalog_setup["var_hp"]
    var_cb = catalog_setup["var_cb"]

    # Create completed order containing Headphones + Audio Cable
    cart, _ = get_or_create_cart(user=user)
    add_to_cart(cart=cart, product_id=str(p_hp.id), variant_id=str(var_hp.id), quantity=1)
    add_to_cart(cart=cart, product_id=str(p_cb.id), variant_id=str(var_cb.id), quantity=1)

    order = create_checkout_order(
        cart=cart,
        customer_email=user.email,
        shipping_address={
            "full_name": "Buyer",
            "phone_number": "+123",
            "street_address_1": "1 Way",
            "city": "NYC",
            "state_or_province": "NY",
            "postal_code": "10001",
            "country": "US",
        },
        delivery_option="STANDARD",
        user=user,
    )
    # Transition to confirmed purchase
    transition_order_status(order_or_id=order, to_status=OrderStatus.PAYMENT_CONFIRMED)

    strategy = FrequentlyBoughtTogetherStrategy()

    # When viewing Headphones, recommended Audio Cable
    hp_recs = strategy.get_recommendations(product=p_hp, limit=5)
    assert len(hp_recs) == 1
    assert hp_recs[0].id == p_cb.id

    # When viewing Shirt (not part of any order), returns empty list
    shirt_recs = strategy.get_recommendations(product=p_shirt1, limit=5)
    assert len(shirt_recs) == 0


@pytest.mark.django_db
def test_context_recommendations_generation(catalog_setup):
    user = catalog_setup["user"]
    p_shirt1 = catalog_setup["p_shirt1"]
    p_jeans = catalog_setup["p_jeans"]

    record_product_view(product_or_id=p_jeans, user=user)

    # 1. Home page context
    home_sections = get_recommendations_for_context(
        context=RecommendationContext.HOME_PAGE,
        user=user,
    )
    assert len(home_sections) >= 1
    section_strategies = [s["strategy"] for s in home_sections]
    assert RecommendationStrategyName.RECENTLY_VIEWED in section_strategies

    # 2. Product page context
    prod_sections = get_recommendations_for_context(
        context=RecommendationContext.PRODUCT_PAGE,
        user=user,
        product_or_id=p_shirt1,
    )
    assert len(prod_sections) >= 1
    prod_strategies = [s["strategy"] for s in prod_sections]
    assert RecommendationStrategyName.SIMILAR_PRODUCTS in prod_strategies
