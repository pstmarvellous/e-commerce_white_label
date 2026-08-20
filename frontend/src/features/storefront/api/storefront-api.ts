import { apiClient } from '../../../services/api-client';
import {
  CartSummary,
  CustomerOrderDetail,
  CustomerOrderSummary,
  CustomerRefund,
  PublicStoreConfig,
  RecommendationSection,
  ShipmentTrackingInfo,
  StorefrontCategory,
  StorefrontProduct,
} from '../types';

export const storefrontApi = {
  // Store Config
  getPublicConfig: async (): Promise<PublicStoreConfig> => {
    return apiClient.get('/store/config/');
  },

  // Catalog
  listProducts: async (params?: Record<string, any>): Promise<{ count: number; results: StorefrontProduct[] }> => {
    const res: any = await apiClient.get('/catalog/products/', { params });
    return {
      count: res.count ?? res.data?.count ?? (res.results || []).length,
      results: res.results || res.data?.results || [],
    };
  },

  getProductDetails: async (idOrSlug: string): Promise<{ success: boolean; product: StorefrontProduct }> => {
    return apiClient.get(`/catalog/products/${idOrSlug}/`);
  },

  listCategories: async (): Promise<{ success: boolean; categories: StorefrontCategory[] }> => {
    return apiClient.get('/catalog/categories/');
  },

  // Cart
  getCart: async (sessionId?: string): Promise<{ success: boolean; cart: CartSummary }> => {
    const headers = sessionId ? { 'X-Cart-Session': sessionId } : {};
    return apiClient.get('/cart/', { headers });
  },

  addToCart: async (
    data: { product_id: string; variant_id?: string; quantity: number },
    sessionId?: string
  ): Promise<{ success: boolean; cart: CartSummary }> => {
    const headers = sessionId ? { 'X-Cart-Session': sessionId } : {};
    return apiClient.post('/cart/items/add/', data, { headers });
  },

  updateCartItem: async (
    itemId: string,
    quantity: number,
    sessionId?: string
  ): Promise<{ success: boolean; cart: CartSummary }> => {
    const headers = sessionId ? { 'X-Cart-Session': sessionId } : {};
    return apiClient.patch(`/cart/items/${itemId}/`, { quantity }, { headers });
  },

  removeCartItem: async (itemId: string, sessionId?: string): Promise<{ success: boolean; cart: CartSummary }> => {
    const headers = sessionId ? { 'X-Cart-Session': sessionId } : {};
    return apiClient.delete(`/cart/items/${itemId}/`, { headers });
  },

  // Checkout & Orders
  checkout: async (
    data: {
      customer_email: string;
      shipping_address: Record<string, any>;
      delivery_option: string;
    },
    sessionId?: string
  ): Promise<{ success: boolean; order_id: string; order_number: string; total_amount: string }> => {
    const headers = sessionId ? { 'X-Cart-Session': sessionId } : {};
    return apiClient.post('/orders/checkout/', data, { headers });
  },

  listCustomerOrders: async (): Promise<{ count: number; results: CustomerOrderSummary[] }> => {
    const res: any = await apiClient.get('/orders/');
    return {
      count: res.count ?? res.data?.count ?? (res.results || []).length,
      results: res.results || res.data?.results || [],
    };
  },

  getCustomerOrderDetails: async (orderId: string): Promise<{ success: boolean; order: CustomerOrderDetail }> => {
    return apiClient.get(`/orders/${orderId}/`);
  },

  cancelCustomerOrder: async (orderId: string, reason?: string): Promise<{ success: boolean }> => {
    return apiClient.post(`/orders/${orderId}/cancel/`, { reason });
  },

  // Payments
  initializePayment: async (data: {
    order_id: string;
    provider: string;
    callback_url?: string;
  }): Promise<{ success: boolean; authorization_url?: string; reference: string }> => {
    return apiClient.post('/payments/initialize/', data);
  },

  verifyPayment: async (data: {
    reference: string;
    provider: string;
  }): Promise<{ success: boolean; status: string; order_id: string }> => {
    return apiClient.post('/payments/verify/', data);
  },

  // Tracking
  getShipmentTracking: async (
    trackingNumber: string
  ): Promise<{ success: boolean; shipment: ShipmentTrackingInfo }> => {
    return apiClient.get(`/delivery/tracking/${trackingNumber}/`);
  },

  // Refunds
  listCustomerRefunds: async (): Promise<{ count: number; results: CustomerRefund[] }> => {
    const res: any = await apiClient.get('/refunds/requests/');
    return {
      count: res.count ?? res.data?.count ?? (res.results || []).length,
      results: res.results || res.data?.results || [],
    };
  },

  createRefundRequest: async (data: {
    order_id: string;
    reason: string;
    requested_amount?: number;
  }): Promise<{ success: boolean; refund_id: string }> => {
    return apiClient.post('/refunds/requests/create/', data);
  },

  // Recommendations
  getRecommendations: async (params: {
    context: 'HOME_PAGE' | 'PRODUCT_PAGE' | 'CART_PAGE';
    product_id?: string;
    limit?: number;
  }): Promise<{ success: boolean; sections: RecommendationSection[] }> => {
    return apiClient.get('/recommendations/', { params });
  },

  trackProductView: async (productId: string, sessionId?: string): Promise<{ success: boolean }> => {
    return apiClient.post('/recommendations/views/track/', {
      product_id: productId,
      session_id: sessionId,
    });
  },

  // Chatbot
  startChatSession: async (sessionKey?: string): Promise<{ success: boolean; session: any }> => {
    return apiClient.post('/chatbot/sessions/', { session_key: sessionKey || '' });
  },

  sendChatMessage: async (
    sessionId: string,
    content: string
  ): Promise<{ success: boolean; reply: any }> => {
    return apiClient.post(`/chatbot/sessions/${sessionId}/messages/send/`, { content });
  },

  escalateChat: async (
    sessionId: string,
    data: { subject: string; description: string; priority?: string }
  ): Promise<{ success: boolean; ticket: any }> => {
    return apiClient.post(`/chatbot/sessions/${sessionId}/escalate/`, data);
  },
};
