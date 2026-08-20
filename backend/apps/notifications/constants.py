class NotificationChannel:
    WHATSAPP = "WHATSAPP"
    EMAIL = "EMAIL"
    IN_APP = "IN_APP"
    SMS = "SMS"

    CHOICES = (
        (WHATSAPP, "WhatsApp"),
        (EMAIL, "Email"),
        (IN_APP, "In-App Notification"),
        (SMS, "SMS"),
    )


class NotificationEventType:
    ORDER_CREATED = "ORDER_CREATED"
    PAYMENT_CONFIRMED = "PAYMENT_CONFIRMED"
    ORDER_SHIPPED = "ORDER_SHIPPED"
    OUT_FOR_DELIVERY = "OUT_FOR_DELIVERY"
    ORDER_DELIVERED = "ORDER_DELIVERED"
    REFUND_REQUESTED = "REFUND_REQUESTED"
    REFUND_APPROVED = "REFUND_APPROVED"
    REFUND_COMPLETED = "REFUND_COMPLETED"
    WELCOME = "WELCOME"

    CHOICES = (
        (ORDER_CREATED, "Order Created / Pending Payment"),
        (PAYMENT_CONFIRMED, "Payment Confirmed"),
        (ORDER_SHIPPED, "Order Shipped"),
        (OUT_FOR_DELIVERY, "Out for Delivery"),
        (ORDER_DELIVERED, "Order Delivered"),
        (REFUND_REQUESTED, "Refund Requested"),
        (REFUND_APPROVED, "Refund Approved"),
        (REFUND_COMPLETED, "Refund Completed"),
        (WELCOME, "Welcome New User"),
    )


class DeliveryStatus:
    PENDING = "PENDING"
    PROCESSING = "PROCESSING"
    SENT = "SENT"
    DELIVERED = "DELIVERED"
    READ = "READ"
    FAILED = "FAILED"

    CHOICES = (
        (PENDING, "Pending"),
        (PROCESSING, "Processing"),
        (SENT, "Sent / Dispatched"),
        (DELIVERED, "Delivered to Device"),
        (READ, "Read / Opened"),
        (FAILED, "Delivery Failed"),
    )


class NotificationProviderName:
    WHATSAPP_CLOUD_API = "WHATSAPP_CLOUD_API"
    EMAIL_DJANGO = "EMAIL_DJANGO"
    IN_APP = "IN_APP"
    SMS_TWILIO = "SMS_TWILIO"
