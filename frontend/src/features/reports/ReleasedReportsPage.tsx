import { useState } from 'react'
import { Button, Stack, TextField } from '@mui/material'
import { useQuery } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { api } from '../../services/api/client'
import type { Page } from '../../services/api/types'
import { PageTitle } from '../../components/common/QueryState'
import { DataTable } from '../../components/common/DataTable'
export interface ReleasedReport { id: string; study_id: string; study_code: string; description: string; number: number; signed_at: string; released_at: string; doctor_name: string; content: string; amendment_reason: string }
export function ReleasedReportsPage() {
  const [search, setSearch] = useState(''), [page, setPage] = useState(1), [from, setFrom] = useState(''), [to, setTo] = useState('')
  const params = new URLSearchParams({ q: search, page: String(page) })
  if (from) params.set('from_date', from)
  if (to) params.set('to_date', to)
  const reports = useQuery({ queryKey: ['released-reports', params.toString()], queryFn: () => api<Page<ReleasedReport>>('/reports/released?' + params) })
  return <>
    <PageTitle title="Released reports" subtitle="Read the signed reports your doctor has released to you." />
    <Stack direction="row" sx={{ gap: 2, flexWrap: 'wrap', mb: 3 }}>
      <TextField size="small" label="Study code or examination" value={search} onChange={e => { setSearch(e.target.value); setPage(1) }} />
      <TextField size="small" label="Released from" type="date" slotProps={{ inputLabel: { shrink: true } }} value={from} onChange={e => { setFrom(e.target.value); setPage(1) }} />
      <TextField size="small" label="Released to" type="date" slotProps={{ inputLabel: { shrink: true }, htmlInput: { min: from || undefined } }} value={to} onChange={e => { setTo(e.target.value); setPage(1) }} />
      <Button onClick={() => reports.refetch()} disabled={reports.isFetching}>Refresh reports</Button>
    </Stack>
    <DataTable rows={reports.data?.items || []} total={reports.data?.total || 0} page={page} onPage={setPage} pending={reports.isPending} error={reports.error} retry={reports.refetch} empty="No released reports match these filters."
      columns={[
        { label: 'Report', render: r => <Button component={Link} to={'/patient/reports/' + r.id}>{r.study_code} · v{r.number}</Button> },
        { label: 'Examination', render: r => r.description },
        { label: 'Doctor', render: r => r.doctor_name },
        { label: 'Released', render: r => new Date(r.released_at).toLocaleString() },
      ]} />
  </>
}
