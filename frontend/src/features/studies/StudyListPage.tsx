import { useState } from 'react'
import { Alert, Button, Chip, MenuItem, Paper, Stack, Table, TableBody, TableCell, TableHead, TableRow, TextField } from '@mui/material'
import { useQuery } from '@tanstack/react-query'
import { Link, useOutletContext } from 'react-router-dom'
import { api, type CurrentUser } from '../../services/api/client'
import type { Page, Study } from '../../services/api/types'
import { PageTitle, QueryState } from '../../components/common/QueryState'

export function StudyListPage({ worklist = false }: { worklist?: boolean }) {
  const me = useOutletContext<CurrentUser>()
  const [search, setSearch] = useState('')
  const [status, setStatus] = useState(worklist ? 'READY_FOR_REVIEW' : '')
  const [priority, setPriority] = useState('')
  const [from, setFrom] = useState('')
  const [page, setPage] = useState(1)
  const prefix = me.roles.includes('DOCTOR') ? '/doctor' : me.roles.includes('STAFF') ? '/staff' : '/patient'
  const params = new URLSearchParams({ q: search, page: String(page) })
  if (status) params.set('status', status)
  if (priority) params.set('priority', priority)
  if (from) params.set('from_date', from)
  const studies = useQuery({ queryKey: ['studies', params.toString()], queryFn: () => api<Page<Study>>('/studies?' + params), refetchInterval: 10000 })
  return <>
    <PageTitle title={worklist ? 'Doctor worklist' : prefix === '/patient' ? 'My studies' : 'Studies'} subtitle="Track each study through its clinical workflow." />
    <Stack direction="row" spacing={2} sx={{ mb: 3, flexWrap: 'wrap', gap: 1 }}>
      <TextField size="small" label="Patient or study code" value={search} onChange={e => { setSearch(e.target.value); setPage(1) }} />
      <TextField select size="small" label="Status" value={status} onChange={e => { setStatus(e.target.value); setPage(1) }} sx={{ minWidth: 180 }}>
        <MenuItem value="">All states</MenuItem>{['DRAFT','UPLOADING','INGESTED','AI_QUEUED','AI_PROCESSING','AI_COMPLETED','HERMES_PROCESSING','NEED_MORE_DATA','READY_FOR_REVIEW','DOCTOR_REVIEWING','REVIEWED','SIGNED','RELEASED','ARCHIVED'].map(state => <MenuItem value={state} key={state}>{state.replaceAll('_', ' ')}</MenuItem>)}
      </TextField>
      <TextField select size="small" label="Priority" value={priority} onChange={e => { setPriority(e.target.value); setPage(1) }} sx={{ minWidth: 130 }}>
        <MenuItem value="">All</MenuItem><MenuItem value="ROUTINE">Routine</MenuItem><MenuItem value="URGENT">Urgent</MenuItem>
      </TextField>
      <TextField size="small" type="date" label="From date" slotProps={{ inputLabel: { shrink: true } }} value={from} onChange={e => { setFrom(e.target.value); setPage(1) }} />
      {me.permissions.includes('studies.write') && <Button component={Link} to="/staff/studies/new" variant="contained">New study</Button>}
    </Stack>
    <QueryState pending={studies.isPending} error={studies.error} retry={studies.refetch} />
    {studies.data && <Paper variant="outlined"><Table><TableHead><TableRow><TableCell>Study</TableCell><TableCell>Patient</TableCell><TableCell>Description</TableCell><TableCell>Status</TableCell><TableCell>Priority</TableCell></TableRow></TableHead>
      <TableBody>{studies.data.items.map(study => <TableRow hover key={study.id}>
        <TableCell><Button component={Link} to={prefix + '/studies/' + study.id}>{study.code}</Button></TableCell>
        <TableCell>{study.patient_name}</TableCell><TableCell>{study.description}</TableCell>
        <TableCell><Chip size="small" label={study.status.replaceAll('_', ' ')} color={study.status === 'RELEASED' ? 'success' : 'default'} /></TableCell>
        <TableCell>{study.priority}</TableCell>
      </TableRow>)}</TableBody></Table>
      {!studies.data.items.length && <Alert severity="info">No studies match these filters.</Alert>}
      <Stack direction="row" sx={{ p: 2 }}><Button disabled={page === 1} onClick={() => setPage(page - 1)}>Previous</Button><Button disabled={page * 20 >= studies.data.total} onClick={() => setPage(page + 1)}>Next</Button></Stack>
    </Paper>}
  </>
}
