import { create } from 'zustand';
import { PublicStoreConfig } from './types';

interface StoreState {
  config: PublicStoreConfig | null;
  isLoading: boolean;
  error: string | null;
  setConfig: (config: PublicStoreConfig) => void;
  applyTheme: (config: PublicStoreConfig) => void;
}

export const useStoreConfig = create<StoreState>()((set) => ({
  config: null,
  isLoading: false,
  error: null,
  setConfig: (config: PublicStoreConfig) => {
    set({ config });
    // Dynamically apply CSS variables to root document
    if (typeof document !== 'undefined') {
      const root = document.documentElement;
      root.style.setProperty('--color-primary', config.branding.primary_color);
      root.style.setProperty('--color-secondary', config.branding.secondary_color);
      root.style.setProperty('--color-accent', config.branding.accent_color);
      root.style.setProperty('--font-primary', config.branding.font_family);
      document.title = config.store.name;
    }
  },
  applyTheme: (config: PublicStoreConfig) => {
    if (typeof document !== 'undefined') {
      const root = document.documentElement;
      root.style.setProperty('--color-primary', config.branding.primary_color);
      root.style.setProperty('--color-secondary', config.branding.secondary_color);
      root.style.setProperty('--color-accent', config.branding.accent_color);
      root.style.setProperty('--font-primary', config.branding.font_family);
    }
  },
}));
