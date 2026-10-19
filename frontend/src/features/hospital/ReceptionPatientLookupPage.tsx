import { useState } from 'react'
import { Alert, Button, Divider, Paper, Stack, Table, TableBody, TableCell, TableHead, TableRow, TextField, Typography } from '@mui/material'
import { useQuery } from '@tanstack/react-query'
import { api } from '../../services/api/client'
import type { Page, Patient } from '../../services/api/types'
import { PageTitle, QueryState } from '../../components/common/QueryState'
import { useTranslation } from 'react-i18next'

interface ReceptionPatientSummary {
  id: string; code: string; full_name: string; date_of_birth: string; sex: string
  phone: string; address: string; citizen_id_masked: string; insurance_number_masked: string
  emergency_contact_name: string; emergency_contact_phone: string; is_active: boolean
  recent_encounters: Array<{ id: string; code: string; status: string; reason_for_visit: string; created_at: string }>
}

export function ReceptionPatientLookupPage() {
  const { t } = useTranslation()
  const [query, setQuery] = useState('')
  const [selectedId, setSelectedId] = useState<string | null>(null)
  const patients = useQuery({ queryKey: ['reception-patient-lookup', query], queryFn: () => api<Page<Patient>>('/patients?q=' + encodeURIComponent(query)), enabled: query.trim().length >= 2 })
  const summary = useQuery({ queryKey: ['reception-patient-summary', selectedId], queryFn: () => api<ReceptionPatientSummary>('/reception/patients/' + selectedId + '/summary'), enabled: selectedId !== null })
  return <>
    <PageTitle title={t('hospital.patientLookup')} subtitle="Xác minh hồ sơ trước khi tiếp nhận. CCCD và BHYT luôn được che trên màn hình này." />
    <Paper sx={{ p: 3, mb: 3 }}>
      <TextField fullWidth autoFocus label="Tìm theo mã người bệnh, họ tên, điện thoại, CCCD hoặc BHYT" value={query} onChange={event => { setQuery(event.target.value); setSelectedId(null) }} />
      {query.trim().length > 0 && query.trim().length < 2 && <Typography color="text.secondary" sx={{ mt: 2 }}>Nhập ít nhất 2 ký tự để tìm kiếm.</Typography>}
      <QueryState pending={patients.isPending} error={patients.error} retry={patients.refetch} />
      {patients.data && <Table size="small" sx={{ mt: 2 }}><TableHead><TableRow><TableCell>Người bệnh</TableCell><TableCell>Mã hồ sơ</TableCell><TableCell>Ngày sinh</TableCell><TableCell>CCCD</TableCell><TableCell /></TableRow></TableHead><TableBody>
        {patients.data.items.map(patient => <TableRow key={patient.id} selected={patient.id === selectedId}><TableCell>{patient.full_name}</TableCell><TableCell>{patient.code}</TableCell><TableCell>{patient.date_of_birth}</TableCell><TableCell>{patient.citizen_id_masked || '—'}</TableCell><TableCell><Button size="small" onClick={() => setSelectedId(patient.id)}>Xem thông tin</Button></TableCell></TableRow>)}
      </TableBody></Table>}
      {patients.data && !patients.data.items.length && <Alert severity="info" sx={{ mt: 2 }}>Không tìm thấy hồ sơ phù hợp.</Alert>}
    </Paper>
    <QueryState pending={summary.isPending} error={summary.error} retry={summary.refetch} />
    {summary.data && <Paper sx={{ p: 3 }}><Typography variant="h5">{summary.data.full_name}</Typography><Typography color="text.secondary">{summary.data.code} · {summary.data.date_of_birth}</Typography><Divider sx={{ my: 2 }} />
      <Stack spacing={1}><Typography><strong>CCCD:</strong> {summary.data.citizen_id_masked || 'Chưa cập nhật'}</Typography><Typography><strong>BHYT:</strong> {summary.data.insurance_number_masked || 'Chưa cập nhật'}</Typography><Typography><strong>Điện thoại:</strong> {summary.data.phone || 'Chưa cập nhật'}</Typography><Typography><strong>Địa chỉ:</strong> {summary.data.address || 'Chưa cập nhật'}</Typography><Typography><strong>Liên hệ khẩn:</strong> {[summary.data.emergency_contact_name, summary.data.emergency_contact_phone].filter(Boolean).join(' · ') || 'Chưa cập nhật'}</Typography></Stack>
      <Typography variant="h6" sx={{ mt: 3, mb: 1 }}>Lượt khám gần đây</Typography>
      {!summary.data.recent_encounters.length ? <Typography color="text.secondary">Chưa có lượt khám.</Typography> : <Table size="small"><TableHead><TableRow><TableCell>Mã ca khám</TableCell><TableCell>Lý do khám</TableCell><TableCell>Trạng thái</TableCell><TableCell>Thời gian</TableCell></TableRow></TableHead><TableBody>{summary.data.recent_encounters.map(encounter => <TableRow key={encounter.id}><TableCell>{encounter.code}</TableCell><TableCell>{encounter.reason_for_visit}</TableCell><TableCell>{encounter.status}</TableCell><TableCell>{new Date(encounter.created_at).toLocaleString()}</TableCell></TableRow>)}</TableBody></Table>}
    </Paper>}
  </>
}
