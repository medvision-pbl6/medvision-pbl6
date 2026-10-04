import { useEffect, useMemo, useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Alert, Box, Button, Card, CardContent, Chip, Divider, MenuItem, Stack, TextField, Typography } from '@mui/material'
import { Link } from 'react-router-dom'
import { api } from '../../services/api/client'
import { Department, DiagnosticItem, Dispense, Encounter, Invoice, QueueTicket } from './types'
import { LabAttachmentUploader } from './LabAttachmentUploader'
import { workflowLabel } from './labels'
import { useTranslation } from 'react-i18next'

function State({ value }: { value: string }) {
  const { i18n } = useTranslation()
  return <Chip size="small" label={workflowLabel(value, i18n.language)} color={['CALLED', 'READY', 'RESULTS_READY'].includes(value) ? 'success' : 'default'} />
}

function ErrorLine({ error }: { error: unknown }) {
  return error instanceof Error ? <Alert severity="error">{error.message}</Alert> : null
}

export { ReceptionWizard as ReceptionPage } from './ReceptionWizard'

export function QueuePage({ doctor = false }: { doctor?: boolean }) {
  const cache = useQueryClient()
  const [roomId, setRoomId] = useState('')
  const [transferId, setTransferId] = useState('')
  const [destinationRoomId, setDestinationRoomId] = useState('')
  const [transferReason, setTransferReason] = useState('')
  const departments = useQuery({ queryKey: ['hospital-departments'], queryFn: () => api<Department[]>('/hospital/departments') })
  const rooms = useMemo(() => departments.data?.flatMap(d => d.rooms) || [], [departments.data])
  const queue = useQuery({ queryKey: ['room-queue', roomId], queryFn: () => api<QueueTicket[]>('/queue/rooms/' + roomId), enabled: !!roomId, refetchInterval: 5000 })
  const action = useMutation({
    mutationFn: ({ path, body }: { path: string; body?: object }) => api(path, { method: 'POST', body: body ? JSON.stringify(body) : undefined }),
    onSuccess: () => { setTransferId(''); setDestinationRoomId(''); setTransferReason(''); void cache.invalidateQueries({ queryKey: ['room-queue', roomId] }) },
  })
  const waitingMinutes = (createdAt?: string) => createdAt ? Math.max(0, Math.floor((Date.now() - new Date(createdAt).getTime()) / 60000)) : null
  return <Stack spacing={3}><Box><Typography variant="h4">{doctor ? 'Hàng đợi phòng khám' : 'Điều phối hàng đợi'}</Typography><Typography color="text.secondary">Ưu tiên cấp cứu, sau đó khẩn và thứ tự đăng ký.</Typography></Box>
    <TextField select label="Chọn phòng" value={roomId} onChange={e => setRoomId(e.target.value)} sx={{ maxWidth: 360 }}>{rooms.filter(r => !doctor || r.room_type === 'CONSULTATION').map(r => <MenuItem key={r.id} value={r.id}>{r.code} · {r.name}</MenuItem>)}</TextField>
    <Stack direction="row" spacing={2}><Button variant="contained" disabled={!roomId || action.isPending} onClick={() => action.mutate({ path: '/queue/rooms/' + roomId + '/call-next' })}>Gọi bệnh nhân tiếp theo</Button><Button onClick={() => queue.refetch()}>Làm mới</Button></Stack>
    <ErrorLine error={action.error} />
    {queue.data?.map(ticket => <Card key={ticket.id}><CardContent><Stack spacing={2}><Stack direction={{ xs: 'column', md: 'row' }} spacing={2} sx={{ alignItems: { md: 'center' } }}><Typography variant="h6">{ticket.ticket_number}</Typography><Box sx={{ flex: 1 }}><Typography>{ticket.patient_name} · {ticket.patient_age} tuổi</Typography><Typography color="text.secondary">{ticket.encounter_code} · {ticket.reason_for_visit}</Typography></Box>{ticket.priority && <Chip color={ticket.priority === 'EMERGENCY' ? 'error' : 'default'} label={workflowLabel(ticket.priority, 'vi')} />}{waitingMinutes(ticket.created_at) !== null && <Typography color="text.secondary">Chờ {waitingMinutes(ticket.created_at)} phút</Typography>}<State value={ticket.status} />
      {ticket.status === 'CALLED' && <Button onClick={() => action.mutate({ path: '/queue/tickets/' + ticket.id + '/start' })}>Bắt đầu</Button>}{ticket.status === 'IN_SERVICE' && <Button onClick={() => action.mutate({ path: '/queue/tickets/' + ticket.id + '/complete' })}>Hoàn thành lượt</Button>}{['WAITING', 'CALLED'].includes(ticket.status) && <Button color="warning" onClick={() => window.confirm('Bỏ qua lượt này và đưa người bệnh về cuối hàng đợi?') && action.mutate({ path: '/queue/tickets/' + ticket.id + '/skip' })}>Bỏ qua</Button>}<Button onClick={() => setTransferId(transferId === ticket.id ? '' : ticket.id)}>Chuyển phòng</Button>{doctor && ticket.encounter_id && <Button component={Link} to={'/doctor/encounters/' + ticket.encounter_id}>Mở hồ sơ khám</Button>}</Stack>
      {transferId === ticket.id && <Stack direction={{ xs: 'column', md: 'row' }} spacing={2}><TextField select required label="Phòng nhận" value={destinationRoomId} onChange={e => setDestinationRoomId(e.target.value)} sx={{ minWidth: 260 }}>{rooms.filter(room => room.id !== roomId).map(room => <MenuItem key={room.id} value={room.id}>{room.code} · {room.name}</MenuItem>)}</TextField><TextField required label="Lý do chuyển phòng" value={transferReason} onChange={e => setTransferReason(e.target.value)} fullWidth /><Button variant="contained" disabled={!destinationRoomId || !transferReason.trim()} onClick={() => action.mutate({ path: '/queue/tickets/' + ticket.id + '/transfer', body: { destination_room_id: destinationRoomId, reason: transferReason.trim() } })}>Xác nhận chuyển</Button></Stack>}
    </Stack></CardContent></Card>)}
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
      {category === 'LAB' && item.status === 'IN_PROGRESS' && <LabAttachmentUploader itemId={item.id} />}
      {item.status === 'IN_PROGRESS' && <Stack direction={{ xs: 'column', md: 'row' }} spacing={2}><TextField label={category === 'LAB' ? 'Giá trị kết quả' : 'Kết luận hình ảnh'} value={values[item.id] || ''} onChange={e => setValues({ ...values, [item.id]: e.target.value })} fullWidth /><Button variant="contained" disabled={!values[item.id]} onClick={() => action.mutate({ path: '/diagnostic-items/' + item.id + '/result', body: { value: values[item.id], notes: '' } })}>Xác nhận kết quả</Button></Stack>}
    </Stack></CardContent></Card>)}
  </Stack>
}

export function BillingPage() {
  const cache = useQueryClient()
  const [payment, setPayment] = useState<Record<string, { method: string; reference: string; note: string }>>({})
  const query = useQuery({ queryKey: ['billing'], queryFn: () => api<Invoice[]>('/billing/queue'), refetchInterval: 5000 })
  const action = useMutation({ mutationFn: ({ path, body }: { path: string; body?: object }) => api(path, { method: 'POST', body: body ? JSON.stringify(body) : undefined }), onSuccess: () => cache.invalidateQueries({ queryKey: ['billing'] }) })
  const paymentFor = (id: string) => payment[id] || { method: 'CASH', reference: '', note: '' }
  return <Stack spacing={2}><Typography variant="h4">Thanh toán viện phí</Typography><ErrorLine error={action.error} />{query.data?.map(invoice => { const location = invoice.location; const form = paymentFor(invoice.id); return <Card key={invoice.id}><CardContent><Stack spacing={2}><Stack direction={{ xs: 'column', md: 'row' }} spacing={2} sx={{ alignItems: { md: 'center' } }}><Box sx={{ flex: 1 }}><Typography variant="h6">{invoice.patient_name} · {invoice.encounter_code}</Typography><Typography variant="h5">{Number(invoice.total).toLocaleString('vi-VN')} ₫</Typography>{location && <Typography>{location.room} · số {location.ticket_number}</Typography>}</Box>{location && <State value={location.ticket_status} />}</Stack>
    {invoice.items?.map(item => <Stack key={item.id} direction="row" spacing={2}><Typography sx={{ flex: 1 }}>{item.description} × {item.quantity}</Typography><Typography>{Number(item.amount).toLocaleString('vi-VN')} ₫</Typography></Stack>)}
    {location?.ticket_status === 'WAITING' && <Button variant="contained" onClick={() => action.mutate({ path: '/queue/rooms/' + location.room_id + '/call-next' })}>Gọi bệnh nhân tiếp theo</Button>}
    {location?.ticket_status === 'CALLED' && <Button variant="contained" onClick={() => action.mutate({ path: '/queue/tickets/' + location.ticket_id + '/start' })}>Bắt đầu tiếp nhận thanh toán</Button>}
    {(!location || location.ticket_status === 'IN_SERVICE') && <Stack direction={{ xs: 'column', md: 'row' }} spacing={2}><TextField select label="Phương thức" value={form.method} onChange={e => setPayment({ ...payment, [invoice.id]: { ...form, method: e.target.value } })} sx={{ minWidth: 180 }}><MenuItem value="CASH">Tiền mặt</MenuItem><MenuItem value="CARD">Thẻ</MenuItem><MenuItem value="TRANSFER">Chuyển khoản</MenuItem></TextField><TextField label="Mã giao dịch / tham chiếu" value={form.reference} onChange={e => setPayment({ ...payment, [invoice.id]: { ...form, reference: e.target.value } })} fullWidth /><TextField label="Ghi chú" value={form.note} onChange={e => setPayment({ ...payment, [invoice.id]: { ...form, note: e.target.value } })} fullWidth /><Button variant="contained" disabled={action.isPending} onClick={() => action.mutate({ path: '/invoices/' + invoice.id + '/pay', body: { amount: invoice.total, payment_method: form.method, reference: form.reference, note: form.note } })}>Xác nhận thanh toán</Button></Stack>}
  </Stack></CardContent></Card>})}</Stack>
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
  type AdmissionRow = { id: string; bed_id: string | null; patient_name: string; encounter_code: string; department_name: string; reason: string; status: string; available_beds: Array<{ id: string; code: string; room_name: string }> }
  const cache = useQueryClient()
  const query = useQuery({ queryKey: ['admissions'], queryFn: () => api<AdmissionRow[]>('/admissions/queue'), refetchInterval: 7000 })
  const action = useMutation({ mutationFn: ({ path, bedId }: { path: string; bedId?: string }) => api(path, { method: 'POST', body: bedId ? JSON.stringify({ bed_id: bedId }) : undefined }), onSuccess: () => cache.invalidateQueries({ queryKey: ['admissions'] }) })
  return <Stack spacing={2}><Typography variant="h4">Tiếp nhận nội trú và quản lý giường</Typography><ErrorLine error={action.error} />{query.data?.map(row => <Card key={row.id}><CardContent><Stack spacing={2}><Stack direction="row" spacing={2} sx={{ alignItems: 'center' }}><Box sx={{ flex: 1 }}><Typography variant="h6">{row.patient_name} · {row.encounter_code}</Typography><Typography>{row.department_name} · {row.reason}</Typography></Box><State value={row.status} /></Stack><Typography>{row.status === 'ADMITTED' ? 'Chọn giường trống để chuyển giường:' : 'Giường đầu tiên là gợi ý theo thứ tự phòng và mã giường. Nhân viên phải xác nhận:'}</Typography><Stack direction="row" spacing={1} sx={{ flexWrap: 'wrap' }}>{row.available_beds.map((bed, index) => <Button key={bed.id} variant={index === 0 ? 'contained' : 'outlined'} onClick={() => action.mutate({ path: '/admissions/' + row.id + (row.status === 'ADMITTED' ? '/transfer-bed' : '/assign-bed'), bedId: bed.id })}>{bed.room_name} · giường {bed.code}</Button>)}</Stack>{!row.available_beds.length && <Alert severity="warning">Chưa có giường trống trong khoa.</Alert>}{row.status === 'ADMITTED' && <Button color="error" variant="outlined" onClick={() => action.mutate({ path: '/admissions/' + row.id + '/discharge' })}>Xác nhận xuất viện</Button>}</Stack></CardContent></Card>)}</Stack>
}
export function PatientVisitsPage() {
  const query = useQuery({ queryKey: ['patient-visits'], queryFn: () => api<Encounter[]>('/patient/visits') })
  return <Stack spacing={2}><Typography variant="h4">Các lần khám của tôi</Typography>{query.data?.map(visit => <Card key={visit.id}><CardContent><Stack direction="row" spacing={2} sx={{ alignItems: 'center' }}><Box sx={{ flex: 1 }}><Typography variant="h6">{visit.code}</Typography><Typography>{visit.reason_for_visit}</Typography></Box><State value={visit.status} /></Stack></CardContent></Card>)}</Stack>
}

export function PatientTodayPage() {
  const query = useQuery({ queryKey: ['patient-today'], queryFn: () => api<{ encounter: Encounter | null; next_step: { department: string; floor: string; room: string; queue_number: string; currently_serving: string | null; people_ahead: number | null; status: string; is_your_turn: boolean } | null; diagnostic_progress: { id: string; name: string; status: string }[]; notifications: { id: string; title: string; message: string; is_read: boolean; type?: string; created_at?: string }[]; inpatient: { status: string; department: string; floor?: string | null; room?: string | null; bed?: string | null; discharged_at?: string | null } | null }>('/patient/today'), refetchInterval: 5000 })
  const step = query.data?.next_step
  const markRead = useMutation({ mutationFn: (id: string) => api('/notifications/' + id + '/read', { method: 'POST' }), onSuccess: () => query.refetch() })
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
  return <Stack spacing={3}><Stack direction="row" spacing={2} sx={{ alignItems: "center" }}><Typography variant="h4" sx={{ flex: 1 }}>Hôm nay tôi cần làm gì?</Typography><Button variant="outlined" onClick={() => { const enabled = !soundEnabled; setSoundEnabled(enabled); localStorage.setItem("medvision-queue-sound", enabled ? "on" : "off") }}>{soundEnabled ? "Đã bật âm báo" : "Bật âm báo"}</Button></Stack>{!query.data?.encounter && <Alert severity="info">Bạn không có lượt khám đang diễn ra.</Alert>}{step && <Card sx={{ border: step.is_your_turn ? '3px solid' : undefined, borderColor: 'success.main' }}><CardContent><Typography color="text.secondary">ĐIỂM ĐẾN TIẾP THEO</Typography><Typography variant="h3" sx={{ my: 1 }}>{step.room}</Typography><Typography variant="h5">{step.department} · {step.floor}</Typography><Divider sx={{ my: 2 }} /><Typography variant="h4">Số của bạn: {step.queue_number}</Typography><Typography variant="h6">Đang phục vụ: {step.currently_serving || 'Chưa gọi số'}</Typography><Typography variant="h6">Còn {step.people_ahead ?? 0} lượt phía trước</Typography>{step.is_your_turn && <Alert severity="success" sx={{ mt: 2 }}>Đã đến lượt của bạn. Vui lòng vào phòng.</Alert>}</CardContent></Card>}
    {query.data?.inpatient && <Card sx={{ border: '2px solid', borderColor: query.data.inpatient.status === 'ADMITTED' ? 'primary.main' : 'divider' }}><CardContent><Typography color="text.secondary">NỘI TRÚ</Typography><Typography variant="h4">{query.data.inpatient.status === 'REQUESTED' ? 'Đang chờ xếp giường' : query.data.inpatient.status === 'ADMITTED' ? 'Đã xếp giường nội trú' : 'Đã xuất viện'}</Typography><Typography variant="h6" sx={{ mt: 1 }}>{query.data.inpatient.department}</Typography>{query.data.inpatient.room && <Typography variant="h5">{query.data.inpatient.floor} · {query.data.inpatient.room} · Giường {query.data.inpatient.bed}</Typography>}{query.data.inpatient.discharged_at && <Alert severity="success" sx={{ mt: 2 }}>Xuất viện lúc {new Date(query.data.inpatient.discharged_at).toLocaleString('vi-VN')}. Vui lòng làm theo hướng dẫn của bác sĩ.</Alert>}</CardContent></Card>}`r`n    {!!query.data?.diagnostic_progress?.length && <Card><CardContent><Typography variant="h6" gutterBottom>Tiến độ cận lâm sàng</Typography><Stack spacing={1}>{query.data.diagnostic_progress.map(item => <Typography key={item.id}>{item.status === "VERIFIED" ? "✓" : "○"} {item.name} · {workflowLabel(item.status, 'vi')}</Typography>)}</Stack></CardContent></Card>}
    <Typography variant="h6">Thông báo</Typography>{query.data?.notifications.map(n => <Alert key={n.id} severity={n.is_read ? "info" : "success"} action={!n.is_read ? <Button onClick={() => markRead.mutate(n.id)}>Đã đọc</Button> : undefined}><Stack><b>{n.title}</b><span>{n.message}</span>{n.created_at && <small>{new Date(n.created_at).toLocaleString('vi-VN')}</small>}</Stack></Alert>)}
  </Stack>
}
