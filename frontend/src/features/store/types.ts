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

export interface StoreBranding {
  logo: string | null;
  favicon: string | null;
  primary_color: string;
  secondary_color: string;
  accent_color: string;
  font_family: string;
  homepage_configuration: Record<string, any>;
}

export interface StoreFeatureFlags {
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
  features: StoreFeatureFlags;
}
