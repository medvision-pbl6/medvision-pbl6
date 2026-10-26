import {
  Alert,
  Box,
  Button,
  Card,
  CardContent,
  Chip,
  Divider,
  Stack,
  Typography,
} from '@mui/material'
import { Link } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { api } from '../../services/api/client'
import { PageTitle, QueryState } from '../../components/common/QueryState'
import { useTranslation } from 'react-i18next'
import { useStatusI18n } from '../../utils/statusI18n'
import {
  IconActivity,
  IconBrain,
  IconRadiology,
  IconShield,
  IconSparkles,
  IconUser,
} from '../../components/common/MedicalIcons'
import { PulseDot } from '../../components/common/LivingMotion'

interface Dashboard {
  users: number
  studies: Record<string, number>
  ai_jobs: Record<string, number>
  image_bytes: number
  integration_mode: string
  ai_provider: string
  hermes_provider: string
  ai_configured: boolean
  hermes_configured: boolean
  models: { id: string; name: string; version: string; is_mock: boolean }[]
  thresholds: { id: string; version: string }[]
}

export function AdminDashboard() {
  const { t } = useTranslation('admin')
  const statusI18n = useStatusI18n()
  const data = useQuery({
    queryKey: ['admin-dashboard'],
    queryFn: () => api<Dashboard>('/admin/dashboard'),
    refetchInterval: 10000,
  })

  const dashboard = data.data

  return (
    <Stack spacing={3}>
      {/* Title & Action Bar */}
      <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: 2 }}>
        <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
          <Box
            sx={{
              width: 44,
              height: 44,
              borderRadius: 3,
              bgcolor: 'rgba(36, 120, 207, 0.1)',
              color: 'primary.main',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
            }}
          >
            <IconShield sx={{ fontSize: 24 }} />
          </Box>
          <PageTitle title={t('dashboard.title')} subtitle="Tổng quan vận hành hệ thống, tài nguyên AI và hồ sơ số" />
        </Box>

        <Stack direction="row" spacing={1.5} sx={{ flexWrap: 'wrap', gap: 1 }}>
          <Button
            variant="outlined"
            size="small"
            onClick={() => data.refetch()}
            disabled={data.isFetching}
            sx={{ borderRadius: 2, fontWeight: 700 }}
          >
            {t('dashboard.refresh')}
          </Button>
          <Button
            component={Link}
            to="/admin/users"
            variant="contained"
            size="small"
            sx={{ borderRadius: 2, fontWeight: 700 }}
          >
            {t('dashboard.manageUsers')}
          </Button>
          <Button
            component={Link}
            to="/admin/ai-jobs"
            variant="outlined"
            size="small"
            sx={{ borderRadius: 2, fontWeight: 700 }}
          >
            {t('dashboard.inspectJobs')}
          </Button>
        </Stack>
      </Box>

      <QueryState pending={data.isPending} error={data.error} retry={data.refetch} />

      {dashboard && (
        <Stack spacing={3}>
          {dashboard.ai_provider === 'mock' && (
            <Alert severity="warning" sx={{ borderRadius: 2 }}>
              {t('dashboard.providerMock', { provider: 'AI' })}
            </Alert>
          )}
          {dashboard.hermes_provider === 'mock' && (
            <Alert severity="warning" sx={{ borderRadius: 2 }}>
              {t('dashboard.providerMock', { provider: 'Hermes' })}
            </Alert>
          )}

          {/* Hero KPI Bento Grid */}
          <Box
            sx={{
              display: 'grid',
              gridTemplateColumns: { xs: '1fr', sm: 'repeat(2, 1fr)', lg: 'repeat(4, 1fr)' },
              gap: 2.5,
            }}
          >
            {/* KPI 1: Users */}
            <Card sx={{ borderRadius: 3.5, border: '1px solid', borderColor: 'divider' }}>
              <CardContent sx={{ p: 3 }}>
                <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
                  <Typography variant="body2" sx={{ fontWeight: 700, color: 'text.secondary' }}>
                    Người dùng hệ thống
                  </Typography>
                  <Box sx={{ p: 1, borderRadius: 2, bgcolor: 'rgba(36, 120, 207, 0.08)', color: 'primary.main' }}>
                    <IconUser sx={{ fontSize: 20 }} />
                  </Box>
                </Box>
                <Typography variant="h3" sx={{ fontWeight: 900, color: 'primary.dark', my: 1.5 }}>
                  {dashboard.users}
                </Typography>
                <Typography variant="caption" color="text.secondary">
                  Bác sĩ, nhân viên và người bệnh
                </Typography>
              </CardContent>
            </Card>

            {/* KPI 2: Storage */}
            <Card sx={{ borderRadius: 3.5, border: '1px solid', borderColor: 'divider' }}>
              <CardContent sx={{ p: 3 }}>
                <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
                  <Typography variant="body2" sx={{ fontWeight: 700, color: 'text.secondary' }}>
                    Lưu trữ ảnh DICOM
                  </Typography>
                  <Box sx={{ p: 1, borderRadius: 2, bgcolor: 'rgba(21, 184, 200, 0.1)', color: '#15B8C8' }}>
                    <IconRadiology sx={{ fontSize: 20 }} />
                  </Box>
                </Box>
                <Typography variant="h3" sx={{ fontWeight: 900, color: 'primary.dark', my: 1.5 }}>
                  {(dashboard.image_bytes / 1048576).toFixed(1)} <span style={{ fontSize: '1.2rem', fontWeight: 600 }}>MB</span>
                </Typography>
                <Typography variant="caption" color="text.secondary">
                  Tổng dung lượng tệp chẩn đoán hình ảnh
                </Typography>
              </CardContent>
            </Card>

            {/* KPI 3: AI Service */}
            <Card sx={{ borderRadius: 3.5, border: '1px solid', borderColor: 'divider' }}>
              <CardContent sx={{ p: 3 }}>
                <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
                  <Typography variant="body2" sx={{ fontWeight: 700, color: 'text.secondary' }}>
                    AI Service Backend
                  </Typography>
                  <Box sx={{ p: 1, borderRadius: 2, bgcolor: 'rgba(86, 207, 174, 0.12)', color: '#56CFAE' }}>
                    <IconBrain sx={{ fontSize: 20 }} />
                  </Box>
                </Box>
                <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, my: 1.5 }}>
                  <PulseDot color={dashboard.ai_configured ? '#56CFAE' : '#F4BA67'} />
                  <Typography variant="h5" sx={{ fontWeight: 800, color: 'primary.dark' }}>
                    {dashboard.ai_provider.toUpperCase()}
                  </Typography>
                </Box>
                <Typography variant="caption" color="text.secondary">
                  Trạng thái: {dashboard.ai_configured ? 'Đã kết nối' : 'Chưa cấu hình'}
                </Typography>
              </CardContent>
            </Card>

            {/* KPI 4: Hermes Review */}
            <Card sx={{ borderRadius: 3.5, border: '1px solid', borderColor: 'divider' }}>
              <CardContent sx={{ p: 3 }}>
                <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
                  <Typography variant="body2" sx={{ fontWeight: 700, color: 'text.secondary' }}>
                    Hermes Decision Support
                  </Typography>
                  <Box sx={{ p: 1, borderRadius: 2, bgcolor: 'rgba(145, 133, 222, 0.12)', color: '#9185DE' }}>
                    <IconSparkles sx={{ fontSize: 20 }} />
                  </Box>
                </Box>
                <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, my: 1.5 }}>
                  <PulseDot color={dashboard.hermes_configured ? '#56CFAE' : '#F4BA67'} />
                  <Typography variant="h5" sx={{ fontWeight: 800, color: 'primary.dark' }}>
                    {dashboard.hermes_provider.toUpperCase()}
                  </Typography>
                </Box>
                <Typography variant="caption" color="text.secondary">
                  Trạng thái: {dashboard.hermes_configured ? 'Đã kết nối' : 'Chưa cấu hình'}
                </Typography>
              </CardContent>
            </Card>
          </Box>

          {/* Secondary Bento Grid: Studies & AI Jobs Breakdown */}
          <Box
            sx={{
              display: 'grid',
              gridTemplateColumns: { xs: '1fr', lg: '1fr 1fr' },
              gap: 2.5,
            }}
          >
            {/* Studies Matrix */}
            <Card sx={{ borderRadius: 3.5, border: '1px solid', borderColor: 'divider' }}>
              <CardContent sx={{ p: 3 }}>
                <Box sx={{ display: 'flex', alignItems: 'center', gap: 1.5, mb: 2 }}>
                  <IconRadiology sx={{ color: 'primary.main', fontSize: 22 }} />
                  <Typography variant="h6" sx={{ fontWeight: 800, color: 'primary.dark' }}>
                    {t('dashboard.studyStatus')}
                  </Typography>
                </Box>
                <Divider sx={{ mb: 2 }} />
                <Stack spacing={1.5}>
                  {Object.entries(dashboard.studies).length === 0 ? (
                    <Typography color="text.secondary">Chưa có ca chụp ảnh y khoa.</Typography>
                  ) : (
                    Object.entries(dashboard.studies).map(([key, n]) => (
                      <Box
                        key={key}
                        sx={{
                          display: 'flex',
                          alignItems: 'center',
                          justifyContent: 'space-between',
                          p: 1.5,
                          borderRadius: 2,
                          bgcolor: 'background.default',
                        }}
                      >
                        <Typography variant="body2" sx={{ fontWeight: 600 }}>
                          {statusI18n(key)}
                        </Typography>
                        <Chip
                          size="small"
                          label={n}
                          sx={{ fontWeight: 800, bgcolor: 'background.paper', border: '1px solid', borderColor: 'divider' }}
                        />
                      </Box>
                    ))
                  )}
                </Stack>
              </CardContent>
            </Card>

            {/* AI Jobs Matrix */}
            <Card sx={{ borderRadius: 3.5, border: '1px solid', borderColor: 'divider' }}>
              <CardContent sx={{ p: 3 }}>
                <Box sx={{ display: 'flex', alignItems: 'center', gap: 1.5, mb: 2 }}>
                  <IconBrain sx={{ color: '#15B8C8', fontSize: 22 }} />
                  <Typography variant="h6" sx={{ fontWeight: 800, color: 'primary.dark' }}>
                    {t('dashboard.aiJobs')}
                  </Typography>
                </Box>
                <Divider sx={{ mb: 2 }} />
                <Stack spacing={1.5}>
                  {Object.entries(dashboard.ai_jobs).length === 0 ? (
                    <Typography color="text.secondary">Chưa có tiến trình phân tích AI.</Typography>
                  ) : (
                    Object.entries(dashboard.ai_jobs).map(([key, n]) => (
                      <Box
                        key={key}
                        sx={{
                          display: 'flex',
                          alignItems: 'center',
                          justifyContent: 'space-between',
                          p: 1.5,
                          borderRadius: 2,
                          bgcolor: 'background.default',
                        }}
                      >
                        <Typography variant="body2" sx={{ fontWeight: 600 }}>
                          {statusI18n(key)}
                        </Typography>
                        <Chip
                          size="small"
                          label={n}
                          sx={{ fontWeight: 800, bgcolor: 'background.paper', border: '1px solid', borderColor: 'divider' }}
                        />
                      </Box>
                    ))
                  )}
                </Stack>
              </CardContent>
            </Card>
          </Box>

          {/* Tertiary Bento Panel: Models & Clinical Thresholds */}
          <Card sx={{ borderRadius: 3.5, border: '1px solid', borderColor: 'divider' }}>
            <CardContent sx={{ p: 3 }}>
              <Box sx={{ display: 'flex', alignItems: 'center', gap: 1.5, mb: 2 }}>
                <IconActivity sx={{ color: 'primary.main', fontSize: 22 }} />
                <Typography variant="h6" sx={{ fontWeight: 800, color: 'primary.dark' }}>
                  {t('dashboard.integrations')} & Mô hình AI lâm sàng
                </Typography>
              </Box>
              <Divider sx={{ mb: 2 }} />

              <Stack spacing={1.5}>
                <Typography variant="body2" color="text.secondary">
                  <b>Chế độ tích hợp:</b> AI = {dashboard.ai_provider}, Hermes = {dashboard.hermes_provider}
                </Typography>

                <Box sx={{ display: 'flex', gap: 1, flexWrap: 'wrap', pt: 1 }}>
                  {dashboard.models.map((model) => (
                    <Chip
                      key={model.id}
                      icon={<IconBrain sx={{ fontSize: 16 }} />}
                      label={`${model.name} (${model.version})${model.is_mock ? ' · mock' : ''}`}
                      variant="outlined"
                      sx={{ borderRadius: 2, fontWeight: 700 }}
                    />
                  ))}

                  {dashboard.thresholds.map((row) => (
                    <Chip
                      key={row.id}
                      label={`Threshold ${row.version}`}
                      variant="outlined"
                      sx={{ borderRadius: 2, fontWeight: 600 }}
                    />
                  ))}
                </Box>
              </Stack>
            </CardContent>
          </Card>
        </Stack>
      )}
    </Stack>
  )
}
