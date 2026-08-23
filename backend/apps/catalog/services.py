from decimal import Decimal
from typing import Any

from django.core.files.base import File
from django.db import transaction
from django.utils.text import slugify

from .constants import ProductStatus
from .exceptions import (
    CategoryNotFoundError,
    DuplicateAttributeInVariantError,
    DuplicateVariantCombinationError,
    InvalidAttributeValueError,
    ProductImageNotFoundError,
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


def generate_unique_slug(
    model_class: type,
    base_text: str,
    slug_field: str = "slug",
    instance_id: Any = None,
) -> str:
    """Generate a guaranteed unique slug for a given model instance."""
    base_slug = slugify(base_text)
    if not base_slug:
        base_slug = "item"

    slug = base_slug
    counter = 1

    qs = model_class.objects.all()
    if instance_id:
        qs = qs.exclude(id=instance_id)

    while qs.filter(**{slug_field: slug}).exists():
        slug = f"{base_slug}-{counter}"
        counter += 1

    return slug


# ==========================================
# CATEGORY SERVICES
# ==========================================


@transaction.atomic
def create_category(
    *,
    name: str,
    slug: str | None = None,
    description: str = "",
    image: File | None = None,
    parent_category_id: str | None = None,
    is_active: bool = True,
) -> Category:
    """Create a new category."""
    final_slug = slug.strip() if slug else generate_unique_slug(Category, name)
    if Category.objects.filter(slug=final_slug).exists():
        final_slug = generate_unique_slug(Category, final_slug)

    parent_category = None
    if parent_category_id:
        try:
            parent_category = Category.objects.get(id=parent_category_id)
        except Category.DoesNotExist as err:
            raise CategoryNotFoundError(
                f"Parent category with ID '{parent_category_id}' does not exist."
            ) from err

    category = Category.objects.create(
        name=name.strip(),
        slug=final_slug,
        description=description.strip(),
        image=image,
        parent_category=parent_category,
        is_active=is_active,
    )
    return category


@transaction.atomic
def update_category(
    *,
    category: Category,
    name: str | None = None,
    slug: str | None = None,
    description: str | None = None,
    image: File | None = None,
    parent_category_id: str | None = None,
    is_active: bool | None = None,
    clear_parent: bool = False,
) -> Category:
    """Update an existing category."""
    if name is not None:
        category.name = name.strip()

    if slug is not None and slug.strip():
        final_slug = slug.strip()
        if Category.objects.exclude(id=category.id).filter(slug=final_slug).exists():
            final_slug = generate_unique_slug(Category, final_slug, instance_id=category.id)
        category.slug = final_slug

    if description is not None:
        category.description = description.strip()

    if image is not None:
        category.image = image

    if clear_parent:
        category.parent_category = None
    elif parent_category_id is not None:
        if str(category.id) == str(parent_category_id):
            raise InvalidAttributeValueError("Category cannot be its own parent.")
        try:
            category.parent_category = Category.objects.get(id=parent_category_id)
        except Category.DoesNotExist as err:
            raise CategoryNotFoundError(
                f"Parent category with ID '{parent_category_id}' does not exist."
            ) from err

    if is_active is not None:
        category.is_active = is_active

    category.save()
    return category


@transaction.atomic
def delete_category(category: Category) -> None:
    """Delete a category."""
    category.delete()


# ==========================================
# ATTRIBUTE SERVICES
# ==========================================


@transaction.atomic
def create_attribute(
    *,
    name: str,
    code: str | None = None,
    description: str = "",
) -> ProductAttribute:
    """Create a new product attribute specification."""
    final_code = (
        code.strip() if code else generate_unique_slug(ProductAttribute, name, slug_field="code")
    )
    if ProductAttribute.objects.filter(code=final_code).exists():
        final_code = generate_unique_slug(ProductAttribute, final_code, slug_field="code")

    attribute = ProductAttribute.objects.create(
        name=name.strip(),
        code=final_code,
        description=description.strip(),
    )
    return attribute


@transaction.atomic
def update_attribute(
    *,
    attribute: ProductAttribute,
    name: str | None = None,
    code: str | None = None,
    description: str | None = None,
) -> ProductAttribute:
    """Update an existing product attribute."""
    if name is not None:
        attribute.name = name.strip()

    if code is not None and code.strip():
        final_code = code.strip()
        if ProductAttribute.objects.exclude(id=attribute.id).filter(code=final_code).exists():
            final_code = generate_unique_slug(
                ProductAttribute, final_code, slug_field="code", instance_id=attribute.id
            )
        attribute.code = final_code

    if description is not None:
        attribute.description = description.strip()

    attribute.save()
    return attribute


@transaction.atomic
def create_attribute_value(
    *,
    attribute: ProductAttribute,
    value: str,
    display_value: str = "",
    position: int = 0,
) -> ProductAttributeValue:
    """Create an attribute value."""
    attr_val, _ = ProductAttributeValue.objects.get_or_create(
        attribute=attribute,
        value=value.strip(),
        defaults={
            "display_value": display_value.strip(),
            "position": position,
        },
    )
    return attr_val


@transaction.atomic
def update_attribute_value(
    *,
    attribute_value: ProductAttributeValue,
    value: str | None = None,
    display_value: str | None = None,
    position: int | None = None,
) -> ProductAttributeValue:
    """Update an attribute value."""
    if value is not None:
        attribute_value.value = value.strip()
    if display_value is not None:
        attribute_value.display_value = display_value.strip()
    if position is not None:
        attribute_value.position = position

    attribute_value.save()
    return attribute_value


# ==========================================
# PRODUCT SERVICES
# ==========================================


@transaction.atomic
def create_product(
    *,
    name: str,
    sku: str,
    base_price: Decimal,
    sale_price: Decimal | None = None,
    slug: str | None = None,
    description: str = "",
    short_description: str = "",
    currency: str = "USD",
    brand: str = "",
    category_id: str | None = None,
    status: str = ProductStatus.DRAFT,
    is_featured: bool = False,
) -> Product:
    """Create a new product."""
    final_slug = slug.strip() if slug else generate_unique_slug(Product, name)
    if Product.objects.filter(slug=final_slug).exists():
        final_slug = generate_unique_slug(Product, final_slug)

    category = None
    if category_id:
        try:
            category = Category.objects.get(id=category_id)
        except Category.DoesNotExist as err:
            raise CategoryNotFoundError(
                f"Category with ID '{category_id}' does not exist."
            ) from err

    product = Product.objects.create(
        name=name.strip(),
        slug=final_slug,
        sku=sku.strip().upper(),
        base_price=base_price,
        sale_price=sale_price,
        description=description.strip(),
        short_description=short_description.strip(),
        currency=currency.strip().upper(),
        brand=brand.strip(),
        category=category,
        status=status,
        is_featured=is_featured,
    )
    return product


@transaction.atomic
def update_product(
    *,
    product: Product,
    name: str | None = None,
    slug: str | None = None,
    sku: str | None = None,
    base_price: Decimal | None = None,
    sale_price: Decimal | None = None,
    clear_sale_price: bool = False,
    description: str | None = None,
    short_description: str | None = None,
    currency: str | None = None,
    brand: str | None = None,
    category_id: str | None = None,
    clear_category: bool = False,
    status: str | None = None,
    is_featured: bool | None = None,
) -> Product:
    """Update an existing product."""
    if name is not None:
        product.name = name.strip()

    if slug is not None and slug.strip():
        final_slug = slug.strip()
        if Product.objects.exclude(id=product.id).filter(slug=final_slug).exists():
            final_slug = generate_unique_slug(Product, final_slug, instance_id=product.id)
        product.slug = final_slug

    if sku is not None:
        product.sku = sku.strip().upper()

    if base_price is not None:
        product.base_price = base_price

    if clear_sale_price:
        product.sale_price = None
    elif sale_price is not None:
        product.sale_price = sale_price

    if description is not None:
        product.description = description.strip()

    if short_description is not None:
        product.short_description = short_description.strip()

    if currency is not None:
        product.currency = currency.strip().upper()

    if brand is not None:
        product.brand = brand.strip()

    if clear_category:
        product.category = None
    elif category_id is not None:
        try:
            product.category = Category.objects.get(id=category_id)
        except Category.DoesNotExist as err:
            raise CategoryNotFoundError(
                f"Category with ID '{category_id}' does not exist."
            ) from err

    if status is not None:
        product.status = status

    if is_featured is not None:
        product.is_featured = is_featured

    product.save()
    return product


@transaction.atomic
def delete_product(product: Product, soft: bool = True) -> None:
    """Delete or archive a product."""
    if soft:
        product.status = ProductStatus.ARCHIVED
        product.save(update_fields=["status", "updated_at"])
    else:
        product.delete()


# ==========================================
# PRODUCT IMAGE SERVICES
# ==========================================


@transaction.atomic
def add_product_image(
    *,
    product: Product,
    image: File,
    alt_text: str = "",
    position: int = 0,
    is_primary: bool = False,
) -> ProductImage:
    """Add an image to a product."""
    if is_primary:
        ProductImage.objects.filter(product=product, is_primary=True).update(is_primary=False)
    elif not ProductImage.objects.filter(product=product).exists():
        # First image defaults to primary
        is_primary = True

    prod_image = ProductImage.objects.create(
        product=product,
        image=image,
        alt_text=alt_text.strip(),
        position=position,
        is_primary=is_primary,
    )
    return prod_image


@transaction.atomic
def delete_product_image(product: Product, image_id: str) -> None:
    """Delete a product image and re-assign primary if required."""
    try:
        image = ProductImage.objects.get(id=image_id, product=product)
    except ProductImage.DoesNotExist as err:
        raise ProductImageNotFoundError(
            f"Image with ID '{image_id}' not found on this product."
        ) from err

    was_primary = image.is_primary
    image.delete()

    if was_primary:
        first_remaining = (
            ProductImage.objects.filter(product=product).order_by("position", "created_at").first()
        )
        if first_remaining:
            first_remaining.is_primary = True
            first_remaining.save(update_fields=["is_primary", "updated_at"])


# ==========================================
# PRODUCT VARIANT SERVICES
# ==========================================


@transaction.atomic
def create_product_variant(
    *,
    product: Product,
    sku: str,
    attribute_value_ids: list[str],
    name: str | None = None,
    base_price: Decimal | None = None,
    sale_price: Decimal | None = None,
    is_active: bool = True,
    position: int = 0,
) -> ProductVariant:
    """
    Create a variant for a product with generic attribute values.
    Validates attribute value uniqueness, avoids multiple values for the same attribute,
    and prevents duplicate combinations per product.
    """
    if not attribute_value_ids:
        raise InvalidAttributeValueError("A variant must have at least one attribute value.")

    attribute_values = list(
        ProductAttributeValue.objects.filter(id__in=attribute_value_ids).select_related("attribute")
    )

    if len(attribute_values) != len(attribute_value_ids):
        raise InvalidAttributeValueError("One or more specified attribute values do not exist.")

    # Rule 1: No two values for the same attribute (e.g. Size=Large and Size=Medium)
    seen_attributes = set()
    for av in attribute_values:
        if av.attribute_id in seen_attributes:
            raise DuplicateAttributeInVariantError(
                f"Multiple values specified for attribute '{av.attribute.name}'."
            )
        seen_attributes.add(av.attribute_id)

    # Rule 2: No other variant of this product can have the exact same set of attribute values
    target_attr_val_ids = {str(av.id) for av in attribute_values}
    existing_variants = ProductVariant.objects.filter(product=product).prefetch_related(
        "attribute_values__attribute_value"
    )

    for ex_var in existing_variants:
        existing_val_ids = {str(vav.attribute_value_id) for vav in ex_var.attribute_values.all()}
        if existing_val_ids == target_attr_val_ids:
            raise DuplicateVariantCombinationError(
                f"A variant with this exact combination of attribute values already exists (SKU: {ex_var.sku})."
            )

    # Auto-generate name if not provided
    if not name or not name.strip():
        name = " / ".join(
            av.value for av in sorted(attribute_values, key=lambda x: x.attribute.name)
        )

    variant = ProductVariant.objects.create(
        product=product,
        sku=sku.strip().upper(),
        name=name.strip(),
        base_price=base_price,
        sale_price=sale_price,
        is_active=is_active,
        position=position,
    )

    # Associate attribute values
    VariantAttributeValue.objects.bulk_create(
        [VariantAttributeValue(variant=variant, attribute_value=av) for av in attribute_values]
    )

    return variant


@transaction.atomic
def update_product_variant(
    *,
    variant: ProductVariant,
    sku: str | None = None,
    name: str | None = None,
    base_price: Decimal | None = None,
    clear_base_price: bool = False,
    sale_price: Decimal | None = None,
    clear_sale_price: bool = False,
    is_active: bool | None = None,
    position: int | None = None,
    attribute_value_ids: list[str] | None = None,
) -> ProductVariant:
    """Update a product variant and its attribute values."""
    if sku is not None:
        variant.sku = sku.strip().upper()

    if name is not None:
        variant.name = name.strip()

    if clear_base_price:
        variant.base_price = None
    elif base_price is not None:
        variant.base_price = base_price

    if clear_sale_price:
        variant.sale_price = None
    elif sale_price is not None:
        variant.sale_price = sale_price

    if is_active is not None:
        variant.is_active = is_active

    if position is not None:
        variant.position = position

    if attribute_value_ids is not None:
        if not attribute_value_ids:
            raise InvalidAttributeValueError("A variant must have at least one attribute value.")

        attribute_values = list(
            ProductAttributeValue.objects.filter(id__in=attribute_value_ids).select_related(
                "attribute"
            )
        )

        if len(attribute_values) != len(attribute_value_ids):
            raise InvalidAttributeValueError("One or more specified attribute values do not exist.")

        # Check for multiple values of same attribute
        seen_attributes = set()
        for av in attribute_values:
            if av.attribute_id in seen_attributes:
                raise DuplicateAttributeInVariantError(
                    f"Multiple values specified for attribute '{av.attribute.name}'."
                )
            seen_attributes.add(av.attribute_id)

        # Check for collision with other variants on same product
        target_attr_val_ids = {str(av.id) for av in attribute_values}
        other_variants = (
            ProductVariant.objects.filter(product=variant.product)
            .exclude(id=variant.id)
            .prefetch_related("attribute_values__attribute_value")
        )

        for other_var in other_variants:
            existing_val_ids = {
                str(vav.attribute_value_id) for vav in other_var.attribute_values.all()
            }
            if existing_val_ids == target_attr_val_ids:
                raise DuplicateVariantCombinationError(
                    f"A variant with this exact combination of attribute values already exists (SKU: {other_var.sku})."
                )

        # Update M2M links
        variant.attribute_values.all().delete()
        VariantAttributeValue.objects.bulk_create(
            [VariantAttributeValue(variant=variant, attribute_value=av) for av in attribute_values]
        )

    variant.save()
    return variant


@transaction.atomic
def delete_product_variant(variant: ProductVariant) -> None:
    """Delete a product variant."""
    variant.delete()
