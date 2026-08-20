# Payment Architecture & Verification Workflow

## 1. Zero-Trust Verification Architecture

CommerceForge enforces the core security rule: **The frontend is never trusted to confirm a payment.**

Orders are only moved to `PAYMENT_CONFIRMED` when one of the following authoritative backend actions occurs:
1. **Server-to-Server Verification (`verify_and_confirm_payment`):** The backend actively queries the payment provider API, verifying the transaction status, exact amount, and currency.
2. **Cryptographically Signed Webhook (`handle_provider_webhook`):** The provider calls the webhook endpoint with an HMAC signature. Once validated and deduplicated, the backend confirms the payment.
3. **Staff Cash Collection (`confirm_cod_payment_collection`):** For Cash on Delivery orders, staff or couriers explicitly confirm cash collection in the backoffice.

---

## 2. Payment Lifecycle & State Machine

```mermaid
stateDiagram-v2
    [*] --> PENDING: Payment Initialized
    PENDING --> PROCESSING: Provider Session Active
    PROCESSING --> SUCCEEDED: Server Verification / Webhook
    PROCESSING --> FAILED: Provider Declined / Amount Mismatch
    PENDING --> FAILED: Initialization Timeout / Failure
    PENDING --> CANCELLED: Order Cancelled
    SUCCEEDED --> PARTIALLY_REFUNDED: Partial Refund Executed
    PARTIALLY_REFUNDED --> REFUNDED: Full Refund Reached
    SUCCEEDED --> REFUNDED: Full Refund Executed
    SUCCEEDED --> [*]: Terminal
    FAILED --> [*]: Terminal
    CANCELLED --> [*]: Terminal
    REFUNDED --> [*]: Terminal
```

---

## 3. Webhook Ingestion & Idempotency Pipeline

```mermaid
sequenceDiagram
    autonumber
    actor Gateway as Payment Gateway (Stripe/Paystack)
    participant WebhookAPI as POST /api/v1/payments/webhooks/{provider}/
    participant Provider as PaymentProvider
    participant DB as PostgreSQL (Tx)
    participant Orders as apps.orders

    Gateway->>WebhookAPI: Incoming HTTP Webhook with Signature Header
    WebhookAPI->>Provider: Validate HMAC Signature (SHA256/SHA512)
    alt Invalid Signature
        Provider-->>WebhookAPI: False
        WebhookAPI-->>Gateway: 400 Bad Request
    else Valid Signature
        WebhookAPI->>DB: Check (provider, event_id) in WebhookEvent
        alt Duplicate Event (Already Processed)
            DB-->>WebhookAPI: Event exists
            WebhookAPI-->>Gateway: 200 OK (Ignored / No-op)
        else New Event
            WebhookAPI->>DB: Insert WebhookEvent (status=RECEIVED)
            WebhookAPI->>Provider: Parse event metadata (amount, reference, status)
            alt Event is Successful Payment
                WebhookAPI->>DB: Acquire Payment row lock (SELECT FOR UPDATE)
                WebhookAPI->>DB: Validate exact amount & currency match
                WebhookAPI->>DB: Update Payment (status=SUCCEEDED, paid_at=now)
                WebhookAPI->>Orders: transition_order_status(PAYMENT_CONFIRMED)
                Note over Orders: Consumes inventory reservation
                WebhookAPI->>DB: Update WebhookEvent (status=PROCESSED)
            end
            WebhookAPI-->>Gateway: 200 OK
        end
    end
```

---

## 4. Cash on Delivery (COD) Rules

- **Eligibility:** Verified dynamically by `CashOnDeliveryProvider.is_order_eligible()`.
- **Maximum Limit:** Orders exceeding `COD_MAX_ORDER_AMOUNT` (default $500.00) are rejected from selecting COD.
- **Allowed Regions:** If `COD_ALLOWED_REGIONS` is defined in settings, orders outside permitted states/countries are rejected.
- **Confirmation:** The order remains in `PROCESSING` / `SHIPPED` until staff confirms cash receipt via `POST /api/v1/payments/admin/cod/confirm/`.
