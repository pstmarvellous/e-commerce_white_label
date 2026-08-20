from rest_framework import status

from apps.common.exceptions import ApplicationError


class RefundRequestNotFoundError(ApplicationError):
    def __init__(self, message: str = "Refund request record not found."):
        super().__init__(
            message=message,
            code="REFUND_REQUEST_NOT_FOUND",
            status_code=status.HTTP_404_NOT_FOUND,
        )


class RefundEligibilityError(ApplicationError):
    def __init__(self, message: str = "Order is not eligible for refund."):
        super().__init__(
            message=message,
            code="REFUND_ELIGIBILITY_ERROR",
            status_code=status.HTTP_400_BAD_REQUEST,
        )


class InvalidRefundStateTransitionError(ApplicationError):
    def __init__(self, message: str = "Invalid refund state transition."):
        super().__init__(
            message=message,
            code="INVALID_REFUND_STATE_TRANSITION",
            status_code=status.HTTP_400_BAD_REQUEST,
        )


class RefundProcessingError(ApplicationError):
    def __init__(self, message: str = "Refund payment processing failed."):
        super().__init__(
            message=message,
            code="REFUND_PROCESSING_ERROR",
            status_code=status.HTTP_502_BAD_GATEWAY,
        )
