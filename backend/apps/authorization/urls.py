from django.urls import path

from .views import (
    PermissionListView,
    RoleListView,
    UserRoleDeleteView,
    UserRolesView,
)

urlpatterns = [
    path("roles/", RoleListView.as_view(), name="rbac-roles-list"),
    path("permissions/", PermissionListView.as_view(), name="rbac-permissions-list"),
    path("users/<uuid:user_id>/roles/", UserRolesView.as_view(), name="rbac-user-roles"),
    path(
        "users/<uuid:user_id>/roles/<str:role_code>/",
        UserRoleDeleteView.as_view(),
        name="rbac-user-role-delete",
    ),
]
