import { useQuery } from '@tanstack/react-query'
import { Box, Typography, CircularProgress, Alert } from '@mui/material'
import { fetchHealth } from '../services/api/client'

export const StatusPage = () => {
    const { data, isLoading, isError, error } = useQuery({
        queryKey: ['health'],
        queryFn: fetchHealth,
        retry: false
    })

    return (
        <Box sx={{ p: 4 }}>
            <Typography variant="h4" gutterBottom>
                MEDVISION AI PLATFORM
            </Typography>
            
            <Box sx={{ mb: 4 }}>
                <Typography variant="h6">Frontend status:</Typography>
                <Alert severity="success">ONLINE</Alert>
            </Box>

            <Box>
                <Typography variant="h6">Backend status:</Typography>
                {isLoading ? (
                    <CircularProgress />
                ) : isError ? (
                    <Alert severity="error">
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
        </Box>
    )
}
