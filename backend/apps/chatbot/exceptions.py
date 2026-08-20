from rest_framework import status

from apps.common.exceptions import ApplicationError


class ChatSessionNotFoundError(ApplicationError):
    def __init__(self, message: str = "Chat session not found."):
        super().__init__(
            message=message,
            code="CHAT_SESSION_NOT_FOUND",
            status_code=status.HTTP_404_NOT_FOUND,
        )


class SupportTicketNotFoundError(ApplicationError):
    def __init__(self, message: str = "Support ticket not found."):
        super().__init__(
            message=message,
            code="SUPPORT_TICKET_NOT_FOUND",
            status_code=status.HTTP_404_NOT_FOUND,
        )


class ToolExecutionError(ApplicationError):
    def __init__(self, message: str = "Chatbot tool execution error."):
        super().__init__(
            message=message,
            code="TOOL_EXECUTION_ERROR",
            status_code=status.HTTP_400_BAD_REQUEST,
        )


class UnauthorizedToolAccessError(ApplicationError):
    def __init__(self, message: str = "Access to requested resource is not authorized."):
        super().__init__(
            message=message,
            code="UNAUTHORIZED_TOOL_ACCESS",
            status_code=status.HTTP_403_FORBIDDEN,
        )
