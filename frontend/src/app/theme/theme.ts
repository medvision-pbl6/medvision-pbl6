import { createTheme, alpha } from '@mui/material/styles'

// MedVision Clinical Healthcare Design Tokens (WCAG 2.2 AA Verified >= 4.5:1)
export const MEDVISION_COLORS = {
  navy: '#0F3454',
  blue: '#1B6EC2',
  cyan: '#0E7490',
  mint: '#047857',
  softSky: '#E6F1FA',
  bgWhite: '#F2F7FB',
  hospitalSky: '#E4EFF8',
  cardWhite: '#FFFFFF',
  lavender: '#5B5BD6',
  warmAccent: '#D97706',
  emerald: '#047857',
  amber: '#B45309',
  crimson: '#DC2626',
  slateDark: '#0F2537',
  slateMuted: '#415A72',
  borderLight: 'rgba(27, 110, 194, 0.16)',
  borderMuted: '#D5E3F0',
}

export const theme = createTheme({
  palette: {
    mode: 'light',
    primary: {
      main: MEDVISION_COLORS.blue,
      dark: MEDVISION_COLORS.navy,
      light: '#3B82F6',
      contrastText: '#FFFFFF',
    },
    secondary: {
      main: MEDVISION_COLORS.cyan,
      dark: '#155E75',
      light: '#E0F2FE',
      contrastText: '#FFFFFF',
    },
    info: {
      main: '#0369A1',
      light: '#E0F2FE',
      dark: '#075985',
      contrastText: '#FFFFFF',
    },
    success: {
      main: MEDVISION_COLORS.emerald,
      light: '#D1FAE5',
      dark: '#065F46',
      contrastText: '#FFFFFF',
    },
    warning: {
      main: MEDVISION_COLORS.amber,
      light: '#FEF3C7',
      dark: '#92400E',
      contrastText: '#FFFFFF',
    },
    error: {
      main: MEDVISION_COLORS.crimson,
      light: '#FEE2E2',
      dark: '#B91C1C',
      contrastText: '#FFFFFF',
    },
    background: {
      default: MEDVISION_COLORS.bgWhite,
      paper: '#FFFFFF',
    },
    text: {
      primary: MEDVISION_COLORS.slateDark,
      secondary: MEDVISION_COLORS.slateMuted,
    },
    divider: MEDVISION_COLORS.borderMuted,
  },
  typography: {
    fontFamily: [
      '"Be Vietnam Pro"',
      '"Plus Jakarta Sans"',
      '-apple-system',
      'BlinkMacSystemFont',
      '"Segoe UI"',
      'Roboto',
      '"Helvetica Neue"',
      'Arial',
      'sans-serif',
    ].join(','),
    fontSize: 16,
    h1: {
      fontWeight: 800,
      letterSpacing: '-0.03em',
      lineHeight: 1.18,
      color: MEDVISION_COLORS.navy,
      textWrap: 'balance',
    },
    h2: {
      fontWeight: 800,
      letterSpacing: '-0.025em',
      lineHeight: 1.22,
      color: MEDVISION_COLORS.navy,
      textWrap: 'balance',
    },
    h3: {
      fontWeight: 700,
      letterSpacing: '-0.02em',
      lineHeight: 1.26,
      color: MEDVISION_COLORS.navy,
      textWrap: 'balance',
    },
    h4: {
      fontWeight: 700,
      letterSpacing: '-0.015em',
      lineHeight: 1.3,
      color: MEDVISION_COLORS.navy,
      textWrap: 'balance',
    },
    h5: {
      fontWeight: 700,
      lineHeight: 1.35,
      color: MEDVISION_COLORS.navy,
    },
    h6: {
      fontWeight: 700,
      lineHeight: 1.4,
      color: MEDVISION_COLORS.slateDark,
    },
    subtitle1: {
      fontWeight: 600,
      fontSize: '1rem',
      lineHeight: 1.5,
    },
    subtitle2: {
      fontWeight: 600,
      fontSize: '0.925rem',
      lineHeight: 1.5,
    },
    body1: {
      fontSize: '1rem',
      lineHeight: 1.6,
      color: MEDVISION_COLORS.slateDark,
    },
    body2: {
      fontSize: '0.925rem',
      lineHeight: 1.55,
      color: MEDVISION_COLORS.slateMuted,
    },
    caption: {
      fontSize: '0.8125rem',
      lineHeight: 1.5,
      color: MEDVISION_COLORS.slateMuted,
    },
    button: {
      textTransform: 'none',
      fontWeight: 600,
      fontSize: '0.9375rem',
      letterSpacing: '0.005em',
    },
    overline: {
      fontWeight: 700,
      fontSize: '0.75rem',
      letterSpacing: '0.06em',
      lineHeight: 1.5,
    },
  },
  shape: {
    borderRadius: 14,
  },
  components: {
    MuiCssBaseline: {
      styleOverrides: {
        html: {
          scrollBehavior: 'smooth',
          colorScheme: 'light',
          WebkitTextSizeAdjust: '100%',
        },
        body: {
          backgroundColor: MEDVISION_COLORS.bgWhite,
          color: MEDVISION_COLORS.slateDark,
          WebkitFontSmoothing: 'antialiased',
          MozOsxFontSmoothing: 'grayscale',
          caretColor: MEDVISION_COLORS.blue,
          overflowX: 'hidden',
        },
        '*': {
          boxSizing: 'border-box',
        },
        '::selection': {
          backgroundColor: alpha(MEDVISION_COLORS.blue, 0.18),
          color: MEDVISION_COLORS.navy,
        },
        'a, button, [role="button"], input, select, textarea, label': {
          touchAction: 'manipulation',
          WebkitTapHighlightColor: 'rgba(27, 110, 194, 0.12)',
        },
        'a:focus-visible, button:focus-visible, [role="button"]:focus-visible, [tabindex]:focus-visible': {
          outline: `2px solid ${MEDVISION_COLORS.blue}`,
          outlineOffset: '2px',
        },
        '.mv-skip-link': {
          position: 'fixed',
          top: '-120px',
          left: '16px',
          zIndex: 2000,
          padding: '12px 20px',
          minHeight: '44px',
          display: 'inline-flex',
          alignItems: 'center',
          backgroundColor: MEDVISION_COLORS.navy,
          color: '#FFFFFF',
          fontWeight: 700,
          fontSize: '0.95rem',
          borderRadius: '10px',
          textDecoration: 'none',
          boxShadow: '0 10px 28px rgba(15, 52, 84, 0.28)',
          transition: 'top 160ms ease',
          '&:focus, &:focus-visible': {
            top: '14px',
            outline: '3px solid #38BDF8',
            outlineOffset: '2px',
          },
        },
        '::-webkit-scrollbar': {
          width: '10px',
          height: '10px',
        },
        '::-webkit-scrollbar-track': {
          backgroundColor: '#EBF2F8',
        },
        '::-webkit-scrollbar-thumb': {
          backgroundColor: '#B8CCE0',
          borderRadius: '999px',
          border: '2px solid #EBF2F8',
          '&:hover': {
            backgroundColor: '#94B2CE',
          },
        },
        '@keyframes mv-float-slow': {
          '0%, 100%': { transform: 'translateY(0px)' },
          '50%': { transform: 'translateY(-6px)' },
        },
        '@keyframes mv-float-gentle': {
          '0%, 100%': { transform: 'translateY(0px)' },
          '50%': { transform: 'translateY(-4px)' },
        },
        '@keyframes mv-pulse-glow': {
          '0%, 100%': { opacity: 0.75 },
          '50%': { opacity: 1 },
        },
        '@keyframes mv-ambient-drift': {
          '0%': { transform: 'translate(0px, 0px) scale(1)' },
          '50%': { transform: 'translate(16px, -12px) scale(1.03)' },
          '100%': { transform: 'translate(0px, 0px) scale(1)' },
        },
        '@keyframes mv-ambient-drift-rev': {
          '0%': { transform: 'translate(0px, 0px) scale(1)' },
          '50%': { transform: 'translate(-16px, 12px) scale(1.03)' },
          '100%': { transform: 'translate(0px, 0px) scale(1)' },
        },
        '@keyframes mv-ecg-trace': {
          '0%': { strokeDashoffset: 1200 },
          '100%': { strokeDashoffset: 0 },
        },
        '@keyframes mv-ping': {
          '0%': { transform: 'scale(1)', opacity: 0.7 },
          '75%, 100%': { transform: 'scale(2.2)', opacity: 0 },
        },
        '@media (prefers-reduced-motion: reduce)': {
          html: {
            scrollBehavior: 'auto',
          },
          '*, *::before, *::after': {
            animationDuration: '0.01ms !important',
            animationIterationCount: '1 !important',
            transitionDuration: '0.01ms !important',
          },
        },
      },
    },
    MuiButton: {
      styleOverrides: {
        root: {
          minHeight: 44,
          minWidth: 44,
          borderRadius: 11,
          paddingInline: 18,
          paddingBlock: 9,
          fontWeight: 600,
          transition:
            'background-color 180ms cubic-bezier(0.4, 0, 0.2, 1), border-color 180ms cubic-bezier(0.4, 0, 0.2, 1), color 180ms cubic-bezier(0.4, 0, 0.2, 1), box-shadow 180ms cubic-bezier(0.4, 0, 0.2, 1), transform 140ms cubic-bezier(0.4, 0, 0.2, 1)',
          '&:not(.Mui-disabled):active': {
            transform: 'scale(0.985)',
          },
          '&.Mui-focusVisible': {
            outline: `2px solid ${MEDVISION_COLORS.blue}`,
            outlineOffset: 2,
          },
        },
        sizeSmall: {
          minHeight: 44,
          paddingInline: 14,
          paddingBlock: 8,
          fontSize: '0.875rem',
        },
        sizeLarge: {
          minHeight: 50,
          paddingInline: 24,
          paddingBlock: 12,
          fontSize: '1rem',
        },
        contained: {
          boxShadow: '0 2px 8px rgba(15, 52, 84, 0.16)',
          '&:hover': {
            boxShadow: '0 6px 16px rgba(15, 52, 84, 0.24)',
          },
          '&.MuiButton-containedPrimary': {
            backgroundColor: MEDVISION_COLORS.blue,
            '&:hover': {
              backgroundColor: MEDVISION_COLORS.navy,
            },
          },
          '&.MuiButton-containedSecondary': {
            backgroundColor: MEDVISION_COLORS.cyan,
            color: '#FFFFFF',
            '&:hover': {
              backgroundColor: '#155E75',
            },
          },
        },
        outlined: {
          borderWidth: '1.5px',
          borderColor: 'rgba(27, 110, 194, 0.32)',
          '&:hover': {
            borderWidth: '1.5px',
            borderColor: MEDVISION_COLORS.blue,
            backgroundColor: alpha(MEDVISION_COLORS.blue, 0.05),
          },
        },
      },
    },
    MuiIconButton: {
      styleOverrides: {
        root: {
          minWidth: 44,
          minHeight: 44,
          borderRadius: 10,
          transition: 'background-color 160ms ease, color 160ms ease',
          '&.Mui-focusVisible': {
            outline: `2px solid ${MEDVISION_COLORS.blue}`,
            outlineOffset: 2,
          },
        },
        sizeSmall: {
          minWidth: 44,
          minHeight: 44,
          padding: 10,
        },
      },
    },
    MuiCheckbox: {
      styleOverrides: {
        root: {
          padding: 10,
        },
      },
    },
    MuiRadio: {
      styleOverrides: {
        root: {
          padding: 10,
        },
      },
    },
    MuiTab: {
      styleOverrides: {
        root: {
          minHeight: 48,
          paddingInline: 16,
          fontWeight: 600,
          fontSize: '0.9375rem',
          textTransform: 'none',
          transition: 'color 160ms ease, background-color 160ms ease',
        },
      },
    },
    MuiMenuItem: {
      styleOverrides: {
        root: {
          minHeight: 44,
          fontSize: '0.95rem',
          borderRadius: 8,
          marginInline: 4,
          marginBlock: 2,
        },
      },
    },
    MuiCard: {
      styleOverrides: {
        root: {
          borderRadius: 16,
          border: `1px solid ${MEDVISION_COLORS.borderMuted}`,
          boxShadow: '0 2px 12px rgba(15, 52, 84, 0.04)',
          transition: 'box-shadow 200ms ease, border-color 200ms ease, transform 200ms ease',
          backgroundColor: '#FFFFFF',
          overflow: 'hidden',
        },
      },
    },
    MuiCardContent: {
      styleOverrides: {
        root: {
          padding: 24,
          '&:last-child': {
            paddingBottom: 24,
          },
        },
      },
    },
    MuiPaper: {
      styleOverrides: {
        root: {
          borderRadius: 14,
          backgroundImage: 'none',
        },
        elevation1: {
          border: `1px solid ${MEDVISION_COLORS.borderMuted}`,
          boxShadow: '0 2px 12px rgba(15, 52, 84, 0.04)',
        },
        outlined: {
          borderColor: MEDVISION_COLORS.borderMuted,
        },
      },
    },
    MuiOutlinedInput: {
      styleOverrides: {
        root: {
          minHeight: 46,
          borderRadius: 11,
          backgroundColor: '#FFFFFF',
          fontSize: '1rem',
          transition: 'border-color 160ms ease, box-shadow 160ms ease, background-color 160ms ease',
          '& .MuiOutlinedInput-notchedOutline': {
            borderColor: '#C5D6E6',
          },
          '&:hover:not(.Mui-disabled):not(.Mui-error) .MuiOutlinedInput-notchedOutline': {
            borderColor: MEDVISION_COLORS.blue,
          },
          '&.Mui-focused': {
            boxShadow: `0 0 0 3px ${alpha(MEDVISION_COLORS.blue, 0.16)}`,
          },
          '&.Mui-focused .MuiOutlinedInput-notchedOutline': {
            borderColor: MEDVISION_COLORS.blue,
            borderWidth: 2,
          },
          '&.Mui-error.Mui-focused': {
            boxShadow: `0 0 0 3px ${alpha(MEDVISION_COLORS.crimson, 0.16)}`,
          },
          '&.Mui-disabled': {
            backgroundColor: '#F8FAFC',
          },
        },
        sizeSmall: {
          minHeight: 44,
          '& .MuiOutlinedInput-input': {
            paddingBlock: 10,
          },
        },
        input: {
          paddingBlock: 11.5,
          '&::placeholder': {
            color: '#64748B',
            opacity: 1,
          },
        },
      },
    },
    MuiInputLabel: {
      styleOverrides: {
        root: {
          fontWeight: 600,
          color: MEDVISION_COLORS.slateMuted,
          '&.Mui-focused': {
            color: MEDVISION_COLORS.blue,
          },
        },
      },
    },
    MuiFormHelperText: {
      styleOverrides: {
        root: {
          fontSize: '0.8125rem',
          marginTop: 6,
          lineHeight: 1.45,
        },
      },
    },
    MuiChip: {
      styleOverrides: {
        root: {
          borderRadius: 8,
          fontWeight: 600,
          fontSize: '0.8125rem',
          fontVariantNumeric: 'tabular-nums',
        },
      },
    },
    MuiTableContainer: {
      styleOverrides: {
        root: {
          overflowX: 'auto',
        },
      },
    },
    MuiTableCell: {
      styleOverrides: {
        head: {
          backgroundColor: '#F5F9FC',
          fontWeight: 700,
          fontSize: '0.85rem',
          color: MEDVISION_COLORS.navy,
          borderBottom: `1.5px solid ${MEDVISION_COLORS.borderMuted}`,
          letterSpacing: '0.01em',
          whiteSpace: 'nowrap',
        },
        root: {
          borderColor: '#E8F0F7',
          paddingBlock: 14,
          fontSize: '0.9375rem',
          fontVariantNumeric: 'tabular-nums',
        },
      },
    },
    MuiTablePagination: {
      styleOverrides: {
        actions: {
          '& .MuiIconButton-root': {
            minWidth: 44,
            minHeight: 44,
          },
        },
      },
    },
    MuiDialog: {
      styleOverrides: {
        paper: {
          borderRadius: 18,
          boxShadow: '0 24px 56px -12px rgba(15, 52, 84, 0.24)',
          border: `1px solid ${MEDVISION_COLORS.borderMuted}`,
          overscrollBehavior: 'contain',
        },
      },
    },
    MuiDialogTitle: {
      styleOverrides: {
        root: {
          fontWeight: 700,
          color: MEDVISION_COLORS.navy,
          padding: '20px 24px 12px',
        },
      },
    },
    MuiDialogContent: {
      styleOverrides: {
        root: {
          padding: '12px 24px 20px',
          overscrollBehavior: 'contain',
        },
      },
    },
    MuiDialogActions: {
      styleOverrides: {
        root: {
          padding: '12px 24px 20px',
          gap: 8,
        },
      },
    },
    MuiDrawer: {
      styleOverrides: {
        paper: {
          overscrollBehavior: 'contain',
        },
      },
    },
    MuiAlert: {
      styleOverrides: {
        root: {
          borderRadius: 12,
          alignItems: 'flex-start',
          fontWeight: 500,
          lineHeight: 1.55,
        },
        icon: {
          paddingTop: 3,
        },
      },
    },
  },
})
