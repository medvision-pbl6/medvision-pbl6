import { useMemo, useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Alert, Box, Button, Card, CardContent, Checkbox, Chip, Dialog, DialogActions, DialogContent, DialogTitle, FormControlLabel, MenuItem, Stack, Step, StepLabel, Stepper, TextField, Typography } from '@mui/material'
import { api } from '../../services/api/client'
import { Page, Patient } from '../../services/api/types'
import { Department, Encounter } from './types'

const steps = ['Tìm bệnh nhân', 'Tạo / chọn bệnh nhân', 'BHYT và tiếp nhận', 'Tạo ca khám', 'Triệu chứng ban đầu', 'Chọn khoa / phòng', 'Xác nhận']

type Draft = {
  full_name: string; date_of_birth: string; sex: string; phone: string; address: string
  citizen_id: string; insurance_number: string; insurance_valid_from: string; insurance_valid_to: string
  insurance_notes: string; emergency_contact_name: string; emergency_contact_phone: string; portal_email: string
  reason_for_visit: string; initial_symptoms: string; symptom_duration: string; initial_notes: string
  priority: string; department_id: string; room_id: string
}
const initial: Draft = { full_name: '', date_of_birth: '', sex: 'UNKNOWN', phone: '', address: '', citizen_id: '', insurance_number: '', insurance_valid_from: '', insurance_valid_to: '', insurance_notes: '', emergency_contact_name: '', emergency_contact_phone: '', portal_email: '', reason_for_visit: '', initial_symptoms: '', symptom_duration: '', initial_notes: '', priority: 'ROUTINE', department_id: '', room_id: '' }

export function ReceptionWizard() {
  const cache = useQueryClient()
  const [step, setStep] = useState(0)
  const [queryText, setQueryText] = useState('')
  const [selected, setSelected] = useState<Patient | null>(null)
  const [newPatient, setNewPatient] = useState(false)
  const [confirmed, setConfirmed] = useState(false)
  const [draft, setDraft] = useState(initial)
  const [draftEncounter, setDraftEncounter] = useState<Encounter | null>(null)
  const [credentials, setCredentials] = useState<{ username: string; temporary_password: string } | null>(null)
  const [result, setResult] = useState<{ encounter: Encounter; ticket: { ticket_number: string } } | null>(null)
  const [recovery, setRecovery] = useState<{ id: string; patient_name: string; patient_code: string; citizen_id_masked: string; date_of_birth: string } | null>(null)
  const [recoveryCitizenId, setRecoveryCitizenId] = useState('')
  const [recoveryBirthDate, setRecoveryBirthDate] = useState('')
  const [recoveryCredentials, setRecoveryCredentials] = useState<{ username: string; temporary_password: string } | null>(null)
  const patients = useQuery({ queryKey: ['reception-patients', queryText], queryFn: () => api<Page<Patient>>('/patients?q=' + encodeURIComponent(queryText)), enabled: queryText.trim().length >= 2 })
  const departments = useQuery({ queryKey: ['hospital-departments'], queryFn: () => api<Department[]>('/hospital/departments') })
  const consultationDepartments = useMemo(
    () => (departments.data || []).filter(dept => dept.rooms.some(room => room.room_type === 'CONSULTATION')),
    [departments.data]
  )
  const recoveryRequests = useQuery({ queryKey: ['password-recovery-requests'], queryFn: () => api<Array<{ id: string; patient_id: string; patient_code: string; patient_name: string; date_of_birth: string; citizen_id_masked: string; requested_at: string }>>('/reception/password-recovery-requests'), refetchInterval: 30_000 })
  const rooms = useMemo(
    () => (consultationDepartments.find(item => item.id === draft.department_id)?.rooms || []).filter(room => room.room_type === 'CONSULTATION'),
    [consultationDepartments, draft.department_id]
  )
  const set = (name: keyof Draft, value: string) => setDraft(current => ({ ...current, [name]: value }))
  const complete = useMutation({
    mutationFn: async () => {
      let patient = selected
      let insurancePolicyId: string | undefined
      if (!patient) {
        const registered = await api<{ patient: Patient; username: string; temporary_password: string; insurance_policy?: { id: string } }>('/reception/patients', { method: 'POST', body: JSON.stringify({
          full_name: draft.full_name, date_of_birth: draft.date_of_birth, sex: draft.sex, phone: draft.phone,
          address: draft.address, citizen_id: draft.citizen_id, insurance_number: draft.insurance_number,
          insurance_valid_from: draft.insurance_valid_from || null, insurance_valid_to: draft.insurance_valid_to || null,
          insurance_notes: draft.insurance_notes, emergency_contact_name: draft.emergency_contact_name,
          emergency_contact_phone: draft.emergency_contact_phone, portal_email: draft.portal_email || null,
        }) })
        patient = registered.patient; insurancePolicyId = registered.insurance_policy?.id
        setSelected(patient); setCredentials({ username: registered.username, temporary_password: registered.temporary_password })
      } else if (draft.insurance_number && !draftEncounter) {
        const policy = await api<{ id: string }>('/patients/' + patient.id + '/insurance', { method: 'POST', body: JSON.stringify({
          provider: 'BHYT', policy_number: draft.insurance_number, coverage_type: 'MANUAL',
          valid_from: draft.insurance_valid_from || null, valid_to: draft.insurance_valid_to || null,
          registered_facility: '', notes: draft.insurance_notes,
        }) }); insurancePolicyId = policy.id
      }
      const encounter = draftEncounter || await api<Encounter>('/encounters', { method: 'POST', body: JSON.stringify({
        patient_id: patient.id, reason_for_visit: draft.reason_for_visit, initial_symptoms: draft.initial_symptoms,
        symptom_duration: draft.symptom_duration, initial_notes: draft.initial_notes, priority: draft.priority,
        insurance_policy_id: insurancePolicyId || null,
      }) })
      if (!draftEncounter) setDraftEncounter(encounter)
      const intake = await api<{ encounter: Encounter; ticket: { ticket_number: string } }>('/encounters/' + encounter.id + '/intake', { method: 'POST', body: JSON.stringify({ department_id: draft.department_id, room_id: draft.room_id, priority: draft.priority }) })
      return intake
    },
    onSuccess: data => { setResult(data); setDraftEncounter(null); void cache.invalidateQueries({ queryKey: ['encounters'] }) },
  })
  const completeRecovery = useMutation({ mutationFn: () => api<{ username: string; temporary_password: string }>('/reception/password-recovery-requests/' + recovery?.id + '/complete', { method: 'POST', body: JSON.stringify({ citizen_id: recoveryCitizenId, date_of_birth: recoveryBirthDate }) }), onSuccess: data => { setRecoveryCredentials(data); setRecovery(null); setRecoveryCitizenId(''); setRecoveryBirthDate(''); void recoveryRequests.refetch() } })
  const canContinue = [true, !!selected || newPatient, !!selected || !!draft.full_name, !!draft.reason_for_visit, !!draft.initial_symptoms, !!draft.department_id && !!draft.room_id, true][step]
  if (result) return <Stack spacing={3}><Alert severity="success"><Typography variant="h6">Đã hoàn tất tiếp nhận</Typography>Ca khám {result.encounter.code} · Số thứ tự {result.ticket.ticket_number}</Alert>{credentials && <Alert severity="warning"><b>Chỉ hiển thị một lần</b><br />Tên đăng nhập: <b>{credentials.username}</b><br />Mật khẩu tạm: <b>{credentials.temporary_password}</b><br />Bệnh nhân phải đổi mật khẩu khi đăng nhập lần đầu.</Alert>}<Button variant="contained" onClick={() => { setResult(null); setCredentials(null); setSelected(null); setDraftEncounter(null); setNewPatient(false); setConfirmed(false); setDraft(initial); setStep(0) }}>Tiếp nhận bệnh nhân khác</Button></Stack>
  return <Stack spacing={4}>
    <Box><Typography variant="h4">Tiếp đón và tạo ca khám</Typography><Typography color="text.secondary" sx={{ mt: .75, maxWidth: 760 }}>Hoàn thành từng bước, đối chiếu thông tin với người bệnh và chỉ điều phối đến phòng khám sau khi xác nhận.</Typography></Box>
    <Box role="img" aria-label="Khu tiếp đón bệnh viện" sx={{ height: { xs: 150, md: 220 }, borderRadius: 4, backgroundImage: 'linear-gradient(90deg, rgba(12,57,86,.34), transparent 60%), url(/hospital-reception-v1.png)', backgroundSize: 'cover', backgroundPosition: 'center', border: '4px solid white', boxShadow: '0 12px 32px rgba(23,43,77,.10)' }} />
    <Box sx={{ px: { xs: 0, md: 2 }, py: 2, overflowX: 'auto', bgcolor: 'white', border: '1px solid', borderColor: 'divider', borderRadius: 3 }}><Stepper activeStep={step} alternativeLabel sx={{ minWidth: 760 }}>{steps.map(label => <Step key={label}><StepLabel>{label}</StepLabel></Step>)}</Stepper></Box>
    {step === 0 && <Stack spacing={2}>{patients.data?.items.length ? <Card variant="outlined"><CardContent><Typography variant="subtitle1" sx={{ fontWeight: 700 }}>Kết quả đối chiếu danh tính</Typography><Typography variant="body2" color="text.secondary">CCCD được che số; yêu cầu người bệnh xuất trình giấy tờ trước khi chọn hồ sơ.</Typography>{patients.data.items.map(patient => <Typography key={patient.id} sx={{ mt: 1 }}>{patient.code} · {patient.full_name} · {patient.date_of_birth} · CCCD {patient.citizen_id_masked || 'Chưa cập nhật'}</Typography>)}</CardContent></Card> : null}<Card variant="outlined"><CardContent><Stack direction="row" spacing={1} sx={{ alignItems: 'center', mb: 1 }}><Typography variant="h6">Yêu cầu cấp lại mật khẩu</Typography><Chip size="small" color="warning" label={`${recoveryRequests.data?.length || 0} đang chờ`} /></Stack><Typography variant="body2" color="text.secondary">Chỉ xử lý sau khi kiểm tra CCCD bản gốc và ngày sinh.</Typography>{recoveryRequests.data?.length === 0 && <Typography color="text.secondary" sx={{ mt: 1 }}>Không có yêu cầu đang chờ.</Typography>}<Stack spacing={1} sx={{ mt: 1 }}>{recoveryRequests.data?.map(item => <Stack key={item.id} direction={{ xs: 'column', md: 'row' }} spacing={1} sx={{ alignItems: { md: 'center' } }}><Typography sx={{ flex: 1 }}>{item.patient_name} · {item.patient_code} · CCCD {item.citizen_id_masked} · {item.date_of_birth}<br /><Typography component="span" variant="caption" color="text.secondary">Gửi lúc {new Date(item.requested_at).toLocaleString('vi-VN')}</Typography></Typography><Button onClick={() => { setRecovery(item); setRecoveryBirthDate(item.date_of_birth); completeRecovery.reset() }}>Đối chiếu và cấp lại</Button></Stack>)}</Stack>{recoveryRequests.error instanceof Error && <Alert severity="error" sx={{ mt: 1 }}>{recoveryRequests.error.message}</Alert>}</CardContent></Card></Stack>}
    <Card sx={{ borderTop: '4px solid', borderTopColor: 'primary.main' }}><CardContent><Stack spacing={2.5}>
      {step === 0 && <><Typography variant="h6">Bệnh nhân đã từng khám chưa?</Typography><TextField label="Mã bệnh nhân, họ tên, điện thoại, CCCD hoặc BHYT" value={queryText} onChange={e => setQueryText(e.target.value)} autoFocus /><Stack direction="row" spacing={1} useFlexGap sx={{ flexWrap: 'wrap' }}>{patients.data?.items.map(patient => <Button key={patient.id} variant={selected?.id === patient.id ? 'contained' : 'outlined'} onClick={() => { setSelected(patient); setDraftEncounter(null); setNewPatient(false) }}>{patient.code} · {patient.full_name} · CCCD {patient.citizen_id_masked || 'Chưa cập nhật'}</Button>)}</Stack><Button variant="outlined" onClick={() => { setSelected(null); setDraftEncounter(null); setNewPatient(true) }}>Đây là bệnh nhân mới</Button></>}
      {step === 1 && <>{selected ? <Alert severity="success">Đã chọn: <b>{selected.full_name}</b> · {selected.code}</Alert> : <><Typography variant="h6">Thông tin bệnh nhân mới</Typography><Stack direction={{ xs: 'column', md: 'row' }} spacing={2} useFlexGap sx={{ flexWrap: 'wrap' }}><TextField required label="Họ và tên" value={draft.full_name} onChange={e => set('full_name', e.target.value)} /><TextField required type="date" label="Ngày sinh" value={draft.date_of_birth} onChange={e => set('date_of_birth', e.target.value)} slotProps={{ inputLabel: { shrink: true } }} /><TextField select label="Giới tính" value={draft.sex} onChange={e => set('sex', e.target.value)}><MenuItem value="UNKNOWN">Chưa xác định</MenuItem><MenuItem value="MALE">Nam</MenuItem><MenuItem value="FEMALE">Nữ</MenuItem><MenuItem value="OTHER">Khác</MenuItem></TextField><TextField label="Điện thoại" value={draft.phone} onChange={e => set('phone', e.target.value)} /><TextField label="CCCD" value={draft.citizen_id} onChange={e => set('citizen_id', e.target.value)} /><TextField label="Địa chỉ" value={draft.address} onChange={e => set('address', e.target.value)} fullWidth /><TextField label="Người liên hệ khẩn cấp" value={draft.emergency_contact_name} onChange={e => set('emergency_contact_name', e.target.value)} /><TextField label="SĐT khẩn cấp" value={draft.emergency_contact_phone} onChange={e => set('emergency_contact_phone', e.target.value)} /><TextField type="email" label="Email (không bắt buộc)" value={draft.portal_email} onChange={e => set('portal_email', e.target.value)} /></Stack></>}</>}
      {step === 2 && <><Typography variant="h6">Bảo hiểm y tế</Typography><Alert severity="info">Chưa kết nối hệ thống BHYT quốc gia. Nhân viên nhập và đối chiếu thủ công.</Alert><Stack direction={{ xs: 'column', md: 'row' }} spacing={2}><TextField label="Mã BHYT" value={draft.insurance_number} onChange={e => set('insurance_number', e.target.value)} /><TextField type="date" label="Có hiệu lực từ" value={draft.insurance_valid_from} onChange={e => set('insurance_valid_from', e.target.value)} slotProps={{ inputLabel: { shrink: true } }} /><TextField type="date" label="Có hiệu lực đến" value={draft.insurance_valid_to} onChange={e => set('insurance_valid_to', e.target.value)} slotProps={{ inputLabel: { shrink: true } }} /></Stack><TextField multiline label="Ghi chú đối chiếu" value={draft.insurance_notes} onChange={e => set('insurance_notes', e.target.value)} /><Button disabled variant="outlined">Tra cứu BHYT quốc gia</Button></>}
      {step === 3 && <><Typography variant="h6">Thông tin ca khám mới</Typography><TextField required label="Lý do đến khám" value={draft.reason_for_visit} onChange={e => set('reason_for_visit', e.target.value)} multiline /><TextField select label="Mức ưu tiên" value={draft.priority} onChange={e => set('priority', e.target.value)}><MenuItem value="ROUTINE">Thông thường</MenuItem><MenuItem value="URGENT">Khẩn</MenuItem><MenuItem value="EMERGENCY">Cấp cứu</MenuItem></TextField></>}
      {step === 4 && <><Typography variant="h6">Triệu chứng do bệnh nhân cung cấp</Typography><TextField required label="Triệu chứng ban đầu" value={draft.initial_symptoms} onChange={e => set('initial_symptoms', e.target.value)} multiline minRows={3} /><TextField label="Thời gian xuất hiện" value={draft.symptom_duration} onChange={e => set('symptom_duration', e.target.value)} /><TextField label="Ghi chú tiếp nhận" value={draft.initial_notes} onChange={e => set('initial_notes', e.target.value)} multiline /></>}
      {step === 5 && <><Typography variant="h6">Điều phối đến khoa và phòng</Typography><TextField select label="Khoa" value={draft.department_id} onChange={e => { set('department_id', e.target.value); set('room_id', '') }}>{consultationDepartments.map(item => <MenuItem key={item.id} value={item.id}>{item.name_vi}</MenuItem>)}</TextField><TextField select label="Phòng" value={draft.room_id} onChange={e => set('room_id', e.target.value)}>{rooms.map(room => <MenuItem key={room.id} value={room.id}>{room.code} · {room.name}</MenuItem>)}</TextField></>}
      {step === 6 && <><Typography variant="h6">Kiểm tra trước khi hoàn tất</Typography><Typography><b>Bệnh nhân:</b> {selected?.full_name || draft.full_name}</Typography><Typography><b>Lý do:</b> {draft.reason_for_visit}</Typography><Typography><b>Triệu chứng:</b> {draft.initial_symptoms}</Typography><Typography><b>Nơi đến:</b> {consultationDepartments.find(d => d.id === draft.department_id)?.name_vi} · {rooms.find(room => room.id === draft.room_id)?.name}</Typography><FormControlLabel control={<Checkbox required checked={confirmed} onChange={(_, checked) => setConfirmed(checked)} />} label="Tôi đã đối chiếu thông tin với bệnh nhân" />{complete.error instanceof Error && <Alert severity="error">{complete.error.message}</Alert>}</>}
      <Stack direction="row" spacing={2} sx={{ justifyContent: 'space-between', pt: 1, borderTop: '1px solid', borderColor: 'divider' }}><Button disabled={step === 0 || complete.isPending} onClick={() => setStep(value => value - 1)}>Quay lại</Button>{step < steps.length - 1 ? <Button variant="contained" disabled={!canContinue} onClick={() => setStep(value => value + 1)}>Tiếp tục</Button> : <Button variant="contained" disabled={complete.isPending || !confirmed} onClick={() => complete.mutate()}>Xác nhận và hoàn tất đầu vào</Button>}</Stack>
    </Stack></CardContent></Card>
    <Dialog open={!!recovery} onClose={() => setRecovery(null)} fullWidth maxWidth="xs"><DialogTitle>Đối chiếu CCCD trước khi cấp lại</DialogTitle><DialogContent><Stack spacing={2} sx={{ pt: 1 }}><Typography>{recovery?.patient_name} · {recovery?.patient_code} · CCCD {recovery?.citizen_id_masked}</Typography><Typography color="text.secondary">Đối chiếu CCCD bản gốc và ngày sinh với người bệnh trước khi cấp mật khẩu tạm. Thao tác sẽ đăng xuất các phiên hiện tại.</Typography><TextField label="Nhập lại số CCCD" value={recoveryCitizenId} onChange={event => setRecoveryCitizenId(event.target.value)} required /><TextField type="date" label="Ngày sinh" value={recoveryBirthDate} onChange={event => setRecoveryBirthDate(event.target.value)} slotProps={{ inputLabel: { shrink: true } }} required />{completeRecovery.error instanceof Error && <Alert severity="error">{completeRecovery.error.message}</Alert>}{recoveryCredentials && <Alert severity="warning"><b>Chỉ hiển thị một lần</b><br />Tên đăng nhập: <b>{recoveryCredentials.username}</b><br />Mật khẩu tạm: <b>{recoveryCredentials.temporary_password}</b></Alert>}</Stack></DialogContent><DialogActions><Button onClick={() => setRecovery(null)}>Hủy</Button><Button variant="contained" disabled={completeRecovery.isPending || !recoveryCitizenId || !recoveryBirthDate} onClick={() => completeRecovery.mutate()}>Cấp mật khẩu tạm</Button></DialogActions></Dialog>
  </Stack>
}
