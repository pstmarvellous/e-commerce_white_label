"""Exceptions for the inventory domain."""

from rest_framework import status

from apps.common.exceptions import ApplicationError


class InventoryNotFoundError(ApplicationError):
    def __init__(self, message: str = "Inventory record not found."):
        super().__init__(
            message=message,
            code="INVENTORY_NOT_FOUND",
            status_code=status.HTTP_404_NOT_FOUND,
        )


class InsufficientStockError(ApplicationError):
    def __init__(
        self,
        message: str = "Insufficient available inventory to complete this operation.",
    ):
        super().__init__(
            message=message,
            code="INSUFFICIENT_STOCK",
            status_code=status.HTTP_400_BAD_REQUEST,
        )


class InvalidStockOperationError(ApplicationError):
    def __init__(self, message: str = "Invalid stock operation requested."):
        super().__init__(
            message=message,
            code="INVALID_STOCK_OPERATION",
            status_code=status.HTTP_400_BAD_REQUEST,
        )


class ReservationNotFoundError(ApplicationError):
    def __init__(self, message: str = "Inventory reservation was not found."):
        super().__init__(
            message=message,
            code="RESERVATION_NOT_FOUND",
            status_code=status.HTTP_404_NOT_FOUND,
        )


class ReservationAlreadyProcessedError(ApplicationError):
    def __init__(
        self,
        message: str = "This inventory reservation has already been confirmed or released.",
    ):
        super().__init__(
            message=message,
            code="RESERVATION_ALREADY_PROCESSED",
            status_code=status.HTTP_400_BAD_REQUEST,
        )
