from django.urls import path

from .views import (
    AdminAttributeDetailView,
    AdminAttributeListCreateView,
    AdminAttributeValueCreateView,
    AdminCategoryDetailView,
    AdminCategoryListCreateView,
    AdminProductDetailView,
    AdminProductImageDetailView,
    AdminProductImageListCreateView,
    AdminProductListCreateView,
    AdminProductVariantDetailView,
    AdminProductVariantListCreateView,
    PublicAttributeListView,
    PublicCategoryDetailView,
    PublicCategoryListView,
    PublicFeaturedProductListView,
    PublicProductDetailView,
    PublicProductListView,
)

urlpatterns = [
    # ==========================================
    # Public Storefront Endpoints
    # ==========================================
    path("categories/", PublicCategoryListView.as_view(), name="public-category-list"),
    path(
        "categories/<str:identifier>/",
        PublicCategoryDetailView.as_view(),
        name="public-category-detail",
    ),
    path("products/", PublicProductListView.as_view(), name="public-product-list"),
    path(
        "products/featured/",
        PublicFeaturedProductListView.as_view(),
        name="public-product-featured",
    ),
    path(
        "products/<str:identifier>/",
        PublicProductDetailView.as_view(),
        name="public-product-detail",
    ),
    path("attributes/", PublicAttributeListView.as_view(), name="public-attribute-list"),
    # ==========================================
    # Admin Backoffice Endpoints
    # ==========================================
    path(
        "admin/categories/",
        AdminCategoryListCreateView.as_view(),
        name="admin-category-list-create",
    ),
    path(
        "admin/categories/<str:identifier>/",
        AdminCategoryDetailView.as_view(),
        name="admin-category-detail",
    ),
    path(
        "admin/attributes/",
        AdminAttributeListCreateView.as_view(),
        name="admin-attribute-list-create",
    ),
    path(
        "admin/attributes/<str:identifier>/",
        AdminAttributeDetailView.as_view(),
        name="admin-attribute-detail",
    ),
    path(
        "admin/attributes/<str:identifier>/values/",
        AdminAttributeValueCreateView.as_view(),
        name="admin-attribute-value-create",
    ),
    path("admin/products/", AdminProductListCreateView.as_view(), name="admin-product-list-create"),
    path(
        "admin/products/<uuid:product_id>/",
        AdminProductDetailView.as_view(),
        name="admin-product-detail",
    ),
    path(
        "admin/products/<uuid:product_id>/images/",
        AdminProductImageListCreateView.as_view(),
        name="admin-product-image-list-create",
    ),
    path(
        "admin/products/<uuid:product_id>/images/<uuid:image_id>/",
        AdminProductImageDetailView.as_view(),
        name="admin-product-image-detail",
    ),
    path(
        "admin/products/<uuid:product_id>/variants/",
        AdminProductVariantListCreateView.as_view(),
        name="admin-product-variant-list-create",
    ),
    path(
        "admin/products/<uuid:product_id>/variants/<uuid:variant_id>/",
        AdminProductVariantDetailView.as_view(),
        name="admin-product-variant-detail",
    ),
]
