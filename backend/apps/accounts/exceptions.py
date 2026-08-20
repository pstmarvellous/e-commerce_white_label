from rest_framework import status

from apps.common.exceptions import ApplicationError


class InvalidCredentialsError(ApplicationError):
    def __init__(self, message: str = "Invalid email or password."):
        super().__init__(
            message=message,
            code="INVALID_CREDENTIALS",
            status_code=status.HTTP_401_UNAUTHORIZED,
        )


class AccountInactiveError(ApplicationError):
    def __init__(self, message: str = "Account is disabled or inactive."):
        super().__init__(
            message=message,
            code="ACCOUNT_INACTIVE",
            status_code=status.HTTP_403_FORBIDDEN,
        )


class EmailAlreadyExistsError(ApplicationError):
    def __init__(self, message: str = "An account with this email already exists."):
        super().__init__(
            message=message,
            code="EMAIL_ALREADY_EXISTS",
            status_code=status.HTTP_400_BAD_REQUEST,
        )


class InvalidOrExpiredTokenError(ApplicationError):
    def __init__(self, message: str = "The verification or reset token is invalid or has expired."):
        super().__init__(
            message=message,
            code="INVALID_OR_EXPIRED_TOKEN",
            status_code=status.HTTP_400_BAD_REQUEST,
        )


class PasswordValidationError(ApplicationError):
    def __init__(self, message: str = "Password does not satisfy the security requirements."):
        super().__init__(
            message=message,
            code="INVALID_PASSWORD",
            status_code=status.HTTP_400_BAD_REQUEST,
        )
