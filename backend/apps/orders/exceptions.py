"""Exceptions for checkout and order management."""

from rest_framework import status

from apps.common.exceptions import ApplicationError


class OrderNotFoundError(ApplicationError):
    def __init__(self, message: str = "Order not found."):
        super().__init__(
            message=message,
            code="ORDER_NOT_FOUND",
            status_code=status.HTTP_404_NOT_FOUND,
        )


class InvalidOrderStateTransitionError(ApplicationError):
    def __init__(self, from_status: str, to_status: str):
        super().__init__(
            message=f"Illegal order state transition from '{from_status}' to '{to_status}'.",
            code="INVALID_ORDER_STATE_TRANSITION",
            status_code=status.HTTP_400_BAD_REQUEST,
        )


class OrderCancellationError(ApplicationError):
    def __init__(self, message: str = "This order cannot be cancelled in its current state."):
        super().__init__(
            message=message,
            code="ORDER_CANCELLATION_ERROR",
            status_code=status.HTTP_400_BAD_REQUEST,
        )


class CheckoutValidationError(ApplicationError):
    def __init__(self, message: str = "Checkout validation failed."):
        super().__init__(
            message=message,
            code="CHECKOUT_VALIDATION_ERROR",
            status_code=status.HTTP_400_BAD_REQUEST,
        )
