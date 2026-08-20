import logging
import threading
import uuid
from collections.abc import Callable

from django.http import HttpRequest, HttpResponse

_thread_locals = threading.local()


def get_current_request_id() -> str | None:
    """Retrieve the correlation Request ID for the current execution thread."""
    return getattr(_thread_locals, "request_id", None)


class RequestIDLogFilter(logging.Filter):
    """Logging filter that injects the correlation request_id into every log record."""

    def filter(self, record: logging.LogRecord) -> bool:
        record.request_id = get_current_request_id() or "-"
        return True


class RequestIDMiddleware:
    """
    Middleware that ensures every incoming HTTP request is assigned a unique
    correlation Request ID (X-Request-ID).

    If the caller provided an X-Request-ID header, it is validated and propagated.
    Otherwise, a new UUID4 string is generated.
    The Request ID is stored in thread-local storage for structured logging and
    returned in the HTTP response headers.
    """

    HEADER_NAME = "HTTP_X_REQUEST_ID"
    RESPONSE_HEADER = "X-Request-ID"

    def __init__(self, get_response: Callable[[HttpRequest], HttpResponse]):
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        request_id = request.META.get(self.HEADER_NAME)
        if not request_id or len(request_id) > 128:
            request_id = str(uuid.uuid4())

        # Set on request object and thread-local context
        request.request_id = request_id
        _thread_locals.request_id = request_id

        try:
            response = self.get_response(request)
        finally:
            # Clean up thread-local state
            _thread_locals.request_id = None

        response[self.RESPONSE_HEADER] = request_id
        return response
