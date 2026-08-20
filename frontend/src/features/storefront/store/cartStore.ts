import { create } from 'zustand';

interface CartUIState {
  isCartDrawerOpen: boolean;
  cartSessionId: string;
  openCartDrawer: () => void;
  closeCartDrawer: () => void;
  toggleCartDrawer: () => void;
  setCartSessionId: (id: string) => void;
}

function getInitialSessionId(): string {
  let sid = localStorage.getItem('cf_cart_session_id');
  if (!sid) {
    sid = 'guest_' + Math.random().toString(36).substring(2, 15);
    localStorage.setItem('cf_cart_session_id', sid);
  }
  return sid;
}

export const useCartStore = create<CartUIState>((set) => ({
  isCartDrawerOpen: false,
  cartSessionId: getInitialSessionId(),
  openCartDrawer: () => set({ isCartDrawerOpen: true }),
  closeCartDrawer: () => set({ isCartDrawerOpen: false }),
  toggleCartDrawer: () => set((state) => ({ isCartDrawerOpen: !state.isCartDrawerOpen })),
  setCartSessionId: (id: string) => {
    localStorage.setItem('cf_cart_session_id', id);
    set({ cartSessionId: id });
  },
}));
