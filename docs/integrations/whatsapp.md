# Meta WhatsApp Business Platform Integration

## 1. Overview

CommerceForge integrates with the official Meta WhatsApp Business Cloud API (`Graph API v18.0+`) to deliver real-time transactional updates to customers (order confirmation, dispatch alerts, OTPs, and delivery milestones).

---

## 2. Configuration & Credentials

The following environment variables configure the WhatsApp provider in `backend/config/settings.py`:

```env
WHATSAPP_ACCESS_TOKEN="EAAxxxxxxx..."
WHATSAPP_PHONE_NUMBER_ID="100000000000000"
WHATSAPP_BUSINESS_ACCOUNT_ID="200000000000000"
WHATSAPP_API_VERSION="v18.0"
WHATSAPP_VERIFY_TOKEN="commerceforge_whatsapp_verify"
```

---

## 3. Message Dispatch Flow

```mermaid
sequenceDiagram
    autonumber
    participant App as Business Domain (Orders / Delivery)
    participant Engine as apps.notifications.services
    participant Provider as WhatsAppCloudApiProvider
    participant Meta as Meta Graph API (Cloud API)
    participant Customer as Customer WhatsApp Client
    participant Webhook as /api/v1/notifications/whatsapp/webhook/

    App->>Engine: publish_business_event(ORDER_SHIPPED, context, phone)
    Engine->>Provider: send_notification(notification, delivery)
    Provider->>Meta: POST /v18.0/{phone_number_id}/messages
    Meta-->>Provider: {"messages": [{"id": "wamid.HBg..."}]}
    Provider-->>Engine: Delivery status: SENT (provider_message_id=wamid...)
    Meta->>Customer: Message Delivered

    Customer->>Meta: Message Read / Received
    Meta->>Webhook: POST Webhook (status=delivered / read, id=wamid...)
    Webhook->>Engine: Update NotificationDelivery status to DELIVERED / READ
```

---

## 4. Meta Webhook Verification & Events

### 4.1 Verification Challenge (`GET /api/v1/notifications/whatsapp/webhook/`)
Meta sends:
- `hub.mode=subscribe`
- `hub.verify_token=commerceforge_whatsapp_verify`
- `hub.challenge=<random_string>`

The endpoint validates the token and echoes the challenge string.

### 4.2 Status Updates (`POST /api/v1/notifications/whatsapp/webhook/`)
Receives webhook events when messages change status:
- `sent`
- `delivered`
- `read`
- `failed`
