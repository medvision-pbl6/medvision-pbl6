import { useState } from 'react'
import { Alert, Button, Dialog, DialogContent, DialogTitle, MenuItem, Paper, Stack, Table, TableBody, TableCell, TableHead, TableRow, TextField } from '@mui/material'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Link, useOutletContext } from 'react-router-dom'
import { api, type CurrentUser } from '../../services/api/client'
import type { Page, Patient } from '../../services/api/types'
import { PageTitle, QueryState } from '../../components/common/QueryState'
import { useTranslation } from 'react-i18next'

const empty = { full_name: '', date_of_birth: '', sex: 'UNKNOWN', phone: '', address: '' }

export function PatientsPage() {
  const { t } = useTranslation(['patient', 'common'])
  const me = useOutletContext<CurrentUser>()
  const canWritePatient = me.permissions.includes('patients.write')
  const [search, setSearch] = useState('')
  const [page, setPage] = useState(1)
  const [open, setOpen] = useState(false)
  const [form, setForm] = useState(empty)
  const client = useQueryClient()
  const patients = useQuery({ queryKey: ['patients', search, page], queryFn: () => api<Page<Patient>>('/patients?q=' + encodeURIComponent(search) + '&page=' + page) })
  const create = useMutation({ mutationFn: () => api<Patient>('/patients', { method: 'POST', body: JSON.stringify(form) }),
    onSuccess: () => { setOpen(false); setForm(empty); client.invalidateQueries({ queryKey: ['patients'] }) } })
  return <>
    <PageTitle title={t('title')} subtitle={t('subtitle')} />
    <Stack direction="row" spacing={2} sx={{ mb: 3 }}>
      <TextField label={t('searchLabel')} size="small" value={search} onChange={e => { setSearch(e.target.value); setPage(1) }} sx={{ flex: 1 }} />
      {canWritePatient && <Button variant="contained" onClick={() => { create.reset(); setOpen(true) }}>{t('newPatient')}</Button>}
    </Stack>
    {create.isSuccess && <Alert severity="success" sx={{ mb: 2 }}>{t('createdSuccess')}</Alert>}
    <QueryState pending={patients.isPending} error={patients.error} retry={patients.refetch} />
    {patients.data && <Paper variant="outlined"><Table><TableHead><TableRow>
      <TableCell>{t('table.patient')}</TableCell><TableCell>{t('table.code')}</TableCell><TableCell>{t('table.dob')}</TableCell><TableCell>{t('table.status')}</TableCell>
    </TableRow></TableHead><TableBody>{patients.data.items.map(patient => <TableRow key={patient.id} hover>
      <TableCell><Button component={Link} to={'/staff/patients/' + patient.id}>{patient.full_name}</Button></TableCell>
      <TableCell>{patient.code}</TableCell><TableCell>{patient.date_of_birth}</TableCell><TableCell>{patient.is_active ? t('status.active') : t('status.inactive')}</TableCell>
    </TableRow>)}</TableBody></Table>
      {!patients.data.items.length && <Alert severity="info">{t('noPatients')}</Alert>}
      <Stack direction="row" spacing={2} sx={{ p: 2 }}><Button disabled={page === 1} onClick={() => setPage(page - 1)}>{t('previous')}</Button>
        <Button disabled={page * 20 >= patients.data.total} onClick={() => setPage(page + 1)}>{t('next')}</Button></Stack>
    </Paper>}
    <Dialog open={open} onClose={() => !create.isPending && setOpen(false)} fullWidth><DialogTitle>{t('newPatient')}</DialogTitle><DialogContent>
      <form onSubmit={e => { e.preventDefault(); create.mutate() }}><Stack spacing={2} sx={{ pt: 1 }}>
        <TextField label={t('form.fullName')} required slotProps={{ htmlInput: { maxLength: 150 } }} value={form.full_name} onChange={e => setForm({ ...form, full_name: e.target.value })} />
        <TextField label={t('table.dob')} type="date" required slotProps={{ inputLabel: { shrink: true }, htmlInput: { max: new Date().toISOString().slice(0, 10) } }} value={form.date_of_birth} onChange={e => setForm({ ...form, date_of_birth: e.target.value })} />
        <TextField select label={t('form.sex')} value={form.sex} onChange={e => setForm({ ...form, sex: e.target.value })}>{['UNKNOWN', 'FEMALE', 'MALE', 'OTHER'].map(sex => <MenuItem key={sex} value={sex}>{t(`sex.${sex}`)}</MenuItem>)}</TextField>
        <TextField label={t('form.phone')} value={form.phone} onChange={e => setForm({ ...form, phone: e.target.value })} />
        <TextField label={t('form.address')} value={form.address} onChange={e => setForm({ ...form, address: e.target.value })} />
        {create.isError && <Alert severity="error">{create.error.message}</Alert>}
        <Button variant="contained" type="submit" disabled={create.isPending}>{t('form.create')}</Button>
      </Stack></form>
    </DialogContent></Dialog>
  </>
}
