from typing import Any

from django.db.models import Q

from apps.catalog.constants import ProductStatus
from apps.catalog.models import Product

from ..constants import RecommendationStrategyName
from ..models import ProductViewEvent
from .base import BaseRecommendationStrategy


class RecentlyViewedStrategy(BaseRecommendationStrategy):
    """
    Retrieves recently viewed active products for authenticated users or guest visitor sessions.
    """

    @property
    def name(self) -> str:
        return RecommendationStrategyName.RECENTLY_VIEWED

    @property
    def title(self) -> str:
        return "Recently Viewed"

    def get_recommendations(
        self,
        *,
        user: Any | None = None,
        product: Product | None = None,
        cart_product_ids: list[str] | None = None,
        session_id: str = "",
        limit: int = 10,
    ) -> list[Product]:
        if not user and not session_id:
            return []

        q_filter = Q(user=user) if (user and user.is_authenticated) else Q(session_id=session_id)

        events_qs = (
            ProductViewEvent.objects.filter(q_filter, product__status=ProductStatus.ACTIVE)
            .order_by("-viewed_at")
            .values_list("product_id", flat=True)
        )

        exclude_id = product.id if product else None
        seen_ids = set()
        ordered_ids: list[Any] = []

        for pid in events_qs:
            if pid != exclude_id and pid not in seen_ids:
                seen_ids.add(pid)
                ordered_ids.append(pid)
            if len(ordered_ids) >= limit:
                break

        if not ordered_ids:
            return []

        products_map = {
            p.id: p
            for p in Product.objects.filter(id__in=ordered_ids, status=ProductStatus.ACTIVE)
            .select_related("category")
            .prefetch_related("variants", "images")
        }

        return [products_map[pid] for pid in ordered_ids if pid in products_map]
