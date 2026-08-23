class ShipmentStatus:
    PENDING = "PENDING"
    PROCESSING = "PROCESSING"
    PICKED_UP = "PICKED_UP"
    IN_TRANSIT = "IN_TRANSIT"
    OUT_FOR_DELIVERY = "OUT_FOR_DELIVERY"
    DELIVERED = "DELIVERED"
    FAILED = "FAILED"
    RETURNED = "RETURNED"

    CHOICES = (
        (PENDING, "Pending"),
        (PROCESSING, "Processing"),
        (PICKED_UP, "Picked Up"),
        (IN_TRANSIT, "In Transit"),
        (OUT_FOR_DELIVERY, "Out for Delivery"),
        (DELIVERED, "Delivered"),
        (FAILED, "Delivery Failed"),
        (RETURNED, "Returned to Sender"),
    )


class DeliveryCarrier:
    MANUAL = "MANUAL"
    DHL = "DHL"
    FEDEX = "FEDEX"
    UPS = "UPS"
    LOCAL_COURIER = "LOCAL_COURIER"

    CHOICES = (
        (MANUAL, "Manual In-House Delivery"),
        (DHL, "DHL Express"),
        (FEDEX, "FedEx"),
        (UPS, "UPS"),
        (LOCAL_COURIER, "Local Courier Dispatch"),
    )


ALLOWED_SHIPMENT_TRANSITIONS: dict[str, set[str]] = {
    ShipmentStatus.PENDING: {
        ShipmentStatus.PROCESSING,
        ShipmentStatus.PICKED_UP,
        ShipmentStatus.IN_TRANSIT,
        ShipmentStatus.FAILED,
    },
    ShipmentStatus.PROCESSING: {
        ShipmentStatus.PICKED_UP,
        ShipmentStatus.IN_TRANSIT,
        ShipmentStatus.FAILED,
    },
    ShipmentStatus.PICKED_UP: {
        ShipmentStatus.IN_TRANSIT,
        ShipmentStatus.OUT_FOR_DELIVERY,
        ShipmentStatus.DELIVERED,
        ShipmentStatus.FAILED,
    },
    ShipmentStatus.IN_TRANSIT: {
        ShipmentStatus.OUT_FOR_DELIVERY,
        ShipmentStatus.DELIVERED,
        ShipmentStatus.FAILED,
        ShipmentStatus.RETURNED,
    },
    ShipmentStatus.OUT_FOR_DELIVERY: {
        ShipmentStatus.DELIVERED,
        ShipmentStatus.FAILED,
        ShipmentStatus.RETURNED,
    },
    ShipmentStatus.FAILED: {
        ShipmentStatus.IN_TRANSIT,
        ShipmentStatus.RETURNED,
        ShipmentStatus.OUT_FOR_DELIVERY,
    },
    ShipmentStatus.DELIVERED: set(),  # Terminal
    ShipmentStatus.RETURNED: set(),  # Terminal
}
