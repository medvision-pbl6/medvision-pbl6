import { useEffect, useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { Alert, Box, Card, CardContent, Chip, Stack, Typography } from '@mui/material'
import { useParams } from 'react-router-dom'
import { api } from '../../services/api/client'
import { PulseDot } from '../../components/common/LivingMotion'
import { IconHospital } from '../../components/common/MedicalIcons'
import { SeoHead } from '../../components/common/SeoHead'

type Display = {
  room: string
  room_code: string
  floor: string
  currently_serving: string | null
  next_tickets: string[]
  waiting_count: number
}

export function QueueDisplayPage() {
  const { roomId = '' } = useParams()
  const [now, setNow] = useState(() => new Date())

  useEffect(() => {
    const timer = window.setInterval(() => setNow(new Date()), 1000)
    return () => window.clearInterval(timer)
  }, [])

  const query = useQuery({
    queryKey: ['public-queue', roomId],
    queryFn: () => api<Display>('/queue-display/' + roomId),
    enabled: !!roomId,
    refetchInterval: 3000,
  })

  return (
    <Box
      component="main"
      sx={{
        minHeight: '100vh',
        bgcolor: 'background.default',
        p: { xs: 2.5, md: 6 },
        display: 'flex',
        flexDirection: 'column',
        justifyContent: 'center',
      }}
    >
      <SeoHead title={`${query.data?.room || 'Màn hình gọi số'} — MedVision`} noindex />
      <Stack spacing={4} sx={{ maxWidth: 1120, width: '100%', mx: 'auto', textAlign: 'center' }}>
        <Stack spacing={1} sx={{ alignItems: 'center' }}>
          <Stack direction="row" spacing={1.25} sx={{ alignItems: 'center' }}>
            <Box
              sx={{
                width: 38,
                height: 38,
                borderRadius: 2,
                bgcolor: 'primary.main',
                color: '#FFFFFF',
                display: 'grid',
                placeItems: 'center',
              }}
            >
              <IconHospital sx={{ fontSize: 20 }} />
            </Box>
            <Chip
              icon={<PulseDot color={query.isError ? '#DC2626' : '#059669'} ping={!query.isError} />}
              label={query.isError ? 'Đang kết nối lại máy chủ…' : `Đang chờ: ${query.data?.waiting_count ?? 0} lượt`}
              sx={{ bgcolor: 'background.paper', border: '1px solid', borderColor: 'divider', fontWeight: 700 }}
            />
            <Chip
              label={now.toLocaleTimeString('vi-VN', { hour: '2-digit', minute: '2-digit', second: '2-digit' })}
              sx={{
                bgcolor: 'background.paper',
                border: '1px solid',
                borderColor: 'divider',
                fontWeight: 800,
                fontVariantNumeric: 'tabular-nums',
              }}
            />
          </Stack>
          {query.isError && (
            <Alert severity="warning" sx={{ mt: 1, borderRadius: 2 }}>
              Mất kết nối tạm thời tới máy chủ gọi số. Màn hình sẽ tự động đồng bộ lại khi có mạng.
            </Alert>
          )}
          <Typography variant="h2" component="h1" sx={{ fontWeight: 800, color: 'primary.dark', mt: 1 }}>
            {query.data?.room || 'Phòng khám'}
          </Typography>
          {query.data?.floor && (
            <Typography variant="h5" component="p" color="text.secondary" sx={{ fontWeight: 600 }}>
              {query.data.floor} {query.data.room_code ? `· Mã phòng ${query.data.room_code}` : ''}
            </Typography>
          )}
        </Stack>

        <Card
          sx={{
            border: '2px solid',
            borderColor: 'primary.main',
            boxShadow: '0 16px 44px -10px rgba(15, 52, 84, 0.14)',
            borderRadius: 4,
          }}
        >
          <CardContent sx={{ py: { xs: 4, md: 6 } }}>
            <Typography variant="h5" component="h2" color="text.secondary" sx={{ fontWeight: 700, mb: 1 }}>
              SỐ THỨ TỰ ĐANG PHỤC VỤ
            </Typography>
            <Typography
              aria-live="polite"
              sx={{
                fontSize: { xs: '4.5rem', sm: '6rem', md: '8rem' },
                fontWeight: 800,
                color: 'primary.main',
                lineHeight: 1.08,
                fontVariantNumeric: 'tabular-nums',
              }}
            >
              {query.data?.currently_serving || '—'}
            </Typography>
          </CardContent>
        </Card>

        <Box>
          <Typography variant="h5" component="h2" sx={{ fontWeight: 700, mb: 2, color: 'primary.dark' }}>
            LƯỢT CHUẨN BỊ TIẾP THEO
          </Typography>
          {query.data?.next_tickets.length ? (
            <Stack direction="row" useFlexGap spacing={2.5} sx={{ justifyContent: 'center', flexWrap: 'wrap' }}>
              {query.data.next_tickets.map((ticket) => (
                <Card key={ticket} sx={{ minWidth: 140, borderRadius: 3 }}>
                  <CardContent sx={{ py: 2.5, px: 3.5 }}>
                    <Typography variant="h3" component="p" sx={{ fontWeight: 800, fontVariantNumeric: 'tabular-nums' }}>
                      {ticket}
                    </Typography>
                  </CardContent>
                </Card>
              ))}
            </Stack>
          ) : (
            <Typography color="text.secondary">Chưa có số thứ tự kế tiếp trong hàng chờ.</Typography>
          )}
        </Box>
      </Stack>
    </Box>
  )
}
