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
from apps.inventory.services import get_or_create_inventory
from apps.orders.constants import OrderStatus
from apps.orders.services import create_checkout_order, transition_order_status
from apps.payments.constants import PaymentProviderName, PaymentStatus
from apps.payments.models import Payment
from apps.refunds.constants import RefundReason, RefundStatus
from apps.refunds.exceptions import (
    InvalidRefundStateTransitionError,
    RefundEligibilityError,
)
from apps.refunds.services import (
    approve_and_process_refund,
    create_refund_request,
    move_refund_to_under_review,
    reject_refund_request,
)


@pytest.fixture
def refund_setup(db):
    user, _, _ = register_user(email="refundee@example.com", password="RefundPassword123!")
    staff, _, _ = register_user(email="staff_refund@example.com", password="StaffPassword123!")
    staff.is_staff = True
    staff.save()

    cat = create_category(name="Shoes")
    prod = create_product(
        name="Sport Sneakers",
        sku="SS-100",
        base_price=Decimal("120.00"),
        category_id=str(cat.id),
        status=ProductStatus.ACTIVE,
    )
    attr = create_attribute(name="Size", code="size")
    val = create_attribute_value(attribute=attr, value="10")
    var = create_product_variant(
        product=prod,
        sku="SS-100-10",
        base_price=Decimal("120.00"),
        attribute_value_ids=[str(val.id)],
    )
    get_or_create_inventory(variant=var, quantity=10)

    cart, _ = get_or_create_cart(user=user)
    add_to_cart(cart=cart, product_id=str(prod.id), variant_id=str(var.id), quantity=1)

    order = create_checkout_order(
        cart=cart,
        customer_email="refundee@example.com",
        shipping_address={
            "full_name": "Refund User",
            "phone_number": "+1234567890",
            "street_address_1": "100 Return Way",
            "city": "Boston",
            "state_or_province": "MA",
            "postal_code": "02108",
            "country": "United States",
        },
        delivery_option="STANDARD",
        user=user,
    )
    # Move order to confirmed and attach successful Payment
    order = transition_order_status(order_or_id=order, to_status=OrderStatus.PAYMENT_CONFIRMED)

    payment = Payment.objects.create(
        order=order,
        provider=PaymentProviderName.STRIPE,
        reference="pi_test_refund_123",
        amount=order.total_amount,  # 125.00 (120 + 5)
        currency="USD",
        status=PaymentStatus.SUCCEEDED,
    )

    return {"user": user, "staff": staff, "order": order, "payment": payment}


@pytest.mark.django_db
def test_successful_refund_request_creation(refund_setup):
    order = refund_setup["order"]
    user = refund_setup["user"]

    refund = create_refund_request(
        order=order,
        requested_amount=Decimal("125.00"),
        reason=RefundReason.SIZE_FIT_ISSUE,
        description="Shoes were too small",
        customer=user,
    )
    assert refund.order == order
    assert refund.customer == user
    assert refund.requested_amount == Decimal("125.00")
    assert refund.status == RefundStatus.REQUESTED
    assert refund.audit_logs.count() == 1
    assert refund.audit_logs.first().action == "CUSTOMER_REQUESTED"


@pytest.mark.django_db
def test_ineligible_refund_on_unpaid_order(refund_setup):
    order = refund_setup["order"]
    user = refund_setup["user"]

    # Delete payment to simulate unpaid state
    refund_setup["payment"].delete()
    order.status = OrderStatus.PAYMENT_PENDING
    order.save()

    with pytest.raises(RefundEligibilityError):
        create_refund_request(
            order=order,
            requested_amount=Decimal("50.00"),
            customer=user,
        )


@pytest.mark.django_db
def test_ineligible_refund_amount_exceeding_paid_amount(refund_setup):
    order = refund_setup["order"]
    user = refund_setup["user"]

    # Requesting $200 when total paid was $125
    with pytest.raises(RefundEligibilityError):
        create_refund_request(
            order=order,
            requested_amount=Decimal("200.00"),
            customer=user,
        )


@pytest.mark.django_db
def test_ineligible_duplicate_active_refund_request(refund_setup):
    order = refund_setup["order"]
    user = refund_setup["user"]

    create_refund_request(order=order, requested_amount=Decimal("50.00"), customer=user)

    # Submitting second request while first is still pending must fail
    with pytest.raises(RefundEligibilityError):
        create_refund_request(order=order, requested_amount=Decimal("50.00"), customer=user)


@pytest.mark.django_db
def test_move_refund_to_under_review(refund_setup):
    order = refund_setup["order"]
    user = refund_setup["user"]
    staff = refund_setup["staff"]

    refund = create_refund_request(order=order, requested_amount=Decimal("60.00"), customer=user)
    assert refund.status == RefundStatus.REQUESTED

    under_review = move_refund_to_under_review(
        refund_request_or_id=refund,
        admin_notes="Checking warehouse return tracking",
        user=staff,
    )
    assert under_review.status == RefundStatus.UNDER_REVIEW
    assert under_review.admin_notes == "Checking warehouse return tracking"
    assert under_review.audit_logs.count() == 2


@pytest.mark.django_db
def test_full_refund_approval_and_payment_disbursement(refund_setup):
    order = refund_setup["order"]
    user = refund_setup["user"]
    staff = refund_setup["staff"]
    payment = refund_setup["payment"]

    refund = create_refund_request(order=order, requested_amount=Decimal("125.00"), customer=user)

    completed_refund = approve_and_process_refund(
        refund_request_or_id=refund,
        approved_amount=Decimal("125.00"),
        admin_notes="Full refund approved",
        user=staff,
    )
    assert completed_refund.status == RefundStatus.COMPLETED
    assert completed_refund.approved_amount == Decimal("125.00")
    assert completed_refund.resolved_at is not None
    assert completed_refund.resolved_by == staff

    # Verify payment record was updated
    payment.refresh_from_db()
    assert payment.status == PaymentStatus.REFUNDED
    assert payment.refunded_amount == Decimal("125.00")
    assert payment.refundable_amount == Decimal("0.00")


@pytest.mark.django_db
def test_partial_refund_approval_and_remaining_balance(refund_setup):
    order = refund_setup["order"]
    user = refund_setup["user"]
    staff = refund_setup["staff"]
    payment = refund_setup["payment"]

    refund = create_refund_request(order=order, requested_amount=Decimal("125.00"), customer=user)

    # Approve partial amount ($50.00)
    completed_refund = approve_and_process_refund(
        refund_request_or_id=refund,
        approved_amount=Decimal("50.00"),
        admin_notes="Partial restocking fee deducted",
        user=staff,
    )
    assert completed_refund.status == RefundStatus.COMPLETED
    assert completed_refund.approved_amount == Decimal("50.00")

    payment.refresh_from_db()
    assert payment.status == PaymentStatus.PARTIALLY_REFUNDED
    assert payment.refunded_amount == Decimal("50.00")
    assert payment.refundable_amount == Decimal("75.00")


@pytest.mark.django_db
def test_refund_rejection_flow_and_audit_logs(refund_setup):
    order = refund_setup["order"]
    user = refund_setup["user"]
    staff = refund_setup["staff"]

    refund = create_refund_request(order=order, requested_amount=Decimal("125.00"), customer=user)

    rejected = reject_refund_request(
        refund_request_or_id=refund,
        rejection_reason="Item returned in damaged/worn condition",
        admin_notes="Photos show item had tags removed and was heavily worn",
        user=staff,
    )
    assert rejected.status == RefundStatus.REJECTED
    assert rejected.rejection_reason == "Item returned in damaged/worn condition"
    assert rejected.resolved_at is not None

    # Cannot approve an already rejected refund
    with pytest.raises(InvalidRefundStateTransitionError):
        approve_and_process_refund(refund_request_or_id=rejected, user=staff)
