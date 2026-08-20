# Architecture: Authorization & Role-Based Access Control (RBAC)

## 1. System Overview

CommerceForge implements a granular Role-Based Access Control (RBAC) architecture decoupled from HTTP views and business services.

### Core Concepts:
- **`Permission`**: Atomic string capability code with business domain namespace (e.g. `products.create`, `orders.update`, `refunds.approve`).
- **`Role`**: Named entity grouping zero or more permissions (e.g. `STORE_ADMIN`, `MANAGER`, `CUSTOMER_CARE`).
- **`UserRole`**: Association between a `User` and assigned `Role`s.

---

## 2. Authorization Layer Structure

```text
backend/apps/authorization/
├── constants.py    # Canonical RoleCode and PermissionCode constants + default matrices
├── models.py       # Permission, Role, UserRole models
├── selectors.py    # Read queries for roles, perms, and permission checks
├── services.py     # Role assignment, permission creation, and bootstrapping
└── permissions.py  # DRF BasePermission classes and dynamic factories
```

---

## 3. Enforcement & Usage Patterns

### A. View-Level Permission Enforcement
Never hardcode raw role string checks inside views or serializers. Use declarative DRF permission classes:

```python
from rest_framework.views import APIView
from apps.authorization.permissions import require_permission, IsStoreAdmin, CanManageProducts

class ProductCreateView(APIView):
    permission_classes = [CanManageProducts]
    # ...
```

### B. Dynamic Permission Class Factory
```python
class SensitiveReportView(APIView):
    permission_classes = [require_permission("settings.manage", "reports.view")]
```

### C. Object-Level Ownership Checks
```python
class OrderDetailView(APIView):
    permission_classes = [IsOwnerOrStaff(owner_field="user", staff_permission="orders.view")]
```
