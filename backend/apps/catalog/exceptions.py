"""Domain-specific exceptions for the product catalog module."""

from rest_framework import status

from apps.common.exceptions import ApplicationError


class CategoryNotFoundError(ApplicationError):
    def __init__(self, message: str = "Category not found."):
        super().__init__(
            message=message,
            code="CATEGORY_NOT_FOUND",
            status_code=status.HTTP_404_NOT_FOUND,
        )


class ProductNotFoundError(ApplicationError):
    def __init__(self, message: str = "Product not found."):
        super().__init__(
            message=message,
            code="PRODUCT_NOT_FOUND",
            status_code=status.HTTP_404_NOT_FOUND,
        )


class ProductVariantNotFoundError(ApplicationError):
    def __init__(self, message: str = "Product variant not found."):
        super().__init__(
            message=message,
            code="VARIANT_NOT_FOUND",
            status_code=status.HTTP_404_NOT_FOUND,
        )


class ProductAttributeNotFoundError(ApplicationError):
    def __init__(self, message: str = "Product attribute not found."):
        super().__init__(
            message=message,
            code="ATTRIBUTE_NOT_FOUND",
            status_code=status.HTTP_404_NOT_FOUND,
        )


class ProductImageNotFoundError(ApplicationError):
    def __init__(self, message: str = "Product image not found."):
        super().__init__(
            message=message,
            code="IMAGE_NOT_FOUND",
            status_code=status.HTTP_404_NOT_FOUND,
        )


class DuplicateVariantCombinationError(ApplicationError):
    def __init__(
        self,
        message: str = "A variant with this exact combination of attribute values already exists for this product.",
    ):
        super().__init__(
            message=message,
            code="DUPLICATE_VARIANT_COMBINATION",
            status_code=status.HTTP_400_BAD_REQUEST,
        )


class DuplicateAttributeInVariantError(ApplicationError):
    def __init__(
        self,
        message: str = "A variant cannot have multiple values for the same attribute.",
    ):
        super().__init__(
            message=message,
            code="DUPLICATE_ATTRIBUTE_IN_VARIANT",
            status_code=status.HTTP_400_BAD_REQUEST,
        )


class InvalidAttributeValueError(ApplicationError):
    def __init__(self, message: str = "Invalid attribute value specified."):
        super().__init__(
            message=message,
            code="INVALID_ATTRIBUTE_VALUE",
            status_code=status.HTTP_400_BAD_REQUEST,
        )
