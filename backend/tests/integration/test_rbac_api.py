import pytest
from rest_framework import status
from rest_framework.response import Response
from rest_framework.test import APIClient, APIRequestFactory, force_authenticate
from rest_framework.views import APIView

from apps.accounts.models import User
from apps.accounts.services import register_user
from apps.authorization.constants import RoleCode
from apps.authorization.permissions import (
    CanManageProducts,
    IsOwnerOrStaff,
    IsStaffMember,
)
from apps.authorization.services import (
    assign_role_to_user,
    sync_default_roles_and_permissions,
)


# Test Views for permission validation
class MockStaffOnlyView(APIView):
    permission_classes = [IsStaffMember]

    def get(self, request):
        return Response({"status": "allowed"})


class MockProductManageView(APIView):
    permission_classes = [CanManageProducts]

    def get(self, request):
        return Response({"action": "view"})

    def post(self, request):
        return Response({"action": "create"})


class MockResource:
    def __init__(self, user):
        self.user = user


class MockResourceDetailView(APIView):
    permission_classes = [IsOwnerOrStaff]

    def get(self, request, resource_user):
        obj = MockResource(user=resource_user)
        self.check_object_permissions(request, obj)
        return Response({"data": "resource_data"})


@pytest.mark.django_db
def test_rbac_unauthenticated_access_denied():
    factory = APIRequestFactory()
    request = factory.get("/api/v1/test/")
    view = MockStaffOnlyView.as_view()
    response = view(request)
    assert response.status_code in [status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN]


@pytest.mark.django_db
def test_customer_cannot_access_staff_view():
    sync_default_roles_and_permissions()
    customer, _, _ = register_user(
        email="regularcustomer@example.com",
        password="SecurePassword123!",
    )
    assign_role_to_user(user=customer, role_code=RoleCode.CUSTOMER)

    factory = APIRequestFactory()
    request = factory.get("/api/v1/test/")
    force_authenticate(request, user=customer)

    view = MockStaffOnlyView.as_view()
    response = view(request)
    assert response.status_code == status.HTTP_403_FORBIDDEN


@pytest.mark.django_db
def test_manager_can_access_staff_view():
    sync_default_roles_and_permissions()
    manager, _, _ = register_user(
        email="manageruser@example.com",
        password="SecurePassword123!",
    )
    assign_role_to_user(user=manager, role_code=RoleCode.MANAGER)

    factory = APIRequestFactory()
    request = factory.get("/api/v1/test/")
    force_authenticate(request, user=manager)

    view = MockStaffOnlyView.as_view()
    response = view(request)
    assert response.status_code == status.HTTP_200_OK


@pytest.mark.django_db
def test_inventory_manager_product_permissions():
    sync_default_roles_and_permissions()
    inv_user, _, _ = register_user(
        email="invmanager@example.com",
        password="SecurePassword123!",
    )
    assign_role_to_user(user=inv_user, role_code=RoleCode.INVENTORY_MANAGER)

    factory = APIRequestFactory()

    # GET products (Allowed)
    get_req = factory.get("/api/v1/products/")
    force_authenticate(get_req, user=inv_user)
    get_resp = MockProductManageView.as_view()(get_req)
    assert get_resp.status_code == status.HTTP_200_OK

    # POST products (Forbidden for INVENTORY_MANAGER)
    post_req = factory.post("/api/v1/products/")
    force_authenticate(post_req, user=inv_user)
    post_resp = MockProductManageView.as_view()(post_req)
    assert post_resp.status_code == status.HTTP_403_FORBIDDEN


@pytest.mark.django_db
def test_store_admin_product_create_permission():
    sync_default_roles_and_permissions()
    admin_user, _, _ = register_user(
        email="storeadmin@example.com",
        password="SecurePassword123!",
    )
    assign_role_to_user(user=admin_user, role_code=RoleCode.STORE_ADMIN)

    factory = APIRequestFactory()
    post_req = factory.post("/api/v1/products/")
    force_authenticate(post_req, user=admin_user)
    post_resp = MockProductManageView.as_view()(post_req)
    assert post_resp.status_code == status.HTTP_200_OK


@pytest.mark.django_db
def test_object_level_ownership_enforcement():
    sync_default_roles_and_permissions()
    user_a, _, _ = register_user(
        email="usera@example.com",
        password="SecurePassword123!",
    )
    user_b, _, _ = register_user(
        email="userb@example.com",
        password="SecurePassword123!",
    )

    factory = APIRequestFactory()

    # User A accessing their own object -> Allowed
    req_a = factory.get("/api/v1/resource/")
    force_authenticate(req_a, user=user_a)
    view_a = MockResourceDetailView.as_view()
    resp_a = view_a(req_a, resource_user=user_a)
    assert resp_a.status_code == status.HTTP_200_OK

    # User B accessing User A's object -> Forbidden
    req_b = factory.get("/api/v1/resource/")
    force_authenticate(req_b, user=user_b)
    view_b = MockResourceDetailView.as_view()
    resp_b = view_b(req_b, resource_user=user_a)
    assert resp_b.status_code == status.HTTP_403_FORBIDDEN


@pytest.mark.django_db
def test_rbac_management_endpoints():
    sync_default_roles_and_permissions()
    superadmin = User.objects.create_superuser(
        email="superadminapi@example.com",
        password="SuperPassword123!",
    )
    target_user, _, _ = register_user(
        email="target@example.com",
        password="SecurePassword123!",
    )

    client = APIClient()
    client.force_authenticate(user=superadmin)

    # 1. List roles
    roles_res = client.get("/api/v1/auth/roles/")
    assert roles_res.status_code == status.HTTP_200_OK
    assert len(roles_res.json()["data"]) >= 5

    # 2. Assign role to target user
    assign_res = client.post(
        f"/api/v1/auth/users/{target_user.id}/roles/",
        {"role_code": RoleCode.MANAGER},
        format="json",
    )
    assert assign_res.status_code == status.HTTP_201_CREATED

    # 3. List target user roles
    user_roles_res = client.get(f"/api/v1/auth/users/{target_user.id}/roles/")
    assert user_roles_res.status_code == status.HTTP_200_OK
    assert user_roles_res.json()["data"][0]["code"] == RoleCode.MANAGER

    # 4. Remove role
    del_res = client.delete(f"/api/v1/auth/users/{target_user.id}/roles/{RoleCode.MANAGER}/")
    assert del_res.status_code == status.HTTP_200_OK
