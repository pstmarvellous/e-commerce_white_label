"""Constants for Role-Based Access Control (RBAC)."""


# System Roles
class RoleCode:
    SUPER_ADMIN = "SUPER_ADMIN"
    STORE_ADMIN = "STORE_ADMIN"
    MANAGER = "MANAGER"
    CUSTOMER_CARE = "CUSTOMER_CARE"
    INVENTORY_MANAGER = "INVENTORY_MANAGER"
    CUSTOMER = "CUSTOMER"

    CHOICES = (
        (SUPER_ADMIN, "Super Admin"),
        (STORE_ADMIN, "Store Admin"),
        (MANAGER, "Manager"),
        (CUSTOMER_CARE, "Customer Care"),
        (INVENTORY_MANAGER, "Inventory Manager"),
        (CUSTOMER, "Customer"),
    )


# System Permission Codes
class PermissionCode:
    # Products
    PRODUCTS_VIEW = "products.view"
    PRODUCTS_CREATE = "products.create"
    PRODUCTS_UPDATE = "products.update"
    PRODUCTS_DELETE = "products.delete"

    # Orders
    ORDERS_VIEW = "orders.view"
    ORDERS_UPDATE = "orders.update"
    ORDERS_CANCEL = "orders.cancel"

    # Inventory
    INVENTORY_VIEW = "inventory.view"
    INVENTORY_UPDATE = "inventory.update"

    # Refunds
    REFUNDS_VIEW = "refunds.view"
    REFUNDS_APPROVE = "refunds.approve"
    REFUNDS_REJECT = "refunds.reject"

    # Customers
    CUSTOMERS_VIEW = "customers.view"

    # Settings & Staff
    SETTINGS_MANAGE = "settings.manage"
    STAFF_MANAGE = "staff.manage"


# Default Role -> Permissions Matrix
DEFAULT_ROLE_PERMISSIONS = {
    RoleCode.SUPER_ADMIN: [
        PermissionCode.PRODUCTS_VIEW,
        PermissionCode.PRODUCTS_CREATE,
        PermissionCode.PRODUCTS_UPDATE,
        PermissionCode.PRODUCTS_DELETE,
        PermissionCode.ORDERS_VIEW,
        PermissionCode.ORDERS_UPDATE,
        PermissionCode.ORDERS_CANCEL,
        PermissionCode.INVENTORY_VIEW,
        PermissionCode.INVENTORY_UPDATE,
        PermissionCode.REFUNDS_VIEW,
        PermissionCode.REFUNDS_APPROVE,
        PermissionCode.REFUNDS_REJECT,
        PermissionCode.CUSTOMERS_VIEW,
        PermissionCode.SETTINGS_MANAGE,
        PermissionCode.STAFF_MANAGE,
    ],
    RoleCode.STORE_ADMIN: [
        PermissionCode.PRODUCTS_VIEW,
        PermissionCode.PRODUCTS_CREATE,
        PermissionCode.PRODUCTS_UPDATE,
        PermissionCode.PRODUCTS_DELETE,
        PermissionCode.ORDERS_VIEW,
        PermissionCode.ORDERS_UPDATE,
        PermissionCode.ORDERS_CANCEL,
        PermissionCode.INVENTORY_VIEW,
        PermissionCode.INVENTORY_UPDATE,
        PermissionCode.REFUNDS_VIEW,
        PermissionCode.REFUNDS_APPROVE,
        PermissionCode.REFUNDS_REJECT,
        PermissionCode.CUSTOMERS_VIEW,
        PermissionCode.SETTINGS_MANAGE,
    ],
    RoleCode.MANAGER: [
        PermissionCode.PRODUCTS_VIEW,
        PermissionCode.PRODUCTS_CREATE,
        PermissionCode.PRODUCTS_UPDATE,
        PermissionCode.ORDERS_VIEW,
        PermissionCode.ORDERS_UPDATE,
        PermissionCode.ORDERS_CANCEL,
        PermissionCode.INVENTORY_VIEW,
        PermissionCode.INVENTORY_UPDATE,
        PermissionCode.REFUNDS_VIEW,
        PermissionCode.CUSTOMERS_VIEW,
    ],
    RoleCode.INVENTORY_MANAGER: [
        PermissionCode.PRODUCTS_VIEW,
        PermissionCode.INVENTORY_VIEW,
        PermissionCode.INVENTORY_UPDATE,
    ],
    RoleCode.CUSTOMER_CARE: [
        PermissionCode.PRODUCTS_VIEW,
        PermissionCode.ORDERS_VIEW,
        PermissionCode.REFUNDS_VIEW,
        PermissionCode.CUSTOMERS_VIEW,
    ],
    RoleCode.CUSTOMER: [
        PermissionCode.PRODUCTS_VIEW,
    ],
}
