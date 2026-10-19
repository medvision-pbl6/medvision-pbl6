import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { CssBaseline, ThemeProvider, createTheme } from '@mui/material'

const queryClient = new QueryClient()

const theme = createTheme({
    typography: { fontFamily: 'Inter, "Be Vietnam Pro", Arial, sans-serif', fontSize: 16, h1: { fontWeight: 800 }, h2: { fontWeight: 800 }, h3: { fontWeight: 750 }, h4: { fontWeight: 750 }, body1: { fontSize: '1rem', lineHeight: 1.65 }, button: { textTransform: 'none', fontWeight: 700 } },
    shape: { borderRadius: 12 },
    palette: {
        mode: 'light', primary: { main: '#1769AA', dark: '#124F82' }, secondary: { main: '#0F766E', light: '#DFF5F1' }, background: { default: '#F5F8FC', paper: '#FFFFFF' }, text: { primary: '#172B4D', secondary: '#526579' }, divider: '#E2E8F0', success: { main: '#15803D' }, warning: { main: '#B45309' }, error: { main: '#B91C1C' }, info: { main: '#2563EB' },
    },
    components: { MuiButton: { styleOverrides: { root: { minHeight: 44, transition: 'background-color 180ms ease, box-shadow 180ms ease' } } }, MuiTextField: { defaultProps: { size: 'medium' } }, MuiCard: { styleOverrides: { root: { boxShadow: '0 8px 28px rgba(23,43,77,.07)', border: '1px solid #E2E8F0' } } }, MuiCssBaseline: { styleOverrides: { html: { scrollBehavior: 'smooth' }, '@media (prefers-reduced-motion: reduce)': { html: { scrollBehavior: 'auto' }, '*': { animationDuration: '0.01ms !important', transitionDuration: '0.01ms !important' } } } } },
})

export const AppProviders = ({ children }: { children: React.ReactNode }) => {
    return (
        <QueryClientProvider client={queryClient}>
            <ThemeProvider theme={theme}>
                <CssBaseline />{children}
            </ThemeProvider>
        </QueryClientProvider>
    )
}
