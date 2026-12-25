import { createTheme } from '@mui/material';

export const theme = createTheme({
  palette: {
    mode: 'light',
    primary: { main: '#1f6f68' },
    secondary: { main: '#8a4b2a' },
    error: { main: '#b3261e' },
    warning: { main: '#a66300' },
    success: { main: '#2e7d32' },
    background: { default: '#f6f7f3', paper: '#ffffff' }
  },
  shape: { borderRadius: 8 },
  typography: {
    fontFamily: 'Inter, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif',
    h1: { fontSize: 28, fontWeight: 700 },
    h2: { fontSize: 20, fontWeight: 700 },
    h3: { fontSize: 17, fontWeight: 700 },
    button: { textTransform: 'none', fontWeight: 700, letterSpacing: 0 }
  },
  components: {
    MuiButton: {
      defaultProps: { variant: 'outlined', disableElevation: true },
      styleOverrides: {
        root: {
          minHeight: 38,
          lineHeight: 1.35,
          border: '1px solid currentColor',
          '&.Mui-disabled': { borderColor: '#bdc6c2', color: '#68746f' },
          '&.Mui-focusVisible': { outline: '2px solid currentColor', outlineOffset: 2 }
        },
        contained: {
          borderColor: 'rgba(0, 0, 0, 0.24)',
          '&:hover': { borderColor: 'rgba(0, 0, 0, 0.4)' },
          '&.Mui-focusVisible': { outlineColor: '#1f6f68' }
        }
      }
    },
    MuiIconButton: {
      styleOverrides: {
        root: {
          border: '1px solid currentColor',
          borderRadius: 8,
          '&.Mui-disabled': { borderColor: 'currentColor' }
        }
      }
    },
    MuiPaper: { styleOverrides: { root: { backgroundImage: 'none' } } }
  }
});
