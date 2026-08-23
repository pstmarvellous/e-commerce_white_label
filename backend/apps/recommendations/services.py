from datetime import timedelta
from typing import Any

from django.db import transaction
from django.utils import timezone

from apps.catalog.models import Product

from .constants import RecommendationContext
from .exceptions import InvalidProductError, RecommendationContextError
from .models import ProductViewEvent
from .strategies.base import BaseRecommendationStrategy
from .strategies.factory import get_recommendation_strategy, get_strategies_for_context


def _resolve_product_instance(product_or_id: Any) -> Product | None:
    if not product_or_id:
        return None
    if isinstance(product_or_id, Product):
        return product_or_id
    try:
        return (
            Product.objects.select_related("category")
            .prefetch_related("variants", "images")
            .get(id=str(product_or_id))
        )
    except (Product.DoesNotExist, ValueError) as err:
        raise InvalidProductError(f"Product '{product_or_id}' not found.") from err


@transaction.atomic
def record_product_view(
    *,
    product_or_id: Any,
    user: Any | None = None,
    session_id: str = "",
) -> ProductViewEvent:
    """
    Log or refresh a product view timestamp for recently-viewed feeds and popularity scoring.
    """
    product = _resolve_product_instance(product_or_id)
    if not product:
        raise InvalidProductError("Valid product required to record view event.")

    now = timezone.now()
    ten_minutes_ago = now - timedelta(minutes=10)

    # Check if identical view occurred recently to avoid spamming table
    existing = None
    if user and user.is_authenticated:
        existing = ProductViewEvent.objects.filter(
            user=user,
            product=product,
            viewed_at__gte=ten_minutes_ago,
        ).first()
    elif session_id:
        existing = ProductViewEvent.objects.filter(
            session_id=session_id,
            product=product,
            viewed_at__gte=ten_minutes_ago,
        ).first()

    if existing:
        existing.viewed_at = now
        existing.save(update_fields=["viewed_at", "updated_at"])
        return existing

    return ProductViewEvent.objects.create(
        user=user if (user and user.is_authenticated) else None,
        session_id=session_id or "",
        product=product,
        viewed_at=now,
    )


def get_recommendations_for_context(
    *,
    context: str,
    user: Any | None = None,
    session_id: str = "",
    product_or_id: Any | None = None,
    cart_product_ids: list[str] | None = None,
    limit_per_section: int = 10,
) -> list[dict[str, Any]]:
    """
    Generate grouped recommendation sections tailored for specific page display contexts.
    """
    valid_contexts = {c[0] for c in RecommendationContext.CHOICES}
    if context.upper() not in valid_contexts:
        raise RecommendationContextError(
            f"Context '{context}' is invalid. Supported: {', '.join(sorted(valid_contexts))}."
        )

    product = _resolve_product_instance(product_or_id)
    strategies: list[BaseRecommendationStrategy] = get_strategies_for_context(context)

    sections: list[dict[str, Any]] = []

    for strategy in strategies:
        products = strategy.get_recommendations(
            user=user,
            product=product,
            cart_product_ids=cart_product_ids,
            session_id=session_id,
            limit=limit_per_section,
        )

        product_list = list(products)
        if product_list:
            sections.append(
                {
                    "strategy": strategy.name,
                    "title": strategy.title,
                    "products": product_list,
                }
            )

    return sections


def get_strategy_recommendations(
    *,
    strategy_name: str,
    user: Any | None = None,
    session_id: str = "",
    product_or_id: Any | None = None,
    cart_product_ids: list[str] | None = None,
    limit: int = 10,
) -> list[Product]:
    """Execute a single strategy directly."""
    product = _resolve_product_instance(product_or_id)
    strategy = get_recommendation_strategy(strategy_name)
    results = strategy.get_recommendations(
        user=user,
        product=product,
        cart_product_ids=cart_product_ids,
        session_id=session_id,
        limit=limit,
    )
    return list(results)
