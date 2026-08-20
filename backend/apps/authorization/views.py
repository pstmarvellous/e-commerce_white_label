from django.contrib.auth import get_user_model
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from .permissions import CanManageStaff
from .selectors import (
    get_all_permissions,
    get_all_roles,
    get_user_roles,
)
from .serializers import (
    AssignRoleSerializer,
    PermissionSerializer,
    RoleSerializer,
    UserRoleSerializer,
)
from .services import (
    assign_role_to_user,
    remove_role_from_user,
)

User = get_user_model()


class RoleListView(APIView):
    """List all available system roles with their permissions."""

    permission_classes = [CanManageStaff]

    def get(self, request):
        roles = get_all_roles()
        serializer = RoleSerializer(roles, many=True)
        return Response(
            {
                "success": True,
                "data": serializer.data,
                "message": "Roles retrieved successfully.",
            },
            status=status.HTTP_200_OK,
        )


class PermissionListView(APIView):
    """List all registered system permissions."""

    permission_classes = [CanManageStaff]

    def get(self, request):
        permissions = get_all_permissions()
        serializer = PermissionSerializer(permissions, many=True)
        return Response(
            {
                "success": True,
                "data": serializer.data,
                "message": "Permissions retrieved successfully.",
            },
            status=status.HTTP_200_OK,
        )


class UserRolesView(APIView):
    """List roles assigned to a user or assign a new role to a user."""

    permission_classes = [CanManageStaff]

    def get(self, request, user_id):
        user = get_object_or_404(User, id=user_id)
        roles = get_user_roles(user=user)
        serializer = RoleSerializer(roles, many=True)
        return Response(
            {
                "success": True,
                "data": serializer.data,
                "message": "User roles retrieved successfully.",
            },
            status=status.HTTP_200_OK,
        )

    def post(self, request, user_id):
        user = get_object_or_404(User, id=user_id)
        serializer = AssignRoleSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user_role = assign_role_to_user(user=user, role_code=serializer.validated_data["role_code"])
        return Response(
            {
                "success": True,
                "data": UserRoleSerializer(user_role).data,
                "message": f"Role '{user_role.role.name}' assigned to user.",
            },
            status=status.HTTP_201_CREATED,
        )


class UserRoleDeleteView(APIView):
    """Remove a specific role assignment from a user."""

    permission_classes = [CanManageStaff]

    def delete(self, request, user_id, role_code):
        user = get_object_or_404(User, id=user_id)
        remove_role_from_user(user=user, role_code=role_code)
        return Response(
            {
                "success": True,
                "data": {},
                "message": f"Role '{role_code}' removed from user.",
            },
            status=status.HTTP_200_OK,
        )
