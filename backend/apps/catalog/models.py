from django.db import models
from django.utils.text import slugify

from apps.common.models import TimeStampedModel

from .constants import ProductStatus


class Category(TimeStampedModel):
    """Hierarchical product category model."""

    name = models.CharField(max_length=255)
    slug = models.SlugField(max_length=255, unique=True, db_index=True)
    description = models.TextField(blank=True)
    image = models.ImageField(upload_to="categories/", blank=True, null=True)
    parent_category = models.ForeignKey(
        "self",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="children",
    )
    is_active = models.BooleanField(default=True, db_index=True)

    class Meta:
        verbose_name = "Category"
        verbose_name_plural = "Categories"
        ordering = ["name"]

    def __str__(self) -> str:
        if self.parent_category:
            return f"{self.parent_category.name} > {self.name}"
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)


class Product(TimeStampedModel):
    """Generic base product model without hardcoded apparel/electronics columns."""

    name = models.CharField(max_length=255)
    slug = models.SlugField(max_length=255, unique=True, db_index=True)
    sku = models.CharField(max_length=100, unique=True, db_index=True)
    description = models.TextField(blank=True)
    short_description = models.CharField(max_length=500, blank=True)
    base_price = models.DecimalField(max_digits=12, decimal_places=2)
    sale_price = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    currency = models.CharField(max_length=3, default="USD")
    brand = models.CharField(max_length=150, blank=True, db_index=True)
    category = models.ForeignKey(
        Category,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="products",
    )
    status = models.CharField(
        max_length=20,
        choices=ProductStatus.CHOICES,
        default=ProductStatus.DRAFT,
        db_index=True,
    )
    is_featured = models.BooleanField(default=False, db_index=True)

    class Meta:
        verbose_name = "Product"
        verbose_name_plural = "Products"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.name} ({self.sku})"

    @property
    def effective_price(self):
        """Returns sale_price if set and lower than base_price, else base_price."""
        if self.sale_price is not None and self.sale_price < self.base_price:
            return self.sale_price
        return self.base_price

    @property
    def is_active(self) -> bool:
        return self.status == ProductStatus.ACTIVE


class ProductImage(TimeStampedModel):
    """Media assets attached to a product."""

    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name="images",
    )
    image = models.ImageField(upload_to="products/")
    alt_text = models.CharField(max_length=255, blank=True)
    position = models.PositiveIntegerField(default=0)
    is_primary = models.BooleanField(default=False)

    class Meta:
        verbose_name = "Product Image"
        verbose_name_plural = "Product Images"
        ordering = ["position", "created_at"]

    def __str__(self) -> str:
        return f"Image for {self.product.name} ({'Primary' if self.is_primary else 'Pos ' + str(self.position)})"


class ProductAttribute(TimeStampedModel):
    """Generic attribute definition (e.g. Size, Color, Storage, RAM, Material, Processor)."""

    name = models.CharField(max_length=100)
    code = models.SlugField(max_length=100, unique=True, db_index=True)
    description = models.TextField(blank=True)

    class Meta:
        verbose_name = "Product Attribute"
        verbose_name_plural = "Product Attributes"
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name

    def save(self, *args, **kwargs):
        if not self.code:
            self.code = slugify(self.name)
        super().save(*args, **kwargs)


class ProductAttributeValue(TimeStampedModel):
    """Concrete value for an attribute (e.g. 'Large', '256GB', 'Midnight Black', '16GB')."""

    attribute = models.ForeignKey(
        ProductAttribute,
        on_delete=models.CASCADE,
        related_name="values",
    )
    value = models.CharField(max_length=100)
    display_value = models.CharField(
        max_length=100,
        blank=True,
        help_text="Optional display label or hex color code (e.g. #FFFFFF)",
    )
    position = models.PositiveIntegerField(default=0)

    class Meta:
        verbose_name = "Product Attribute Value"
        verbose_name_plural = "Product Attribute Values"
        unique_together = ("attribute", "value")
        ordering = ["position", "value"]

    def __str__(self) -> str:
        return f"{self.attribute.name}: {self.value}"


class ProductVariant(TimeStampedModel):
    """Distinct purchasable SKU variant with specific attribute combinations."""

    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name="variants",
    )
    sku = models.CharField(max_length=100, unique=True, db_index=True)
    name = models.CharField(
        max_length=255,
        blank=True,
        help_text="Human-readable variant label, e.g. 'Large / Blue' or '256GB / Silver'",
    )
    base_price = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Optional price override. If omitted, product base_price applies.",
    )
    sale_price = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Optional sale price override.",
    )
    is_active = models.BooleanField(default=True, db_index=True)
    position = models.PositiveIntegerField(default=0)

    class Meta:
        verbose_name = "Product Variant"
        verbose_name_plural = "Product Variants"
        ordering = ["position", "created_at"]

    def __str__(self) -> str:
        return f"{self.product.name} - {self.name or self.sku}"

    @property
    def effective_price(self):
        """Resolves variant price override or falls back to product price."""
        if self.sale_price is not None:
            return self.sale_price
        if self.base_price is not None:
            return self.base_price
        return self.product.effective_price


class VariantAttributeValue(TimeStampedModel):
    """M2M mapping between a variant and concrete attribute values."""

    variant = models.ForeignKey(
        ProductVariant,
        on_delete=models.CASCADE,
        related_name="attribute_values",
    )
    attribute_value = models.ForeignKey(
        ProductAttributeValue,
        on_delete=models.CASCADE,
        related_name="variant_associations",
    )

    class Meta:
        verbose_name = "Variant Attribute Value"
        verbose_name_plural = "Variant Attribute Values"
        unique_together = ("variant", "attribute_value")

    def __str__(self) -> str:
        return f"{self.variant.sku} -> {self.attribute_value}"
