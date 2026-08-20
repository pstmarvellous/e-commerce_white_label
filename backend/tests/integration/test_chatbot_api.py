from decimal import Decimal

import pytest
from rest_framework import status
from rest_framework.test import APIClient

from apps.accounts.services import register_user
from apps.authorization.constants import RoleCode
from apps.authorization.services import assign_role_to_user, sync_default_roles_and_permissions
from apps.catalog.constants import ProductStatus
from apps.catalog.services import create_category, create_product
from apps.chatbot.constants import TicketStatus


@pytest.fixture
def auth_roles():
    sync_default_roles_and_permissions()


@pytest.fixture
def store_admin_user(auth_roles):
    user, _, _ = register_user(email="admin_chat_api@example.com", password="AdminPassword123!")
    assign_role_to_user(user=user, role_code=RoleCode.STORE_ADMIN)
    return user


@pytest.fixture
def customer_user(auth_roles):
    user, _, _ = register_user(email="cust_chat_api@example.com", password="CustomerPassword123!")
    assign_role_to_user(user=user, role_code=RoleCode.CUSTOMER)
    return user


@pytest.fixture
def catalog_product(db):
    cat = create_category(name="Backpacks")
    prod = create_product(
        name="Hiking Backpack 40L",
        sku="HBP-40",
        base_price=Decimal("89.99"),
        category_id=str(cat.id),
        status=ProductStatus.ACTIVE,
    )
    return prod


@pytest.mark.django_db
def test_chat_session_creation_and_messaging_api(customer_user, catalog_product):
    client = APIClient()
    client.force_authenticate(user=customer_user)

    # 1. Create / Resume session
    session_res = client.post(
        "/api/v1/chatbot/sessions/",
        {"session_key": "client_session_token_123"},
        format="json",
    )
    assert session_res.status_code == status.HTTP_200_OK
    session_id = session_res.json()["session"]["id"]

    # 2. Send message searching for products
    msg_res = client.post(
        f"/api/v1/chatbot/sessions/{session_id}/messages/send/",
        {"content": "Can you search for a backpack?"},
        format="json",
    )
    assert msg_res.status_code == status.HTTP_200_OK
    assert "Hiking Backpack 40L" in msg_res.json()["reply"]["content"]

    # 3. Retrieve conversation history
    history_res = client.get(f"/api/v1/chatbot/sessions/{session_id}/messages/")
    assert history_res.status_code == status.HTTP_200_OK
    assert len(history_res.json()["messages"]) >= 2


@pytest.mark.django_db
def test_chat_escalate_to_human_api(customer_user):
    client = APIClient()
    client.force_authenticate(user=customer_user)

    session_res = client.post("/api/v1/chatbot/sessions/", {}, format="json")
    session_id = session_res.json()["session"]["id"]

    # Escalate
    escalate_res = client.post(
        f"/api/v1/chatbot/sessions/{session_id}/escalate/",
        {
            "subject": "Need custom billing invoice",
            "description": "Please generate a tax invoice with company VAT registration.",
            "priority": "HIGH",
        },
        format="json",
    )
    assert escalate_res.status_code == status.HTTP_201_CREATED
    ticket_data = escalate_res.json()["ticket"]
    assert ticket_data["ticket_number"].startswith("TKT-")
    assert ticket_data["status"] == TicketStatus.OPEN


@pytest.mark.django_db
def test_admin_support_tickets_list_and_patch_api(store_admin_user, customer_user):
    client = APIClient()
    client.force_authenticate(user=customer_user)

    session_res = client.post("/api/v1/chatbot/sessions/", {}, format="json")
    session_id = session_res.json()["session"]["id"]

    escalate_res = client.post(
        f"/api/v1/chatbot/sessions/{session_id}/escalate/",
        {"subject": "Refund clarification", "description": "Need return label."},
        format="json",
    )
    ticket_id = escalate_res.json()["ticket"]["id"]

    # Admin client
    admin_client = APIClient()
    admin_client.force_authenticate(user=store_admin_user)

    # 1. Admin lists tickets
    list_res = admin_client.get("/api/v1/chatbot/admin/tickets/")
    assert list_res.status_code == status.HTTP_200_OK
    assert list_res.json()["data"]["count"] == 1

    # 2. Admin patches ticket resolution
    patch_res = admin_client.patch(
        f"/api/v1/chatbot/admin/tickets/{ticket_id}/",
        {
            "status": TicketStatus.RESOLVED,
            "resolution_notes": "Return shipping label generated and emailed to customer.",
        },
        format="json",
    )
    assert patch_res.status_code == status.HTTP_200_OK
    assert patch_res.json()["ticket"]["status"] == TicketStatus.RESOLVED


@pytest.mark.django_db
def test_admin_ticket_authorization_protection(customer_user):
    client = APIClient()

    # Unauthenticated rejected
    unauth = client.get("/api/v1/chatbot/admin/tickets/")
    assert unauth.status_code in [status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN]

    # Customer forbidden
    client.force_authenticate(user=customer_user)
    forbidden = client.get("/api/v1/chatbot/admin/tickets/")
    assert forbidden.status_code == status.HTTP_403_FORBIDDEN
