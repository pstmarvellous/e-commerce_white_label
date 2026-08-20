from typing import Any

from django.db.models import Count

from apps.catalog.constants import ProductStatus
from apps.catalog.models import Product
from apps.orders.constants import OrderStatus
from apps.orders.models import OrderItem

from ..constants import RecommendationStrategyName
from .base import BaseRecommendationStrategy

COMPLETED_ORDER_STATUSES = [
    OrderStatus.PAYMENT_CONFIRMED,
    OrderStatus.PROCESSING,
    OrderStatus.PACKED,
    OrderStatus.SHIPPED,
    OrderStatus.OUT_FOR_DELIVERY,
    OrderStatus.DELIVERED,
]


class FrequentlyBoughtTogetherStrategy(BaseRecommendationStrategy):
    """
    Derives bundle recommendations from completed order co-occurrence patterns.
    """

    @property
    def name(self) -> str:
        return RecommendationStrategyName.FREQUENTLY_BOUGHT_TOGETHER

    @property
    def title(self) -> str:
        return "Frequently Bought Together"

    def get_recommendations(
        self,
        *,
        user: Any | None = None,
        product: Product | None = None,
        cart_product_ids: list[str] | None = None,
        session_id: str = "",
        limit: int = 10,
    ) -> list[Product]:
        source_product_ids = []
        if product:
            source_product_ids.append(str(product.id))
        if cart_product_ids:
            source_product_ids.extend([str(pid) for pid in cart_product_ids])

        if not source_product_ids:
            return []

        # Find orders that contained any of the source products
        matching_order_ids = (
            OrderItem.objects.filter(
                order__status__in=COMPLETED_ORDER_STATUSES,
                product_id__in=source_product_ids,
            )
            .values_list("order_id", flat=True)
            .distinct()
        )

        if not matching_order_ids:
            return []

        # Find items in those same orders, excluding the source products
        co_purchases = (
            OrderItem.objects.filter(
                order_id__in=matching_order_ids,
                product__status=ProductStatus.ACTIVE,
            )
            .exclude(product_id__in=source_product_ids)
            .values("product_id")
            .annotate(freq=Count("id"))
            .order_by("-freq")
        )

        target_ids = [row["product_id"] for row in co_purchases[:limit]]
        if not target_ids:
            return []

        products_map = {
            p.id: p
            for p in Product.objects.filter(id__in=target_ids, status=ProductStatus.ACTIVE)
            .select_related("category")
            .prefetch_related("variants", "images")
        }

        return [products_map[pid] for pid in target_ids if pid in products_map]
