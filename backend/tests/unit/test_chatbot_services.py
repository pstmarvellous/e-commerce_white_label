from decimal import Decimal

import pytest

from apps.accounts.services import register_user
from apps.cart.services import add_to_cart, get_or_create_cart
from apps.catalog.constants import ProductStatus
from apps.catalog.services import (
    create_attribute,
    create_attribute_value,
    create_category,
    create_product,
    create_product_variant,
)
from apps.chatbot.constants import (
    ChatRole,
    ChatSessionStatus,
    TicketPriority,
    TicketStatus,
)
from apps.chatbot.services import (
    create_support_ticket_from_session,
    get_or_create_chat_session,
    process_user_message,
    update_support_ticket,
)
from apps.chatbot.tools.executor import execute_tool
from apps.delivery.services import create_shipment_for_order
from apps.inventory.services import get_or_create_inventory
from apps.orders.constants import OrderStatus
from apps.orders.services import create_checkout_order, transition_order_status
from apps.payments.constants import PaymentProviderName, PaymentStatus
from apps.payments.models import Payment


@pytest.fixture
def chatbot_test_setup(db):
    user_alice, _, _ = register_user(email="alice_chat@example.com", password="Password123!")
    user_bob, _, _ = register_user(email="bob_chat@example.com", password="Password123!")
    staff_user, _, _ = register_user(email="agent_support@example.com", password="Password123!")
    staff_user.is_staff = True
    staff_user.save()

    cat = create_category(name="Jackets")
    prod = create_product(
        name="Winter Parka Jacket",
        sku="WPJ-01",
        base_price=Decimal("180.00"),
        category_id=str(cat.id),
        status=ProductStatus.ACTIVE,
    )
    attr = create_attribute(name="Size", code="size")
    val_l = create_attribute_value(attribute=attr, value="L")
    var = create_product_variant(
        product=prod,
        sku="WPJ-01-L",
        base_price=Decimal("180.00"),
        attribute_value_ids=[str(val_l.id)],
    )
    get_or_create_inventory(variant=var, quantity=20)

    # Alice's order
    cart, _ = get_or_create_cart(user=user_alice)
    add_to_cart(cart=cart, product_id=str(prod.id), variant_id=str(var.id), quantity=1)
    order_alice = create_checkout_order(
        cart=cart,
        customer_email=user_alice.email,
        shipping_address={
            "full_name": "Alice",
            "phone_number": "+123",
            "street_address_1": "1 Park Way",
            "city": "Boston",
            "state_or_province": "MA",
            "postal_code": "02108",
            "country": "US",
        },
        delivery_option="STANDARD",
        user=user_alice,
    )
    order_alice = transition_order_status(
        order_or_id=order_alice, to_status=OrderStatus.PAYMENT_CONFIRMED
    )
    Payment.objects.create(
        order=order_alice,
        provider=PaymentProviderName.STRIPE,
        reference="pi_alice_123",
        amount=order_alice.total_amount,
        status=PaymentStatus.SUCCEEDED,
    )
    shipment_alice = create_shipment_for_order(order=order_alice)

    session_alice = get_or_create_chat_session(session_key="session_alice_1", user=user_alice)
    session_bob = get_or_create_chat_session(session_key="session_bob_1", user=user_bob)

    return {
        "alice": user_alice,
        "bob": user_bob,
        "staff": staff_user,
        "product": prod,
        "order_alice": order_alice,
        "shipment_alice": shipment_alice,
        "session_alice": session_alice,
        "session_bob": session_bob,
    }


@pytest.mark.django_db
def test_tool_search_products(chatbot_test_setup):
    res = execute_tool(tool_name="search_products", arguments={"query": "Winter"})
    assert res["count"] >= 1
    assert "Winter Parka Jacket" in [p["name"] for p in res["products"]]


@pytest.mark.django_db
def test_tool_get_product_details(chatbot_test_setup):
    prod = chatbot_test_setup["product"]
    res = execute_tool(tool_name="get_product_details", arguments={"product_id_or_slug": prod.slug})
    assert res["name"] == "Winter Parka Jacket"
    assert res["base_price"] == "$180.00"
    assert res["variants_count"] == 1


@pytest.mark.django_db
def test_tool_get_order_status_authorized_owner(chatbot_test_setup):
    alice = chatbot_test_setup["alice"]
    order = chatbot_test_setup["order_alice"]
    session = chatbot_test_setup["session_alice"]

    # Authorized Alice requesting her own order
    res = execute_tool(
        tool_name="get_order_status",
        arguments={"order_number": order.order_number},
        user=alice,
        session=session,
    )
    assert "error" not in res
    assert res["order_number"] == order.order_number
    assert res["status"] == OrderStatus.PAYMENT_CONFIRMED
    assert len(res["items"]) == 1


@pytest.mark.django_db
def test_tool_get_order_status_unauthorized_rejection(chatbot_test_setup):
    bob = chatbot_test_setup["bob"]
    order_alice = chatbot_test_setup["order_alice"]
    session_bob = chatbot_test_setup["session_bob"]

    # Unauthorized Bob attempting to look up Alice's order
    res = execute_tool(
        tool_name="get_order_status",
        arguments={"order_number": order_alice.order_number},
        user=bob,
        session=session_bob,
    )
    assert "error" in res
    assert "Access Denied" in res["error"]


@pytest.mark.django_db
def test_tool_get_shipment_status(chatbot_test_setup):
    shipment = chatbot_test_setup["shipment_alice"]
    res = execute_tool(
        tool_name="get_shipment_status",
        arguments={"tracking_number": shipment.tracking_number},
    )
    assert "error" not in res
    assert res["tracking_number"] == shipment.tracking_number
    assert res["status"] == "PENDING"


@pytest.mark.django_db
def test_tool_get_refund_and_shipping_policies():
    refund_res = execute_tool(tool_name="get_refund_policy", arguments={})
    assert refund_res["refund_window_days"] == 30

    shipping_res = execute_tool(tool_name="get_shipping_policy", arguments={})
    assert len(shipping_res["delivery_methods"]) >= 1


@pytest.mark.django_db
def test_tool_create_support_ticket_and_human_handoff(chatbot_test_setup):
    alice = chatbot_test_setup["alice"]
    session = chatbot_test_setup["session_alice"]

    res = execute_tool(
        tool_name="create_support_ticket",
        arguments={"subject": "Damaged zipper", "description": "Zipper broke after 1 day"},
        user=alice,
        session=session,
    )
    assert "ticket_number" in res
    assert res["status"] == TicketStatus.OPEN

    session.refresh_from_db()
    assert session.status == ChatSessionStatus.HANDED_OFF_TO_HUMAN


@pytest.mark.django_db
def test_process_user_message_end_to_end_tool_cycle(chatbot_test_setup):
    alice = chatbot_test_setup["alice"]
    order = chatbot_test_setup["order_alice"]
    session = chatbot_test_setup["session_alice"]

    # User asks: "What is the status of my order ORD-..."
    msg_reply = process_user_message(
        session=session,
        user_message_text=f"What is the status of my order {order.order_number}?",
        user=alice,
    )
    assert msg_reply.role == ChatRole.ASSISTANT
    assert order.order_number in msg_reply.content
    assert OrderStatus.PAYMENT_CONFIRMED in msg_reply.content

    # Verify message sequence logged in session
    messages = session.messages.all().order_by("created_at")
    roles = [m.role for m in messages]
    assert roles == [ChatRole.USER, ChatRole.ASSISTANT, ChatRole.TOOL, ChatRole.ASSISTANT]


@pytest.mark.django_db
def test_support_ticket_lifecycle(chatbot_test_setup):
    alice = chatbot_test_setup["alice"]
    staff = chatbot_test_setup["staff"]
    session = chatbot_test_setup["session_alice"]

    ticket = create_support_ticket_from_session(
        session=session,
        subject="Missing manual",
        description="Please email the user manual.",
        priority=TicketPriority.LOW,
        user=alice,
    )
    assert ticket.status == TicketStatus.OPEN

    updated = update_support_ticket(
        ticket_or_id=ticket,
        status=TicketStatus.RESOLVED,
        assigned_to=staff,
        resolution_notes="Sent manual via email.",
    )
    assert updated.status == TicketStatus.RESOLVED
    assert updated.assigned_to == staff
    assert updated.resolved_at is not None
