# Paystack Integration Guide

## 1. Overview

CommerceForge integrates with Paystack for debit card, bank transfer, USSD, and mobile money payments across African markets.

---

## 2. Configuration & Environment Variables

| Variable | Description | Default / Example |
| :--- | :--- | :--- |
| `PAYSTACK_PUBLIC_KEY` | Public key used on the frontend checkout widget | `pk_test_...` |
| `PAYSTACK_SECRET_KEY` | Secret key used for backend verification and HMAC | `sk_test_...` |

---

## 3. Webhook Signature Validation

Paystack signs webhook payloads using HMAC SHA-512 with the secret key:
```python
signature = request.META.get("HTTP_X_PAYSTACK_SIGNATURE")
computed = hmac.new(secret.encode('utf-8'), request.body, hashlib.sha512).hexdigest()
is_valid = hmac.compare_digest(computed, signature)
```

Webhook URL:
- `POST /api/v1/payments/webhooks/paystack/`

---

## 4. End-to-End Payment Flow

1. **Initialize:** Client calls `POST /api/v1/payments/initialize/` with `order_id` and `provider: "PAYSTACK"`.
2. **Checkout:** Client redirects user to Paystack hosted page (`checkout_url`) or pops up the inline modal using the generated reference.
3. **Verify:**
   - Upon completion, client triggers `POST /api/v1/payments/verify/` with `reference`.
   - Simultaneously, Paystack delivers the `charge.success` webhook to `/api/v1/payments/webhooks/paystack/`.
4. **Order Confirmation:** Backend verifies amount and currency match, marks payment `SUCCEEDED`, and confirms the order.
