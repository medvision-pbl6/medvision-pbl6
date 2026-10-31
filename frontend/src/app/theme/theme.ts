import { createTheme, alpha } from '@mui/material/styles'

// MedVision Living Healthcare Design Tokens
export const MEDVISION_COLORS = {
  navy: '#123B5D',
  blue: '#2478CF',
  cyan: '#15B8C8',
  mint: '#56CFAE',
  softSky: '#D6EBF8',
  bgWhite: '#DEF0FA', // Distinct Soothing Hospital Blue background
  hospitalSky: '#CEE5F5',
  cardWhite: '#FFFFFF',
  lavender: '#9185DE',
  warmAccent: '#F4BA67',
  emerald: '#059669',
  amber: '#D97706',
  crimson: '#DC2626',
  slateDark: '#0E2439',
  slateMuted: '#385570',
  borderLight: 'rgba(36, 120, 207, 0.18)',
  borderMuted: '#CCE3F5',
}

export const theme = createTheme({
  palette: {
    mode: 'light',
    primary: {
      main: MEDVISION_COLORS.blue,
      dark: MEDVISION_COLORS.navy,
      light: '#4C95E0',
      contrastText: '#FFFFFF',
    },
    secondary: {
      main: MEDVISION_COLORS.cyan,
      dark: '#0E93A0',
      light: '#E2FAF8',
      contrastText: '#FFFFFF',
    },
    info: {
      main: '#0284C7',
      light: '#E0F2FE',
      dark: '#0369A1',
    },
    success: {
      main: MEDVISION_COLORS.emerald,
      light: '#D1FAE5',
      dark: '#047857',
    },
    warning: {
      main: MEDVISION_COLORS.amber,
      light: '#FEF3C7',
      dark: '#B45309',
    },
    error: {
      main: MEDVISION_COLORS.crimson,
      light: '#FEE2E2',
      dark: '#B91C1C',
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
      '"Plus Jakarta Sans"',
      '"Inter"',
      '-apple-system',
      'BlinkMacSystemFont',
      '"Segoe UI"',
      'Roboto',
      '"Helvetica Neue"',
      'Arial',
      'sans-serif',
    ].join(','),
    fontSize: 15,
    h1: {
      fontWeight: 800,
      letterSpacing: '-0.035em',
      lineHeight: 1.15,
      color: MEDVISION_COLORS.navy,
    },
    h2: {
      fontWeight: 800,
      letterSpacing: '-0.025em',
      lineHeight: 1.2,
      color: MEDVISION_COLORS.navy,
    },
    h3: {
      fontWeight: 750,
      letterSpacing: '-0.02em',
      lineHeight: 1.25,
      color: MEDVISION_COLORS.navy,
    },
    h4: {
      fontWeight: 700,
      letterSpacing: '-0.015em',
      lineHeight: 1.3,
      color: MEDVISION_COLORS.navy,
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
      lineHeight: 1.5,
    },
    subtitle2: {
      fontWeight: 600,
      lineHeight: 1.5,
    },
    body1: {
      fontSize: '0.975rem',
      lineHeight: 1.6,
      color: MEDVISION_COLORS.slateDark,
    },
    body2: {
      fontSize: '0.875rem',
      lineHeight: 1.55,
      color: MEDVISION_COLORS.slateMuted,
    },
    button: {
      textTransform: 'none',
      fontWeight: 700,
      letterSpacing: '0.01em',
    },
    overline: {
      fontWeight: 800,
      letterSpacing: '0.08em',
      lineHeight: 1.5,
    },
  },
  shape: {
    borderRadius: 16,
  },
  components: {
    MuiCssBaseline: {
      styleOverrides: {
        html: {
          scrollBehavior: 'smooth',
          colorScheme: 'light',
        },
        body: {
          backgroundColor: MEDVISION_COLORS.bgWhite,
          color: MEDVISION_COLORS.slateDark,
          WebkitFontSmoothing: 'antialiased',
          MozOsxFontSmoothing: 'grayscale',
        },
        '*': {
          boxSizing: 'border-box',
        },
        /* Keyframes for Continuous Living Healthcare Animations */
        '@keyframes mv-float-slow': {
          '0%, 100%': { transform: 'translateY(0px) rotate(0deg)' },
          '50%': { transform: 'translateY(-8px) rotate(0.4deg)' },
        },
        '@keyframes mv-float-gentle': {
          '0%, 100%': { transform: 'translateY(0px)' },
          '50%': { transform: 'translateY(-5px)' },
        },
        '@keyframes mv-pulse-glow': {
          '0%, 100%': {
            boxShadow: '0 0 20px rgba(21, 184, 200, 0.25)',
            opacity: 0.9,
          },
          '50%': {
            boxShadow: '0 0 35px rgba(21, 184, 200, 0.45)',
            opacity: 1,
          },
        },
        '@keyframes mv-ambient-drift': {
          '0%': { transform: 'translate(0px, 0px) scale(1)' },
          '33%': { transform: 'translate(25px, -18px) scale(1.06)' },
          '66%': { transform: 'translate(-18px, 15px) scale(0.96)' },
          '100%': { transform: 'translate(0px, 0px) scale(1)' },
        },
        '@keyframes mv-ambient-drift-rev': {
          '0%': { transform: 'translate(0px, 0px) scale(1)' },
          '33%': { transform: 'translate(-25px, 20px) scale(1.08)' },
          '66%': { transform: 'translate(20px, -16px) scale(0.94)' },
          '100%': { transform: 'translate(0px, 0px) scale(1)' },
        },
        '@keyframes mv-ecg-trace': {
          '0%': { strokeDashoffset: 1200 },
          '100%': { strokeDashoffset: 0 },
        },
        '@keyframes mv-qr-scan': {
          '0%': { top: '4%', opacity: 0.85 },
          '50%': { top: '94%', opacity: 1 },
          '100%': { top: '4%', opacity: 0.85 },
        },
        '@keyframes mv-emergency-pulse': {
          '0%, 100%': {
            boxShadow: '0 0 16px rgba(239, 68, 68, 0.45), inset 0 0 8px rgba(239, 68, 68, 0.2)',
            borderColor: 'rgba(239, 68, 68, 0.65)',
          },
          '50%': {
            boxShadow: '0 0 32px rgba(249, 115, 22, 0.7), inset 0 0 16px rgba(249, 115, 22, 0.35)',
            borderColor: 'rgba(249, 115, 22, 0.95)',
          },
        },
        '@keyframes mv-ping': {
          '0%': { transform: 'scale(1)', opacity: 0.8 },
          '75%, 100%': { transform: 'scale(2.4)', opacity: 0 },
        },
        /* Accessibility: Strict Reduced Motion */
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
          borderRadius: 12,
          paddingInline: 20,
          fontWeight: 700,
          transition: 'all 200ms cubic-bezier(0.4, 0, 0.2, 1)',
          '&:not(.Mui-disabled):active': {
            transform: 'scale(0.98)',
          },
        },
        contained: {
          boxShadow: '0 4px 14px 0 rgba(36, 120, 207, 0.28)',
          '&:hover': {
            boxShadow: '0 6px 20px 0 rgba(36, 120, 207, 0.40)',
            transform: 'translateY(-1px)',
          },
          '&.MuiButton-containedPrimary': {
            background: `linear-gradient(135deg, ${MEDVISION_COLORS.navy} 0%, ${MEDVISION_COLORS.blue} 100%)`,
          },
          '&.MuiButton-containedSecondary': {
            background: `linear-gradient(135deg, ${MEDVISION_COLORS.cyan} 0%, ${MEDVISION_COLORS.mint} 100%)`,
            color: '#0A3F45',
          },
        },
        outlined: {
          borderWidth: '1.5px',
          borderColor: 'rgba(36, 120, 207, 0.25)',
          '&:hover': {
            borderWidth: '1.5px',
            borderColor: MEDVISION_COLORS.blue,
            backgroundColor: alpha(MEDVISION_COLORS.blue, 0.04),
          },
        },
      },
    },
    MuiCard: {
      styleOverrides: {
        root: {
          borderRadius: 18,
          border: '1px solid rgba(23, 105, 170, 0.08)',
          boxShadow: '0 8px 30px -4px rgba(18, 59, 93, 0.06)',
          transition: 'transform 240ms ease, box-shadow 240ms ease, border-color 240ms ease',
          backgroundColor: '#FFFFFF',
          overflow: 'hidden',
          '&:hover': {
            boxShadow: '0 14px 38px -6px rgba(18, 59, 93, 0.10)',
          },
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
          borderRadius: 16,
          border: '1px solid rgba(23, 105, 170, 0.08)',
          boxShadow: '0 6px 24px -2px rgba(18, 59, 93, 0.05)',
        },
      },
    },
    MuiOutlinedInput: {
      styleOverrides: {
        root: {
          borderRadius: 12,
          backgroundColor: '#FFFFFF',
          transition: 'border-color 180ms ease, box-shadow 180ms ease',
          '& .MuiOutlinedInput-notchedOutline': {
            borderColor: '#D0DCE7',
          },
          '&:hover .MuiOutlinedInput-notchedOutline': {
            borderColor: MEDVISION_COLORS.blue,
          },
          '&.Mui-focused': {
            boxShadow: `0 0 0 3px ${alpha(MEDVISION_COLORS.blue, 0.15)}`,
          },
          '&.Mui-focused .MuiOutlinedInput-notchedOutline': {
            borderColor: MEDVISION_COLORS.blue,
            borderWidth: 2,
          },
        },
        input: {
          paddingBlock: 13,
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
    MuiChip: {
      styleOverrides: {
        root: {
          borderRadius: 9,
          fontWeight: 700,
          fontSize: '0.8rem',
        },
      },
    },
    MuiTableCell: {
      styleOverrides: {
        head: {
          backgroundColor: '#F3F7FA',
          fontWeight: 750,
          color: MEDVISION_COLORS.navy,
          borderBottom: `2px solid ${MEDVISION_COLORS.borderMuted}`,
          letterSpacing: '0.01em',
        },
        root: {
          borderColor: '#EBF1F6',
          paddingBlock: 14,
          fontSize: '0.925rem',
        },
      },
    },
    MuiDialog: {
      styleOverrides: {
        paper: {
          borderRadius: 22,
          boxShadow: '0 25px 60px -15px rgba(18, 59, 93, 0.22)',
          border: '1px solid rgba(255, 255, 255, 0.8)',
        },
      },
    },
    MuiAlert: {
      styleOverrides: {
        root: {
          borderRadius: 14,
          alignItems: 'center',
          fontWeight: 500,
        },
      },
    },
  },
})
