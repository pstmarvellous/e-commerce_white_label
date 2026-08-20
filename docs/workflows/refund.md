# Refund Management & RMA Workflow

## 1. Overview

The refund domain in `apps.refunds` handles customer-initiated return requests, eligibility validation, administrative review and decisioning, and automatic gateway payment disbursement through the provider-agnostic payment architecture.

---

## 2. Customer & Administrative Refund Flow

```mermaid
sequenceDiagram
    autonumber
    actor Customer
    participant RefundAPI as POST /api/v1/refunds/requests/create/
    participant Eligibility as apps.refunds.services
    participant Admin as Staff / Store Admin
    participant Payments as apps.payments.services
    participant Gateway as Payment Gateway (Stripe/Paystack)
    participant DB as PostgreSQL (Tx)

    Customer->>RefundAPI: Submit refund request (order_id, amount, reason)
    RefundAPI->>Eligibility: validate_refund_eligibility(order, requested_amount)
    alt Ineligible (Unpaid / Window Expired / Amount Exceeded)
        Eligibility-->>RefundAPI: RefundEligibilityError
        RefundAPI-->>Customer: 400 Bad Request
    else Eligible
        RefundAPI->>DB: Insert RefundRequest (status=REQUESTED)
        RefundAPI->>DB: Insert RefundAuditLog (action=CUSTOMER_REQUESTED)
        RefundAPI-->>Customer: 201 Created
    end

    Admin->>RefundAPI: Move to Under Review (admin_notes)
    RefundAPI->>DB: Update RefundRequest (status=UNDER_REVIEW)

    alt Admin Rejects
        Admin->>RefundAPI: POST /requests/{id}/reject/ (rejection_reason)
        RefundAPI->>DB: Update RefundRequest (status=REJECTED)
        RefundAPI->>DB: Log RefundAuditLog (action=REFUND_REJECTED)
    else Admin Approves
        Admin->>RefundAPI: POST /requests/{id}/approve/ (approved_amount)
        RefundAPI->>Payments: refund_order_payment(payment, amount)
        Payments->>Gateway: Disburse refund to customer card/account
        Payments->>DB: Update Payment (refunded_amount, status=REFUNDED / PARTIALLY_REFUNDED)
        RefundAPI->>DB: Update RefundRequest (status=COMPLETED, resolved_at=now)
        RefundAPI->>DB: Log RefundAuditLog (action=APPROVED_AND_DISBURSED)
    end
```

---

## 3. Configurable Eligibility Validation Rules

1. **Order State:** Order must be confirmed, fulfilled, or delivered (`PAYMENT_CONFIRMED`, `PROCESSING`, `PACKED`, `SHIPPED`, `OUT_FOR_DELIVERY`, `DELIVERED`).
2. **Refund Window:** Orders must fall within `REFUND_WINDOW_DAYS` (default 30 days) from purchase/fulfillment.
3. **Confirmed Payment Required:** Order must have a `SUCCEEDED` payment record.
4. **Refundable Amount Ceiling:** `requested_amount <= payment.refundable_amount`.
5. **No Duplicate Pending Requests:** Active requests in `REQUESTED`, `UNDER_REVIEW`, `APPROVED`, or `PROCESSING` prevent creating duplicate conflicting claims.

---

## 4. Provider-Agnostic Payment Integration

The refund service never invokes Stripe or Paystack directly. It executes `apps.payments.services.refund_order_payment`, ensuring complete decoupling and supporting all past and future payment gateways seamlessly.

---

## 5. REST API Reference

### 5.1 Customer Endpoints
- `POST /api/v1/refunds/requests/create/`: Submit return/refund claim.
- `GET /api/v1/refunds/requests/`: List authenticated customer's claims.
- `GET /api/v1/refunds/requests/<refund_id>/`: View status and timeline.

### 5.2 Admin Endpoints (`CanManageOrders` Permission)
- `GET /api/v1/refunds/admin/requests/`: List and filter all refund claims.
- `GET /api/v1/refunds/admin/requests/<refund_id>/`: Full detail with complete audit log.
- `POST /api/v1/refunds/admin/requests/<refund_id>/review/`: Move claim to `UNDER_REVIEW`.
- `POST /api/v1/refunds/admin/requests/<refund_id>/approve/`: Approve claim and trigger payment disbursement.
- `POST /api/v1/refunds/admin/requests/<refund_id>/reject/`: Reject claim with reason.
