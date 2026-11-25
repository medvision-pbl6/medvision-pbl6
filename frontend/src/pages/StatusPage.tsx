import { useQuery } from '@tanstack/react-query'
import { Alert, Box, Container, Paper, Skeleton, Stack, Typography } from '@mui/material'
import { fetchHealth } from '../services/api/client'
import { SeoHead } from '../components/common/SeoHead'

export const StatusPage = () => {
    const { data, isLoading, isError, error } = useQuery({
        queryKey: ['health'],
        queryFn: fetchHealth,
        retry: false
    })

    return (
        <Container maxWidth="sm" sx={{ py: { xs: 4, md: 8 } }}>
            <SeoHead title="Trạng thái hệ thống — MedVision Hospital" noindex />
            <Paper variant="outlined" sx={{ p: { xs: 3, md: 4 }, borderRadius: 3 }}>
                <Typography variant="h4" component="h1" gutterBottom sx={{ fontWeight: 800, color: 'primary.dark' }}>
                    MEDVISION AI PLATFORM
                </Typography>

                <Box sx={{ mb: 3, mt: 2 }}>
                    <Typography variant="h6" sx={{ mb: 1, fontWeight: 700 }}>Frontend status:</Typography>
                    <Alert severity="success">ONLINE</Alert>
                </Box>

                <Box>
                    <Typography variant="h6" sx={{ mb: 1, fontWeight: 700 }}>Backend status:</Typography>
                    {isLoading ? (
                        <Stack spacing={1} role="status" aria-busy="true" aria-label="Checking backend health">
                            <Skeleton variant="rounded" height={64} />
                        </Stack>
                    ) : isError ? (
                        <Alert severity="error" role="alert">
                            OFFLINE: {error instanceof Error ? error.message : 'Unknown error'}
                        </Alert>
                    ) : (
                        <Alert severity="success">
                            Service: {data?.service} <br/>
                            Version: {data?.version} <br/>
                            Status: {data?.status}
                        </Alert>
                    )}
                </Box>
            </Paper>
        </Container>
    )
}
