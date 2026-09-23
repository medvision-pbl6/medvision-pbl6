import { Alert, Button, Paper, Stack, Typography } from '@mui/material'
import { Link } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { api } from '../../services/api/client'
import { PageTitle, QueryState } from '../../components/common/QueryState'
import { useTranslation } from 'react-i18next'
import { useStatusI18n } from '../../utils/statusI18n'

interface Dashboard { users: number; studies: Record<string, number>; ai_jobs: Record<string, number>; image_bytes: number; integration_mode: string; ai_provider: string; hermes_provider: string; ai_configured: boolean; hermes_configured: boolean; models: { id: string; name: string; version: string; is_mock: boolean }[]; thresholds: { id: string; version: string }[] }
export function AdminDashboard() {
  const { t } = useTranslation('admin')
  const statusI18n = useStatusI18n()
  const data = useQuery({ queryKey: ['admin-dashboard'], queryFn: () => api<Dashboard>('/admin/dashboard'), refetchInterval: 10000 })
  return <><PageTitle title={t('dashboard.title')} /><Stack direction="row" spacing={2} sx={{ mb: 3 }}><Button onClick={() => data.refetch()} disabled={data.isFetching}>{t('dashboard.refresh')}</Button><Button component={Link} to="/admin/users">{t('dashboard.manageUsers')}</Button><Button component={Link} to="/admin/ai-jobs">{t('dashboard.inspectJobs')}</Button></Stack><QueryState pending={data.isPending} error={data.error} retry={data.refetch} />
    {data.data && <Stack spacing={2}>
      {data.data.ai_provider === 'mock' && <Alert severity="warning">{t('dashboard.providerMock', { provider: 'AI' })}</Alert>}
      {data.data.hermes_provider === 'mock' && <Alert severity="warning">{t('dashboard.providerMock', { provider: 'Hermes' })}</Alert>}
      <Paper sx={{ p: 3 }}><Typography variant="h6">{t('dashboard.usersCount', { count: data.data.users })} · {t('dashboard.imageSize', { size: (data.data.image_bytes / 1048576).toFixed(2) })}</Typography></Paper>
      <Paper sx={{ p: 3 }}><Typography variant="h6">{t('dashboard.studyStatus')}</Typography>{Object.entries(data.data.studies).map(([key,n]) => <Typography key={key}>{statusI18n(key)}: {n}</Typography>)}</Paper>
      <Paper sx={{ p: 3 }}><Typography variant="h6">{t('dashboard.aiJobs')}</Typography>{Object.entries(data.data.ai_jobs).map(([key,n]) => <Typography key={key}>{statusI18n(key)}: {n}</Typography>)}</Paper>
      <Paper sx={{ p: 3 }}><Typography variant="h6">{t('dashboard.integrations')}</Typography><Typography>{t('dashboard.mode', { mode: 'AI=' + data.data.ai_provider + ', Hermes=' + data.data.hermes_provider })} · {t('dashboard.aiEndpoint', { status: data.data.ai_configured ? t('dashboard.configured') : t('dashboard.notConfigured') })} · {t('dashboard.hermesEndpoint', { status: data.data.hermes_configured ? t('dashboard.configured') : t('dashboard.notConfigured') })}</Typography>
        {data.data.models.map(model => <Typography key={model.id}>{t('dashboard.model', { name: model.name, version: model.version })} {model.is_mock ? '(mock)' : ''}</Typography>)}
        {data.data.thresholds.map(row => <Typography key={row.id}>{t('dashboard.threshold', { version: row.version })}</Typography>)}
      </Paper>
    </Stack>}
  </>
}
