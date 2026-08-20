# Stripe Integration Guide

## 1. Overview

CommerceForge integrates with Stripe using the **PaymentIntents API** for global credit card, Apple Pay, Google Pay, and localized European payment methods.

---

## 2. Configuration & Environment Variables

| Variable | Description | Default / Example |
| :--- | :--- | :--- |
| `STRIPE_PUBLISHABLE_KEY` | Public key used on the frontend Elements integration | `pk_test_...` |
| `STRIPE_SECRET_KEY` | Secret key used for backend PaymentIntent management | `sk_test_...` |
| `STRIPE_WEBHOOK_SECRET` | Secret key for verifying webhook signatures (`whsec_...`) | `whsec_test_...` |

---

## 3. Webhook Signature Validation

Stripe signs requests in the `Stripe-Signature` header (`t=timestamp,v1=signature`):
```python
signed_payload = f"{timestamp}.".encode("utf-8") + request.body
computed = hmac.new(webhook_secret.encode("utf-8"), signed_payload, hashlib.sha256).hexdigest()
is_valid = hmac.compare_digest(computed, v1_signature)
```

Webhook URL:
- `POST /api/v1/payments/webhooks/stripe/`

---

## 4. Payment Intent Lifecycle & Events Handled

| Stripe Event | Handled Action |
| :--- | :--- |
| `payment_intent.succeeded` | Verifies amount, transitions payment to `SUCCEEDED`, and transitions order to `PAYMENT_CONFIRMED`. |
| `payment_intent.payment_failed` | Records error message and sets payment status to `FAILED`. |
| `charge.refunded` | Records refund amount and updates status to `PARTIALLY_REFUNDED` or `REFUNDED`. |
