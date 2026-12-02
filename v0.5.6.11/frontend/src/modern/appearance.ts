import { createContext, useContext } from 'react';

export type ThemePreference = 'system' | 'light' | 'dark';
export const preferenceKey = 'portal-modern-theme';
export const themeOptions: Record<ThemePreference, string> = { system: 'Sistema', light: 'Claro', dark: 'Escuro' };

export const ModernAppearance = createContext<{
  preference: ThemePreference;
  setPreference: (value: ThemePreference) => void;
}>({ preference: 'system', setPreference: () => undefined });

export const useModernAppearance = () => useContext(ModernAppearance);
