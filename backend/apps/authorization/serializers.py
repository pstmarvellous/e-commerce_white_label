from rest_framework import serializers

from .constants import RoleCode
from .models import Permission, Role, UserRole


class PermissionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Permission
        fields = ("id", "code", "name", "description")


class RoleSerializer(serializers.ModelSerializer):
    permissions = PermissionSerializer(many=True, read_only=True)

    class Meta:
        model = Role
        fields = ("id", "code", "name", "description", "permissions")


class UserRoleSerializer(serializers.ModelSerializer):
    role = RoleSerializer(read_only=True)

    class Meta:
        model = UserRole
        fields = ("id", "user", "role", "created_at")


class AssignRoleSerializer(serializers.Serializer):
    role_code = serializers.ChoiceField(choices=RoleCode.CHOICES, required=True)
