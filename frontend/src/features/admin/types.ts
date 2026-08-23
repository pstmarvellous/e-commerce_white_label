export interface PaginatedResponse<T> {
  count: number;
  next: string | null;
  previous: string | null;
  results?: T[];
  data?: {
    count: number;
    next: string | null;
    previous: string | null;
    results: T[];
  };
}

export interface AdminDashboardMetrics {
  total_revenue: number;
  total_orders: number;
  pending_orders: number;
  active_products: number;
  low_stock_count: number;
  open_support_tickets: number;
  pending_refunds: number;
  recent_orders: AdminOrderSummary[];
  top_products: AdminTopProduct[];
  sales_trend: { date: string; revenue: number; orders_count: number }[];
}

export interface AdminTopProduct {
  id: string;
  name: string;
  sku: string;
  total_sold: number;
  revenue: number;
}

export interface AdminCategory {
  id: string;
  name: string;
  slug: string;
  description: string;
  parent_id: string | null;
  parent_name?: string | null;
  is_active: boolean;
  children_count?: number;
}

export interface AdminAttributeValue {
  id: string;
  value: string;
  display_order?: number;
}

export interface AdminAttribute {
  id: string;
  name: string;
  code: string;
  values: AdminAttributeValue[];
}

export interface AdminProductVariant {
  id: string;
  sku: string;
  name: string;
  base_price: string | number;
  effective_price: string | number;
  is_active: boolean;
  attribute_values: { attribute: string; value: string }[];
  stock_quantity?: number;
  available_stock?: number;
}

export interface AdminProductImage {
  id: string;
  image: string;
  alt_text: string;
  is_feature: boolean;
}

export interface AdminProduct {
  id: string;
  name: string;
  slug: string;
  sku: string;
  short_description: string;
  description: string;
  base_price: string | number;
  currency: string;
  category: AdminCategory | null;
  category_id?: string;
  status: 'DRAFT' | 'ACTIVE' | 'ARCHIVED';
  variants: AdminProductVariant[];
  images: AdminProductImage[];
  variants_count?: number;
  total_stock?: number;
  created_at: string;
  updated_at: string;
}

export interface AdminInventoryItem {
  id: string;
  product_name: string;
  variant_name: string;
  sku: string;
  quantity: number;
  reserved_quantity: number;
  available_quantity: number;
  low_stock_threshold: number;
  is_low_stock: boolean;
}

export interface AdminOrderItem {
  id: string;
  product_name: string;
  variant_name: string;
  product_sku: string;
  quantity: number;
  unit_price: string | number;
  total_price: string | number;
}

export interface AdminOrderSummary {
  id: string;
  order_number: string;
  customer_email: string;
  customer_name?: string;
  status: string;
  total_amount: string | number;
  currency: string;
  payment_status?: string;
  items_count?: number;
  created_at: string;
}

export interface AdminOrderDetail extends AdminOrderSummary {
  subtotal_amount: string | number;
  tax_amount: string | number;
  shipping_amount: string | number;
  delivery_option: string;
  shipping_address: {
    full_name: string;
    phone_number: string;
    street_address_1: string;
    street_address_2?: string;
    city: string;
    state_or_province: string;
    postal_code: string;
    country: string;
  };
  items: AdminOrderItem[];
  timeline: { status: string; timestamp: string; note?: string }[];
}

export interface AdminPayment {
  id: string;
  order_number: string;
  provider: string;
  reference: string;
  amount: string | number;
  currency: string;
  status: string;
  created_at: string;
}

export interface AdminRefundRequest {
  id: string;
  order_number: string;
  customer_email: string;
  requested_amount: string | number;
  approved_amount?: string | number;
  reason: string;
  status: string;
  admin_notes?: string;
  rejection_reason?: string;
  created_at: string;
  resolved_at?: string;
}

export interface AdminShipment {
  id: string;
  order_number: string;
  tracking_number: string;
  carrier: string;
  status: string;
  shipped_at?: string;
  delivered_at?: string;
  events?: { status: string; location: string; description: string; timestamp: string }[];
}

export interface AdminSupportTicket {
  id: string;
  ticket_number: string;
  customer_email: string;
  customer_name: string;
  subject: string;
  description: string;
  priority: 'LOW' | 'MEDIUM' | 'HIGH' | 'URGENT';
  status: 'OPEN' | 'IN_PROGRESS' | 'RESOLVED' | 'CLOSED';
  assigned_to_email?: string;
  resolution_notes?: string;
  created_at: string;
  resolved_at?: string;
}

export interface AdminStaffUser {
  id: string;
  email: string;
  first_name: string;
  last_name: string;
  roles: string[];
  is_active: boolean;
  is_staff: boolean;
  is_superuser: boolean;
  created_at: string;
}

export interface AdminRole {
  id: string;
  code: string;
  name: string;
  description: string;
  permissions_count: number;
}

export interface AdminNotificationTemplate {
  id: string;
  event_type: string;
  channel: 'EMAIL' | 'WHATSAPP' | 'IN_APP';
  title_template?: string;
  subject?: string;
  body_template: string;
  whatsapp_template_name?: string;
  is_active: boolean;
}

export interface AdminStoreSettings {
  store: {
    name: string;
    description: string;
    currency: string;
    country: string;
    timezone: string;
    support_email: string;
    support_phone: string;
    whatsapp_number: string;
  };
  branding: {
    logo: string | null;
    favicon: string | null;
    primary_color: string;
    secondary_color: string;
    accent_color: string;
    font_family: string;
    homepage_configuration?: Record<string, any>;
  };
  features: {
    stripe_enabled: boolean;
    paystack_enabled: boolean;
    cash_on_delivery_enabled: boolean;
    delivery_tracking_enabled: boolean;
    refund_enabled: boolean;
    chatbot_enabled: boolean;
    recommendations_enabled: boolean;
    free_shipping_threshold: number;
  };
}
