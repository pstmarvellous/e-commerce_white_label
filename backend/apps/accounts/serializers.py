from rest_framework import serializers

from .models import Address, CustomerProfile, User


class RegisterSerializer(serializers.Serializer):
    email = serializers.EmailField(required=True)
    password = serializers.CharField(required=True, write_only=True, min_length=8)
    first_name = serializers.CharField(required=False, allow_blank=True, default="")
    last_name = serializers.CharField(required=False, allow_blank=True, default="")
    phone_number = serializers.CharField(required=False, allow_blank=True, default="")


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField(required=True)
    password = serializers.CharField(required=True, write_only=True)


class TokenRefreshSerializer(serializers.Serializer):
    refresh = serializers.CharField(required=True)


class LogoutSerializer(serializers.Serializer):
    refresh = serializers.CharField(required=True)


class VerifyEmailSerializer(serializers.Serializer):
    token = serializers.CharField(required=True)


class PasswordResetRequestSerializer(serializers.Serializer):
    email = serializers.EmailField(required=True)


class PasswordResetConfirmSerializer(serializers.Serializer):
    token = serializers.CharField(required=True)
    new_password = serializers.CharField(required=True, write_only=True, min_length=8)


class CustomerProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = CustomerProfile
        fields = ("avatar", "date_of_birth", "default_currency")


class UserProfileSerializer(serializers.ModelSerializer):
    profile = CustomerProfileSerializer(source="customer_profile", read_only=True)
    roles = serializers.SerializerMethodField()
    permissions = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = (
            "id",
            "email",
            "phone_number",
            "first_name",
            "last_name",
            "is_active",
            "is_staff",
            "is_superuser",
            "is_verified",
            "roles",
            "permissions",
            "profile",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "email",
            "is_active",
            "is_staff",
            "is_superuser",
            "is_verified",
            "roles",
            "permissions",
            "created_at",
            "updated_at",
        )

    def get_roles(self, obj) -> list[str]:
        from apps.authorization.selectors import get_user_role_codes

        return sorted(get_user_role_codes(user=obj))

    def get_permissions(self, obj) -> list[str]:
        from apps.authorization.selectors import get_user_permission_codes

        return sorted(get_user_permission_codes(user=obj))


class UserProfileUpdateSerializer(serializers.Serializer):
    first_name = serializers.CharField(required=False, allow_blank=True)
    last_name = serializers.CharField(required=False, allow_blank=True)
    phone_number = serializers.CharField(required=False, allow_blank=True)
    date_of_birth = serializers.DateField(required=False, allow_null=True)
    default_currency = serializers.CharField(required=False, max_length=3)
    avatar = serializers.ImageField(required=False, allow_null=True)


class AddressSerializer(serializers.ModelSerializer):
    class Meta:
        model = Address
        fields = (
            "id",
            "address_type",
            "full_name",
            "phone_number",
            "street_address_1",
            "street_address_2",
            "city",
            "state_or_province",
            "postal_code",
            "country",
            "is_default",
            "created_at",
        )
        read_only_fields = ("id", "created_at")
