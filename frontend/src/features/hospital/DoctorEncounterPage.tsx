import { useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Alert, Box, Button, Card, CardContent, MenuItem, Stack, TextField, Typography } from '@mui/material'
import { Link, useParams } from 'react-router-dom'
import { ApiError, api } from '../../services/api/client'
import { Department, Encounter, Service } from './types'
import { DoctorDecisionSupportPanel } from './DoctorDecisionSupportPanel'
import { DoctorPatientContext } from './DoctorPatientContext'
import { DiagnosticOrderBuilder } from './DiagnosticOrderBuilder'
import { PrescriptionEditor } from './PrescriptionEditor'
import { workflowLabel } from './labels'
import { useTranslation } from 'react-i18next'

export function DoctorEncounterPage() {
  const { id = '' } = useParams(); const cache = useQueryClient(); const { i18n } = useTranslation()
  const [selectedServices, setSelectedServices] = useState<string[]>([])
  const [orderDrafts, setOrderDrafts] = useState<Record<string, { priority: string; notes: string; destination_room_id?: string }>>({})
  const encounter = useQuery({ queryKey: ['encounter', id], queryFn: () => api<Encounter>('/encounters/' + id), enabled: !!id })
  const services = useQuery({ queryKey: ['hospital-services'], queryFn: () => api<Service[]>('/hospital/services') })
  const systems = useQuery({ queryKey: ['clinical-systems'], queryFn: () => api<Array<{ code: string; name_vi: string }>>('/hospital/clinical-systems') })
  const departments = useQuery({ queryKey: ['hospital-departments'], queryFn: () => api<Department[]>('/hospital/departments') })
  const mutation = useMutation({
    mutationFn: ({ path, method = 'POST', body }: { path: string; method?: string; body: object }) => api(path, { method, body: JSON.stringify(body) }),
    onSuccess: () => cache.invalidateQueries({ queryKey: ['encounter', id] }),
  })
  const submit = (event: React.FormEvent<HTMLFormElement>, path: string, method = 'POST') => {
    event.preventDefault(); mutation.mutate({ path, method, body: Object.fromEntries(new FormData(event.currentTarget)) })
  }
  if (encounter.isPending) return <Typography>Đang tải hồ sơ khám…</Typography>
  if (!encounter.data) return <Alert severity="error">Không tìm thấy lượt khám.</Alert>
  const row = encounter.data
  const activeConsultation = ['IN_CONSULTATION', 'IN_RECONSULTATION'].includes(row.status)
  const errorMessage = mutation.error instanceof ApiError && mutation.error.code === 'CONSULTATION_NOT_ACTIVE' ? 'Ca khám chưa được bắt đầu. Vui lòng gọi và bắt đầu lượt khám trong Hàng đợi khám trước khi nhập thông tin.' : mutation.error instanceof ApiError && ['FORBIDDEN', 'SERVICE_ROLE_REQUIRED'].includes(mutation.error.code) ? 'Phiên hiện tại không có quyền bác sĩ cho thao tác này. Hãy đăng xuất, đóng các tab đang dùng role khác và đăng nhập lại bằng tài khoản bác sĩ.' : mutation.error instanceof Error ? mutation.error.message : ''
  return <Stack spacing={3}>
    <Box><Typography variant="h4">Khám bệnh · {row.code}</Typography><Typography>{row.patient?.full_name} · {row.reason_for_visit}</Typography><Typography color="text.secondary">Trạng thái: {workflowLabel(row.status, i18n.language)}</Typography></Box>
    {errorMessage && <Alert severity="error">{errorMessage}</Alert>}
    {!activeConsultation && ['WAITING_CONSULTATION', 'WAITING_RECONSULTATION'].includes(row.status) && <Alert severity="warning" action={<Button component={Link} to="/doctor/queue" color="inherit">Về hàng đợi khám</Button>}>Ca này đang chờ {row.status === 'WAITING_RECONSULTATION' ? 'tái khám' : 'khám'}. Hãy chọn đúng phòng trong Hàng đợi khám, bấm Gọi bệnh nhân tiếp theo rồi bấm Bắt đầu. Sau đó mới có thể lưu thông tin lâm sàng.</Alert>}
    <DoctorPatientContext encounter={row} />
    <Card><CardContent><Typography variant="h6">Thông tin lâm sàng</Typography><Box component="form" onSubmit={event => submit(event, '/encounters/' + id + '/consultation', 'PUT')}>
      <Stack spacing={2} sx={{ mt: 2 }}><TextField name="initial_symptoms" label="Triệu chứng" multiline defaultValue={row.initial_symptoms || ''} /><TextField name="symptom_duration" label="Thời gian xuất hiện" defaultValue={row.symptom_duration || ''} /><TextField name="physical_examination" label="Khám thực thể" multiline defaultValue={row.physical_examination || ''} /><TextField name="vital_signs" label="Dấu hiệu sinh tồn" multiline defaultValue={row.vital_signs || ''} /><TextField name="initial_notes" label="Ghi chú" multiline defaultValue={row.initial_notes || ''} /><TextField name="organ_system" select label="Hệ cơ quan" defaultValue={row.organ_system || 'OTHER'}>{systems.data?.map(system => <MenuItem key={system.code} value={system.code}>{system.name_vi}</MenuItem>)}</TextField><Button type="submit" variant="contained" disabled={!activeConsultation}>Lưu thông tin khám</Button></Stack>
    </Box></CardContent></Card>
    <DiagnosticOrderBuilder services={services.data || []} departments={departments.data || []} selected={selectedServices} drafts={orderDrafts} disabled={!['IN_CONSULTATION', 'IN_RECONSULTATION'].includes(row.status)} onToggle={(serviceId, checked) => setSelectedServices(checked ? [...selectedServices, serviceId] : selectedServices.filter(value => value !== serviceId))} onDraft={(serviceId, draft) => setOrderDrafts({ ...orderDrafts, [serviceId]: draft })} onSubmit={() => mutation.mutate({ path: '/encounters/' + id + '/orders', body: { reason: 'Chỉ định do bác sĩ duyệt trong buổi khám', items: selectedServices.map(service_id => ({ service_id, priority: orderDrafts[service_id]?.priority || 'ROUTINE', notes: orderDrafts[service_id]?.notes || '', destination_room_id: orderDrafts[service_id]?.destination_room_id || services.data?.find(service => service.id === service_id)?.default_room_id })) } })} />
    <Card><CardContent><Typography variant="h6">Kết quả cận lâm sàng</Typography><Stack spacing={1} sx={{ mt: 2 }}>{row.diagnostic_items?.length ? row.diagnostic_items.map(item => <Alert key={item.id} severity={item.result ? "success" : "info"}><b>{item.service.name_vi}</b>: {item.result ? item.result.value + " " + item.result.unit : "Chưa có kết quả"}</Alert>) : <Typography color="text.secondary">Chưa có chỉ định.</Typography>}</Stack></CardContent></Card>
    <DoctorDecisionSupportPanel encounterId={id} active={['IN_CONSULTATION','IN_RECONSULTATION'].includes(row.status)} onAddSuggestedTests={codes => setSelectedServices(Array.from(new Set([...selectedServices, ...(services.data || []).filter(service => codes.includes(service.code)).map(service => service.id)])))} />
    <Card><CardContent><Typography variant="h6">Chẩn đoán cuối cùng</Typography><Box component="form" onSubmit={event => submit(event, '/encounters/' + id + '/diagnosis')}><Stack direction={{ xs: 'column', md: 'row' }} spacing={2} sx={{ mt: 2 }}><TextField name="code" label="Mã ICD (nếu có)" /><TextField name="name" label="Chẩn đoán" required fullWidth /><TextField name="notes" label="Ghi chú" /><Button type="submit" disabled={!['IN_CONSULTATION','IN_RECONSULTATION'].includes(row.status)}>Xác nhận</Button></Stack></Box></CardContent></Card>
    <PrescriptionEditor encounterId={id} enabled={row.status === "DIAGNOSED"} />
    <Card><CardContent><Typography variant="h6">Chỉ định nhập viện</Typography><Box component="form" onSubmit={event => submit(event, "/encounters/" + id + "/admission")}><Stack direction={{ xs: "column", md: "row" }} spacing={2} sx={{ mt: 2 }}><TextField name="department_id" select label="Khoa nội trú" required sx={{ minWidth: 240 }}>{departments.data?.filter(d => d.code === "INPATIENT" || d.code === "GENERAL").map(d => <MenuItem key={d.id} value={d.id}>{d.name_vi}</MenuItem>)}</TextField><TextField name="reason" label="Lý do nhập viện" required fullWidth /><Button type="submit" disabled={!["IN_CONSULTATION","IN_RECONSULTATION","DIAGNOSED","TREATMENT_PLANNED"].includes(row.status)}>Chuyển nội trú</Button></Stack></Box></CardContent></Card>
  </Stack>
}