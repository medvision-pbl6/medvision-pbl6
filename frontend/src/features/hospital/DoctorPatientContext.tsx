import { useState } from 'react'
import { Alert, Button, Card, CardContent, Chip, Divider, Grid, Stack, TextField, Typography } from '@mui/material'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { useTranslation } from 'react-i18next'
import { api } from '../../services/api/client'
import { workflowLabel } from './labels'
import { Encounter } from './types'

function formatDiagnosis(diag: unknown): string {
  if (!diag) return 'Chưa có chẩn đoán cuối'
  if (typeof diag === 'string') return diag
  if (typeof diag === 'object' && diag !== null) {
    const d = diag as { code?: string; name?: string; notes?: string }
    return `${d.code ? `[${d.code}] ` : ''}${d.name || d.notes || 'Chẩn đoán xác định'}`
  }
  return 'Chưa có chẩn đoán cuối'
}

export function DoctorPatientContext({ encounter }: { encounter: Encounter }) {
  const { i18n } = useTranslation()
  const cache = useQueryClient()
  const patient = encounter.patient
  const [historyText, setHistoryText] = useState('')
  const [medName, setMedName] = useState('')
  const [medDose, setMedDose] = useState('')

  const addHistory = useMutation({
    mutationFn: () => api('/patients/' + patient?.id + '/history', { method: 'POST', body: JSON.stringify({ description: historyText.trim() }) }),
    onSuccess: () => {
      setHistoryText('')
      void cache.invalidateQueries({ queryKey: ['encounter', encounter.id] })
      if (patient?.id) void cache.invalidateQueries({ queryKey: ['patient', patient.id] })
    },
  })

  const addMedication = useMutation({
    mutationFn: () => api('/patients/' + patient?.id + '/medications', { method: 'POST', body: JSON.stringify({ name: medName.trim(), dose: medDose.trim() }) }),
    onSuccess: () => {
      setMedName('')
      setMedDose('')
      void cache.invalidateQueries({ queryKey: ['encounter', encounter.id] })
      if (patient?.id) void cache.invalidateQueries({ queryKey: ['patient', patient.id] })
    },
  })

  return <Grid container spacing={2}>
    <Grid size={{ xs: 12, lg: 5 }}><Card sx={{ height: '100%' }}><CardContent><Typography variant="h6">Tóm tắt người bệnh</Typography><Stack spacing={1} sx={{ mt: 2 }}>
      <Typography variant="h5">{patient?.full_name}</Typography>
      <Typography>Mã người bệnh: <b>{patient?.code}</b></Typography>
      <Typography>Ngày sinh: {patient?.date_of_birth || 'Chưa cập nhật'}</Typography>
      <Typography>Lý do khám: {encounter.reason_for_visit}</Typography>
      <Divider /><Typography sx={{ fontWeight: 700 }}>Tiền sử</Typography>
      {encounter.medical_history?.length ? encounter.medical_history.map((row, index) => <Typography key={index}>• {row.description || row.condition}{row.notes ? ` — ${row.notes}` : ''}</Typography>) : <Typography color="text.secondary">Chưa ghi nhận tiền sử.</Typography>}
      {patient?.id && (
        <Stack direction={{ xs: 'column', sm: 'row' }} spacing={1} sx={{ pt: 0.5 }}>
          <TextField size="small" label="Thêm tiền sử bệnh nền" value={historyText} onChange={e => setHistoryText(e.target.value)} fullWidth />
          <Button size="small" variant="outlined" disabled={!historyText.trim() || addHistory.isPending} onClick={() => addHistory.mutate()} sx={{ whiteSpace: 'nowrap', fontWeight: 700 }}>Thêm tiền sử</Button>
        </Stack>
      )}
      {addHistory.isError && <Alert severity="error">{addHistory.error.message}</Alert>}
      <Typography sx={{ fontWeight: 700, mt: 1 }}>Thuốc đang dùng</Typography>
      {encounter.current_medications?.length ? encounter.current_medications.map((row, index) => <Typography key={index}>• {row.name} {row.dose} {row.frequency}</Typography>) : <Typography color="text.secondary">Chưa ghi nhận thuốc đang dùng.</Typography>}
      {patient?.id && (
        <Stack direction={{ xs: 'column', sm: 'row' }} spacing={1} sx={{ pt: 0.5 }}>
          <TextField size="small" label="Tên thuốc đang dùng" value={medName} onChange={e => setMedName(e.target.value)} sx={{ flex: 1.2 }} />
          <TextField size="small" label="Liều dùng" value={medDose} onChange={e => setMedDose(e.target.value)} sx={{ flex: 1 }} />
          <Button size="small" variant="outlined" disabled={!medName.trim() || !medDose.trim() || addMedication.isPending} onClick={() => addMedication.mutate()} sx={{ whiteSpace: 'nowrap', fontWeight: 700 }}>Thêm thuốc</Button>
        </Stack>
      )}
      {addMedication.isError && <Alert severity="error">{addMedication.error.message}</Alert>}
    </Stack></CardContent></Card></Grid>
    <Grid size={{ xs: 12, lg: 7 }}><Card sx={{ height: '100%' }}><CardContent><Typography variant="h6">Dòng thời gian ca khám</Typography><Stack spacing={1.5} sx={{ mt: 2 }}>
      {encounter.events?.length ? encounter.events.map(event => <Stack key={event.id} direction={{ xs: 'column', md: 'row' }} spacing={2} sx={{ alignItems: { md: 'center' } }}><Typography color="text.secondary" sx={{ minWidth: 150 }}>{new Date(event.created_at).toLocaleString('vi-VN')}</Typography><Chip size="small" label={workflowLabel(event.to_state || event.to_status || '', i18n.language)} /><Typography>{event.actor_name || 'Hệ thống'}{(event.reason || event.note) ? ` — ${event.reason || event.note}` : ''}</Typography></Stack>) : <Typography color="text.secondary">Chưa có sự kiện.</Typography>}
    </Stack></CardContent></Card></Grid>
    <Grid size={12}><Card><CardContent><Typography variant="h6">Các lần khám trước</Typography><Stack spacing={1} sx={{ mt: 2 }}>
      {encounter.previous_encounters?.length ? encounter.previous_encounters.map(previous => <Card key={previous.id} variant="outlined"><CardContent><Stack direction={{ xs: 'column', md: 'row' }} spacing={2}><Typography sx={{ fontWeight: 700 }}>{previous.code}</Typography><Typography sx={{ flex: 1 }}>{previous.reason_for_visit}</Typography><Typography>{formatDiagnosis(previous.final_diagnosis)}</Typography><Typography color="text.secondary">{previous.medications?.join(', ') || 'Không có đơn thuốc'}</Typography></Stack></CardContent></Card>) : <Typography color="text.secondary">Chưa có lần khám trước.</Typography>}
    </Stack></CardContent></Card></Grid>
  </Grid>
}
