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
    const res: any = await apiClient.get('/store/config/');
    return res?.data || res;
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
    const res: any = await apiClient.get(`/catalog/products/${idOrSlug}/`);
    return {
      success: res?.success ?? true,
      product: res?.product || res?.data || res,
    };
  },

  listCategories: async (): Promise<{ success: boolean; categories: StorefrontCategory[] }> => {
    const res: any = await apiClient.get('/catalog/categories/');
    const categories = res?.categories || res?.data || (Array.isArray(res) ? res : []);
    return { success: true, categories };
  },

  // Cart
  getCart: async (sessionId?: string): Promise<{ success: boolean; cart: CartSummary }> => {
    const headers = sessionId ? { 'X-Cart-Session': sessionId } : {};
    const res: any = await apiClient.get('/cart/', { headers });
    return {
      success: res?.success ?? true,
      cart: res?.cart || res?.data || res,
    };
  },

  addToCart: async (
    data: { product_id: string; variant_id?: string; quantity: number },
    sessionId?: string
  ): Promise<{ success: boolean; cart: CartSummary }> => {
    const headers = sessionId ? { 'X-Cart-Session': sessionId } : {};
    const res: any = await apiClient.post('/cart/items/add/', data, { headers });
    return {
      success: res?.success ?? true,
      cart: res?.cart || res?.data || res,
    };
  },

  updateCartItem: async (
    itemId: string,
    quantity: number,
    sessionId?: string
  ): Promise<{ success: boolean; cart: CartSummary }> => {
    const headers = sessionId ? { 'X-Cart-Session': sessionId } : {};
    const res: any = await apiClient.patch(`/cart/items/${itemId}/`, { quantity }, { headers });
    return {
      success: res?.success ?? true,
      cart: res?.cart || res?.data || res,
    };
  },

  removeCartItem: async (itemId: string, sessionId?: string): Promise<{ success: boolean; cart: CartSummary }> => {
    const headers = sessionId ? { 'X-Cart-Session': sessionId } : {};
    const res: any = await apiClient.delete(`/cart/items/${itemId}/`, { headers });
    return {
      success: res?.success ?? true,
      cart: res?.cart || res?.data || res,
    };
  },

  // Checkout & Orders
  checkout: async (
    data: {
      customer_email: string;
      shipping_address: Record<string, any>;
      delivery_option: string;
      customer_phone?: string;
      billing_address?: Record<string, any>;
      notes?: string;
    },
    sessionId?: string
  ): Promise<{ success: boolean; order_id: string; order_number: string; total_amount: string }> => {
    const headers = sessionId ? { 'X-Cart-Session': sessionId } : {};
    const res: any = await apiClient.post('/orders/checkout/', data, { headers });
    const orderData = res?.data || res;
    return {
      success: res?.success ?? true,
      order_id: orderData?.id || orderData?.order_id || res?.order_id,
      order_number: orderData?.order_number || res?.order_number,
      total_amount: orderData?.total_amount || res?.total_amount,
    };
  },

  listCustomerOrders: async (): Promise<{ count: number; results: CustomerOrderSummary[] }> => {
    const res: any = await apiClient.get('/orders/');
    return {
      count: res.count ?? res.data?.count ?? (res.results || []).length,
      results: res.results || res.data?.results || [],
    };
  },

  getCustomerOrderDetails: async (orderId: string): Promise<{ success: boolean; order: CustomerOrderDetail }> => {
    const res: any = await apiClient.get(`/orders/${orderId}/`);
    return {
      success: res?.success ?? true,
      order: res?.order || res?.data || res,
    };
  },

  cancelCustomerOrder: async (orderId: string, reason?: string): Promise<{ success: boolean }> => {
    return apiClient.post(`/orders/${orderId}/cancel/`, { reason: reason || 'Customer requested cancellation' });
  },

  // Payments
  initializePayment: async (data: {
    order_id: string;
    provider: string;
    callback_url?: string;
  }): Promise<{ success: boolean; authorization_url?: string; reference: string }> => {
    const res: any = await apiClient.post('/payments/initialize/', data);
    const pData = res?.data || res;
    return {
      success: res?.success ?? true,
      authorization_url: pData?.checkout_url || pData?.authorization_url,
      reference: pData?.reference,
    };
  },

  verifyPayment: async (data: {
    reference: string;
    provider: string;
  }): Promise<{ success: boolean; status: string; order_id: string }> => {
    const res: any = await apiClient.post('/payments/verify/', data);
    const pData = res?.data || res;
    return {
      success: res?.success ?? true,
      status: pData?.status || 'PAID',
      order_id: pData?.order || pData?.order_id || '',
    };
  },

  // Tracking
  getShipmentTracking: async (
    trackingNumber: string
  ): Promise<{ success: boolean; shipment: ShipmentTrackingInfo }> => {
    const res: any = await apiClient.get(`/delivery/tracking/${trackingNumber}/`);
    return {
      success: res?.success ?? true,
      shipment: res?.shipment || res?.data || res,
    };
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
    const res: any = await apiClient.post('/refunds/requests/create/', data);
    const rData = res?.data || res;
    return {
      success: res?.success ?? true,
      refund_id: rData?.id || rData?.refund_id || '',
    };
  },

  // Recommendations
  getRecommendations: async (params: {
    context: 'HOME_PAGE' | 'PRODUCT_PAGE' | 'CART_PAGE';
    product_id?: string;
    limit?: number;
  }): Promise<{ success: boolean; sections: RecommendationSection[] }> => {
    const res: any = await apiClient.get('/recommendations/', { params });
    const sections = res?.sections || res?.data || (Array.isArray(res) ? res : []);
    return { success: true, sections };
  },

  trackProductView: async (productId: string, sessionId?: string): Promise<{ success: boolean }> => {
    return apiClient.post('/recommendations/views/track/', {
      product_id: productId,
      session_id: sessionId,
    });
  },

  // Chatbot
  startChatSession: async (sessionKey?: string): Promise<{ success: boolean; session: any }> => {
    const res: any = await apiClient.post('/chatbot/sessions/', { session_key: sessionKey || '' });
    return {
      success: res?.success ?? true,
      session: res?.session || res?.data || res,
    };
  },

  sendChatMessage: async (
    sessionId: string,
    content: string
  ): Promise<{ success: boolean; reply: any }> => {
    const res: any = await apiClient.post(`/chatbot/sessions/${sessionId}/messages/send/`, { content });
    return {
      success: res?.success ?? true,
      reply: res?.reply || res?.data || res,
    };
  },

  escalateChat: async (
    sessionId: string,
    data: { subject: string; description: string; priority?: string }
  ): Promise<{ success: boolean; ticket: any }> => {
    const res: any = await apiClient.post(`/chatbot/sessions/${sessionId}/escalate/`, data);
    return {
      success: res?.success ?? true,
      ticket: res?.ticket || res?.data || res,
    };
  },
};
