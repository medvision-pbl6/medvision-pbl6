import { PatientSummary } from './PatientSummary'
import { StudyListPage } from '../studies/StudyListPage'
import { useState } from 'react'
import { Alert, Button, Paper, Stack, TextField, Typography } from '@mui/material'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Link, useParams } from 'react-router-dom'
import { api } from '../../services/api/client'
import type { Patient } from '../../services/api/types'
import { PageTitle, QueryState } from '../../components/common/QueryState'

export function PatientDetailPage() {
  const { id } = useParams()
  const queryClient = useQueryClient()
  const patient = useQuery({ queryKey: ['patient', id], queryFn: () => api<Patient>('/patients/' + id) })
  const [portalEmail, setPortalEmail] = useState('')
  const linkPortal = useMutation({ mutationFn: () => api('/patients/' + id + '/portal-account', { method: 'POST', body: JSON.stringify({ email: portalEmail }) }), onSuccess: () => { setPortalEmail(''); void queryClient.invalidateQueries({ queryKey: ['patient', id] }) } })
  const [history, setHistory] = useState('')
  const [medication, setMedication] = useState('')
  const [dose, setDose] = useState('')
  const [edit, setEdit] = useState<{full_name: string; phone: string; address: string; is_active: boolean} | null>(null)
  const save = useMutation({ mutationFn: () => api('/patients/' + id, { method: 'PATCH', body: JSON.stringify(edit) }),
    onSuccess: () => { setEdit(null); queryClient.invalidateQueries({ queryKey: ['patient', id] }) } })
  const add = useMutation({ mutationFn: (kind: 'history' | 'medications') => api('/patients/' + id + '/' + kind, {
    method: 'POST', body: JSON.stringify(kind === 'history' ? { description: history } : { name: medication, dose }) }),
    onSuccess: () => { setHistory(''); setMedication(''); setDose(''); queryClient.invalidateQueries({ queryKey: ['patient', id] }) } })
  return <>
    <QueryState pending={patient.isPending} error={patient.error} retry={patient.refetch} />
    {patient.data && <>
      <PageTitle title={patient.data.full_name} subtitle={patient.data.code + ' · ' + patient.data.date_of_birth} />
      <PatientSummary id={id!} />
      <Stack direction="row" spacing={2} sx={{ mb: 3 }}>
        <Button component={Link} to={'/staff/studies/new?patient_id=' + id} variant="contained">Create study</Button>
        <Button onClick={() => setEdit({ full_name: patient.data.full_name, phone: patient.data.phone, address: patient.data.address, is_active: patient.data.is_active })}>Edit patient</Button>
      </Stack>
      <Paper sx={{ p: 2, mb: 3 }}><Typography variant="h6">Patient portal</Typography>
        {patient.data.user_id ? <Typography>Portal account linked.</Typography> : <Stack direction="row" spacing={2}><TextField label="Patient account email" type="email" value={portalEmail} onChange={e => setPortalEmail(e.target.value)} /><Button disabled={!portalEmail || linkPortal.isPending} onClick={() => linkPortal.mutate()}>Link existing patient account</Button></Stack>}
        {linkPortal.error && <Alert severity="error">{linkPortal.error.message}</Alert>}
      </Paper>
      {edit && <Paper sx={{ p: 3, mb: 3 }}><Stack spacing={2}>
        <TextField label="Full name" value={edit.full_name} onChange={e => setEdit({ ...edit, full_name: e.target.value })} />
        <TextField label="Phone" value={edit.phone} onChange={e => setEdit({ ...edit, phone: e.target.value })} />
        <TextField label="Address" value={edit.address} onChange={e => setEdit({ ...edit, address: e.target.value })} />
        {save.isError && <Alert severity="error">{save.error.message}</Alert>}
        <Button onClick={() => save.mutate()} disabled={save.isPending || !edit.full_name.trim()}>Save patient</Button>
      </Stack></Paper>}
      {save.isSuccess && <Alert severity="success">Patient saved.</Alert>}
      {add.isSuccess && <Alert severity="success">Patient record updated.</Alert>}
      <Paper sx={{ p: 3, mb: 3 }}><Typography variant="h6">Medical history</Typography>
        {!patient.data.medical_history?.length && <Typography color="text.secondary">No history recorded.</Typography>}
        {patient.data.medical_history?.map(item => <Typography key={item.id} sx={{ my: 1 }}>{item.description}</Typography>)}
        <Stack direction="row" spacing={2} sx={{ mt: 2 }}><TextField label="History entry" value={history} onChange={e => setHistory(e.target.value)} fullWidth />
          <Button disabled={!history || add.isPending} onClick={() => add.mutate('history')}>Add</Button></Stack>
      </Paper>
      <Paper sx={{ p: 3 }}><Typography variant="h6">Medications</Typography>
        {!patient.data.medications?.length && <Typography color="text.secondary">No medications recorded.</Typography>}
        {patient.data.medications?.map(item => <Typography key={item.id} sx={{ my: 1 }}>{item.name} — {item.dose}</Typography>)}
        <Stack spacing={2} direction="row" sx={{ mt: 2 }}>
          <TextField label="Medication" value={medication} onChange={e => setMedication(e.target.value)} />
          <TextField label="Dose" value={dose} onChange={e => setDose(e.target.value)} />
          <Button disabled={!medication || !dose || add.isPending} onClick={() => add.mutate('medications')}>Add</Button>
        </Stack>
        {add.isError && <Alert severity="error">{add.error.message}</Alert>}
      </Paper>
      <Stack sx={{ mt: 4 }}><StudyListPage patientId={id} /></Stack>
    </>}
  </>
}
