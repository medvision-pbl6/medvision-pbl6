import { Alert, Button, Paper, Stack, Typography } from '@mui/material'
import { Link } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { api } from '../../services/api/client'
import { PageTitle, QueryState } from '../../components/common/QueryState'
interface Dashboard { users: number; studies: Record<string, number>; ai_jobs: Record<string, number>; image_bytes: number; integration_mode: string; ai_configured: boolean; hermes_configured: boolean; models: { id: string; name: string; version: string; is_mock: boolean }[]; thresholds: { id: string; version: string }[] }
export function AdminDashboard() {
  const data = useQuery({ queryKey: ['admin-dashboard'], queryFn: () => api<Dashboard>('/admin/dashboard'), refetchInterval: 10000 })
  return <><PageTitle title="Administration" /><Stack direction="row" spacing={2} sx={{ mb: 3 }}><Button onClick={() => data.refetch()} disabled={data.isFetching}>Refresh dashboard</Button><Button component={Link} to="/admin/users">Manage users</Button><Button component={Link} to="/admin/ai-jobs">Inspect AI jobs</Button></Stack><QueryState pending={data.isPending} error={data.error} retry={data.refetch} />
    {data.data && <Stack spacing={2}>
      {data.data.integration_mode === 'mock' && <Alert severity="warning">Development mocks enabled. No AI inference or Hermes reasoning performed.</Alert>}
      <Paper sx={{ p: 3 }}><Typography variant="h6">{data.data.users} users · {(data.data.image_bytes / 1048576).toFixed(2)} MiB original images</Typography></Paper>
      <Paper sx={{ p: 3 }}><Typography variant="h6">Study status</Typography>{Object.entries(data.data.studies).map(([key,n]) => <Typography key={key}>{key}: {n}</Typography>)}</Paper>
      <Paper sx={{ p: 3 }}><Typography variant="h6">AI jobs</Typography>{Object.entries(data.data.ai_jobs).map(([key,n]) => <Typography key={key}>{key}: {n}</Typography>)}</Paper>
      <Paper sx={{ p: 3 }}><Typography variant="h6">Integrations and provenance</Typography><Typography>Mode: {data.data.integration_mode} · AI endpoint: {data.data.ai_configured ? 'Configured' : 'Not configured'} · Hermes endpoint: {data.data.hermes_configured ? 'Configured' : 'Not configured'}</Typography>
        {data.data.models.map(model => <Typography key={model.id}>Model: {model.name} / {model.version} {model.is_mock ? '(mock)' : ''}</Typography>)}
        {data.data.thresholds.map(row => <Typography key={row.id}>Threshold: {row.version}</Typography>)}
      </Paper>
    </Stack>}
  </>
}
