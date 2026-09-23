import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { CssBaseline, ThemeProvider, createTheme } from '@mui/material'

const queryClient = new QueryClient()

const theme = createTheme({
    typography: { fontFamily: 'Arial, sans-serif', button: { textTransform: 'none', fontWeight: 600 } },
    shape: { borderRadius: 10 },
    palette: {
        mode: 'light', primary: { main: '#15495a' }, background: { default: '#f3f6f9' },
    },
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
