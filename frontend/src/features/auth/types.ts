export type RoleCode =
  | 'SUPER_ADMIN'
  | 'STORE_ADMIN'
  | 'MANAGER'
  | 'CUSTOMER_CARE'
  | 'INVENTORY_MANAGER'
  | 'CUSTOMER';

export type PermissionCode =
  | 'products.view'
  | 'products.create'
  | 'products.update'
  | 'products.delete'
  | 'orders.view'
  | 'orders.update'
  | 'orders.cancel'
  | 'inventory.view'
  | 'inventory.update'
  | 'refunds.view'
  | 'refunds.approve'
  | 'refunds.reject'
  | 'customers.view'
  | 'settings.manage'
  | 'staff.manage';

export interface UserRole {
  id: string;
  code: RoleCode;
  name: string;
  description: string;
}

export interface User {
  id: string;
  email: string;
  first_name: string;
  last_name: string;
  phone_number?: string;
  is_active: boolean;
  is_verified: boolean;
  is_staff?: boolean;
  is_superuser?: boolean;
  roles?: RoleCode[];
  permissions?: PermissionCode[];
  created_at: string;
}
