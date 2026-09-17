import { useState } from 'react'
import { Alert, Button, MenuItem, Paper, Stack, TextField } from '@mui/material'
import { useMutation, useQuery } from '@tanstack/react-query'
import { useNavigate, useSearchParams } from 'react-router-dom'
import { api } from '../../services/api/client'
import type { Page, Patient, Study } from '../../services/api/types'
import { PageTitle, QueryState } from '../../components/common/QueryState'

export function NewStudyPage() {
  const [params] = useSearchParams()
  const navigate = useNavigate()
  const [form, setForm] = useState({ patient_id: params.get('patient_id') || '', description: '', modality: 'DX', priority: 'ROUTINE' })
  const [search, setSearch] = useState('')
  const patients = useQuery({ queryKey: ['patients', 'select', search], queryFn: () => api<Page<Patient>>('/patients?page_size=100&q=' + encodeURIComponent(search)) })
  const selected = useQuery({ queryKey: ['patient', form.patient_id], queryFn: () => api<Patient>('/patients/' + form.patient_id), enabled: !!form.patient_id })
  const options = [...(selected.data ? [selected.data] : []), ...(patients.data?.items.filter(p => p.id !== selected.data?.id) || [])]
  const create = useMutation({ mutationFn: () => api<Study>('/studies', { method: 'POST', body: JSON.stringify(form) }),
    onSuccess: study => navigate('/staff/studies/' + study.id + '/setup') })
  return <><PageTitle title="Create study" subtitle="Start with the patient and the requested examination." />
    <Paper sx={{ p: 4, maxWidth: 720 }}><form onSubmit={e => { e.preventDefault(); create.mutate() }}><Stack spacing={3}>
      <TextField label="Find patient by name or code" value={search} onChange={e => setSearch(e.target.value)} helperText="Search to narrow results; up to 100 matches are shown." />
      <QueryState pending={patients.isPending} error={patients.error || selected.error} retry={patients.refetch} />
      {patients.data?.items.length === 0 && <Alert severity="info">No patients match this search.</Alert>}
      <TextField select required label="Patient" value={form.patient_id} onChange={e => setForm({ ...form, patient_id: e.target.value })}>
        {options.filter(p => p.is_active).map(p => <MenuItem key={p.id} value={p.id}>{p.full_name} · {p.code}</MenuItem>)}
      </TextField>
      {patients.isError && <Alert severity="error">{patients.error.message}</Alert>}
      <TextField label="Examination / description" required value={form.description} onChange={e => setForm({ ...form, description: e.target.value })} />
      <TextField select label="Modality" value={form.modality} onChange={e => setForm({ ...form, modality: e.target.value })}>{['DX','CR','CT','MR'].map(m => <MenuItem key={m} value={m}>{m}</MenuItem>)}</TextField>
      <TextField select label="Priority" value={form.priority} onChange={e => setForm({ ...form, priority: e.target.value })}><MenuItem value="ROUTINE">Routine</MenuItem><MenuItem value="URGENT">Urgent</MenuItem></TextField>
      {create.isError && <Alert severity="error">{create.error.message}</Alert>}
      <Button variant="contained" type="submit" disabled={!form.patient_id || !form.description.trim() || create.isPending}>Create study</Button>
    </Stack></form></Paper>
  </>
}
