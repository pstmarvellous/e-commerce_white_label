from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import InvalidToken, TokenError
from rest_framework_simplejwt.tokens import RefreshToken

from .serializers import (
    LoginSerializer,
    LogoutSerializer,
    PasswordResetConfirmSerializer,
    PasswordResetRequestSerializer,
    RegisterSerializer,
    TokenRefreshSerializer,
    UserProfileSerializer,
    UserProfileUpdateSerializer,
    VerifyEmailSerializer,
)
from .services import (
    authenticate_user,
    confirm_password_reset,
    register_user,
    request_password_reset,
    revoke_refresh_token,
    update_user_profile,
    verify_email,
)


class RegisterView(APIView):
    """Register a new customer account."""

    permission_classes = [AllowAny]

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user, tokens, verification_token = register_user(**serializer.validated_data)
        user_data = UserProfileSerializer(user).data

        return Response(
            {
                "success": True,
                "data": {
                    "user": user_data,
                    "tokens": tokens,
                    "verification_token": verification_token.token,
                },
                "message": "Registration successful. Please verify your email.",
            },
            status=status.HTTP_201_CREATED,
        )


class LoginView(APIView):
    """Authenticate with email and password."""

    permission_classes = [AllowAny]

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user, tokens = authenticate_user(**serializer.validated_data)
        user_data = UserProfileSerializer(user).data

        return Response(
            {
                "success": True,
                "data": {
                    "user": user_data,
                    "tokens": tokens,
                },
                "message": "Login successful.",
            },
            status=status.HTTP_200_OK,
        )


class TokenRefreshView(APIView):
    """Obtain a new access token and rotate refresh token."""

    permission_classes = [AllowAny]

    def post(self, request):
        serializer = TokenRefreshSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            refresh = RefreshToken(serializer.validated_data["refresh"])
            data = {
                "access": str(refresh.access_token),
                "refresh": str(refresh),
            }
            # Token rotation
            refresh.set_jti()
            refresh.set_exp()
            refresh.set_iat()
            data["refresh"] = str(refresh)
        except (TokenError, InvalidToken) as e:
            return Response(
                {
                    "success": False,
                    "error": {
                        "code": "INVALID_TOKEN",
                        "message": str(e),
                    },
                },
                status=status.HTTP_401_UNAUTHORIZED,
            )

        return Response(
            {
                "success": True,
                "data": data,
                "message": "Token refreshed successfully.",
            },
            status=status.HTTP_200_OK,
        )


class LogoutView(APIView):
    """Revoke/blacklist refresh token on logout."""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = LogoutSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            revoke_refresh_token(refresh_token=serializer.validated_data["refresh"])
        except Exception:
            return Response(
                {
                    "success": False,
                    "error": {
                        "code": "LOGOUT_FAILED",
                        "message": "Invalid token or already logged out.",
                    },
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response(
            {
                "success": True,
                "data": {},
                "message": "Logged out successfully.",
            },
            status=status.HTTP_200_OK,
        )


class VerifyEmailView(APIView):
    """Verify customer email using token."""

    permission_classes = [AllowAny]

    def post(self, request):
        serializer = VerifyEmailSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user = verify_email(token=serializer.validated_data["token"])
        user_data = UserProfileSerializer(user).data

        return Response(
            {
                "success": True,
                "data": {"user": user_data},
                "message": "Email verified successfully.",
            },
            status=status.HTTP_200_OK,
        )


class PasswordResetRequestView(APIView):
    """Initiate password reset request (enumeration-resistant)."""

    permission_classes = [AllowAny]

    def post(self, request):
        serializer = PasswordResetRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        request_password_reset(email=serializer.validated_data["email"])

        return Response(
            {
                "success": True,
                "data": {},
                "message": "If an account with this email exists, a password reset link has been sent.",
            },
            status=status.HTTP_200_OK,
        )


class PasswordResetConfirmView(APIView):
    """Set new password using reset token."""

    permission_classes = [AllowAny]

    def post(self, request):
        serializer = PasswordResetConfirmSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        confirm_password_reset(**serializer.validated_data)

        return Response(
            {
                "success": True,
                "data": {},
                "message": "Password has been successfully reset. You can now login with your new password.",
            },
            status=status.HTTP_200_OK,
        )


class ProfileView(APIView):
    """Retrieve and update authenticated user profile."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        serializer = UserProfileSerializer(request.user)
        return Response(
            {
                "success": True,
                "data": serializer.data,
                "message": "User profile retrieved successfully.",
            },
            status=status.HTTP_200_OK,
        )

    def patch(self, request):
        serializer = UserProfileUpdateSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)

        updated_user = update_user_profile(user=request.user, **serializer.validated_data)
        data = UserProfileSerializer(updated_user).data

        return Response(
            {
                "success": True,
                "data": data,
                "message": "Profile updated successfully.",
            },
            status=status.HTTP_200_OK,
        )
