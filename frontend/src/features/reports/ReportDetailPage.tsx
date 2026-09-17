import { Button, Paper, Stack, Typography } from '@mui/material'
import { useQuery } from '@tanstack/react-query'
import { Link, useParams } from 'react-router-dom'
import { api } from '../../services/api/client'
import { PageTitle, QueryState } from '../../components/common/QueryState'
import { StatusChip } from '../../components/common/StatusChip'
import type { ReleasedReport } from './ReleasedReportsPage'
export function ReportDetailPage() {
  const { id = '' } = useParams()
  const report = useQuery({ queryKey: ['released-report', id], queryFn: () => api<ReleasedReport>('/reports/released/' + id), retry: false })
  const r = report.data
  return <>
    <PageTitle title="Report detail" subtitle={r ? r.study_code + ' · Version ' + r.number : undefined} />
    <Button component={Link} to="/patient/reports" sx={{ mb: 2 }}>Back to released reports</Button>
    <QueryState pending={report.isPending} error={report.error} retry={report.refetch} />
    {r && <Paper variant="outlined" sx={{ p: 4 }}>
      <Stack direction="row" spacing={2} sx={{ mb: 2 }}><StatusChip status="RELEASED" /><Typography>{r.description}</Typography></Stack>
      <Typography>Doctor: {r.doctor_name}</Typography>
      <Typography color="text.secondary">Signed {new Date(r.signed_at).toLocaleString()} · Released {new Date(r.released_at).toLocaleString()}</Typography>
      {r.amendment_reason && <Typography sx={{ mt: 2 }}>Amendment reason: {r.amendment_reason}</Typography>}
      <Typography sx={{ whiteSpace: 'pre-wrap', my: 4, lineHeight: 1.8 }}>{r.content}</Typography>
      <Button component={Link} to={'/patient/studies/' + r.study_id}>Open study</Button>
    </Paper>}
  </>
}
