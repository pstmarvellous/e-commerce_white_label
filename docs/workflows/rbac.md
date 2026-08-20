# Workflow: Role-Based Access Control (RBAC) Matrix

## 1. System Roles

| Role Code | Description | Default Permissions Summary |
| :--- | :--- | :--- |
| **`SUPER_ADMIN`** | Complete system authority | All permissions including staff and settings management. |
| **`STORE_ADMIN`** | Store operational owner | Full product, order, inventory, customer, and refund controls. |
| **`MANAGER`** | Store operations supervisor | Product catalog editing, order operations, inventory adjustments. |
| **`INVENTORY_MANAGER`** | Warehouse and stock manager | Inventory viewing and stock level adjustments. |
| **`CUSTOMER_CARE`** | Support and customer helpdesk | Read-only access to products, orders, customers, and refund lookup. |
| **`CUSTOMER`** | Standard storefront shopper | Read-only catalog access, ownership-restricted order & profile management. |

---

## 2. Permission Code Catalog

### Products
- `products.view`: View product listings and detail data.
- `products.create`: Create new products and variants.
- `products.update`: Edit existing product metadata, pricing, and assets.
- `products.delete`: Archive or soft-delete products.

### Orders
- `orders.view`: View orders (customer views own; staff views store-wide).
- `orders.update`: Update order status (fulfill, ship, mark delivered).
- `orders.cancel`: Cancel active orders.

### Inventory
- `inventory.view`: View warehouse stock levels and stock adjustment history.
- `inventory.update`: Adjust stock quantities, reserve stock, and reorder.

### Refunds
- `refunds.view`: View customer refund requests.
- `refunds.approve`: Approve refund requests and trigger payment gateway credit.
- `refunds.reject`: Reject refund requests with resolution reason.

### Administration
- `settings.manage`: Update store settings, currency, and payment integrations.
- `staff.manage`: Assign and revoke staff roles.
