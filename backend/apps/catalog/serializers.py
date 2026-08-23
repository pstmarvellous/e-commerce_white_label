from rest_framework import serializers

from .constants import ProductSortOption, ProductStatus
from .models import (
    Category,
    Product,
    ProductAttribute,
    ProductAttributeValue,
    ProductImage,
    ProductVariant,
    VariantAttributeValue,
)

# ==========================================
# CATEGORY SERIALIZERS
# ==========================================


class SubCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ("id", "name", "slug", "description", "image", "is_active")


class CategorySerializer(serializers.ModelSerializer):
    children = SubCategorySerializer(many=True, read_only=True)
    parent_category_name = serializers.CharField(
        source="parent_category.name", read_only=True, default=None
    )

    class Meta:
        model = Category
        fields = (
            "id",
            "name",
            "slug",
            "description",
            "image",
            "parent_category",
            "parent_category_name",
            "is_active",
            "children",
            "created_at",
            "updated_at",
        )


class CategoryAdminCreateUpdateSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=255, required=True)
    slug = serializers.SlugField(max_length=255, required=False, allow_blank=True)
    description = serializers.CharField(required=False, allow_blank=True, default="")
    image = serializers.ImageField(required=False, allow_null=True)
    parent_category_id = serializers.UUIDField(required=False, allow_null=True)
    is_active = serializers.BooleanField(required=False, default=True)


# ==========================================
# ATTRIBUTE & VALUE SERIALIZERS
# ==========================================


class ProductAttributeValueSerializer(serializers.ModelSerializer):
    attribute_name = serializers.CharField(source="attribute.name", read_only=True)
    attribute_code = serializers.CharField(source="attribute.code", read_only=True)

    class Meta:
        model = ProductAttributeValue
        fields = (
            "id",
            "attribute",
            "attribute_name",
            "attribute_code",
            "value",
            "display_value",
            "position",
            "created_at",
        )
        read_only_fields = ("id", "created_at")


class ProductAttributeSerializer(serializers.ModelSerializer):
    values = ProductAttributeValueSerializer(many=True, read_only=True)

    class Meta:
        model = ProductAttribute
        fields = ("id", "name", "code", "description", "values", "created_at", "updated_at")
        read_only_fields = ("id", "created_at", "updated_at")


class ProductAttributeAdminCreateUpdateSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=100, required=True)
    code = serializers.SlugField(max_length=100, required=False, allow_blank=True)
    description = serializers.CharField(required=False, allow_blank=True, default="")


class ProductAttributeValueAdminCreateUpdateSerializer(serializers.Serializer):
    value = serializers.CharField(max_length=100, required=True)
    display_value = serializers.CharField(
        max_length=100, required=False, allow_blank=True, default=""
    )
    position = serializers.IntegerField(required=False, default=0)


# ==========================================
# IMAGE SERIALIZERS
# ==========================================


class ProductImageSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductImage
        fields = ("id", "image", "alt_text", "position", "is_primary", "created_at")
        read_only_fields = ("id", "created_at")


class ProductImageCreateSerializer(serializers.Serializer):
    image = serializers.ImageField(required=True)
    alt_text = serializers.CharField(max_length=255, required=False, allow_blank=True, default="")
    position = serializers.IntegerField(required=False, default=0)
    is_primary = serializers.BooleanField(required=False, default=False)


# ==========================================
# VARIANT SERIALIZERS
# ==========================================


class VariantAttributeValueDetailSerializer(serializers.ModelSerializer):
    attribute_id = serializers.UUIDField(source="attribute_value.attribute.id", read_only=True)
    attribute_name = serializers.CharField(source="attribute_value.attribute.name", read_only=True)
    attribute_code = serializers.CharField(source="attribute_value.attribute.code", read_only=True)
    value_id = serializers.UUIDField(source="attribute_value.id", read_only=True)
    value = serializers.CharField(source="attribute_value.value", read_only=True)
    display_value = serializers.CharField(source="attribute_value.display_value", read_only=True)

    class Meta:
        model = VariantAttributeValue
        fields = (
            "attribute_id",
            "attribute_name",
            "attribute_code",
            "value_id",
            "value",
            "display_value",
        )


class ProductVariantSerializer(serializers.ModelSerializer):
    attributes = VariantAttributeValueDetailSerializer(
        source="attribute_values", many=True, read_only=True
    )
    effective_price = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)

    class Meta:
        model = ProductVariant
        fields = (
            "id",
            "sku",
            "name",
            "base_price",
            "sale_price",
            "effective_price",
            "is_active",
            "position",
            "attributes",
            "created_at",
            "updated_at",
        )


class ProductVariantAdminCreateSerializer(serializers.Serializer):
    sku = serializers.CharField(max_length=100, required=True)
    attribute_value_ids = serializers.ListField(
        child=serializers.UUIDField(), required=True, min_length=1
    )
    name = serializers.CharField(max_length=255, required=False, allow_blank=True, default="")
    base_price = serializers.DecimalField(
        max_digits=12, decimal_places=2, required=False, allow_null=True
    )
    sale_price = serializers.DecimalField(
        max_digits=12, decimal_places=2, required=False, allow_null=True
    )
    is_active = serializers.BooleanField(required=False, default=True)
    position = serializers.IntegerField(required=False, default=0)


class ProductVariantAdminUpdateSerializer(serializers.Serializer):
    sku = serializers.CharField(max_length=100, required=False)
    attribute_value_ids = serializers.ListField(
        child=serializers.UUIDField(), required=False, min_length=1
    )
    name = serializers.CharField(max_length=255, required=False, allow_blank=True)
    base_price = serializers.DecimalField(
        max_digits=12, decimal_places=2, required=False, allow_null=True
    )
    sale_price = serializers.DecimalField(
        max_digits=12, decimal_places=2, required=False, allow_null=True
    )
    is_active = serializers.BooleanField(required=False)
    position = serializers.IntegerField(required=False)


# ==========================================
# PRODUCT SERIALIZERS
# ==========================================


class ProductListSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source="category.name", read_only=True, default=None)
    category_slug = serializers.CharField(source="category.slug", read_only=True, default=None)
    primary_image = serializers.SerializerMethodField()
    effective_price = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)
    has_variants = serializers.SerializerMethodField()

    class Meta:
        model = Product
        fields = (
            "id",
            "name",
            "slug",
            "sku",
            "short_description",
            "base_price",
            "sale_price",
            "effective_price",
            "currency",
            "brand",
            "category_name",
            "category_slug",
            "status",
            "is_featured",
            "primary_image",
            "has_variants",
            "created_at",
        )

    def get_primary_image(self, obj: Product):
        images = getattr(obj, "images", None)
        if images:
            img_list = list(images.all())
            for img in img_list:
                if img.is_primary:
                    request = self.context.get("request")
                    if img.image and hasattr(img.image, "url"):
                        return (
                            request.build_absolute_uri(img.image.url) if request else img.image.url
                        )
                    return None
            if img_list:
                first = img_list[0]
                request = self.context.get("request")
                if first.image and hasattr(first.image, "url"):
                    return (
                        request.build_absolute_uri(first.image.url) if request else first.image.url
                    )
        return None

    def get_has_variants(self, obj: Product) -> bool:
        variants = getattr(obj, "variants", None)
        if variants is not None:
            return len(variants.all()) > 0
        return obj.variants.exists()


class ProductDetailSerializer(serializers.ModelSerializer):
    category = CategorySerializer(read_only=True)
    images = ProductImageSerializer(many=True, read_only=True)
    variants = ProductVariantSerializer(many=True, read_only=True)
    effective_price = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)

    class Meta:
        model = Product
        fields = (
            "id",
            "name",
            "slug",
            "sku",
            "description",
            "short_description",
            "base_price",
            "sale_price",
            "effective_price",
            "currency",
            "brand",
            "category",
            "status",
            "is_featured",
            "images",
            "variants",
            "created_at",
            "updated_at",
        )


class ProductAdminCreateSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=255, required=True)
    sku = serializers.CharField(max_length=100, required=True)
    base_price = serializers.DecimalField(max_digits=12, decimal_places=2, required=True)
    sale_price = serializers.DecimalField(
        max_digits=12, decimal_places=2, required=False, allow_null=True
    )
    slug = serializers.SlugField(max_length=255, required=False, allow_blank=True)
    description = serializers.CharField(required=False, allow_blank=True, default="")
    short_description = serializers.CharField(
        max_length=500, required=False, allow_blank=True, default=""
    )
    currency = serializers.CharField(max_length=3, required=False, default="USD")
    brand = serializers.CharField(max_length=150, required=False, allow_blank=True, default="")
    category_id = serializers.UUIDField(required=False, allow_null=True)
    status = serializers.ChoiceField(
        choices=ProductStatus.CHOICES, required=False, default=ProductStatus.DRAFT
    )
    is_featured = serializers.BooleanField(required=False, default=False)


class ProductAdminUpdateSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=255, required=False)
    sku = serializers.CharField(max_length=100, required=False)
    base_price = serializers.DecimalField(max_digits=12, decimal_places=2, required=False)
    sale_price = serializers.DecimalField(
        max_digits=12, decimal_places=2, required=False, allow_null=True
    )
    slug = serializers.SlugField(max_length=255, required=False, allow_blank=True)
    description = serializers.CharField(required=False, allow_blank=True)
    short_description = serializers.CharField(max_length=500, required=False, allow_blank=True)
    currency = serializers.CharField(max_length=3, required=False)
    brand = serializers.CharField(max_length=150, required=False, allow_blank=True)
    category_id = serializers.UUIDField(required=False, allow_null=True)
    status = serializers.ChoiceField(choices=ProductStatus.CHOICES, required=False)
    is_featured = serializers.BooleanField(required=False)


class ProductFilterQuerySerializer(serializers.Serializer):
    category = serializers.CharField(required=False, help_text="Category ID or Slug")
    brand = serializers.CharField(required=False)
    min_price = serializers.DecimalField(required=False, max_digits=12, decimal_places=2)
    max_price = serializers.DecimalField(required=False, max_digits=12, decimal_places=2)
    is_featured = serializers.BooleanField(required=False, allow_null=True, default=None)
    search = serializers.CharField(required=False)
    sort_by = serializers.ChoiceField(choices=ProductSortOption.CHOICES, required=False)
    attribute_value_ids = serializers.ListField(child=serializers.UUIDField(), required=False)
