import logging

from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import exception_handler

logger = logging.getLogger(__name__)


class ApplicationError(Exception):
    """Base application exception for business domain errors."""

    def __init__(
        self,
        message: str,
        code: str = "BAD_REQUEST",
        status_code: int = status.HTTP_400_BAD_REQUEST,
    ):
        super().__init__(message)
        self.message = message
        self.code = code
        self.status_code = status_code


def custom_exception_handler(exc, context):
    """Custom DRF exception handler returning standardized error envelope."""
    response = exception_handler(exc, context)

    if isinstance(exc, ApplicationError):
        return Response(
            {
                "success": False,
                "error": {
                    "code": exc.code,
                    "message": exc.message,
                },
            },
            status=exc.status_code,
        )

    if response is not None:
        error_code = "VALIDATION_ERROR"
        if response.status_code == status.HTTP_401_UNAUTHORIZED:
            error_code = "AUTHENTICATION_FAILED"
        elif response.status_code == status.HTTP_403_FORBIDDEN:
            error_code = "PERMISSION_DENIED"
        elif response.status_code == status.HTTP_404_NOT_FOUND:
            error_code = "NOT_FOUND"

        return Response(
            {
                "success": False,
                "error": {
                    "code": error_code,
                    "message": "An error occurred while processing the request.",
                    "details": response.data,
                },
            },
            status=response.status_code,
        )

    logger.exception("Unhandled server error: %s", exc)
    return Response(
        {
            "success": False,
            "error": {
                "code": "INTERNAL_SERVER_ERROR",
                "message": "A server error occurred. Please try again later.",
            },
        },
        status=status.HTTP_500_INTERNAL_SERVER_ERROR,
    )
