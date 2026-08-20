from rest_framework import permissions, status
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from .constants import RecommendationStrategyName
from .serializers import (
    ProductViewTrackSerializer,
    RecommendationContextQuerySerializer,
    RecommendationProductSerializer,
    RecommendationSectionSerializer,
)
from .services import (
    get_recommendations_for_context,
    get_strategy_recommendations,
    record_product_view,
)


class TrackProductViewAPIView(APIView):
    """Log customer or guest product view event for recommendation analytics."""

    permission_classes = (permissions.AllowAny,)

    def post(self, request: Request) -> Response:
        serializer = ProductViewTrackSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        record_product_view(
            product_or_id=str(data["product_id"]),
            user=request.user if request.user.is_authenticated else None,
            session_id=data.get("session_id", ""),
        )

        return Response(
            {"success": True, "message": "Product view recorded."},
            status=status.HTTP_200_OK,
        )


class ContextRecommendationsAPIView(APIView):
    """
    Retrieve modular, multi-section recommendations tailored for a specific page context
    (e.g. HOME_PAGE, PRODUCT_PAGE, CART_PAGE).
    """

    permission_classes = (permissions.AllowAny,)

    def get(self, request: Request) -> Response:
        query_serializer = RecommendationContextQuerySerializer(data=request.query_params)
        query_serializer.is_valid(raise_exception=True)
        params = query_serializer.validated_data

        sections = get_recommendations_for_context(
            context=params["context"],
            user=request.user if request.user.is_authenticated else None,
            session_id=params.get("session_id", ""),
            product_or_id=params.get("product_id"),
            cart_product_ids=params.get("cart_product_ids", []),
            limit_per_section=params.get("limit", 10),
        )

        serialized_sections = RecommendationSectionSerializer(sections, many=True).data
        return Response(
            {
                "success": True,
                "context": params["context"],
                "sections": serialized_sections,
            },
            status=status.HTTP_200_OK,
        )


class SimilarProductsAPIView(APIView):
    """Retrieve similar products matching category hierarchy and price proximity."""

    permission_classes = (permissions.AllowAny,)

    def get(self, request: Request, product_id: str) -> Response:
        limit = int(request.query_params.get("limit", 10))
        products = get_strategy_recommendations(
            strategy_name=RecommendationStrategyName.SIMILAR_PRODUCTS,
            product_or_id=str(product_id),
            limit=limit,
        )
        return Response(
            {
                "success": True,
                "products": RecommendationProductSerializer(products, many=True).data,
            },
            status=status.HTTP_200_OK,
        )


class PopularProductsAPIView(APIView):
    """Retrieve top trending and popular products across the store."""

    permission_classes = (permissions.AllowAny,)

    def get(self, request: Request) -> Response:
        limit = int(request.query_params.get("limit", 10))
        products = get_strategy_recommendations(
            strategy_name=RecommendationStrategyName.POPULAR_PRODUCTS,
            limit=limit,
        )
        return Response(
            {
                "success": True,
                "products": RecommendationProductSerializer(products, many=True).data,
            },
            status=status.HTTP_200_OK,
        )


class RecentlyViewedAPIView(APIView):
    """Retrieve recently viewed products for the current visitor or user."""

    permission_classes = (permissions.AllowAny,)

    def get(self, request: Request) -> Response:
        session_id = request.query_params.get("session_id", "")
        limit = int(request.query_params.get("limit", 10))
        products = get_strategy_recommendations(
            strategy_name=RecommendationStrategyName.RECENTLY_VIEWED,
            user=request.user if request.user.is_authenticated else None,
            session_id=session_id,
            limit=limit,
        )
        return Response(
            {
                "success": True,
                "products": RecommendationProductSerializer(products, many=True).data,
            },
            status=status.HTTP_200_OK,
        )
