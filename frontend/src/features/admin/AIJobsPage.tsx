import { useState } from 'react'
import { Button, Dialog, DialogContent, DialogTitle, MenuItem, Stack, TextField, Typography } from '@mui/material'
import { useQuery } from '@tanstack/react-query'
import { api } from '../../services/api/client'
import { PageTitle, QueryState } from '../../components/common/QueryState'
import { DataTable } from '../../components/common/DataTable'
import { StatusChip } from '../../components/common/StatusChip'
import type { Page } from '../../services/api/types'
interface Job { id: string; study_code: string; status: string; error_code: string; created_at: string; requested_by: string }
interface JobDetail extends Job { runs: { id: string; attempt: number; adapter: string; status: string; created_at: string; completed_at: string | null }[] }
export function AIJobsPage() {
  const [q, setQ] = useState(''), [status, setStatus] = useState(''), [page, setPage] = useState(1), [selected, setSelected] = useState<string | null>(null)
  const params = new URLSearchParams({ q, page: String(page) })
  if (status) params.set('status', status)
  const jobs = useQuery({ queryKey: ['admin-jobs', params.toString()], queryFn: () => api<Page<Job>>('/admin/ai-jobs?' + params), refetchInterval: 5000 })
  const detail = useQuery({ queryKey: ['admin-job', selected], queryFn: () => api<JobDetail>('/admin/ai-jobs/' + selected), enabled: !!selected, refetchInterval: 5000 })
  return <><PageTitle title="AI jobs" subtitle="Monitor real worker jobs and execution attempts." />
    <Stack direction="row" sx={{ gap: 2, flexWrap: 'wrap', mb: 3 }}>
      <TextField label="Study code" size="small" value={q} onChange={e => { setQ(e.target.value); setPage(1) }} />
      <TextField select label="Job status" size="small" value={status} sx={{ minWidth: 170 }} onChange={e => { setStatus(e.target.value); setPage(1) }}>
        <MenuItem value="">All statuses</MenuItem>{['QUEUED','PROCESSING','COMPLETED','FAILED'].map(s => <MenuItem key={s} value={s}>{s}</MenuItem>)}
      </TextField><Button onClick={() => jobs.refetch()} disabled={jobs.isFetching}>Refresh jobs</Button>
    </Stack>
    <DataTable rows={jobs.data?.items || []} total={jobs.data?.total || 0} page={page} onPage={setPage} pending={jobs.isPending} error={jobs.error} retry={jobs.refetch}
      columns={[
        { label: 'Study', render: r => <Button onClick={() => setSelected(r.id)}>{r.study_code}</Button> },
        { label: 'Job ID', render: r => r.id }, { label: 'Status', render: r => <StatusChip status={r.status} /> },
        { label: 'Error', render: r => r.error_code || 'None' }, { label: 'Created', render: r => new Date(r.created_at).toLocaleString() },
      ]} />
    <Dialog open={!!selected} onClose={() => setSelected(null)} fullWidth maxWidth="md"><DialogTitle>Job execution details</DialogTitle><DialogContent>
      <QueryState pending={detail.isPending} error={detail.error} retry={detail.refetch} />
      {detail.data && <Stack spacing={2}><Typography>{detail.data.study_code} · {detail.data.id}</Typography><StatusChip status={detail.data.status} />
        <Typography>Error: {detail.data.error_code || 'None'}</Typography>
        {!detail.data.runs.length && <Typography>No execution attempts yet.</Typography>}
        {detail.data.runs.map(run => <Typography key={run.id}>Attempt {run.attempt} · {run.adapter} · {run.status} · {new Date(run.created_at).toLocaleString()}{run.completed_at ? ' → ' + new Date(run.completed_at).toLocaleString() : ''}</Typography>)}
      </Stack>}<Button sx={{ mt: 3 }} onClick={() => setSelected(null)}>Close job details</Button>
    </DialogContent></Dialog>
  </>
}
