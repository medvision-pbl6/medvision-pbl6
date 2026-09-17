import { useState } from 'react'
import { Button, MenuItem, Stack, TextField } from '@mui/material'
import { useQuery } from '@tanstack/react-query'
import { Link, useLocation, useOutletContext, useSearchParams } from 'react-router-dom'
import { api, type CurrentUser } from '../../services/api/client'
import type { Page, Study } from '../../services/api/types'
import { PageTitle } from '../../components/common/QueryState'
import { DataTable } from '../../components/common/DataTable'
import { StatusChip } from '../../components/common/StatusChip'

export function StudyListPage({ worklist = false, patientId }: { worklist?: boolean; patientId?: string }) {
  const me = useOutletContext<CurrentUser>(), location = useLocation()
  const [urlParams] = useSearchParams()
  const [search, setSearch] = useState(''), [status, setStatus] = useState(urlParams.get('status') ?? (worklist ? 'READY_FOR_REVIEW' : ''))
  const [priority, setPriority] = useState(''), [from, setFrom] = useState(''), [to, setTo] = useState(''), [page, setPage] = useState(1)
  const prefix = '/' + location.pathname.split('/')[1]
  const params = new URLSearchParams({ q: search, page: String(page) })
  if (prefix === "/patient") params.set("own", "true")
  if (status) params.set('status', status)
  if (priority) params.set('priority', priority)
  if (from) params.set('from_date', from)
  if (to) params.set('to_date', to)
  if (patientId) params.set('patient_id', patientId)
  const studies = useQuery({ queryKey: ['studies', params.toString()], queryFn: () => api<Page<Study>>('/studies?' + params), refetchInterval: 10000 })
  return <>
    <PageTitle title={worklist ? 'Doctor worklist' : prefix === '/patient' ? 'My studies' : patientId ? 'Patient studies' : 'Studies'} subtitle="Track each study through its clinical workflow." />
    <Stack direction="row" sx={{ mb: 3, flexWrap: 'wrap', gap: 2 }}>
      <TextField size="small" label="Patient or study code" value={search} onChange={e => { setSearch(e.target.value); setPage(1) }} />
      <TextField select size="small" label="Status" value={status} onChange={e => { setStatus(e.target.value); setPage(1) }} sx={{ minWidth: 180 }}>
        <MenuItem value="">All states</MenuItem>{['DRAFT','UPLOADING','INGESTED','AI_QUEUED','AI_PROCESSING','AI_COMPLETED','HERMES_PROCESSING','NEED_MORE_DATA','READY_FOR_REVIEW','DOCTOR_REVIEWING','REVIEWED','SIGNED','RELEASED','ARCHIVED'].map(state => <MenuItem value={state} key={state}>{state.replaceAll('_', ' ')}</MenuItem>)}
      </TextField>
      <TextField select size="small" label="Priority" value={priority} onChange={e => { setPriority(e.target.value); setPage(1) }} sx={{ minWidth: 130 }}>
        <MenuItem value="">All</MenuItem><MenuItem value="ROUTINE">Routine</MenuItem><MenuItem value="URGENT">Urgent</MenuItem>
      </TextField>
      <TextField size="small" type="date" label="From date" slotProps={{ inputLabel: { shrink: true } }} value={from} onChange={e => { setFrom(e.target.value); setPage(1) }} />
      <TextField size="small" type="date" label="To date" slotProps={{ inputLabel: { shrink: true }, htmlInput: { min: from || undefined } }} value={to} onChange={e => { setTo(e.target.value); setPage(1) }} />
      <Button onClick={() => studies.refetch()} disabled={studies.isFetching}>Refresh studies</Button>
      {me.permissions.includes('studies.write') && <Button component={Link} to={'/staff/studies/new' + (patientId ? '?patient_id=' + patientId : '')} variant="contained">New study</Button>}
    </Stack>
    <DataTable rows={studies.data?.items || []} total={studies.data?.total || 0} page={page} onPage={setPage} pending={studies.isPending} error={studies.error} retry={studies.refetch} empty="No studies match these filters."
      columns={[
        { label: 'Study', render: s => <Button component={Link} to={prefix + '/studies/' + s.id}>{s.code}</Button> },
        { label: 'Patient', render: s => s.patient_name },
        { label: 'Examination', render: s => s.description },
        { label: 'Status', render: s => <StatusChip status={s.status} /> },
        { label: 'Priority', render: s => <StatusChip status={s.priority} /> },
        { label: 'Created', render: s => new Date(s.created_at).toLocaleDateString() },
      ]} />
  </>
}
