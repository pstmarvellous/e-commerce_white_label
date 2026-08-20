# Notifications & Multi-Channel Messaging Workflow

## 1. Architectural Principles

1. **Decoupled Business Events:** Core domain models (`Order`, `Payment`, `Shipment`, `RefundRequest`) never construct channel-specific payloads directly. They emit domain events via `publish_business_event()`.
2. **Multi-Channel Delivery:** Channels include `WHATSAPP`, `EMAIL`, `IN_APP`, and `SMS`.
3. **Configurable Templates:** Database-driven `NotificationTemplate` supports dynamic parameter rendering (`{{ order_number }}`, `{{ customer_name }}`) and fallback defaults.
4. **Idempotency Protection:** Event triggers with `idempotency_key` prevent duplicate message dispatching.
5. **Audited Deliveries:** Every message attempt generates a `NotificationDelivery` record tracking provider responses, retry counts, errors, and delivery timestamps.

---

## 2. Event Lifecycle & Celery Worker

```mermaid
sequenceDiagram
    autonumber
    actor Customer
    participant OrderService as apps.orders.services
    participant Engine as apps.notifications.services
    participant Celery as Celery Async Task
    participant Provider as BaseNotificationProvider (WhatsApp/Email/In-App)
    participant DB as PostgreSQL

    Customer->>OrderService: Create Checkout Order
    OrderService->>Engine: publish_business_event(ORDER_CREATED, context, user)
    Engine->>DB: Render & Insert Notification records
    Engine->>DB: Insert NotificationDelivery (status=PENDING)
    Engine->>Celery: dispatch_notification_delivery_task.delay(delivery_id)
    Celery->>Provider: send_notification(notification, delivery)
    alt Success
        Provider-->>Celery: is_success=True, provider_message_id
        Celery->>DB: Update NotificationDelivery (status=SENT, sent_at=now)
    else Transient Failure
        Provider-->>Celery: is_success=False, error_message
        Celery->>DB: Increment retry_count, status=PENDING
        Celery->>Celery: Exponential Backoff Retry (up to max_retries)
    end
```

---

## 3. Supported Business Events

- `ORDER_CREATED`: Order received and awaiting payment.
- `PAYMENT_CONFIRMED`: Payment verified and confirmed.
- `ORDER_SHIPPED`: Consignment dispatched with tracking number.
- `OUT_FOR_DELIVERY`: Shipment on delivery vehicle.
- `ORDER_DELIVERED`: Delivery completed.
- `REFUND_REQUESTED`: Return request received.
- `REFUND_APPROVED`: Return claim approved and disbursed.
- `REFUND_COMPLETED`: Refund settlement finished.
- `WELCOME`: Customer account registration.

---

## 4. REST APIs

### 4.1 Customer
- `GET /api/v1/notifications/`: List in-app notifications and unread counter.
- `POST /api/v1/notifications/<id>/read/`: Mark notification read.
- `POST /api/v1/notifications/read-all/`: Mark all notifications read.

### 4.2 Admin (`CanManageOrders` Permission)
- `GET /api/v1/notifications/admin/`: View all notifications across all channels.
- `GET /api/v1/notifications/admin/<id>/`: View full notification and delivery attempts.
- `GET, POST /api/v1/notifications/admin/templates/`: List and create notification templates.
- `GET, PATCH /api/v1/notifications/admin/templates/<id>/`: View and update notification template.
- `POST /api/v1/notifications/admin/deliveries/<id>/retry/`: Manually retry a failed delivery.
