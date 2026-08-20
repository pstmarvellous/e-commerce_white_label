"""Exceptions for the payment domain."""

from rest_framework import status

from apps.common.exceptions import ApplicationError


class PaymentNotFoundError(ApplicationError):
    def __init__(self, message: str = "Payment record not found."):
        super().__init__(
            message=message,
            code="PAYMENT_NOT_FOUND",
            status_code=status.HTTP_404_NOT_FOUND,
        )


class PaymentValidationError(ApplicationError):
    def __init__(self, message: str = "Payment verification failed."):
        super().__init__(
            message=message,
            code="PAYMENT_VALIDATION_ERROR",
            status_code=status.HTTP_400_BAD_REQUEST,
        )


class PaymentProviderError(ApplicationError):
    def __init__(self, message: str = "Payment provider error."):
        super().__init__(
            message=message,
            code="PAYMENT_PROVIDER_ERROR",
            status_code=status.HTTP_502_BAD_GATEWAY,
        )


class InvalidWebhookSignatureError(ApplicationError):
    def __init__(self, message: str = "Invalid webhook cryptographic signature."):
        super().__init__(
            message=message,
            code="INVALID_WEBHOOK_SIGNATURE",
            status_code=status.HTTP_400_BAD_REQUEST,
        )


class PaymentAlreadyProcessedError(ApplicationError):
    def __init__(self, message: str = "This payment has already been processed."):
        super().__init__(
            message=message,
            code="PAYMENT_ALREADY_PROCESSED",
            status_code=status.HTTP_400_BAD_REQUEST,
        )


class PaymentNotEligibleError(ApplicationError):
    def __init__(self, message: str = "Order is not eligible for this payment method."):
        super().__init__(
            message=message,
            code="PAYMENT_NOT_ELIGIBLE",
            status_code=status.HTTP_400_BAD_REQUEST,
        )
