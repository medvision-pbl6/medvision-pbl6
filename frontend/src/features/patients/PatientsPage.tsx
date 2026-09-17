import { useState } from 'react'
import { Alert, Button, Dialog, DialogContent, DialogTitle, MenuItem, Paper, Stack, Table, TableBody, TableCell, TableHead, TableRow, TextField } from '@mui/material'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { api } from '../../services/api/client'
import type { Page, Patient } from '../../services/api/types'
import { PageTitle, QueryState } from '../../components/common/QueryState'

const empty = { full_name: '', date_of_birth: '', sex: 'UNKNOWN', phone: '', address: '' }

export function PatientsPage() {
  const [search, setSearch] = useState('')
  const [page, setPage] = useState(1)
  const [open, setOpen] = useState(false)
  const [form, setForm] = useState(empty)
  const client = useQueryClient()
  const patients = useQuery({ queryKey: ['patients', search, page], queryFn: () => api<Page<Patient>>('/patients?q=' + encodeURIComponent(search) + '&page=' + page) })
  const create = useMutation({ mutationFn: () => api<Patient>('/patients', { method: 'POST', body: JSON.stringify(form) }),
    onSuccess: () => { setOpen(false); setForm(empty); client.invalidateQueries({ queryKey: ['patients'] }) } })
  return <>
    <PageTitle title="Patients" subtitle="Manage patient records and begin a new study." />
    <Stack direction="row" spacing={2} sx={{ mb: 3 }}>
      <TextField label="Search name or patient code" size="small" value={search} onChange={e => { setSearch(e.target.value); setPage(1) }} sx={{ flex: 1 }} />
      <Button variant="contained" onClick={() => { create.reset(); setOpen(true) }}>New patient</Button>
    </Stack>
    {create.isSuccess && <Alert severity="success" sx={{ mb: 2 }}>Patient created successfully.</Alert>}
    <QueryState pending={patients.isPending} error={patients.error} retry={patients.refetch} />
    {patients.data && <Paper variant="outlined"><Table><TableHead><TableRow>
      <TableCell>Patient</TableCell><TableCell>Code</TableCell><TableCell>Date of birth</TableCell><TableCell>Status</TableCell>
    </TableRow></TableHead><TableBody>{patients.data.items.map(patient => <TableRow key={patient.id} hover>
      <TableCell><Button component={Link} to={'/staff/patients/' + patient.id}>{patient.full_name}</Button></TableCell>
      <TableCell>{patient.code}</TableCell><TableCell>{patient.date_of_birth}</TableCell><TableCell>{patient.is_active ? 'Active' : 'Inactive'}</TableCell>
    </TableRow>)}</TableBody></Table>
      {!patients.data.items.length && <Alert severity="info">No patients found.</Alert>}
      <Stack direction="row" spacing={2} sx={{ p: 2 }}><Button disabled={page === 1} onClick={() => setPage(page - 1)}>Previous</Button>
        <Button disabled={page * 20 >= patients.data.total} onClick={() => setPage(page + 1)}>Next</Button></Stack>
    </Paper>}
    <Dialog open={open} onClose={() => !create.isPending && setOpen(false)} fullWidth><DialogTitle>New patient</DialogTitle><DialogContent>
      <form onSubmit={e => { e.preventDefault(); create.mutate() }}><Stack spacing={2} sx={{ pt: 1 }}>
        <TextField label="Full name" required slotProps={{ htmlInput: { maxLength: 150 } }} value={form.full_name} onChange={e => setForm({ ...form, full_name: e.target.value })} />
        <TextField label="Date of birth" type="date" required slotProps={{ inputLabel: { shrink: true }, htmlInput: { max: new Date().toISOString().slice(0, 10) } }} value={form.date_of_birth} onChange={e => setForm({ ...form, date_of_birth: e.target.value })} />
        <TextField select label="Sex" value={form.sex} onChange={e => setForm({ ...form, sex: e.target.value })}>{['UNKNOWN', 'FEMALE', 'MALE', 'OTHER'].map(sex => <MenuItem key={sex} value={sex}>{sex}</MenuItem>)}</TextField>
        <TextField label="Phone" value={form.phone} onChange={e => setForm({ ...form, phone: e.target.value })} />
        <TextField label="Address" value={form.address} onChange={e => setForm({ ...form, address: e.target.value })} />
        {create.isError && <Alert severity="error">{create.error.message}</Alert>}
        <Button variant="contained" type="submit" disabled={create.isPending}>Create patient</Button>
      </Stack></form>
    </DialogContent></Dialog>
  </>
}
