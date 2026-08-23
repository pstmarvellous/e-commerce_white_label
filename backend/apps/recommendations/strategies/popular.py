from typing import Any

from django.db.models import Count, QuerySet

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


class PopularProductsStrategy(BaseRecommendationStrategy):
    """
    Ranks products deterministically based on successful completed purchase volume and view signals.
    """

    @property
    def name(self) -> str:
        return RecommendationStrategyName.POPULAR_PRODUCTS

    @property
    def title(self) -> str:
        return "Popular Products"

    def get_recommendations(
        self,
        *,
        user: Any | None = None,
        product: Product | None = None,
        cart_product_ids: list[str] | None = None,
        session_id: str = "",
        limit: int = 10,
    ) -> QuerySet[Product]:
        exclude_ids = [product.id] if product else []

        # Aggregate completed order items count
        popular_sales = (
            OrderItem.objects.filter(
                order__status__in=COMPLETED_ORDER_STATUSES,
                product__status=ProductStatus.ACTIVE,
            )
            .exclude(product_id__in=exclude_ids)
            .values("product_id")
            .annotate(sales_count=Count("id"))
            .order_by("-sales_count")
        )

        ordered_product_ids = [row["product_id"] for row in popular_sales[:limit]]

        if ordered_product_ids:
            products_map = {
                p.id: p
                for p in Product.objects.filter(
                    id__in=ordered_product_ids, status=ProductStatus.ACTIVE
                )
                .select_related("category")
                .prefetch_related("variants", "images")
            }
            ordered_list = [products_map[pid] for pid in ordered_product_ids if pid in products_map]

            if len(ordered_list) < limit:
                needed = limit - len(ordered_list)
                existing_ids = [p.id for p in ordered_list] + exclude_ids
                fallback = (
                    Product.objects.filter(status=ProductStatus.ACTIVE)
                    .exclude(id__in=existing_ids)
                    .select_related("category")
                    .prefetch_related("variants", "images")
                    .order_by("-created_at")[:needed]
                )
                ordered_list.extend(fallback)
            return ordered_list

        # Fallback to recent active products when store has no purchase history yet
        return (
            Product.objects.filter(status=ProductStatus.ACTIVE)
            .exclude(id__in=exclude_ids)
            .select_related("category")
            .prefetch_related("variants", "images")
            .order_by("-created_at")[:limit]
        )
