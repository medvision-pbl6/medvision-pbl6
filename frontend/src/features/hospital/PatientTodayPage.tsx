import { useEffect, useState } from 'react'
import { useMutation, useQuery } from '@tanstack/react-query'
import {
  Alert,
  Box,
  Button,
  Card,
  CardContent,
  Chip,
  Divider,
  Grid,
  Paper,
  Stack,
  Step,
  StepLabel,
  Stepper,
  Typography,
} from '@mui/material'
import { api } from '../../services/api/client'
import { Encounter } from './types'
import { QueryState } from '../../components/common/QueryState'
import { IconBell, IconBellOff, IconCheck } from '../../components/common/MedicalIcons'
import { PulseDot } from '../../components/common/LivingMotion'
import { ErrorLine, StateBadge } from './hospitalShared'

export function PatientTodayPage() {
  const query = useQuery({
    queryKey: ['patient-today'],
    queryFn: () =>
      api<{
        encounter: Encounter | null
        next_step: {
          department: string
          floor: string
          room: string
          queue_number: string
          currently_serving: string | null
          people_ahead: number | null
          status: string
          is_your_turn: boolean
        } | null
        diagnostic_progress: { id: string; name: string; status: string }[]
        notifications: {
          id: string
          title: string
          message: string
          is_read: boolean
          type?: string
          created_at?: string
        }[]
        inpatient: {
          status: string
          department: string
          floor?: string | null
          room?: string | null
          bed?: string | null
          discharged_at?: string | null
        } | null
      }>('/patient/today'),
    refetchInterval: 5000,
  })

  const step = query.data?.next_step
  const markRead = useMutation({
    mutationFn: (id: string) => api('/notifications/' + id + '/read', { method: 'POST' }),
    onSuccess: () => void query.refetch(),
  })

  const [soundEnabled, setSoundEnabled] = useState(() => localStorage.getItem('medvision-queue-sound') === 'on')

  useEffect(() => {
    if (!soundEnabled || !step?.is_your_turn || !query.data?.encounter) return
    const key = 'medvision-called-' + query.data.encounter.id + '-' + (step.queue_number || 'turn')
    if (sessionStorage.getItem(key)) return
    sessionStorage.setItem(key, 'played')
    const context = new AudioContext()
    const oscillator = context.createOscillator()
    const gain = context.createGain()
    oscillator.connect(gain)
    gain.connect(context.destination)
    oscillator.frequency.value = 660
    gain.gain.value = 0.08
    oscillator.start()
    oscillator.stop(context.currentTime + 0.35)
    oscillator.addEventListener('ended', () => context.close())
  }, [query.data?.encounter, soundEnabled, step?.is_your_turn, step?.queue_number])

  const journeySteps = ['Tiếp đón', 'Khám bác sĩ', 'Cận lâm sàng', 'Kết luận', 'Thu ngân', 'Nhận thuốc / Nội trú']
  const activeJourneyStep = (() => {
    const s = query.data?.encounter?.status
    if (!s) return 0
    if (['REGISTERED', 'INTAKE', 'ROUTED'].includes(s)) return 0
    if (['WAITING_CONSULTATION', 'IN_CONSULTATION'].includes(s)) return 1
    if (['ORDERS_PENDING', 'WAITING_DIAGNOSTIC', 'DIAGNOSTIC_IN_PROGRESS', 'RESULTS_PENDING', 'RESULTS_READY'].includes(s)) return 2
    if (['WAITING_RECONSULTATION', 'IN_RECONSULTATION', 'DIAGNOSED', 'TREATMENT_PLANNED'].includes(s)) return 3
    if (['WAITING_PAYMENT', 'PAID'].includes(s)) return 4
    if (['PHARMACY_WAITING', 'ADMISSION_REQUESTED', 'BED_ASSIGNMENT', 'ADMITTED'].includes(s)) return 5
    return 6
  })()

  return (
    <Stack spacing={3}>
      <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: 2 }}>
        <Box>
          <Typography variant="h4" component="h1" sx={{ fontWeight: 800, color: 'primary.dark' }}>
            Hôm nay tôi cần làm gì?
          </Typography>
          <Typography variant="body2" color="text.secondary">
            Chỉ dẫn từng bước quy trình khám, vị trí phòng khám và gọi số thời gian thực.
          </Typography>
        </Box>

        <Button
          variant={soundEnabled ? 'contained' : 'outlined'}
          color={soundEnabled ? 'primary' : 'inherit'}
          size="small"
          aria-pressed={soundEnabled}
          startIcon={soundEnabled ? <IconBell sx={{ fontSize: 18 }} /> : <IconBellOff sx={{ fontSize: 18 }} />}
          onClick={() => {
            const enabled = !soundEnabled
            setSoundEnabled(enabled)
            localStorage.setItem('medvision-queue-sound', enabled ? 'on' : 'off')
          }}
          sx={{ fontWeight: 700, borderRadius: 2.5 }}
        >
          {soundEnabled ? 'Đã bật âm báo' : 'Bật âm báo số'}
        </Button>
      </Box>

      <ErrorLine error={markRead.error} />
      <QueryState
        pending={query.isPending}
        error={query.error instanceof Error ? query.error : null}
        retry={() => query.refetch()}
      />

      {!query.isPending && !query.isError && !query.data?.encounter && (
        <Alert severity="info" sx={{ borderRadius: 2.5 }}>
          Bạn hiện không có lượt khám nào đang diễn ra hôm nay. Khi đăng ký tại quầy tiếp nhận, quy trình khám sẽ tự động xuất hiện tại đây.
        </Alert>
      )}

      {query.data?.encounter && (
        <Paper
          elevation={0}
          sx={{
            p: { xs: 2, sm: 2.5 },
            borderRadius: 3,
            border: '1px solid',
            borderColor: 'divider',
            bgcolor: 'background.paper',
            overflowX: 'auto',
          }}
        >
          <Stack direction="row" spacing={1} sx={{ alignItems: 'center', justifyContent: 'space-between', mb: 1.5, flexWrap: 'wrap' }}>
            <Typography variant="subtitle1" sx={{ fontWeight: 800, color: 'primary.dark' }}>
              Hành trình khám bệnh hôm nay ({query.data.encounter.code})
            </Typography>
            <StateBadge value={query.data.encounter.status} />
          </Stack>
          <Stepper activeStep={activeJourneyStep} alternativeLabel sx={{ minWidth: 580 }}>
            {journeySteps.map((label, idx) => (
              <Step key={label} completed={activeJourneyStep > idx}>
                <StepLabel>{label}</StepLabel>
              </Step>
            ))}
          </Stepper>
        </Paper>
      )}

      {/* Next Step Hero Destination Card */}
      {step && (
        <Card
          sx={{
            borderRadius: 4,
            border: step.is_your_turn ? '2px solid' : '1px solid',
            borderColor: step.is_your_turn ? 'success.main' : 'divider',
            background: step.is_your_turn
              ? 'linear-gradient(135deg, rgba(5, 150, 105, 0.08) 0%, rgba(255, 255, 255, 0.98) 100%)'
              : 'linear-gradient(135deg, rgba(230, 241, 250, 0.6) 0%, rgba(255, 255, 255, 0.98) 100%)',
            boxShadow: step.is_your_turn
              ? '0 14px 36px -8px rgba(5, 150, 105, 0.22)'
              : '0 6px 24px -4px rgba(15, 52, 84, 0.06)',
            position: 'relative',
            overflow: 'hidden',
          }}
        >
          <CardContent sx={{ p: { xs: 2.5, sm: 4 } }}>
            <Stack direction="row" spacing={1} sx={{ alignItems: 'center', mb: 1 }}>
              <PulseDot color={step.is_your_turn ? '#047857' : '#1B6EC2'} ping={step.is_your_turn} />
              <Chip
                size="small"
                color={step.is_your_turn ? 'success' : 'primary'}
                label="Điểm đến tiếp theo"
              />
            </Stack>

            <Typography variant="h3" component="h2" sx={{ fontWeight: 800, color: 'primary.dark', mb: 0.5 }}>
              {step.room}
            </Typography>
            <Typography variant="h6" component="p" color="text.secondary" sx={{ fontWeight: 600 }}>
              {step.department} · {step.floor}
            </Typography>

            <Divider sx={{ my: 2.5 }} />

            <Grid container spacing={2}>
              <Grid size={{ xs: 12, sm: 4 }}>
                <Paper elevation={0} sx={{ p: 2, borderRadius: 2.5, bgcolor: 'background.paper', border: '1px solid', borderColor: 'divider' }}>
                  <Typography variant="caption" color="text.secondary" sx={{ fontWeight: 700 }}>
                    SỐ CỦA BẠN
                  </Typography>
                  <Typography variant="h4" sx={{ fontWeight: 900, color: 'primary.main', mt: 0.5 }}>
                    {step.queue_number}
                  </Typography>
                </Paper>
              </Grid>

              <Grid size={{ xs: 12, sm: 4 }}>
                <Paper elevation={0} sx={{ p: 2, borderRadius: 2.5, bgcolor: 'background.paper', border: '1px solid', borderColor: 'divider' }}>
                  <Typography variant="caption" color="text.secondary" sx={{ fontWeight: 700 }}>
                    ĐANG PHỤC VỤ
                  </Typography>
                  <Typography variant="h4" sx={{ fontWeight: 900, color: 'text.primary', mt: 0.5 }}>
                    {step.currently_serving || 'Chưa gọi'}
                  </Typography>
                </Paper>
              </Grid>

              <Grid size={{ xs: 12, sm: 4 }}>
                <Paper elevation={0} sx={{ p: 2, borderRadius: 2.5, bgcolor: 'background.paper', border: '1px solid', borderColor: 'divider' }}>
                  <Typography variant="caption" color="text.secondary" sx={{ fontWeight: 700 }}>
                    LƯỢT PHÍA TRƯỚC
                  </Typography>
                  <Typography variant="h4" sx={{ fontWeight: 900, color: 'warning.main', mt: 0.5 }}>
                    {step.people_ahead ?? 0}
                  </Typography>
                </Paper>
              </Grid>
            </Grid>

            {step.is_your_turn && (
              <Alert severity="success" sx={{ mt: 3, borderRadius: 2, fontWeight: 700 }}>
                Đã đến lượt của bạn! Vui lòng vào phòng {step.room} để được phục vụ.
              </Alert>
            )}
          </CardContent>
        </Card>
      )}

      {/* Inpatient Information */}
      {query.data?.inpatient && (
        <Card sx={{ borderRadius: 3, border: '1px solid', borderColor: 'divider' }}>
          <CardContent sx={{ p: 3 }}>
            <Chip size="small" variant="outlined" label="Thông tin điều trị nội trú" sx={{ mb: 1 }} />
            <Typography variant="h5" component="h2" sx={{ fontWeight: 800, mt: 0.5 }}>
              {query.data.inpatient.status === 'REQUESTED'
                ? 'Đang chờ xếp giường nội trú'
                : query.data.inpatient.status === 'ADMITTED'
                  ? 'Đang điều trị nội trú'
                  : 'Đã hoàn tất xuất viện'}
            </Typography>
            <Typography variant="body1" sx={{ mt: 1 }}>
              Khoa: <b>{query.data.inpatient.department}</b>
            </Typography>
            {query.data.inpatient.room && (
              <Typography variant="h6" color="primary.main" sx={{ mt: 0.5, fontWeight: 700 }}>
                {query.data.inpatient.floor} · {query.data.inpatient.room} · Giường {query.data.inpatient.bed}
              </Typography>
            )}
            {query.data.inpatient.discharged_at && (
              <Alert severity="success" sx={{ mt: 2, borderRadius: 2 }}>
                Xuất viện lúc {new Date(query.data.inpatient.discharged_at).toLocaleString('vi-VN')}. Vui lòng làm theo hướng dẫn tái khám của bác sĩ.
              </Alert>
            )}
          </CardContent>
        </Card>
      )}

      {/* Diagnostic Progress */}
      {!!query.data?.diagnostic_progress?.length && (
        <Card sx={{ borderRadius: 3, border: '1px solid', borderColor: 'divider' }}>
          <CardContent sx={{ p: 3 }}>
            <Typography variant="h6" sx={{ fontWeight: 800, color: 'primary.dark', mb: 2 }}>
              Tiến độ chỉ định cận lâm sàng
            </Typography>
            <Stack spacing={1.5}>
              {query.data.diagnostic_progress.map((item) => (
                <Box
                  key={item.id}
                  sx={{
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'space-between',
                    p: 1.5,
                    bgcolor: 'background.default',
                    borderRadius: 2,
                  }}
                >
                  <Stack direction="row" spacing={1} sx={{ alignItems: 'center' }}>
                    {item.status === 'VERIFIED' ? (
                      <IconCheck sx={{ fontSize: 18, color: 'success.main' }} />
                    ) : (
                      <PulseDot color="#1B6EC2" size={8} />
                    )}
                    <Typography variant="body2" sx={{ fontWeight: 700, color: 'text.primary' }}>
                      {item.name}
                    </Typography>
                  </Stack>
                  <StateBadge value={item.status} />
                </Box>
              ))}
            </Stack>
          </CardContent>
        </Card>
      )}

      {/* Notifications */}
      <Box>
        <Typography variant="h6" sx={{ fontWeight: 800, color: 'primary.dark', mb: 1.5 }}>
          Thông báo từ bệnh viện
        </Typography>
        <Stack spacing={1.5}>
          {query.data?.notifications?.length === 0 && (
            <Typography variant="body2" color="text.secondary">
              Không có thông báo mới.
            </Typography>
          )}
          {query.data?.notifications.map((n) => (
            <Alert
              key={n.id}
              severity={n.is_read ? 'info' : 'success'}
              action={
                !n.is_read ? (
                  <Button size="small" disabled={markRead.isPending} onClick={() => markRead.mutate(n.id)}>
                    Đã đọc
                  </Button>
                ) : undefined
              }
              sx={{ borderRadius: 2 }}
            >
              <Stack>
                <b>{n.title}</b>
                <span>{n.message}</span>
                {n.created_at && <small>{new Date(n.created_at).toLocaleString('vi-VN')}</small>}
              </Stack>
            </Alert>
          ))}
        </Stack>
      </Box>
    </Stack>
  )
}
