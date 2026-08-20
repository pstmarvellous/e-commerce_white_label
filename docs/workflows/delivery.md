# Delivery Tracking & Shipment Architecture

## 1. Overview

The delivery tracking domain in `apps.delivery` provides carrier-agnostic consignment tracking, milestone audit logging (`DeliveryEvent`), and automated order status synchronization across the parcel fulfillment lifecycle.

---

## 2. Shipment State Machine & Transitions

```mermaid
stateDiagram-v2
    [*] --> PENDING: Shipment Consignment Created
    PENDING --> PROCESSING: Package at Sorting Hub
    PENDING --> PICKED_UP: Courier Pickup
    PENDING --> IN_TRANSIT: Direct Courier Dispatch
    PROCESSING --> PICKED_UP: Carrier Picked Up
    PROCESSING --> IN_TRANSIT: Dispatch Truck Departure
    PICKED_UP --> IN_TRANSIT: In Transit Between Facilities
    IN_TRANSIT --> OUT_FOR_DELIVERY: Local Delivery Van Dispatch
    OUT_FOR_DELIVERY --> DELIVERED: Recipient Signature Confirmed
    IN_TRANSIT --> DELIVERED: Direct Delivery Confirmed
    IN_TRANSIT --> FAILED: Delivery Attempt Failed
    OUT_FOR_DELIVERY --> FAILED: Customer Unavailable
    FAILED --> OUT_FOR_DELIVERY: Re-attempt Delivery
    FAILED --> RETURNED: Returned to Origin Warehouse
    PENDING --> FAILED: Cancelled / Misrouted
    DELIVERED --> [*]: Terminal
    RETURNED --> [*]: Terminal
```

---

## 3. Order Lifecycle Synchronization

When a shipment status changes, parent `Order` records are synchronized automatically:

| Shipment Status Transition | Synchronized Order Status | Notes |
| :--- | :--- | :--- |
| `PICKED_UP` or `IN_TRANSIT` | `SHIPPED` | Dispatches tracking notification to customer. Sets `shipped_at` timestamp. |
| `OUT_FOR_DELIVERY` | `OUT_FOR_DELIVERY` | Local courier out on delivery route. |
| `DELIVERED` | `DELIVERED` | Order marked completed. Sets `delivered_at` timestamp. |

---

## 4. Delivery Carrier Abstraction

Logistics integrations implement `BaseDeliveryProvider`:
```python
class BaseDeliveryProvider(ABC):
    @abstractmethod
    def create_shipment(self, order: Order, **kwargs) -> dict: ...

    @abstractmethod
    def track_shipment(self, tracking_number: str) -> dict: ...

    @abstractmethod
    def cancel_shipment(self, shipment: Any) -> bool: ...
```

- **`ManualDeliveryProvider`**: Default provider generating unique human-readable tracking identifiers (`TRK-YYYYMMDD-XXXXXX`) for in-house delivery, localized courier drivers, or direct dispatch operations.

---

## 5. REST API Reference

### 5.1 Customer / Public Endpoints
- `GET /api/v1/delivery/tracking/<tracking_number>/` (Public): Returns full tracking journey with chronological milestones.
- `GET /api/v1/delivery/orders/<order_id>/` (Authenticated): Returns customer's order shipment details.

### 5.2 Admin Endpoints (`CanManageOrders` Permission)
- `POST /api/v1/delivery/admin/shipments/create/`: Create a consignment and assign tracking number.
- `GET /api/v1/delivery/admin/shipments/`: Paginated shipment list with carrier and status filters.
- `GET /api/v1/delivery/admin/shipments/<shipment_id>/`: Detailed shipment view with full milestone events.
- `POST /api/v1/delivery/admin/shipments/<shipment_id>/status/`: Advance shipment status and log checkpoint event.
- `POST /api/v1/delivery/admin/shipments/<shipment_id>/events/`: Append manual hub scan / location milestone.
