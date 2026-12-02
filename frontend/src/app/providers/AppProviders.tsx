import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { CssBaseline, ThemeProvider } from '@mui/material'
import { ToastProvider } from '../../components/common/ToastProvider'

const queryClient = new QueryClient()

import { theme } from '../theme/theme'

export const AppProviders = ({ children }: { children: React.ReactNode }) => {
    return (
        <QueryClientProvider client={queryClient}>
            <ThemeProvider theme={theme}>
                <CssBaseline />
                <ToastProvider>{children}</ToastProvider>
            </ThemeProvider>
        </QueryClientProvider>
    )
}
