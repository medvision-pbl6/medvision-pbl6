import { useQuery } from '@tanstack/react-query'
import { Box, Card, CardContent, Stack, Typography } from '@mui/material'
import { useParams } from 'react-router-dom'
import { api } from '../../services/api/client'

type Display = { room: string; room_code: string; floor: string; currently_serving: string | null; next_tickets: string[]; waiting_count: number }
export function QueueDisplayPage() {
  const { roomId = '' } = useParams()
  const query = useQuery({ queryKey: ['public-queue', roomId], queryFn: () => api<Display>('/queue-display/' + roomId), enabled: !!roomId, refetchInterval: 3000 })
  return <Box sx={{ minHeight: '100vh', bgcolor: '#eef7fb', p: { xs: 2, md: 6 } }}><Stack spacing={4} sx={{ maxWidth: 1100, mx: 'auto', textAlign: 'center' }}>
    <Box><Typography variant="h2" sx={{ fontWeight: 800 }}>{query.data?.room || 'Phòng khám'}</Typography><Typography variant="h4">{query.data?.floor}</Typography></Box>
    <Card sx={{ border: '4px solid', borderColor: 'primary.main' }}><CardContent sx={{ py: 5 }}><Typography variant="h4">ĐANG PHỤC VỤ</Typography><Typography sx={{ fontSize: { xs: 72, md: 128 }, fontWeight: 900, color: 'primary.main', lineHeight: 1.1 }}>{query.data?.currently_serving || '—'}</Typography></CardContent></Card>
    <Typography variant="h3">TIẾP THEO</Typography><Stack direction="row" spacing={3} sx={{ justifyContent: 'center' }}>{query.data?.next_tickets.map(ticket => <Card key={ticket}><CardContent><Typography variant="h3" sx={{ fontWeight: 800 }}>{ticket}</Typography></CardContent></Card>)}</Stack>
  </Stack></Box>
}