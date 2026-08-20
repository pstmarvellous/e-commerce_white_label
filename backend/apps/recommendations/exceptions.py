from rest_framework import status

from apps.common.exceptions import ApplicationError


class RecommendationContextError(ApplicationError):
    def __init__(self, message: str = "Invalid recommendation context specified."):
        super().__init__(
            message=message,
            code="INVALID_RECOMMENDATION_CONTEXT",
            status_code=status.HTTP_400_BAD_REQUEST,
        )


class InvalidProductError(ApplicationError):
    def __init__(self, message: str = "Product not found or invalid for recommendations."):
        super().__init__(
            message=message,
            code="INVALID_PRODUCT",
            status_code=status.HTTP_404_NOT_FOUND,
        )
