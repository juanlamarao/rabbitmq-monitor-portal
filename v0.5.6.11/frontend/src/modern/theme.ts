import { createTheme } from '@mui/material/styles';

// Semantic light tokens from Design System v0.2, adapted to the Portal's MUI components.
const lightColors = {
  background: '#f8f9fb',
  surface: '#ffffff',
  raised: '#f2f3f6',
  border: '#e1e3e9',
  text: '#202127',
  muted: '#60636e',
  action: '#4f46e5',
  actionText: '#4338ca',
  selected: '#eeedff',
  success: '#167347',
  warning: '#976200',
  danger: '#b91c1c',
  info: '#0369a1',
} as const;

const darkColors = {
  ...lightColors,
  background: '#141518',
  surface: '#191a1e',
  raised: '#212228',
  border: '#30323a',
  text: '#f0f0f3',
  muted: '#a4a5b0',
  actionText: '#a5b4fc',
  selected: '#292a40',
  success: '#67dca0',
  warning: '#f5d16a',
  danger: '#fda4a4',
  info: '#7dd3fc',
} as const;

export const themeColors = (mode: 'light' | 'dark') => mode === 'dark' ? darkColors : lightColors;
export const layout = { expanded: 222, collapsed: 58, topbar: 54, motion: 160 } as const;

export function createModernTheme(mode: 'light' | 'dark') {
  const colors = themeColors(mode);
  return createTheme({
    palette: {
      mode,
      primary: { main: colors.action, dark: '#4338ca', light: colors.actionText, contrastText: '#fff' },
      secondary: { main: colors.muted },
      background: { default: colors.background, paper: colors.surface },
      text: { primary: colors.text, secondary: colors.muted },
      divider: colors.border,
      success: { main: colors.success },
      warning: { main: colors.warning },
      error: { main: colors.danger },
      info: { main: colors.info },
    },
    typography: {
      fontFamily: 'Inter, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif',
      fontSize: 13,
      h4: { fontSize: '1.625rem', fontWeight: 700, letterSpacing: '-.025em' },
      h5: { fontSize: '1.375rem', fontWeight: 700, letterSpacing: '-.02em' },
      h6: { fontSize: '1rem', fontWeight: 650 },
      button: { textTransform: 'none', fontWeight: 650 },
    },
    shape: { borderRadius: 6 },
    components: {
      MuiCssBaseline: { styleOverrides: {
        body: { colorScheme: mode, fontVariantNumeric: 'tabular-nums', '--portal-selected': colors.selected, '--portal-accent-text': colors.actionText,
          '--portal-text': colors.text, '--portal-muted': colors.muted, '--portal-border': colors.border,
          '--portal-success': colors.success, '--portal-warning': colors.warning },
        ':focus-visible': { outline: `2px solid ${colors.action}`, outlineOffset: 2 },
        '@media (prefers-reduced-motion: reduce)': { '*, *::before, *::after': { scrollBehavior: 'auto !important', transitionDuration: '0ms !important' } },
      } },
      MuiCard: { styleOverrides: { root: { border: `1px solid ${colors.border}`, borderRadius: 8, boxShadow: 'none' } } },
      MuiPaper: { styleOverrides: { root: { backgroundImage: 'none' }, rounded: { borderRadius: 8 } } },
      MuiButton: { defaultProps: { disableElevation: true }, styleOverrides: { root: { minHeight: 32 } } },
      MuiTextField: { defaultProps: { size: 'small' } },
      MuiFormControl: { defaultProps: { size: 'small' } },
      MuiSelect: { defaultProps: { size: 'small' } },
      MuiTableHead: { styleOverrides: { root: { backgroundColor: colors.raised } } },
      MuiTableCell: { styleOverrides: {
        root: { borderColor: colors.border, padding: '8px 12px' },
        head: { fontWeight: 650, fontSize: 12, color: colors.muted },
      } },
      MuiTableRow: { styleOverrides: { root: { height: 44, '&.MuiTableRow-hover:hover': { backgroundColor: colors.background } } } },
      MuiChip: { styleOverrides: { root: { borderRadius: 6 } } },
      MuiDialog: { styleOverrides: { paper: { borderRadius: 8 } } },
    },
  });
}
