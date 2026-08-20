from django.contrib import admin

from .models import (
    Category,
    Product,
    ProductAttribute,
    ProductAttributeValue,
    ProductImage,
    ProductVariant,
    VariantAttributeValue,
)


class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 1


class VariantAttributeValueInline(admin.TabularInline):
    model = VariantAttributeValue
    extra = 1


class ProductVariantInline(admin.StackedInline):
    model = ProductVariant
    extra = 0


class ProductAttributeValueInline(admin.TabularInline):
    model = ProductAttributeValue
    extra = 2


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "parent_category", "is_active", "created_at")
    list_filter = ("is_active", "parent_category")
    search_fields = ("name", "slug", "description")
    prepopulated_fields = {"slug": ("name",)}


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "sku",
        "category",
        "base_price",
        "sale_price",
        "status",
        "is_featured",
        "created_at",
    )
    list_filter = ("status", "is_featured", "category", "brand")
    search_fields = ("name", "sku", "brand", "description")
    prepopulated_fields = {"slug": ("name",)}
    inlines = [ProductImageInline, ProductVariantInline]


@admin.register(ProductAttribute)
class ProductAttributeAdmin(admin.ModelAdmin):
    list_display = ("name", "code", "created_at")
    search_fields = ("name", "code")
    prepopulated_fields = {"code": ("name",)}
    inlines = [ProductAttributeValueInline]


@admin.register(ProductAttributeValue)
class ProductAttributeValueAdmin(admin.ModelAdmin):
    list_display = ("attribute", "value", "display_value", "position")
    list_filter = ("attribute",)
    search_fields = ("value", "display_value", "attribute__name")


@admin.register(ProductVariant)
class ProductVariantAdmin(admin.ModelAdmin):
    list_display = ("sku", "product", "name", "base_price", "sale_price", "is_active")
    list_filter = ("is_active", "product")
    search_fields = ("sku", "name", "product__name")
    inlines = [VariantAttributeValueInline]


@admin.register(ProductImage)
class ProductImageAdmin(admin.ModelAdmin):
    list_display = ("product", "alt_text", "position", "is_primary", "created_at")
    list_filter = ("is_primary",)
    search_fields = ("product__name", "alt_text")
