import { PatientSummary } from './PatientSummary'
import { StudyListPage } from '../studies/StudyListPage'
import { useState } from 'react'
import { Alert, Button, Paper, Stack, TextField, Typography } from '@mui/material'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Link, useOutletContext, useParams } from 'react-router-dom'
import { api, type CurrentUser } from '../../services/api/client'
import type { Patient } from '../../services/api/types'
import { PageTitle, QueryState } from '../../components/common/QueryState'
import { useTranslation } from 'react-i18next'

export function PatientDetailPage() {
  const { t } = useTranslation(['patient', 'common'])
  const { id } = useParams()
  const me = useOutletContext<CurrentUser>()
  const canWritePatient = me.permissions.includes('patients.write')
  const canWriteClinicalHistory = me.permissions.includes('consultations.write')
  const canCreateStudy = me.permissions.includes('studies.write')
  const queryClient = useQueryClient()
  const patient = useQuery({ queryKey: ['patient', id], queryFn: () => api<Patient>('/patients/' + id) })
  const [portalEmail, setPortalEmail] = useState('')
  const linkPortal = useMutation({
    mutationFn: () => api('/patients/' + id + '/portal-account', { method: 'POST', body: JSON.stringify({ email: portalEmail }) }),
    onSuccess: () => { setPortalEmail(''); void queryClient.invalidateQueries({ queryKey: ['patient', id] }) },
  })
  const [history, setHistory] = useState('')
  const [medication, setMedication] = useState('')
  const [dose, setDose] = useState('')
  const canReadStudies = me.permissions.includes('studies.read')
  const [edit, setEdit] = useState<{
    full_name: string
    phone: string
    address: string
    citizen_id?: string
    insurance_number?: string
    emergency_contact_name: string
    emergency_contact_phone: string
    is_active: boolean
  } | null>(null)
  const save = useMutation({
    mutationFn: () => api('/patients/' + id, { method: 'PATCH', body: JSON.stringify(edit) }),
    onSuccess: () => { setEdit(null); void queryClient.invalidateQueries({ queryKey: ['patient', id] }) },
  })
  const add = useMutation({
    mutationFn: (kind: 'history' | 'medications') => api('/patients/' + id + '/' + kind, {
      method: 'POST', body: JSON.stringify(kind === 'history' ? { description: history } : { name: medication, dose }),
    }),
    onSuccess: () => { setHistory(''); setMedication(''); setDose(''); void queryClient.invalidateQueries({ queryKey: ['patient', id] }) },
  })
  return <>
    <QueryState pending={patient.isPending} error={patient.error} retry={patient.refetch} />
    {patient.data && <>
      <PageTitle title={patient.data.full_name} subtitle={patient.data.code + ' · ' + patient.data.date_of_birth} />
      <PatientSummary id={id!} />
      <Stack direction="row" spacing={2} sx={{ mb: 3, flexWrap: 'wrap', gap: 1.5 }}>
        {canCreateStudy && <Button component={Link} to={'/staff/studies/new?patient_id=' + id} variant="contained">{t('detail.createStudy')}</Button>}
        {canWritePatient && <Button variant="outlined" onClick={() => setEdit({
          full_name: patient.data.full_name,
          phone: patient.data.phone || '',
          address: patient.data.address || '',
          ...(patient.data.citizen_id !== undefined ? { citizen_id: patient.data.citizen_id ?? '' } : {}),
          ...(patient.data.insurance_number !== undefined ? { insurance_number: patient.data.insurance_number ?? '' } : {}),
          emergency_contact_name: patient.data.emergency_contact_name ?? '',
          emergency_contact_phone: patient.data.emergency_contact_phone ?? '',
          is_active: patient.data.is_active,
        })}>{t('detail.editPatient')}</Button>}
      </Stack>
      {canWritePatient && (
        <Paper variant="outlined" sx={{ p: 3, mb: 3 }}><Typography variant="h6" sx={{ mb: 1.5 }}>{t('detail.portal')}</Typography>
          {patient.data.user_id ? <Typography>{t('detail.portalLinked')}</Typography> : <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2}><TextField label={t('form.portalEmail')} type="email" spellCheck={false} fullWidth value={portalEmail} onChange={e => setPortalEmail(e.target.value)} /><Button variant="outlined" sx={{ flexShrink: 0 }} disabled={!portalEmail || linkPortal.isPending} onClick={() => linkPortal.mutate()}>{t('form.linkPortal')}</Button></Stack>}
          {linkPortal.error && <Alert severity="error" sx={{ mt: 1.5 }}>{linkPortal.error.message}</Alert>}
        </Paper>
      )}
      {canWritePatient && edit && <Paper variant="outlined" sx={{ p: 3, mb: 3 }}><Stack spacing={2}>
        <TextField label={t('form.fullName')} value={edit.full_name} onChange={e => setEdit({ ...edit, full_name: e.target.value })} />
        <TextField label={t('form.phone')} type="tel" autoComplete="tel" slotProps={{ htmlInput: { inputMode: 'tel' } }} value={edit.phone} onChange={e => setEdit({ ...edit, phone: e.target.value })} />
        <TextField label={t('form.address')} value={edit.address} onChange={e => setEdit({ ...edit, address: e.target.value })} />
        {edit.citizen_id !== undefined && (
          <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2}>
            <TextField label="Số CCCD / CMND" fullWidth slotProps={{ htmlInput: { inputMode: 'numeric' } }} value={edit.citizen_id} onChange={e => setEdit({ ...edit, citizen_id: e.target.value })} />
            <TextField label="Mã thẻ BHYT" fullWidth value={edit.insurance_number || ''} onChange={e => setEdit({ ...edit, insurance_number: e.target.value })} />
          </Stack>
        )}
        <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2}>
          <TextField label="Người liên hệ khẩn cấp" fullWidth value={edit.emergency_contact_name} onChange={e => setEdit({ ...edit, emergency_contact_name: e.target.value })} />
          <TextField label="SĐT liên hệ khẩn cấp" type="tel" autoComplete="tel" fullWidth slotProps={{ htmlInput: { inputMode: 'tel' } }} value={edit.emergency_contact_phone} onChange={e => setEdit({ ...edit, emergency_contact_phone: e.target.value })} />
        </Stack>
        {save.isError && <Alert severity="error">{save.error.message}</Alert>}
        <Stack direction="row" spacing={1.5}>
          <Button variant="contained" onClick={() => save.mutate()} disabled={save.isPending || !edit.full_name.trim()}>{t('form.save')}</Button>
          <Button onClick={() => setEdit(null)} disabled={save.isPending}>{t('common:cancel', { defaultValue: 'Hủy' })}</Button>
        </Stack>
      </Stack></Paper>}
      {save.isSuccess && <Alert severity="success" sx={{ mb: 2 }}>{t('detail.saved')}</Alert>}
      {add.isSuccess && <Alert severity="success" sx={{ mb: 2 }}>{t('detail.updated')}</Alert>}
      <Paper variant="outlined" sx={{ p: 3, mb: 3 }}><Typography variant="h6" sx={{ mb: 1 }}>{t('detail.history')}</Typography>
        {!patient.data.medical_history?.length && <Typography color="text.secondary">{t('detail.noHistory')}</Typography>}
        {patient.data.medical_history?.map(item => <Typography key={item.id} sx={{ my: 1 }}>{item.description}</Typography>)}
        {canWriteClinicalHistory && (
          <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2} sx={{ mt: 2 }}><TextField label={t('detail.historyEntry')} value={history} onChange={e => setHistory(e.target.value)} fullWidth />
            <Button variant="outlined" sx={{ flexShrink: 0 }} disabled={!history || add.isPending} onClick={() => add.mutate('history')}>{t('detail.add')}</Button></Stack>
        )}
      </Paper>
      <Paper variant="outlined" sx={{ p: 3 }}><Typography variant="h6" sx={{ mb: 1 }}>{t('detail.medications')}</Typography>
        {!patient.data.medications?.length && <Typography color="text.secondary">{t('detail.noMedications')}</Typography>}
        {patient.data.medications?.map(item => <Typography key={item.id} sx={{ my: 1 }}>{item.name} — {item.dose}</Typography>)}
        {canWriteClinicalHistory && (
          <Stack spacing={2} direction={{ xs: 'column', sm: 'row' }} sx={{ mt: 2 }}>
            <TextField label={t('detail.medication')} fullWidth value={medication} onChange={e => setMedication(e.target.value)} />
            <TextField label={t('detail.dose')} fullWidth value={dose} onChange={e => setDose(e.target.value)} />
            <Button variant="outlined" sx={{ flexShrink: 0 }} disabled={!medication || !dose || add.isPending} onClick={() => add.mutate('medications')}>{t('detail.add')}</Button>
          </Stack>
        )}
        {add.isError && <Alert severity="error" sx={{ mt: 1.5 }}>{add.error.message}</Alert>}
      </Paper>
      {canReadStudies && <Stack sx={{ mt: 4 }}><StudyListPage patientId={id} /></Stack>}
    </>}
  </>
}
