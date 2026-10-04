import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { CssBaseline, ThemeProvider, createTheme } from '@mui/material'

const queryClient = new QueryClient()

const theme = createTheme({
    typography: { fontFamily: 'Arial, sans-serif', fontSize: 16, body1: { fontSize: '1.0625rem', lineHeight: 1.6 }, button: { textTransform: 'none', fontWeight: 700 } },
    shape: { borderRadius: 10 },
    palette: {
        mode: 'light', primary: { main: '#087b8c' }, secondary: { main: '#2f6fb0' }, background: { default: '#f3f9fc', paper: '#ffffff' },
    },
    components: { MuiButton: { styleOverrides: { root: { minHeight: 44 } } }, MuiTextField: { defaultProps: { size: 'medium' } }, MuiCard: { styleOverrides: { root: { boxShadow: '0 8px 28px rgba(21,73,90,.08)', border: '1px solid #e3edf2' } } } },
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
