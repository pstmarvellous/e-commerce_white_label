from decimal import Decimal


class PaymentProviderName:
    PAYSTACK = "PAYSTACK"
    STRIPE = "STRIPE"
    CASH_ON_DELIVERY = "CASH_ON_DELIVERY"
    BANK_TRANSFER = "BANK_TRANSFER"

    CHOICES = (
        (PAYSTACK, "Paystack"),
        (STRIPE, "Stripe"),
        (CASH_ON_DELIVERY, "Cash on Delivery"),
        (BANK_TRANSFER, "Direct Bank Transfer"),
    )


class PaymentStatus:
    PENDING = "PENDING"
    PROCESSING = "PROCESSING"
    SUCCEEDED = "SUCCEEDED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"
    REFUNDED = "REFUNDED"
    PARTIALLY_REFUNDED = "PARTIALLY_REFUNDED"

    CHOICES = (
        (PENDING, "Pending"),
        (PROCESSING, "Processing"),
        (SUCCEEDED, "Succeeded"),
        (FAILED, "Failed"),
        (CANCELLED, "Cancelled"),
        (REFUNDED, "Refunded"),
        (PARTIALLY_REFUNDED, "Partially Refunded"),
    )


class WebhookStatus:
    RECEIVED = "RECEIVED"
    PROCESSED = "PROCESSED"
    IGNORED = "IGNORED"
    FAILED = "FAILED"

    CHOICES = (
        (RECEIVED, "Received"),
        (PROCESSED, "Processed Successfully"),
        (IGNORED, "Ignored / Duplicate"),
        (FAILED, "Processing Failed"),
    )


DEFAULT_COD_MAX_ORDER_AMOUNT = Decimal("500.00")
