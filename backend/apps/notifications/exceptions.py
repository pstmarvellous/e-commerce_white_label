from rest_framework import status

from apps.common.exceptions import ApplicationError


class NotificationNotFoundError(ApplicationError):
    def __init__(self, message: str = "Notification not found."):
        super().__init__(
            message=message,
            code="NOTIFICATION_NOT_FOUND",
            status_code=status.HTTP_404_NOT_FOUND,
        )


class TemplateNotFoundError(ApplicationError):
    def __init__(self, message: str = "Notification template not found."):
        super().__init__(
            message=message,
            code="TEMPLATE_NOT_FOUND",
            status_code=status.HTTP_404_NOT_FOUND,
        )


class NotificationDeliveryError(ApplicationError):
    def __init__(self, message: str = "Notification delivery failed."):
        super().__init__(
            message=message,
            code="NOTIFICATION_DELIVERY_ERROR",
            status_code=status.HTTP_502_BAD_GATEWAY,
        )


class TemplateRenderingError(ApplicationError):
    def __init__(self, message: str = "Template parameter rendering error."):
        super().__init__(
            message=message,
            code="TEMPLATE_RENDERING_ERROR",
            status_code=status.HTTP_400_BAD_REQUEST,
        )
