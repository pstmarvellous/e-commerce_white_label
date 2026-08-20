from rest_framework import status

from apps.common.exceptions import ApplicationError


class ShipmentNotFoundError(ApplicationError):
    def __init__(self, message: str = "Shipment record not found."):
        super().__init__(
            message=message,
            code="SHIPMENT_NOT_FOUND",
            status_code=status.HTTP_404_NOT_FOUND,
        )


class ShipmentValidationError(ApplicationError):
    def __init__(self, message: str = "Shipment validation error."):
        super().__init__(
            message=message,
            code="SHIPMENT_VALIDATION_ERROR",
            status_code=status.HTTP_400_BAD_REQUEST,
        )


class InvalidShipmentStateTransitionError(ApplicationError):
    def __init__(self, message: str = "Invalid shipment state transition."):
        super().__init__(
            message=message,
            code="INVALID_SHIPMENT_STATE_TRANSITION",
            status_code=status.HTTP_400_BAD_REQUEST,
        )


class DeliveryProviderError(ApplicationError):
    def __init__(self, message: str = "Delivery carrier provider error."):
        super().__init__(
            message=message,
            code="DELIVERY_PROVIDER_ERROR",
            status_code=status.HTTP_502_BAD_GATEWAY,
        )
