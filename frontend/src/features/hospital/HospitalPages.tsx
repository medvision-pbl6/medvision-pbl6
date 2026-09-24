import { useEffect, useMemo, useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Alert, Box, Button, Card, CardContent, Chip, Divider, MenuItem, Stack, TextField, Typography } from '@mui/material'
import { Link } from 'react-router-dom'
import { api } from '../../services/api/client'
import { Page, Patient } from '../../services/api/types'
import { Department, DiagnosticItem, Dispense, Encounter, Invoice, QueueTicket } from './types'

const stateVi: Record<string, string> = {
  REGISTERED: 'Đã đăng ký', INTAKE: 'Đang tiếp nhận', ROUTED: 'Đã phân luồng',
  WAITING_CONSULTATION: 'Chờ khám', IN_CONSULTATION: 'Đang khám', ORDERS_PENDING: 'Có chỉ định',
  WAITING_DIAGNOSTIC: 'Chờ cận lâm sàng', DIAGNOSTIC_IN_PROGRESS: 'Đang thực hiện cận lâm sàng',
  RESULTS_PENDING: 'Đang chờ kết quả', RESULTS_READY: 'Đã có kết quả',
  WAITING_RECONSULTATION: 'Chờ tái khám', IN_RECONSULTATION: 'Đang tái khám', DIAGNOSED: 'Đã chẩn đoán',
  TREATMENT_PLANNED: 'Đã lập kế hoạch điều trị', WAITING_PAYMENT: 'Chờ thanh toán', PAID: 'Đã thanh toán',
  PHARMACY_WAITING: 'Chờ nhận thuốc', DISPENSED: 'Đã cấp thuốc', COMPLETED: 'Hoàn tất',
  ADMISSION_REQUESTED: 'Đề nghị nhập viện', BED_ASSIGNMENT: 'Chờ xếp giường', ADMITTED: 'Đã nhập viện',
  WAITING: 'Đang chờ', CALLED: 'Đã gọi', IN_SERVICE: 'Đang phục vụ', PREPARING: 'Đang soạn thuốc', READY: 'Sẵn sàng',
}

function State({ value }: { value: string }) {
  return <Chip size="small" label={stateVi[value] || value} color={['CALLED', 'READY', 'RESULTS_READY'].includes(value) ? 'success' : 'default'} />
}

function ErrorLine({ error }: { error: unknown }) {
  return error instanceof Error ? <Alert severity="error">{error.message}</Alert> : null
}

export function ReceptionPage() {
  const cache = useQueryClient()
  const [q, setQ] = useState('')
  const [selected, setSelected] = useState<Patient | null>(null)
  const [reason, setReason] = useState('')
  const [departmentId, setDepartmentId] = useState('')
  const [roomId, setRoomId] = useState('')
  const [credentials, setCredentials] = useState<{ portal_email: string; temporary_password: string } | null>(null)
  const patients = useQuery({ queryKey: ['patients', q], queryFn: () => api<Page<Patient>>('/patients?q=' + encodeURIComponent(q)) })
  const departments = useQuery({ queryKey: ['hospital-departments'], queryFn: () => api<Department[]>('/hospital/departments') })
  const encounters = useQuery({ queryKey: ['encounters'], queryFn: () => api<Page<Encounter>>('/encounters?page_size=50') })
  const register = useMutation({
    mutationFn: (form: FormData) => api<{ patient: Patient; portal_email: string; temporary_password: string }>('/reception/patients', {
      method: 'POST', body: JSON.stringify(Object.fromEntries(form)),
    }),
    onSuccess: data => { setCredentials(data); setSelected(data.patient); cache.invalidateQueries({ queryKey: ['patients'] }) },
  })
  const createEncounter = useMutation({
    mutationFn: () => api<Encounter>('/encounters', { method: 'POST', body: JSON.stringify({ patient_id: selected?.id, reason_for_visit: reason }) }),
    onSuccess: () => { setReason(''); cache.invalidateQueries({ queryKey: ['encounters'] }) },
  })
  const intake = useMutation({
    mutationFn: (encounterId: string) => api('/encounters/' + encounterId + '/intake', {
      method: 'POST', body: JSON.stringify({ department_id: departmentId, room_id: roomId, priority: 'ROUTINE' }),
    }),
    onSuccess: () => cache.invalidateQueries({ queryKey: ['encounters'] }),
  })
  const rooms = departments.data?.find(d => d.id === departmentId)?.rooms || []
  return <Stack spacing={3}>
    <Box><Typography variant="h4">Tiếp đón bệnh nhân</Typography><Typography color="text.secondary">Tạo hồ sơ, lượt khám và phân bệnh nhân đến đúng phòng.</Typography></Box>
    <Card><CardContent><Typography variant="h6" gutterBottom>Đăng ký bệnh nhân mới</Typography>
      <Box component="form" onSubmit={event => { event.preventDefault(); register.mutate(new FormData(event.currentTarget)) }}>
        <Stack direction={{ xs: 'column', md: 'row' }} spacing={2} sx={{ flexWrap: 'wrap' }}>
          <TextField name="full_name" label="Họ và tên" required /><TextField name="date_of_birth" type="date" label="Ngày sinh" slotProps={{ inputLabel: { shrink: true } }} required />
          <TextField name="sex" select label="Giới tính" defaultValue="UNKNOWN"><MenuItem value="UNKNOWN">Chưa xác định</MenuItem><MenuItem value="MALE">Nam</MenuItem><MenuItem value="FEMALE">Nữ</MenuItem><MenuItem value="OTHER">Khác</MenuItem></TextField>
          <TextField name="phone" label="Số điện thoại" /><TextField name="citizen_id" label="CCCD" />
          <TextField name="insurance_number" label="Mã BHYT" /><TextField name="portal_email" label="Email tài khoản bệnh nhân" type="email" />
          <Button type="submit" variant="contained" disabled={register.isPending}>Đăng ký</Button>
        </Stack>
      </Box><ErrorLine error={register.error} />
      {credentials?.temporary_password && <Alert severity="success" sx={{ mt: 2 }}>Tài khoản: <b>{credentials.portal_email}</b> · Mật khẩu tạm: <b>{credentials.temporary_password}</b>. Chỉ hiển thị một lần.</Alert>}
    </CardContent></Card>
    <Card><CardContent><Typography variant="h6">Tìm bệnh nhân và tạo lượt khám</Typography>
      <TextField fullWidth value={q} onChange={e => setQ(e.target.value)} label="Tên, mã bệnh nhân, điện thoại, CCCD hoặc BHYT" sx={{ my: 2 }} />
      <Stack direction="row" spacing={1} sx={{ flexWrap: 'wrap' }}>{patients.data?.items.map(p => <Button key={p.id} variant={selected?.id === p.id ? 'contained' : 'outlined'} onClick={() => setSelected(p)}>{p.code} · {p.full_name}</Button>)}</Stack>
      {selected && <Stack direction={{ xs: 'column', md: 'row' }} spacing={2} sx={{ mt: 2 }}><TextField fullWidth value={reason} onChange={e => setReason(e.target.value)} label="Lý do khám" /><Button variant="contained" onClick={() => createEncounter.mutate()} disabled={!reason}>Tạo lượt khám</Button></Stack>}
      <ErrorLine error={createEncounter.error} />
    </CardContent></Card>
    <Card><CardContent><Typography variant="h6">Phân luồng lượt khám mới</Typography>
      <Stack direction={{ xs: 'column', md: 'row' }} spacing={2} sx={{ my: 2 }}><TextField select value={departmentId} onChange={e => { setDepartmentId(e.target.value); setRoomId('') }} label="Khoa" sx={{ minWidth: 240 }}>{departments.data?.map(d => <MenuItem key={d.id} value={d.id}>{d.name_vi}</MenuItem>)}</TextField>
        <TextField select value={roomId} onChange={e => setRoomId(e.target.value)} label="Phòng" sx={{ minWidth: 240 }}>{rooms.map(r => <MenuItem key={r.id} value={r.id}>{r.name}</MenuItem>)}</TextField></Stack>
      <Stack spacing={1}>{encounters.data?.items.filter(e => e.status === 'REGISTERED').map(e => <Stack key={e.id} direction="row" spacing={2} sx={{ alignItems: 'center' }}><Typography sx={{ flex: 1 }}>{e.code} · {e.patient_name} · {e.reason_for_visit}</Typography><Button disabled={!roomId || intake.isPending} onClick={() => intake.mutate(e.id)}>Phân đến phòng</Button></Stack>)}</Stack>
      <ErrorLine error={intake.error} />
    </CardContent></Card>
  </Stack>
}

export function QueuePage({ doctor = false }: { doctor?: boolean }) {
  const cache = useQueryClient(); const [roomId, setRoomId] = useState('')
  const departments = useQuery({ queryKey: ['hospital-departments'], queryFn: () => api<Department[]>('/hospital/departments') })
  const rooms = useMemo(() => departments.data?.flatMap(d => d.rooms) || [], [departments.data])
  const queue = useQuery({ queryKey: ['room-queue', roomId], queryFn: () => api<QueueTicket[]>('/queue/rooms/' + roomId), enabled: !!roomId, refetchInterval: 5000 })
  const action = useMutation({ mutationFn: ({ path }: { path: string }) => api(path, { method: 'POST' }), onSuccess: () => cache.invalidateQueries({ queryKey: ['room-queue', roomId] }) })
  return <Stack spacing={3}><Box><Typography variant="h4">{doctor ? 'Hàng đợi phòng khám' : 'Điều phối hàng đợi'}</Typography><Typography color="text.secondary">Ưu tiên cấp cứu, sau đó khẩn và thứ tự đăng ký.</Typography></Box>
    <TextField select label="Chọn phòng" value={roomId} onChange={e => setRoomId(e.target.value)} sx={{ maxWidth: 360 }}>{rooms.filter(r => !doctor || r.room_type === 'CONSULTATION').map(r => <MenuItem key={r.id} value={r.id}>{r.code} · {r.name}</MenuItem>)}</TextField>
    <Stack direction="row" spacing={2}><Button variant="contained" disabled={!roomId} onClick={() => action.mutate({ path: '/queue/rooms/' + roomId + '/call-next' })}>Gọi bệnh nhân tiếp theo</Button><Button onClick={() => queue.refetch()}>Làm mới</Button></Stack>
    <ErrorLine error={action.error} />
    {queue.data?.map(ticket => <Card key={ticket.id}><CardContent><Stack direction={{ xs: 'column', md: 'row' }} spacing={2} sx={{ alignItems: { md: 'center' } }}><Typography variant="h6">{ticket.ticket_number}</Typography><Box sx={{ flex: 1 }}><Typography>{ticket.patient_name} · {ticket.patient_age} tuổi</Typography><Typography color="text.secondary">{ticket.encounter_code} · {ticket.reason_for_visit}</Typography></Box><State value={ticket.status} />{ticket.status === 'CALLED' && <Button onClick={() => action.mutate({ path: '/queue/tickets/' + ticket.id + '/start' })}>Bắt đầu</Button>}{ticket.status === 'IN_SERVICE' && <Button onClick={() => action.mutate({ path: '/queue/tickets/' + ticket.id + '/complete' })}>Hoàn thành lượt</Button>}{doctor && ticket.encounter_id && <Button component={Link} to={'/doctor/encounters/' + ticket.encounter_id}>Mở hồ sơ khám</Button>}</Stack></CardContent></Card>)}
  </Stack>
}

export function DiagnosticQueuePage({ category }: { category: 'LAB' | 'IMAGING' }) {
  const cache = useQueryClient(); const [values, setValues] = useState<Record<string, string>>({})
  const query = useQuery({ queryKey: ['diagnostic-queue', category], queryFn: () => api<DiagnosticItem[]>('/diagnostic-orders/queue?category=' + category), refetchInterval: 7000 })
  const action = useMutation({ mutationFn: ({ path, body }: { path: string; body?: object }) => api(path, { method: 'POST', body: body ? JSON.stringify(body) : undefined }), onSuccess: () => cache.invalidateQueries({ queryKey: ['diagnostic-queue', category] }) })
  return <Stack spacing={3}><Typography variant="h4">{category === 'LAB' ? 'Hàng đợi xét nghiệm' : 'Hàng đợi chẩn đoán hình ảnh'}</Typography><ErrorLine error={action.error} />
    {query.data?.map(item => <Card key={item.id}><CardContent><Stack spacing={2}><Stack direction="row" spacing={2} sx={{ alignItems: 'center' }}><Box sx={{ flex: 1 }}><Typography variant="h6">{item.service.name_vi}</Typography><Typography>{item.patient_name} · {item.encounter_code}</Typography></Box><State value={item.status} /></Stack>
      {item.status === 'WAITING' && <Button onClick={() => action.mutate({ path: '/diagnostic-items/' + item.id + '/start' })}>Bắt đầu thực hiện</Button>}
      {category === 'IMAGING' && <Stack direction="row" spacing={1}><Button onClick={() => action.mutate({ path: '/diagnostic-items/' + item.id + '/imaging-study' })}>Tạo ca ảnh DICOM</Button><Button component={Link} to="/staff/studies">Mở danh sách ảnh và AI</Button></Stack>}
      {item.status === 'IN_PROGRESS' && <Stack direction={{ xs: 'column', md: 'row' }} spacing={2}><TextField label={category === 'LAB' ? 'Giá trị kết quả' : 'Kết luận hình ảnh'} value={values[item.id] || ''} onChange={e => setValues({ ...values, [item.id]: e.target.value })} fullWidth /><Button variant="contained" disabled={!values[item.id]} onClick={() => action.mutate({ path: '/diagnostic-items/' + item.id + '/result', body: { value: values[item.id], notes: '' } })}>Xác nhận kết quả</Button></Stack>}
    </Stack></CardContent></Card>)}
  </Stack>
}

export function BillingPage() {
  const cache = useQueryClient(); const query = useQuery({ queryKey: ['billing'], queryFn: () => api<Invoice[]>('/billing/queue') })
  const pay = useMutation({ mutationFn: (invoice: Invoice) => api('/invoices/' + invoice.id + '/pay', { method: 'POST', body: JSON.stringify({ amount: invoice.total }) }), onSuccess: () => cache.invalidateQueries({ queryKey: ['billing'] }) })
  return <Stack spacing={2}><Typography variant="h4">Thanh toán viện phí</Typography><ErrorLine error={pay.error} />{query.data?.map(i => <Card key={i.id}><CardContent><Stack direction="row" spacing={2} sx={{ alignItems: 'center' }}><Box sx={{ flex: 1 }}><Typography variant="h6">{i.patient_name} · {i.encounter_code}</Typography><Typography>{Number(i.total).toLocaleString('vi-VN')} ₫</Typography></Box><Button variant="contained" onClick={() => pay.mutate(i)}>Xác nhận thanh toán</Button></Stack></CardContent></Card>)}</Stack>
}

export function PharmacyPage() {
  const cache = useQueryClient(); const query = useQuery({ queryKey: ['pharmacy'], queryFn: () => api<Dispense[]>('/pharmacy/queue'), refetchInterval: 7000 })
  const action = useMutation({ mutationFn: ({ path }: { path: string }) => api(path, { method: 'POST' }), onSuccess: () => cache.invalidateQueries({ queryKey: ['pharmacy'] }) })
  const next: Record<string, [string, string]> = { WAITING: ['PREPARING', 'Bắt đầu soạn thuốc'], PREPARING: ['READY', 'Đánh dấu sẵn sàng'], READY: ['DISPENSED', 'Xác nhận đã cấp thuốc'] }
  return <Stack spacing={2}><Typography variant="h4">Cấp phát thuốc</Typography><ErrorLine error={action.error} />{query.data?.map(d => <Card key={d.id}><CardContent><Stack spacing={2}><Stack direction="row" spacing={2} sx={{ alignItems: 'center' }}><Box sx={{ flex: 1 }}><Typography variant="h6">{d.patient_name} · {d.encounter_code}</Typography><State value={d.status} /></Box>{next[d.status] && <Button variant="contained" disabled={d.status === 'PREPARING' && d.items.some(item => !item.dispensed)} onClick={() => action.mutate({ path: '/pharmacy/' + d.id + '/' + next[d.status][0] })}>{next[d.status][1]}</Button>}</Stack>
    {d.items.map(item => <Stack key={item.id} direction={{ xs: 'column', md: 'row' }} spacing={2} sx={{ alignItems: { md: 'center' }, p: 1.5, bgcolor: 'background.default', borderRadius: 1 }}><Box sx={{ flex: 1 }}><Typography sx={{ fontWeight: 700 }}>{item.medication} {item.strength}</Typography><Typography>{item.dose} · {item.frequency} · {item.duration} · SL {item.quantity}</Typography></Box>{item.dispensed ? <Chip color="success" label="Đã xác nhận" /> : <Button disabled={!['PREPARING', 'READY'].includes(d.status)} onClick={() => action.mutate({ path: '/pharmacy/' + d.id + '/items/' + item.id + '/dispense' })}>Xác nhận thuốc</Button>}</Stack>)}
  </Stack></CardContent></Card>)}</Stack>
}

export function AdmissionPage() {
  type AdmissionRow = { id: string; patient_name: string; encounter_code: string; department_name: string; reason: string; status: string; available_beds: Array<{ id: string; code: string; room_name: string }> }
  const cache = useQueryClient()
  const query = useQuery({ queryKey: ['admissions'], queryFn: () => api<AdmissionRow[]>('/admissions/queue'), refetchInterval: 7000 })
  const assign = useMutation({ mutationFn: ({ admissionId, bedId }: { admissionId: string; bedId: string }) => api('/admissions/' + admissionId + '/assign-bed', { method: 'POST', body: JSON.stringify({ bed_id: bedId }) }), onSuccess: () => cache.invalidateQueries({ queryKey: ['admissions'] }) })
  return <Stack spacing={2}><Typography variant="h4">Tiếp nhận nội trú và xếp giường</Typography><ErrorLine error={assign.error} />{query.data?.map(row => <Card key={row.id}><CardContent><Typography variant="h6">{row.patient_name} · {row.encounter_code}</Typography><Typography>{row.department_name} · {row.reason}</Typography><Stack direction="row" spacing={1} sx={{ mt: 2, flexWrap: 'wrap' }}>{row.available_beds.map(bed => <Button key={bed.id} variant="outlined" onClick={() => assign.mutate({ admissionId: row.id, bedId: bed.id })}>{bed.room_name} · giường {bed.code}</Button>)}</Stack>{!row.available_beds.length && <Alert severity="warning" sx={{ mt: 2 }}>Chưa có giường trống trong khoa.</Alert>}</CardContent></Card>)}</Stack>
}

export function PatientVisitsPage() {
  const query = useQuery({ queryKey: ['patient-visits'], queryFn: () => api<Encounter[]>('/patient/visits') })
  return <Stack spacing={2}><Typography variant="h4">Các lần khám của tôi</Typography>{query.data?.map(visit => <Card key={visit.id}><CardContent><Stack direction="row" spacing={2} sx={{ alignItems: 'center' }}><Box sx={{ flex: 1 }}><Typography variant="h6">{visit.code}</Typography><Typography>{visit.reason_for_visit}</Typography></Box><State value={visit.status} /></Stack></CardContent></Card>)}</Stack>
}

export function PatientTodayPage() {
  const query = useQuery({ queryKey: ['patient-today'], queryFn: () => api<{ encounter: Encounter | null; next_step: { department: string; floor: string; room: string; queue_number: string; currently_serving: number; status: string; is_your_turn: boolean } | null; notifications: { id: string; title: string; message: string }[] }>('/patient/today'), refetchInterval: 5000 })
  const step = query.data?.next_step
  const [soundEnabled, setSoundEnabled] = useState(() => localStorage.getItem("medvision-queue-sound") === "on")
  useEffect(() => {
    if (!soundEnabled || !step?.is_your_turn || !query.data?.encounter) return
    const key = "medvision-called-" + query.data.encounter.id
    if (sessionStorage.getItem(key)) return
    sessionStorage.setItem(key, "played")
    const context = new AudioContext(); const oscillator = context.createOscillator(); const gain = context.createGain()
    oscillator.connect(gain); gain.connect(context.destination); oscillator.frequency.value = 660; gain.gain.value = 0.08
    oscillator.start(); oscillator.stop(context.currentTime + 0.35); oscillator.addEventListener("ended", () => context.close())
  }, [query.data?.encounter, soundEnabled, step?.is_your_turn])
  return <Stack spacing={3}><Stack direction="row" spacing={2} sx={{ alignItems: "center" }}><Typography variant="h4" sx={{ flex: 1 }}>Hôm nay tôi cần làm gì?</Typography><Button variant="outlined" onClick={() => { const enabled = !soundEnabled; setSoundEnabled(enabled); localStorage.setItem("medvision-queue-sound", enabled ? "on" : "off") }}>{soundEnabled ? "Đã bật âm báo" : "Bật âm báo"}</Button></Stack>{!query.data?.encounter && <Alert severity="info">Bạn không có lượt khám đang diễn ra.</Alert>}{step && <Card sx={{ border: step.is_your_turn ? '3px solid' : undefined, borderColor: 'success.main' }}><CardContent><Typography color="text.secondary">ĐIỂM ĐẾN TIẾP THEO</Typography><Typography variant="h3" sx={{ my: 1 }}>{step.room}</Typography><Typography variant="h5">{step.department} · {step.floor}</Typography><Divider sx={{ my: 2 }} /><Typography variant="h4">Số của bạn: {step.queue_number}</Typography><Typography>Đang phục vụ số thứ tự: {step.currently_serving}</Typography>{step.is_your_turn && <Alert severity="success" sx={{ mt: 2 }}>Đã đến lượt của bạn. Vui lòng vào phòng.</Alert>}</CardContent></Card>}
    <Typography variant="h6">Thông báo</Typography>{query.data?.notifications.map(n => <Alert key={n.id} severity="info"><b>{n.title}</b> — {n.message}</Alert>)}
  </Stack>
}
