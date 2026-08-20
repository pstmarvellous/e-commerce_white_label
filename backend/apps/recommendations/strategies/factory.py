from ..constants import RecommendationContext, RecommendationStrategyName
from .base import BaseRecommendationStrategy
from .frequently_bought_together import FrequentlyBoughtTogetherStrategy
from .popular import PopularProductsStrategy
from .recently_viewed import RecentlyViewedStrategy
from .similar import SimilarProductsStrategy

_STRATEGIES: dict[str, type[BaseRecommendationStrategy]] = {
    RecommendationStrategyName.SIMILAR_PRODUCTS: SimilarProductsStrategy,
    RecommendationStrategyName.POPULAR_PRODUCTS: PopularProductsStrategy,
    RecommendationStrategyName.RECENTLY_VIEWED: RecentlyViewedStrategy,
    RecommendationStrategyName.FREQUENTLY_BOUGHT_TOGETHER: FrequentlyBoughtTogetherStrategy,
}

_CONTEXT_STRATEGIES: dict[str, list[type[BaseRecommendationStrategy]]] = {
    RecommendationContext.HOME_PAGE: [
        RecentlyViewedStrategy,
        PopularProductsStrategy,
    ],
    RecommendationContext.PRODUCT_PAGE: [
        FrequentlyBoughtTogetherStrategy,
        SimilarProductsStrategy,
        PopularProductsStrategy,
    ],
    RecommendationContext.CART_PAGE: [
        FrequentlyBoughtTogetherStrategy,
        PopularProductsStrategy,
    ],
}


def get_recommendation_strategy(strategy_name: str) -> BaseRecommendationStrategy:
    """Retrieve strategy instance by name."""
    strategy_cls = _STRATEGIES.get(strategy_name.upper())
    if not strategy_cls:
        return PopularProductsStrategy()
    return strategy_cls()


def get_strategies_for_context(context: str) -> list[BaseRecommendationStrategy]:
    """Retrieve ordered list of strategy instances configured for the given display context."""
    strategy_classes = _CONTEXT_STRATEGIES.get(context.upper(), [PopularProductsStrategy])
    return [cls() for cls in strategy_classes]
