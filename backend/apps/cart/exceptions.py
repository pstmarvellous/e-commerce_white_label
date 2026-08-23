"""Exceptions for the shopping cart domain."""

from rest_framework import status

from apps.common.exceptions import ApplicationError


class CartNotFoundError(ApplicationError):
    def __init__(self, message: str = "Cart was not found."):
        super().__init__(
            message=message,
            code="CART_NOT_FOUND",
            status_code=status.HTTP_404_NOT_FOUND,
        )


class CartItemNotFoundError(ApplicationError):
    def __init__(self, message: str = "Cart item was not found."):
        super().__init__(
            message=message,
            code="CART_ITEM_NOT_FOUND",
            status_code=status.HTTP_404_NOT_FOUND,
        )


class InvalidCartOperationError(ApplicationError):
    def __init__(self, message: str = "Invalid cart operation."):
        super().__init__(
            message=message,
            code="INVALID_CART_OPERATION",
            status_code=status.HTTP_400_BAD_REQUEST,
        )


class ItemUnavailableError(ApplicationError):
    def __init__(
        self, message: str = "One or more items in the cart are unavailable or out of stock."
    ):
        super().__init__(
            message=message,
            code="ITEM_UNAVAILABLE",
            status_code=status.HTTP_400_BAD_REQUEST,
        )


class InvalidVariantForProductError(ApplicationError):
    def __init__(self, message: str = "The selected variant does not belong to this product."):
        super().__init__(
            message=message,
            code="INVALID_VARIANT_FOR_PRODUCT",
            status_code=status.HTTP_400_BAD_REQUEST,
        )
