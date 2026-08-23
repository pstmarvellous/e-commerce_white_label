from rest_framework import status
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.authorization.permissions import CanManageProducts
from apps.common.pagination import StandardResultsSetPagination

from .constants import ProductStatus
from .selectors import (
    get_active_categories_tree,
    get_attribute_by_id_or_code,
    get_categories_list,
    get_category_by_id_or_slug,
    get_product_by_id,
    get_product_detail,
    get_variant_by_id,
    list_attributes_with_values,
    list_products,
)
from .serializers import (
    CategoryAdminCreateUpdateSerializer,
    CategorySerializer,
    ProductAdminCreateSerializer,
    ProductAdminUpdateSerializer,
    ProductAttributeAdminCreateUpdateSerializer,
    ProductAttributeSerializer,
    ProductAttributeValueAdminCreateUpdateSerializer,
    ProductAttributeValueSerializer,
    ProductDetailSerializer,
    ProductFilterQuerySerializer,
    ProductImageCreateSerializer,
    ProductImageSerializer,
    ProductListSerializer,
    ProductVariantAdminCreateSerializer,
    ProductVariantAdminUpdateSerializer,
    ProductVariantSerializer,
)
from .services import (
    add_product_image,
    create_attribute,
    create_attribute_value,
    create_category,
    create_product,
    create_product_variant,
    delete_category,
    delete_product,
    delete_product_image,
    delete_product_variant,
    update_attribute,
    update_category,
    update_product,
    update_product_variant,
)

# ==========================================
# PUBLIC STOREFRONT VIEWS
# ==========================================


class PublicCategoryListView(APIView):
    """List active categories tree or flat listing for storefront navigation."""

    permission_classes = (AllowAny,)

    def get(self, request: Request) -> Response:
        tree = request.query_params.get("tree", "true").lower() == "true"
        if tree:
            categories = get_active_categories_tree()
        else:
            categories = get_categories_list(is_active=True)
        serializer = CategorySerializer(categories, many=True, context={"request": request})
        return Response({"success": True, "data": serializer.data})


class PublicCategoryDetailView(APIView):
    """Retrieve details for a single active category by slug or UUID."""

    permission_classes = (AllowAny,)

    def get(self, request: Request, identifier: str) -> Response:
        category = get_category_by_id_or_slug(identifier=identifier, is_active=True)
        serializer = CategorySerializer(category, context={"request": request})
        return Response({"success": True, "data": serializer.data})


class PublicProductListView(APIView):
    """List active storefront products with filtering, search, sorting, and pagination."""

    permission_classes = (AllowAny,)
    pagination_class = StandardResultsSetPagination

    def get(self, request: Request) -> Response:
        filter_serializer = ProductFilterQuerySerializer(data=request.query_params)
        filter_serializer.is_valid(raise_exception=True)
        data = filter_serializer.validated_data

        attr_val_ids = request.query_params.getlist("attribute_value_ids") or data.get(
            "attribute_value_ids"
        )

        products = list_products(
            category_slug_or_id=data.get("category"),
            brand=data.get("brand"),
            min_price=data.get("min_price"),
            max_price=data.get("max_price"),
            is_featured=data.get("is_featured"),
            status=ProductStatus.ACTIVE,
            search_query=data.get("search"),
            sort_by=data.get("sort_by"),
            attribute_value_ids=attr_val_ids,
        )

        paginator = self.pagination_class()
        page = paginator.paginate_queryset(products, request)
        serializer = ProductListSerializer(page, many=True, context={"request": request})
        return paginator.get_paginated_response(serializer.data)


class PublicFeaturedProductListView(APIView):
    """List featured active products for storefront homepage."""

    permission_classes = (AllowAny,)

    def get(self, request: Request) -> Response:
        products = list_products(is_featured=True, status=ProductStatus.ACTIVE)[:10]
        serializer = ProductListSerializer(products, many=True, context={"request": request})
        return Response({"success": True, "data": serializer.data})


class PublicProductDetailView(APIView):
    """Retrieve full product details including variants, attributes, and images."""

    permission_classes = (AllowAny,)

    def get(self, request: Request, identifier: str) -> Response:
        product = get_product_detail(identifier=identifier, status=ProductStatus.ACTIVE)
        serializer = ProductDetailSerializer(product, context={"request": request})
        return Response({"success": True, "data": serializer.data})


class PublicAttributeListView(APIView):
    """Retrieve all product attributes and available filter values."""

    permission_classes = (AllowAny,)

    def get(self, request: Request) -> Response:
        attributes = list_attributes_with_values()
        serializer = ProductAttributeSerializer(attributes, many=True)
        return Response({"success": True, "data": serializer.data})


# ==========================================
# ADMIN BACKEND MANAGEMENT VIEWS
# ==========================================


class AdminCategoryListCreateView(APIView):
    """Admin endpoint to list all categories or create a new category."""

    permission_classes = (CanManageProducts,)
    parser_classes = (JSONParser, MultiPartParser, FormParser)

    def get(self, request: Request) -> Response:
        categories = get_categories_list(is_active=None)
        serializer = CategorySerializer(categories, many=True, context={"request": request})
        return Response({"success": True, "data": serializer.data})

    def post(self, request: Request) -> Response:
        serializer = CategoryAdminCreateUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        category = create_category(
            name=data["name"],
            slug=data.get("slug"),
            description=data.get("description", ""),
            image=data.get("image"),
            parent_category_id=str(data["parent_category_id"])
            if data.get("parent_category_id")
            else None,
            is_active=data.get("is_active", True),
        )
        return Response(
            {
                "success": True,
                "message": "Category created successfully.",
                "data": CategorySerializer(category, context={"request": request}).data,
            },
            status=status.HTTP_201_CREATED,
        )


class AdminCategoryDetailView(APIView):
    """Admin endpoint to retrieve, update or delete a category."""

    permission_classes = (CanManageProducts,)
    parser_classes = (JSONParser, MultiPartParser, FormParser)

    def get(self, request: Request, identifier: str) -> Response:
        category = get_category_by_id_or_slug(identifier=identifier, is_active=None)
        serializer = CategorySerializer(category, context={"request": request})
        return Response({"success": True, "data": serializer.data})

    def patch(self, request: Request, identifier: str) -> Response:
        category = get_category_by_id_or_slug(identifier=identifier, is_active=None)
        serializer = CategoryAdminCreateUpdateSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        parent_id = str(data["parent_category_id"]) if data.get("parent_category_id") else None
        clear_parent = "parent_category_id" in data and data["parent_category_id"] is None

        updated = update_category(
            category=category,
            name=data.get("name"),
            slug=data.get("slug"),
            description=data.get("description"),
            image=data.get("image"),
            parent_category_id=parent_id,
            is_active=data.get("is_active"),
            clear_parent=clear_parent,
        )
        return Response(
            {
                "success": True,
                "message": "Category updated successfully.",
                "data": CategorySerializer(updated, context={"request": request}).data,
            }
        )

    def delete(self, request: Request, identifier: str) -> Response:
        category = get_category_by_id_or_slug(identifier=identifier, is_active=None)
        delete_category(category=category)
        return Response(
            {"success": True, "message": "Category deleted successfully."},
            status=status.HTTP_200_OK,
        )


class AdminAttributeListCreateView(APIView):
    """Admin endpoint to list all attributes or create a new attribute."""

    permission_classes = (CanManageProducts,)

    def get(self, request: Request) -> Response:
        attributes = list_attributes_with_values()
        serializer = ProductAttributeSerializer(attributes, many=True)
        return Response({"success": True, "data": serializer.data})

    def post(self, request: Request) -> Response:
        serializer = ProductAttributeAdminCreateUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        attribute = create_attribute(
            name=data["name"],
            code=data.get("code"),
            description=data.get("description", ""),
        )
        return Response(
            {
                "success": True,
                "message": "Attribute created successfully.",
                "data": ProductAttributeSerializer(attribute).data,
            },
            status=status.HTTP_201_CREATED,
        )


class AdminAttributeDetailView(APIView):
    """Admin endpoint to retrieve, update or delete an attribute."""

    permission_classes = (CanManageProducts,)

    def get(self, request: Request, identifier: str) -> Response:
        attribute = get_attribute_by_id_or_code(identifier=identifier)
        return Response({"success": True, "data": ProductAttributeSerializer(attribute).data})

    def patch(self, request: Request, identifier: str) -> Response:
        attribute = get_attribute_by_id_or_code(identifier=identifier)
        serializer = ProductAttributeAdminCreateUpdateSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        updated = update_attribute(
            attribute=attribute,
            name=data.get("name"),
            code=data.get("code"),
            description=data.get("description"),
        )
        return Response(
            {
                "success": True,
                "message": "Attribute updated successfully.",
                "data": ProductAttributeSerializer(updated).data,
            }
        )

    def delete(self, request: Request, identifier: str) -> Response:
        attribute = get_attribute_by_id_or_code(identifier=identifier)
        attribute.delete()
        return Response({"success": True, "message": "Attribute deleted successfully."})


class AdminAttributeValueCreateView(APIView):
    """Admin endpoint to add values to an attribute."""

    permission_classes = (CanManageProducts,)

    def post(self, request: Request, identifier: str) -> Response:
        attribute = get_attribute_by_id_or_code(identifier=identifier)
        serializer = ProductAttributeValueAdminCreateUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        value_obj = create_attribute_value(
            attribute=attribute,
            value=data["value"],
            display_value=data.get("display_value", ""),
            position=data.get("position", 0),
        )
        return Response(
            {
                "success": True,
                "message": "Attribute value created successfully.",
                "data": ProductAttributeValueSerializer(value_obj).data,
            },
            status=status.HTTP_201_CREATED,
        )


class AdminProductListCreateView(APIView):
    """Admin endpoint to list all products (any status) or create a new product."""

    permission_classes = (CanManageProducts,)
    pagination_class = StandardResultsSetPagination

    def get(self, request: Request) -> Response:
        filter_serializer = ProductFilterQuerySerializer(data=request.query_params)
        filter_serializer.is_valid(raise_exception=True)
        data = filter_serializer.validated_data

        status_filter = request.query_params.get("status", None)

        products = list_products(
            category_slug_or_id=data.get("category"),
            brand=data.get("brand"),
            min_price=data.get("min_price"),
            max_price=data.get("max_price"),
            is_featured=data.get("is_featured"),
            status=status_filter,
            search_query=data.get("search"),
            sort_by=data.get("sort_by"),
        )

        paginator = self.pagination_class()
        page = paginator.paginate_queryset(products, request)
        serializer = ProductListSerializer(page, many=True, context={"request": request})
        return paginator.get_paginated_response(serializer.data)

    def post(self, request: Request) -> Response:
        serializer = ProductAdminCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        product = create_product(
            name=data["name"],
            sku=data["sku"],
            base_price=data["base_price"],
            sale_price=data.get("sale_price"),
            slug=data.get("slug"),
            description=data.get("description", ""),
            short_description=data.get("short_description", ""),
            currency=data.get("currency", "USD"),
            brand=data.get("brand", ""),
            category_id=str(data["category_id"]) if data.get("category_id") else None,
            status=data.get("status", ProductStatus.DRAFT),
            is_featured=data.get("is_featured", False),
        )
        return Response(
            {
                "success": True,
                "message": "Product created successfully.",
                "data": ProductDetailSerializer(product, context={"request": request}).data,
            },
            status=status.HTTP_201_CREATED,
        )


class AdminProductDetailView(APIView):
    """Admin endpoint to retrieve, update or delete/archive a product."""

    permission_classes = (CanManageProducts,)

    def get(self, request: Request, product_id: str) -> Response:
        product = get_product_detail(identifier=product_id, status=None)
        serializer = ProductDetailSerializer(product, context={"request": request})
        return Response({"success": True, "data": serializer.data})

    def patch(self, request: Request, product_id: str) -> Response:
        product = get_product_by_id(product_id=product_id)
        serializer = ProductAdminUpdateSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        category_id = str(data["category_id"]) if data.get("category_id") else None
        clear_category = "category_id" in data and data["category_id"] is None
        clear_sale_price = "sale_price" in data and data["sale_price"] is None

        updated = update_product(
            product=product,
            name=data.get("name"),
            slug=data.get("slug"),
            sku=data.get("sku"),
            base_price=data.get("base_price"),
            sale_price=data.get("sale_price"),
            clear_sale_price=clear_sale_price,
            description=data.get("description"),
            short_description=data.get("short_description"),
            currency=data.get("currency"),
            brand=data.get("brand"),
            category_id=category_id,
            clear_category=clear_category,
            status=data.get("status"),
            is_featured=data.get("is_featured"),
        )
        return Response(
            {
                "success": True,
                "message": "Product updated successfully.",
                "data": ProductDetailSerializer(updated, context={"request": request}).data,
            }
        )

    def delete(self, request: Request, product_id: str) -> Response:
        product = get_product_by_id(product_id=product_id)
        soft = request.query_params.get("hard", "false").lower() != "true"
        delete_product(product=product, soft=soft)
        msg = "Product archived successfully." if soft else "Product permanently deleted."
        return Response({"success": True, "message": msg}, status=status.HTTP_200_OK)


class AdminProductImageListCreateView(APIView):
    """Admin endpoint to add images to a product."""

    permission_classes = (CanManageProducts,)
    parser_classes = (MultiPartParser, FormParser)

    def post(self, request: Request, product_id: str) -> Response:
        product = get_product_by_id(product_id=product_id)
        serializer = ProductImageCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        image_obj = add_product_image(
            product=product,
            image=data["image"],
            alt_text=data.get("alt_text", ""),
            position=data.get("position", 0),
            is_primary=data.get("is_primary", False),
        )
        return Response(
            {
                "success": True,
                "message": "Image uploaded successfully.",
                "data": ProductImageSerializer(image_obj, context={"request": request}).data,
            },
            status=status.HTTP_201_CREATED,
        )


class AdminProductImageDetailView(APIView):
    """Admin endpoint to delete an image from a product."""

    permission_classes = (CanManageProducts,)

    def delete(self, request: Request, product_id: str, image_id: str) -> Response:
        product = get_product_by_id(product_id=product_id)
        delete_product_image(product=product, image_id=image_id)
        return Response({"success": True, "message": "Image deleted successfully."})


class AdminProductVariantListCreateView(APIView):
    """Admin endpoint to list variants or create a new variant for a product."""

    permission_classes = (CanManageProducts,)

    def get(self, request: Request, product_id: str) -> Response:
        product = get_product_by_id(product_id=product_id)
        variants = product.variants.all().prefetch_related(
            "attribute_values__attribute_value__attribute"
        )
        serializer = ProductVariantSerializer(variants, many=True)
        return Response({"success": True, "data": serializer.data})

    def post(self, request: Request, product_id: str) -> Response:
        product = get_product_by_id(product_id=product_id)
        serializer = ProductVariantAdminCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        variant = create_product_variant(
            product=product,
            sku=data["sku"],
            attribute_value_ids=[str(i) for i in data["attribute_value_ids"]],
            name=data.get("name", ""),
            base_price=data.get("base_price"),
            sale_price=data.get("sale_price"),
            is_active=data.get("is_active", True),
            position=data.get("position", 0),
        )
        return Response(
            {
                "success": True,
                "message": "Variant created successfully.",
                "data": ProductVariantSerializer(variant).data,
            },
            status=status.HTTP_201_CREATED,
        )


class AdminProductVariantDetailView(APIView):
    """Admin endpoint to retrieve, update or delete a product variant."""

    permission_classes = (CanManageProducts,)

    def get(self, request: Request, product_id: str, variant_id: str) -> Response:
        variant = get_variant_by_id(variant_id=variant_id)
        return Response({"success": True, "data": ProductVariantSerializer(variant).data})

    def patch(self, request: Request, product_id: str, variant_id: str) -> Response:
        variant = get_variant_by_id(variant_id=variant_id)
        serializer = ProductVariantAdminUpdateSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        attr_ids = (
            [str(i) for i in data["attribute_value_ids"]] if "attribute_value_ids" in data else None
        )
        clear_base_price = "base_price" in data and data["base_price"] is None
        clear_sale_price = "sale_price" in data and data["sale_price"] is None

        updated = update_product_variant(
            variant=variant,
            sku=data.get("sku"),
            name=data.get("name"),
            base_price=data.get("base_price"),
            clear_base_price=clear_base_price,
            sale_price=data.get("sale_price"),
            clear_sale_price=clear_sale_price,
            is_active=data.get("is_active"),
            position=data.get("position"),
            attribute_value_ids=attr_ids,
        )
        return Response(
            {
                "success": True,
                "message": "Variant updated successfully.",
                "data": ProductVariantSerializer(updated).data,
            }
        )

    def delete(self, request: Request, product_id: str, variant_id: str) -> Response:
        variant = get_variant_by_id(variant_id=variant_id)
        delete_product_variant(variant=variant)
        return Response({"success": True, "message": "Variant deleted successfully."})
