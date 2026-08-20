export const storefrontKeys = {
  all: ['storefront'] as const,
  config: () => [...storefrontKeys.all, 'config'] as const,
  categories: () => [...storefrontKeys.all, 'categories'] as const,
  products: (params?: Record<string, any>) => [...storefrontKeys.all, 'products', params] as const,
  productDetail: (idOrSlug: string) => [...storefrontKeys.all, 'products', idOrSlug] as const,
  cart: (sessionId?: string) => [...storefrontKeys.all, 'cart', sessionId] as const,
  customerOrders: () => [...storefrontKeys.all, 'orders'] as const,
  customerOrderDetail: (id: string) => [...storefrontKeys.all, 'orders', id] as const,
  shipmentTracking: (trackingNumber: string) => [...storefrontKeys.all, 'tracking', trackingNumber] as const,
  customerRefunds: () => [...storefrontKeys.all, 'refunds'] as const,
  recommendations: (context: string, productId?: string) =>
    [...storefrontKeys.all, 'recommendations', context, productId] as const,
};
