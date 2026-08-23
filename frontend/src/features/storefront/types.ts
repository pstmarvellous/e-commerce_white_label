export interface StoreBranding {
  logo: string | null;
  favicon: string | null;
  primary_color: string;
  secondary_color: string;
  accent_color: string;
  font_family: string;
  homepage_configuration?: Record<string, any>;
}

export interface StoreInfo {
  name: string;
  description: string;
  currency: string;
  country: string;
  timezone: string;
  support_email: string;
  support_phone: string;
  whatsapp_number: string;
}

export interface StoreFeatures {
  stripe_enabled: boolean;
  paystack_enabled: boolean;
  cash_on_delivery_enabled: boolean;
  delivery_tracking_enabled: boolean;
  refund_enabled: boolean;
  chatbot_enabled: boolean;
  recommendations_enabled: boolean;
  free_shipping_threshold: number;
}

export interface PublicStoreConfig {
  store: StoreInfo;
  branding: StoreBranding;
  features: StoreFeatures;
}

export interface StorefrontCategory {
  id: string;
  name: string;
  slug: string;
  description?: string;
  parent_id?: string | null;
}

export interface StorefrontAttributeValue {
  id: string;
  value: string;
  display_order?: number;
}

export interface StorefrontAttribute {
  id: string;
  name: string;
  code: string;
  values: StorefrontAttributeValue[];
}

export interface StorefrontVariant {
  id: string;
  sku: string;
  name: string;
  base_price: string | number;
  effective_price: string | number;
  is_active: boolean;
  attributes?: { [code: string]: string };
  attribute_values?: { attribute: string; value: string; attribute_id?: string; value_id?: string }[];
  stock_quantity?: number;
  available_stock?: number;
}

export interface StorefrontProductImage {
  id: string;
  image: string;
  alt_text: string;
  is_feature: boolean;
}

export interface StorefrontProduct {
  id: string;
  name: string;
  slug: string;
  sku: string;
  short_description: string;
  description: string;
  base_price: string | number;
  currency: string;
  category: StorefrontCategory | null;
  variants: StorefrontVariant[];
  images: StorefrontProductImage[];
  status: string;
  rating?: number;
  reviews_count?: number;
  created_at: string;
}

export interface CartItem {
  id: string;
  product_id: string;
  variant_id: string;
  product_name: string;
  variant_name: string;
  sku: string;
  unit_price: string | number;
  quantity: number;
  line_total: string | number;
  image_url?: string;
}

export interface CartSummary {
  id: string;
  items: CartItem[];
  subtotal_amount: string | number;
  tax_amount: string | number;
  shipping_amount: string | number;
  total_amount: string | number;
  currency: string;
  items_count: number;
}

export interface ShippingAddressInput {
  full_name: string;
  phone_number: string;
  street_address_1: string;
  street_address_2?: string;
  city: string;
  state_or_province: string;
  postal_code: string;
  country: string;
}

export interface CustomerOrderSummary {
  id: string;
  order_number: string;
  status: string;
  total_amount: string | number;
  currency: string;
  delivery_option: string;
  items_count: number;
  created_at: string;
}

export interface CustomerOrderDetail extends CustomerOrderSummary {
  customer_email?: string;
  customer_phone?: string;
  subtotal_amount: string | number;
  shipping_amount: string | number;
  tax_amount: string | number;
  shipping_address?: ShippingAddressInput;
  shipping_address_snapshot?: any;
  items: CartItem[];
  is_cancellable: boolean;
  tracking_number?: string;
}

export interface DeliveryCheckpoint {
  status: string;
  location: string;
  description: string;
  timestamp: string;
}

export interface ShipmentTrackingInfo {
  tracking_number: string;
  carrier: string;
  status: string;
  order_number: string;
  shipped_at?: string;
  estimated_delivery?: string;
  events: DeliveryCheckpoint[];
}

export interface CustomerRefund {
  id: string;
  order_number: string;
  requested_amount: string | number;
  approved_amount?: string | number;
  reason: string;
  status: string;
  created_at: string;
  resolved_at?: string;
}

export interface RecommendationSection {
  strategy_name: string;
  title: string;
  products: StorefrontProduct[];
}

export interface ChatMessageItem {
  id: string;
  role: 'USER' | 'ASSISTANT' | 'SYSTEM' | 'TOOL';
  content: string;
  name?: string;
  created_at: string;
}
