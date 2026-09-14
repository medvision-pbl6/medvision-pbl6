import { Alert, Box, Button, CircularProgress, Typography } from '@mui/material'

export function QueryState({ pending, error, retry }: { pending: boolean; error: Error | null; retry: () => unknown }) {
  if (pending) return <Box sx={{ p: 5 }}><CircularProgress aria-label="Loading" /></Box>
  if (error) return <Alert severity="error" action={<Button onClick={retry}>Retry</Button>}>{error.message}</Alert>
  return null
}
export function PageTitle({ title, subtitle }: { title: string; subtitle?: string }) {
  return <Box sx={{ mb: 3 }}><Typography variant="h4" sx={{ fontWeight: 700 }}>{title}</Typography>
    {subtitle && <Typography color="text.secondary" sx={{ mt: 1 }}>{subtitle}</Typography>}</Box>
}
