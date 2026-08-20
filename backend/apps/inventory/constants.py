"""Constants for inventory management and audit logging."""


class ReservationStatus:
    RESERVED = "RESERVED"
    CONFIRMED = "CONFIRMED"
    RELEASED = "RELEASED"
    EXPIRED = "EXPIRED"

    CHOICES = (
        (RESERVED, "Reserved (Pending Payment)"),
        (CONFIRMED, "Confirmed (Consumed Stock)"),
        (RELEASED, "Released (Cancelled/Expired)"),
        (EXPIRED, "Expired"),
    )


class InventoryChangeType:
    INITIAL = "INITIAL"
    INCREASE = "INCREASE"
    DECREASE = "DECREASE"
    ADJUSTMENT = "ADJUSTMENT"
    RESERVATION_HOLD = "RESERVATION_HOLD"
    RESERVATION_RELEASE = "RESERVATION_RELEASE"
    RESERVATION_CONFIRM = "RESERVATION_CONFIRM"

    CHOICES = (
        (INITIAL, "Initial Stock Setup"),
        (INCREASE, "Stock Inflow / Replenishment"),
        (DECREASE, "Stock Outflow / Shrinkage"),
        (ADJUSTMENT, "Manual Stock Adjustment"),
        (RESERVATION_HOLD, "Checkout Reservation Hold"),
        (RESERVATION_RELEASE, "Reservation Release"),
        (RESERVATION_CONFIRM, "Reservation Order Confirmation"),
    )
