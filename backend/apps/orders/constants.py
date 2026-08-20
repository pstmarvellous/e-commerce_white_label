"""Constants and State Machine definitions for Order Management."""


class OrderStatus:
    PENDING = "PENDING"
    PAYMENT_PENDING = "PAYMENT_PENDING"
    PAYMENT_CONFIRMED = "PAYMENT_CONFIRMED"
    PROCESSING = "PROCESSING"
    PACKED = "PACKED"
    SHIPPED = "SHIPPED"
    OUT_FOR_DELIVERY = "OUT_FOR_DELIVERY"
    DELIVERED = "DELIVERED"
    CANCELLED = "CANCELLED"
    FAILED = "FAILED"

    CHOICES = (
        (PENDING, "Pending"),
        (PAYMENT_PENDING, "Payment Pending"),
        (PAYMENT_CONFIRMED, "Payment Confirmed"),
        (PROCESSING, "Processing"),
        (PACKED, "Packed"),
        (SHIPPED, "Shipped"),
        (OUT_FOR_DELIVERY, "Out for Delivery"),
        (DELIVERED, "Delivered"),
        (CANCELLED, "Cancelled"),
        (FAILED, "Failed"),
    )


# Explicit allowed status transitions mapping
ALLOWED_STATUS_TRANSITIONS: dict[str, set[str]] = {
    OrderStatus.PENDING: {
        OrderStatus.PAYMENT_PENDING,
        OrderStatus.PAYMENT_CONFIRMED,
        OrderStatus.CANCELLED,
        OrderStatus.FAILED,
    },
    OrderStatus.PAYMENT_PENDING: {
        OrderStatus.PAYMENT_CONFIRMED,
        OrderStatus.CANCELLED,
        OrderStatus.FAILED,
    },
    OrderStatus.PAYMENT_CONFIRMED: {
        OrderStatus.PROCESSING,
        OrderStatus.PACKED,
        OrderStatus.SHIPPED,
        OrderStatus.CANCELLED,
    },
    OrderStatus.PROCESSING: {
        OrderStatus.PACKED,
        OrderStatus.SHIPPED,
        OrderStatus.CANCELLED,
    },
    OrderStatus.PACKED: {
        OrderStatus.SHIPPED,
        OrderStatus.CANCELLED,
    },
    OrderStatus.SHIPPED: {
        OrderStatus.OUT_FOR_DELIVERY,
        OrderStatus.DELIVERED,
        OrderStatus.CANCELLED,
    },
    OrderStatus.OUT_FOR_DELIVERY: {
        OrderStatus.DELIVERED,
        OrderStatus.FAILED,
        OrderStatus.CANCELLED,
    },
    OrderStatus.DELIVERED: set(),  # Terminal state (returns handled via refunds)
    OrderStatus.CANCELLED: set(),  # Terminal state
    OrderStatus.FAILED: set(),  # Terminal state
}

# Statuses where customer is permitted to cancel directly
CUSTOMER_CANCELLABLE_STATUSES: set[str] = {
    OrderStatus.PENDING,
    OrderStatus.PAYMENT_PENDING,
    OrderStatus.PAYMENT_CONFIRMED,
}


class PaymentMethod:
    CARD = "CARD"
    BANK_TRANSFER = "BANK_TRANSFER"
    CASH_ON_DELIVERY = "CASH_ON_DELIVERY"
    WALLET = "WALLET"

    CHOICES = (
        (CARD, "Credit / Debit Card"),
        (BANK_TRANSFER, "Direct Bank Transfer"),
        (CASH_ON_DELIVERY, "Cash on Delivery"),
        (WALLET, "Digital Wallet"),
    )


class DeliveryOption:
    STANDARD = "STANDARD"
    EXPRESS = "EXPRESS"
    NEXT_DAY = "NEXT_DAY"

    CHOICES = (
        (STANDARD, "Standard Delivery (3-5 days)"),
        (EXPRESS, "Express Delivery (1-2 days)"),
        (NEXT_DAY, "Next Day Delivery"),
    )

    DELIVERY_RATES = {
        STANDARD: "5.00",
        EXPRESS: "15.00",
        NEXT_DAY: "25.00",
    }
