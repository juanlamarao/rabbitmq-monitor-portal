import { StrictMode, useMemo, useState } from 'react';
import { useMediaQuery } from '@mui/material';
import { createRoot } from 'react-dom/client';
import App from '../App';
import '../styles/global.css';
import ModernLayout from './ModernLayout';
import ModernLogin from './ModernLogin';
import { createModernTheme } from './theme';
import { ModernAppearance, preferenceKey } from './appearance';
import type { ThemePreference } from './appearance';

function ModernApplication() {
  const [preference, setPreference] = useState<ThemePreference>(() => {
    try {
      const saved = localStorage.getItem(preferenceKey);
      return saved === 'light' || saved === 'dark' ? saved : 'system';
    } catch {
      return 'system';
    }
  });
  const systemDark = useMediaQuery('(prefers-color-scheme: dark)');
  const mode = preference === 'system' ? (systemDark ? 'dark' : 'light') : preference;
  const theme = useMemo(() => createModernTheme(mode), [mode]);

  function savePreference(value: ThemePreference) {
    setPreference(value);
    try { localStorage.setItem(preferenceKey, value); }
    catch { /* The preference still applies for this session. */ }
  }

  return <ModernAppearance.Provider value={{ preference, setPreference: savePreference }}>
    <App visualTheme={theme} Layout={ModernLayout} Login={ModernLogin} />
  </ModernAppearance.Provider>;
}

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <ModernApplication />
  </StrictMode>,
);
