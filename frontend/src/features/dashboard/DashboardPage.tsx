import { useQueries } from '@tanstack/react-query'
import { Alert, Box, Button, Paper, Stack, Typography } from '@mui/material'
import { Link, useLocation, useOutletContext } from 'react-router-dom'
import { api, type CurrentUser } from '../../services/api/client'
import type { Page, Study } from '../../services/api/types'
import { PageTitle, QueryState } from '../../components/common/QueryState'

export function DashboardPage() {
  const me = useOutletContext<CurrentUser>()
  const role = useLocation().pathname.split('/')[1]
  const cards = role === 'doctor'
    ? [['Ready for review', 'READY_FOR_REVIEW'], ['Review in progress', 'DOCTOR_REVIEWING'], ['Reviewed', 'REVIEWED']]
    : role === 'staff' ? [['Draft studies', 'DRAFT'], ['Awaiting images', 'UPLOADING'], ['More data requested', 'NEED_MORE_DATA']]
    : [['My studies', ''], ['Released reports', 'REPORTS']]
  const counts = useQueries({ queries: cards.map(([, status]) => ({
    queryKey: ['dashboard', role, status], queryFn: () => api<Page<Study>>(status === 'REPORTS' ? '/reports/released?page_size=1' : '/studies?page_size=1' + (role === 'patient' ? '&own=true' : '') + (status ? '&status=' + status : '')),
    refetchInterval: 15000,
  })) })
  const error = counts.find(q => q.error)?.error || null
  return <>
    <PageTitle title={role === 'patient' ? 'My dashboard' : role === 'doctor' ? 'Doctor dashboard' : 'Staff dashboard'} subtitle={'Welcome, ' + me.display_name + '. Your workspace at a glance.'} />
    <Button onClick={() => counts.forEach(q => void q.refetch())} disabled={counts.some(q => q.isFetching)} sx={{ mb: 2 }}>Refresh dashboard</Button>
    <QueryState pending={counts.some(q => q.isPending)} error={error} retry={() => counts.forEach(q => void q.refetch())} />
    {!error && <Box sx={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: 2 }}>
      {cards.map(([label, status], index) => <Paper variant="outlined" key={label} sx={{ p: 3 }}>
        <Typography color="text.secondary">{label}</Typography>
        <Typography variant="h3" sx={{ my: 2 }}>{counts[index].data?.total ?? '—'}</Typography>
        <Button component={Link} to={status === 'REPORTS' ? '/patient/reports' : '/' + role + (role === 'doctor' ? '/worklist' : '/studies') + '?status=' + status}>{status === 'REPORTS' ? 'View reports' : 'View studies'}</Button>
      </Paper>)}
    </Box>}
    <Stack direction="row" spacing={2} sx={{ my: 3 }}>
      {role === 'staff' && <><Button variant="contained" component={Link} to="/staff/patients">Manage patients</Button><Button variant="outlined" component={Link} to="/staff/studies/new">Create study</Button></>}
      {role === 'doctor' && <Button variant="contained" component={Link} to="/doctor/worklist">Open worklist</Button>}
    </Stack>
    {role === 'patient' && <Alert severity="info">Your studies appear here. Reports become available after your doctor signs and releases them.</Alert>}
  </>
}
