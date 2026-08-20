from abc import ABC, abstractmethod
from typing import Any

from django.db.models import QuerySet

from apps.catalog.models import Product


class BaseRecommendationStrategy(ABC):
    """Abstract interface defining standard recommendation retrieval operations."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Machine-readable strategy identifier."""
        pass

    @property
    @abstractmethod
    def title(self) -> str:
        """User-friendly title for the recommendation carousel or grid."""
        pass

    @abstractmethod
    def get_recommendations(
        self,
        *,
        user: Any | None = None,
        product: Product | None = None,
        cart_product_ids: list[str] | None = None,
        session_id: str = "",
        limit: int = 10,
    ) -> list[Product] | QuerySet[Product]:
        """
        Generate list of recommended active products according to the concrete strategy logic.
        """
        pass
