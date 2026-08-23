import uuid
from decimal import Decimal

from django.db.models import Prefetch, Q, QuerySet

from .constants import ProductSortOption, ProductStatus
from .exceptions import (
    CategoryNotFoundError,
    ProductAttributeNotFoundError,
    ProductNotFoundError,
    ProductVariantNotFoundError,
)
from .models import (
    Category,
    Product,
    ProductAttribute,
    ProductAttributeValue,
    ProductImage,
    ProductVariant,
    VariantAttributeValue,
)


def is_valid_uuid(val: str) -> bool:
    try:
        uuid.UUID(str(val))
        return True
    except (ValueError, AttributeError, TypeError):
        return False


def get_categories_list(is_active: bool | None = True) -> QuerySet[Category]:
    """Retrieve category list with optional active filtering and children prefetching."""
    qs = Category.objects.all().select_related("parent_category")
    if is_active is not None:
        qs = qs.filter(is_active=is_active)
    return qs


def get_active_categories_tree() -> QuerySet[Category]:
    """Retrieve top-level active categories with their active subcategories prefetched."""
    active_children_prefetch = Prefetch(
        "children",
        queryset=Category.objects.filter(is_active=True).order_by("name"),
    )
    return (
        Category.objects.filter(parent_category__isnull=True, is_active=True)
        .prefetch_related(active_children_prefetch)
        .order_by("name")
    )


def get_category_by_id_or_slug(identifier: str, is_active: bool | None = None) -> Category:
    """Retrieve a single category by UUID or slug."""
    qs = Category.objects.all().select_related("parent_category").prefetch_related("children")
    if is_active is not None:
        qs = qs.filter(is_active=is_active)

    try:
        if is_valid_uuid(identifier):
            return qs.get(id=identifier)
        return qs.get(slug=identifier)
    except Category.DoesNotExist as err:
        raise CategoryNotFoundError(f"Category '{identifier}' was not found.") from err


def list_products(
    category_slug_or_id: str | None = None,
    brand: str | None = None,
    min_price: Decimal | None = None,
    max_price: Decimal | None = None,
    is_featured: bool | None = None,
    status: str | None = ProductStatus.ACTIVE,
    search_query: str | None = None,
    sort_by: str | None = None,
    attribute_value_ids: list[str] | None = None,
) -> QuerySet[Product]:
    """
    Optimized product selector avoiding N+1 queries.
    Supports filtering, searching, sorting, and attribute-based queries.
    """
    images_prefetch = Prefetch(
        "images",
        queryset=ProductImage.objects.order_by("position", "created_at"),
    )
    variants_prefetch = Prefetch(
        "variants",
        queryset=ProductVariant.objects.filter(is_active=True)
        .select_related("product")
        .prefetch_related(
            Prefetch(
                "attribute_values",
                queryset=VariantAttributeValue.objects.select_related(
                    "attribute_value", "attribute_value__attribute"
                ),
            )
        )
        .order_by("position", "created_at"),
    )

    qs = (
        Product.objects.all()
        .select_related("category")
        .prefetch_related(images_prefetch, variants_prefetch)
    )

    if status is not None:
        qs = qs.filter(status=status)

    if category_slug_or_id:
        if is_valid_uuid(category_slug_or_id):
            qs = qs.filter(
                Q(category__id=category_slug_or_id)
                | Q(category__parent_category__id=category_slug_or_id)
            )
        else:
            qs = qs.filter(
                Q(category__slug=category_slug_or_id)
                | Q(category__parent_category__slug=category_slug_or_id)
            )

    if brand:
        qs = qs.filter(brand__iexact=brand.strip())

    if min_price is not None:
        qs = qs.filter(base_price__gte=min_price)

    if max_price is not None:
        qs = qs.filter(base_price__lte=max_price)

    if is_featured is not None:
        qs = qs.filter(is_featured=is_featured)

    if search_query:
        query = search_query.strip()
        qs = qs.filter(
            Q(name__icontains=query)
            | Q(description__icontains=query)
            | Q(short_description__icontains=query)
            | Q(brand__icontains=query)
            | Q(sku__icontains=query)
        )

    if attribute_value_ids:
        for val_id in attribute_value_ids:
            qs = qs.filter(variants__attribute_values__attribute_value_id=val_id)

    # Sorting
    if sort_by == ProductSortOption.PRICE_ASC:
        qs = qs.order_by("base_price")
    elif sort_by == ProductSortOption.PRICE_DESC:
        qs = qs.order_by("-base_price")
    elif sort_by == ProductSortOption.NEWEST:
        qs = qs.order_by("-created_at")
    elif sort_by == ProductSortOption.OLDEST:
        qs = qs.order_by("created_at")
    elif sort_by == ProductSortOption.NAME_ASC:
        qs = qs.order_by("name")
    elif sort_by == ProductSortOption.NAME_DESC:
        qs = qs.order_by("-name")
    else:
        qs = qs.order_by("-created_at")

    return qs.distinct()


def get_product_detail(identifier: str, status: str | None = ProductStatus.ACTIVE) -> Product:
    """Retrieve full product details including category, images, variants and attribute values."""
    images_prefetch = Prefetch(
        "images",
        queryset=ProductImage.objects.order_by("position", "created_at"),
    )
    variants_prefetch = Prefetch(
        "variants",
        queryset=ProductVariant.objects.all()
        .select_related("product")
        .prefetch_related(
            Prefetch(
                "attribute_values",
                queryset=VariantAttributeValue.objects.select_related(
                    "attribute_value", "attribute_value__attribute"
                ),
            )
        )
        .order_by("position", "created_at"),
    )

    qs = (
        Product.objects.all()
        .select_related("category", "category__parent_category")
        .prefetch_related(images_prefetch, variants_prefetch)
    )

    if status is not None:
        qs = qs.filter(status=status)

    try:
        if is_valid_uuid(identifier):
            return qs.get(id=identifier)
        return qs.get(slug=identifier)
    except Product.DoesNotExist as err:
        raise ProductNotFoundError(f"Product '{identifier}' was not found.") from err


def get_product_by_id(product_id: str) -> Product:
    """Get product by UUID regardless of status for admin workflows."""
    try:
        return Product.objects.select_related("category").get(id=product_id)
    except Product.DoesNotExist as err:
        raise ProductNotFoundError(f"Product with ID '{product_id}' was not found.") from err


def get_variant_by_id(variant_id: str) -> ProductVariant:
    """Get variant by UUID."""
    try:
        return (
            ProductVariant.objects.select_related("product")
            .prefetch_related(
                "attribute_values__attribute_value__attribute",
            )
            .get(id=variant_id)
        )
    except ProductVariant.DoesNotExist as err:
        raise ProductVariantNotFoundError(
            f"Product variant with ID '{variant_id}' was not found."
        ) from err


def list_attributes_with_values() -> QuerySet[ProductAttribute]:
    """Retrieve all product attributes with their respective values preloaded."""
    values_prefetch = Prefetch(
        "values",
        queryset=ProductAttributeValue.objects.order_by("position", "value"),
    )
    return ProductAttribute.objects.prefetch_related(values_prefetch).order_by("name")


def get_attribute_by_id_or_code(identifier: str) -> ProductAttribute:
    """Retrieve product attribute by UUID or code."""
    values_prefetch = Prefetch(
        "values",
        queryset=ProductAttributeValue.objects.order_by("position", "value"),
    )
    qs = ProductAttribute.objects.prefetch_related(values_prefetch)
    try:
        if is_valid_uuid(identifier):
            return qs.get(id=identifier)
        return qs.get(code=identifier)
    except ProductAttribute.DoesNotExist as err:
        raise ProductAttributeNotFoundError(
            f"Product attribute '{identifier}' was not found."
        ) from err
