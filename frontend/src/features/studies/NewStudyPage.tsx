import { useState } from 'react'
import { Alert, Button, MenuItem, Paper, Stack, TextField } from '@mui/material'
import { useMutation, useQuery } from '@tanstack/react-query'
import { Link, useNavigate, useSearchParams } from 'react-router-dom'
import { api } from '../../services/api/client'
import type { Page, Patient, Study } from '../../services/api/types'
import { PageTitle, QueryState } from '../../components/common/QueryState'
import { useTranslation } from 'react-i18next'

export function NewStudyPage() {
  const { t } = useTranslation('study')
  const [params] = useSearchParams()
  const navigate = useNavigate()
  const [form, setForm] = useState({ patient_id: params.get('patient_id') || '', description: '', modality: 'DX', priority: 'ROUTINE' })
  const [search, setSearch] = useState('')
  const patients = useQuery({ queryKey: ['patients', 'select', search], queryFn: () => api<Page<Patient>>('/patients?page_size=100&q=' + encodeURIComponent(search)) })
  const selected = useQuery({ queryKey: ['patient', form.patient_id], queryFn: () => api<Patient>('/patients/' + form.patient_id), enabled: !!form.patient_id })
  const options = [...(selected.data ? [selected.data] : []), ...(patients.data?.items.filter(p => p.id !== selected.data?.id) || [])]
  const create = useMutation({ mutationFn: () => api<Study>('/studies', { method: 'POST', body: JSON.stringify(form) }),
    onSuccess: study => navigate('/staff/studies/' + study.id + '/setup') })
  return <><PageTitle title={t('new.title')} subtitle={t('new.subtitle')} />
    <Alert
      severity="info"
      sx={{ mb: 2.5, maxWidth: 720, borderRadius: 2.5 }}
      action={
        <Button component={Link} to="/imaging/queue" size="small" color="inherit" sx={{ fontWeight: 700, whiteSpace: 'nowrap' }}>
          Mở Hàng đợi CĐHA
        </Button>
      }
    >
      Lưu ý: Với ca chụp theo chỉ định bác sĩ từ lượt khám V3, KTV Chẩn đoán hình ảnh hãy tiếp nhận & tải ảnh DICOM trực tiếp tại <b>Hàng đợi CĐHA</b>. Biểu mẫu bên dưới dành cho ca chụp độc lập (legacy).
    </Alert>
    <Paper variant="outlined" sx={{ p: { xs: 2.5, md: 4 }, maxWidth: 720, borderRadius: 3 }}><form onSubmit={e => { e.preventDefault(); create.mutate() }}><Stack spacing={3}>
      <TextField label={t('new.searchPatient')} value={search} onChange={e => setSearch(e.target.value)} helperText={t('new.searchHelper')} />
      <QueryState pending={patients.isPending} error={patients.error || selected.error} retry={patients.refetch} />
      {patients.data?.items.length === 0 && <Alert severity="info">{t('new.noPatients')}</Alert>}
      <TextField select required label={t('new.patient')} value={form.patient_id} onChange={e => setForm({ ...form, patient_id: e.target.value })}>
        {options.filter(p => p.is_active).map(p => <MenuItem key={p.id} value={p.id}>{p.full_name} · {p.code}</MenuItem>)}
      </TextField>
      {patients.isError && <Alert severity="error">{patients.error.message}</Alert>}
      <TextField label={t('new.examination')} required value={form.description} onChange={e => setForm({ ...form, description: e.target.value })} />
      <TextField select label={t('new.modality')} value={form.modality} onChange={e => setForm({ ...form, modality: e.target.value })}>{['DX','CR','CT','MR'].map(m => <MenuItem key={m} value={m}>{m}</MenuItem>)}</TextField>
      <TextField select label={t('new.priority')} value={form.priority} onChange={e => setForm({ ...form, priority: e.target.value })}><MenuItem value="ROUTINE">{t('new.routine')}</MenuItem><MenuItem value="URGENT">{t('new.urgent')}</MenuItem></TextField>
      {create.isError && <Alert severity="error">{create.error.message}</Alert>}
      <Button variant="contained" type="submit" disabled={!form.patient_id || !form.description.trim() || create.isPending}>{t('new.create')}</Button>
    </Stack></form></Paper>
  </>
}
