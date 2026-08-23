from decimal import Decimal

import pytest

from apps.catalog.constants import ProductSortOption, ProductStatus
from apps.catalog.exceptions import (
    DuplicateAttributeInVariantError,
    DuplicateVariantCombinationError,
)
from apps.catalog.models import (
    Category,
)
from apps.catalog.selectors import (
    get_active_categories_tree,
    list_products,
)
from apps.catalog.services import (
    create_attribute,
    create_attribute_value,
    create_category,
    create_product,
    create_product_variant,
    delete_category,
    delete_product,
    update_category,
    update_product,
)


@pytest.mark.django_db
def test_category_creation_and_auto_slug():
    cat1 = create_category(name="Men's Fashion", description="Clothing and apparel for men")
    assert cat1.slug == "mens-fashion"
    assert cat1.is_active is True

    # Duplicate name should auto-generate unique slug with suffix
    cat2 = create_category(name="Men's Fashion")
    assert cat2.slug == "mens-fashion-1"


@pytest.mark.django_db
def test_category_hierarchy():
    parent = create_category(name="Electronics")
    create_category(name="Smartphones", parent_category_id=str(parent.id))
    create_category(name="Laptops", parent_category_id=str(parent.id))

    tree = list(get_active_categories_tree())
    assert len(tree) == 1
    assert tree[0].name == "Electronics"
    children_names = [c.name for c in tree[0].children.all()]
    assert "Smartphones" in children_names
    assert "Laptops" in children_names


@pytest.mark.django_db
def test_category_update_and_delete():
    cat = create_category(name="Shoes")
    updated = update_category(category=cat, name="Footwear", is_active=False)
    assert updated.name == "Footwear"
    assert updated.is_active is False

    cat_id = cat.id
    delete_category(category=updated)
    assert not Category.objects.filter(id=cat_id).exists()


@pytest.mark.django_db
def test_generic_attribute_and_values_creation():
    # Test clothing attributes
    attr_size = create_attribute(name="Size", code="size")
    create_attribute_value(attribute=attr_size, value="S", display_value="Small")
    create_attribute_value(attribute=attr_size, value="M", display_value="Medium")
    create_attribute_value(attribute=attr_size, value="L", display_value="Large")

    # Test electronics attributes
    attr_storage = create_attribute(name="Storage", code="storage")
    create_attribute_value(attribute=attr_storage, value="128GB")
    create_attribute_value(attribute=attr_storage, value="256GB")

    assert attr_size.values.count() == 3
    assert attr_storage.values.count() == 2


@pytest.mark.django_db
def test_product_creation_and_slug_generation():
    cat = create_category(name="Apparel")
    prod1 = create_product(
        name="Classic Oxford Shirt",
        sku="OXF-001",
        base_price=Decimal("49.99"),
        category_id=str(cat.id),
        status=ProductStatus.ACTIVE,
    )
    assert prod1.slug == "classic-oxford-shirt"
    assert prod1.effective_price == Decimal("49.99")

    # Duplicate name should generate unique slug
    prod2 = create_product(
        name="Classic Oxford Shirt",
        sku="OXF-002",
        base_price=Decimal("59.99"),
        sale_price=Decimal("39.99"),
        category_id=str(cat.id),
        status=ProductStatus.ACTIVE,
    )
    assert prod2.slug == "classic-oxford-shirt-1"
    assert prod2.effective_price == Decimal("39.99")


@pytest.mark.django_db
def test_clothing_product_with_variants():
    cat = create_category(name="Clothing")
    product = create_product(
        name="Crewneck T-Shirt",
        sku="TSH-001",
        base_price=Decimal("25.00"),
        category_id=str(cat.id),
        status=ProductStatus.ACTIVE,
    )

    attr_size = create_attribute(name="Size", code="size")
    val_large = create_attribute_value(attribute=attr_size, value="Large")
    val_medium = create_attribute_value(attribute=attr_size, value="Medium")

    attr_color = create_attribute(name="Color", code="color")
    val_black = create_attribute_value(attribute=attr_color, value="Black", display_value="#000000")
    val_white = create_attribute_value(attribute=attr_color, value="White", display_value="#FFFFFF")

    # Variant 1: Large / Black
    var1 = create_product_variant(
        product=product,
        sku="TSH-001-L-BLK",
        attribute_value_ids=[str(val_large.id), str(val_black.id)],
    )
    assert var1.name == "Black / Large" or var1.name == "Large / Black"
    assert var1.attribute_values.count() == 2

    # Variant 2: Medium / White with price override
    var2 = create_product_variant(
        product=product,
        sku="TSH-001-M-WHT",
        attribute_value_ids=[str(val_medium.id), str(val_white.id)],
        base_price=Decimal("22.00"),
    )
    assert var2.effective_price == Decimal("22.00")


@pytest.mark.django_db
def test_electronics_product_with_variants():
    cat = create_category(name="Smartphones")
    product = create_product(
        name="Pro Phone 15",
        sku="PHN-15",
        base_price=Decimal("999.00"),
        category_id=str(cat.id),
        status=ProductStatus.ACTIVE,
    )

    attr_storage = create_attribute(name="Storage", code="storage")
    val_256 = create_attribute_value(attribute=attr_storage, value="256GB")

    attr_ram = create_attribute(name="RAM", code="ram")
    val_12 = create_attribute_value(attribute=attr_ram, value="12GB")

    attr_color = create_attribute(name="Color", code="color")
    val_silver = create_attribute_value(attribute=attr_color, value="Silver")

    # Variant: 256GB / 12GB / Silver
    var = create_product_variant(
        product=product,
        sku="PHN-15-256-SILVER",
        attribute_value_ids=[str(val_256.id), str(val_12.id), str(val_silver.id)],
        base_price=Decimal("1099.00"),
    )
    assert var.attribute_values.count() == 3
    assert var.effective_price == Decimal("1099.00")


@pytest.mark.django_db
def test_duplicate_variant_combination_rejected():
    cat = create_category(name="Shoes")
    product = create_product(
        name="Running Shoe",
        sku="SH-01",
        base_price=Decimal("80.00"),
        category_id=str(cat.id),
    )

    attr_size = create_attribute(name="Size", code="size")
    val_10 = create_attribute_value(attribute=attr_size, value="10")

    attr_color = create_attribute(name="Color", code="color")
    val_red = create_attribute_value(attribute=attr_color, value="Red")

    create_product_variant(
        product=product,
        sku="SH-01-10-RED",
        attribute_value_ids=[str(val_10.id), str(val_red.id)],
    )

    # Attempting to create another variant with the exact same combination on this product should fail
    with pytest.raises(DuplicateVariantCombinationError):
        create_product_variant(
            product=product,
            sku="SH-01-10-RED-DUP",
            attribute_value_ids=[str(val_10.id), str(val_red.id)],
        )


@pytest.mark.django_db
def test_duplicate_attribute_in_same_variant_rejected():
    cat = create_category(name="Apparel")
    product = create_product(
        name="Cap",
        sku="CAP-01",
        base_price=Decimal("15.00"),
        category_id=str(cat.id),
    )

    attr_size = create_attribute(name="Size", code="size")
    val_s = create_attribute_value(attribute=attr_size, value="S")
    val_l = create_attribute_value(attribute=attr_size, value="L")

    # Cannot have both Small and Large in the same variant
    with pytest.raises(DuplicateAttributeInVariantError):
        create_product_variant(
            product=product,
            sku="CAP-01-INVALID",
            attribute_value_ids=[str(val_s.id), str(val_l.id)],
        )


@pytest.mark.django_db
def test_product_update_and_archive():
    product = create_product(
        name="Desk Lamp",
        sku="LMP-01",
        base_price=Decimal("30.00"),
        status=ProductStatus.ACTIVE,
    )

    updated = update_product(
        product=product,
        name="Smart Desk Lamp",
        base_price=Decimal("35.00"),
        is_featured=True,
    )
    assert updated.name == "Smart Desk Lamp"
    assert updated.base_price == Decimal("35.00")
    assert updated.is_featured is True

    # Soft delete
    delete_product(product=updated, soft=True)
    product.refresh_from_db()
    assert product.status == ProductStatus.ARCHIVED


@pytest.mark.django_db
def test_catalog_selectors_filtering_and_sorting():
    cat_clothing = create_category(name="Clothing")
    cat_tech = create_category(name="Electronics")

    p1 = create_product(
        name="Silk Shirt",
        sku="SLK-01",
        brand="LuxuryBrand",
        base_price=Decimal("100.00"),
        category_id=str(cat_clothing.id),
        status=ProductStatus.ACTIVE,
        is_featured=True,
    )
    p2 = create_product(
        name="Cotton Hoodie",
        sku="HD-01",
        brand="UrbanWear",
        base_price=Decimal("50.00"),
        category_id=str(cat_clothing.id),
        status=ProductStatus.ACTIVE,
    )
    p3 = create_product(
        name="Wireless Mouse",
        sku="MOU-01",
        brand="TechPro",
        base_price=Decimal("25.00"),
        category_id=str(cat_tech.id),
        status=ProductStatus.ACTIVE,
    )
    create_product(
        name="Draft Product",
        sku="DRF-01",
        base_price=Decimal("10.00"),
        status=ProductStatus.DRAFT,
    )

    # Active listing (should exclude draft)
    active_prods = list_products()
    assert active_prods.count() == 3

    # Category filter
    clothing_prods = list_products(category_slug_or_id="clothing")
    assert clothing_prods.count() == 2

    # Brand filter
    tech_prods = list_products(brand="TechPro")
    assert tech_prods.count() == 1
    assert tech_prods.first().id == p3.id

    # Price range filter
    mid_price_prods = list_products(min_price=Decimal("40.00"), max_price=Decimal("80.00"))
    assert mid_price_prods.count() == 1
    assert mid_price_prods.first().id == p2.id

    # Search query filter
    search_res = list_products(search_query="Silk")
    assert search_res.count() == 1
    assert search_res.first().id == p1.id

    # Sorting
    sorted_asc = list_products(sort_by=ProductSortOption.PRICE_ASC)
    assert [p.base_price for p in sorted_asc] == [
        Decimal("25.00"),
        Decimal("50.00"),
        Decimal("100.00"),
    ]
