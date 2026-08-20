from decimal import Decimal
from typing import Any

from django.db.models import Case, DecimalField, Q, QuerySet, Value, When

from apps.catalog.constants import ProductStatus
from apps.catalog.models import Product

from ..constants import RecommendationStrategyName
from .base import BaseRecommendationStrategy


class SimilarProductsStrategy(BaseRecommendationStrategy):
    """
    Recommends active products based on shared category, price range, and attributes,
    excluding the source product itself.
    """

    @property
    def name(self) -> str:
        return RecommendationStrategyName.SIMILAR_PRODUCTS

    @property
    def title(self) -> str:
        return "Similar Products"

    def get_recommendations(
        self,
        *,
        user: Any | None = None,
        product: Product | None = None,
        cart_product_ids: list[str] | None = None,
        session_id: str = "",
        limit: int = 10,
    ) -> QuerySet[Product]:
        if not product:
            return Product.objects.none()

        base_price = product.base_price
        min_price = base_price * Decimal("0.60")
        max_price = base_price * Decimal("1.40")

        category = product.category

        # Build candidate queryset of active products excluding source product
        qs = (
            Product.objects.filter(status=ProductStatus.ACTIVE)
            .exclude(id=product.id)
            .select_related("category")
            .prefetch_related("variants", "images")
        )

        # Match same category or price bracket
        match_category_q = Q(category=category) if category else Q()
        match_price_q = Q(base_price__gte=min_price, base_price__lte=max_price)

        # Rank: same category + comparable price = 3, same category = 2, comparable price = 1
        ranked_qs = qs.annotate(
            match_score=Case(
                When(match_category_q & match_price_q, then=Value(3)),
                When(match_category_q, then=Value(2)),
                When(match_price_q, then=Value(1)),
                default=Value(0),
                output_field=DecimalField(),
            )
        ).filter(Q(match_category_q) | Q(match_price_q))

        results = list(ranked_qs.order_by("-match_score", "-created_at")[:limit])

        # If not enough products found, backfill with top active products in category
        if len(results) < limit and category:
            needed = limit - len(results)
            already_ids = [p.id for p in results] + [product.id]
            fallback = list(
                Product.objects.filter(status=ProductStatus.ACTIVE, category=category)
                .exclude(id__in=already_ids)
                .select_related("category")
                .prefetch_related("variants", "images")
                .order_by("-created_at")[:needed]
            )
            results.extend(fallback)

        return results
