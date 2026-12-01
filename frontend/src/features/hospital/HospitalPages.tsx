import { useEffect, useMemo, useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import {
  Alert,
  Box,
  Button,
  Card,
  CardContent,
  Checkbox,
  Chip,
  Divider,
  FormControlLabel,
  Grid,
  MenuItem,
  Paper,
  Stack,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  TextField,
  Typography,
} from '@mui/material'
import { Link, useOutletContext } from 'react-router-dom'
import { api, type CurrentUser } from '../../services/api/client'
import { Department, DiagnosticItem, Dispense, Encounter, Invoice, QueueTicket } from './types'
import { LabAttachmentUploader } from './LabAttachmentUploader'
import { DicomPanel } from '../imaging/DicomPanel'
import { workflowLabel } from './labels'
import { QueryState } from '../../components/common/QueryState'
import { useTranslation } from 'react-i18next'
import {
  IconBed,
  IconBell,
  IconBellOff,
  IconCheck,
  IconClock,
  IconFlask,
  IconHospital,
  IconPill,
  IconRadiology,
  IconReceipt,
  IconStethoscope,
  IconUser,
} from '../../components/common/MedicalIcons'
import { PulseDot } from '../../components/common/LivingMotion'

function StateBadge({ value }: { value: string }) {
  const { i18n } = useTranslation()
  const isSuccess = ['CALLED', 'READY', 'RESULTS_READY', 'VERIFIED', 'ADMITTED', 'DISPENSED'].includes(value)
  const isWarning = ['WAITING', 'REQUESTED', 'WAITING_CONSULTATION', 'WAITING_RECONSULTATION'].includes(value)
  const isPrimary = ['IN_SERVICE', 'IN_PROGRESS', 'IN_CONSULTATION', 'PREPARING'].includes(value)

  return (
    <Chip
      size="small"
      label={workflowLabel(value, i18n.language)}
      color={isSuccess ? 'success' : isWarning ? 'warning' : isPrimary ? 'primary' : 'default'}
      sx={{
        fontWeight: 700,
        fontSize: '0.75rem',
        borderRadius: 1.5,
      }}
    />
  )
}

function ErrorLine({ error }: { error: unknown }) {
  return error instanceof Error ? (
    <Alert severity="error" sx={{ borderRadius: 2 }}>
      {error.message}
    </Alert>
  ) : null
}

export { ReceptionWizard as ReceptionPage } from './ReceptionWizard'

/* =========================================================================
   QUEUE COORDINATION & DOCTOR QUEUE
   ========================================================================= */
export function QueuePage({ doctor = false }: { doctor?: boolean }) {
  const me = useOutletContext<CurrentUser>()
  const canWriteQueue = me.permissions.includes('queues.write')
  const cache = useQueryClient()
  const [roomId, setRoomId] = useState('')
  const [transferId, setTransferId] = useState('')
  const [destinationRoomId, setDestinationRoomId] = useState('')
  const [transferReason, setTransferReason] = useState('')

  const departments = useQuery({
    queryKey: ['hospital-departments'],
    queryFn: () => api<Department[]>('/hospital/departments'),
  })
  const rooms = useMemo(() => departments.data?.flatMap((d) => d.rooms) || [], [departments.data])
  const queue = useQuery({
    queryKey: ['room-queue', roomId],
    queryFn: () => api<QueueTicket[]>('/queue/rooms/' + roomId),
    enabled: !!roomId,
    refetchInterval: 5000,
  })

  const action = useMutation({
    mutationFn: ({ path, body }: { path: string; body?: object }) =>
      api(path, { method: 'POST', body: body ? JSON.stringify(body) : undefined }),
    onSuccess: () => {
      setTransferId('')
      setDestinationRoomId('')
      setTransferReason('')
      void cache.invalidateQueries({ queryKey: ['room-queue', roomId] })
    },
  })

  const waitingMinutes = (createdAt?: string) =>
    createdAt ? Math.max(0, Math.floor((Date.now() - new Date(createdAt).getTime()) / 60000)) : null

  return (
    <Stack spacing={3}>
      {/* Header */}
      <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: 2 }}>
        <Box sx={{ display: 'flex', alignItems: 'center', gap: 1.8 }}>
          <Box
            sx={{
              width: 44,
              height: 44,
              borderRadius: 3,
              bgcolor: 'rgba(36, 120, 207, 0.1)',
              color: 'primary.main',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
            }}
          >
            {doctor ? <IconStethoscope sx={{ fontSize: 24 }} /> : <IconHospital sx={{ fontSize: 24 }} />}
          </Box>
          <Box>
            <Typography variant="h4" component="h1" sx={{ fontWeight: 800, color: 'primary.dark' }}>
              {doctor ? 'Hàng đợi phòng khám' : canWriteQueue ? 'Điều phối hàng đợi bệnh viện' : 'Theo dõi hàng đợi & Hướng dẫn người bệnh'}
            </Typography>
            <Typography variant="body2" color="text.secondary">
              {canWriteQueue
                ? 'Ưu tiên ca cấp cứu (Emergency), sau đó theo mức khẩn và thứ tự số đăng ký.'
                : 'Chế độ xem hướng dẫn sảnh (Chỉ đọc) — tra cứu tình trạng gọi số từng phòng để chỉ dẫn người bệnh.'}
            </Typography>
          </Box>
        </Box>

        {roomId && (
          <Chip
            icon={<PulseDot color="#0E7490" />}
            label={`Đang trực tiếp: ${queue.data?.length || 0} bệnh nhân`}
            sx={{ fontWeight: 700, bgcolor: 'background.paper', border: '1px solid', borderColor: 'divider' }}
          />
        )}
      </Box>

      {/* Control bar */}
      <Paper
        elevation={0}
        sx={{
          p: 2.5,
          borderRadius: 3,
          border: '1px solid',
          borderColor: 'divider',
          display: 'flex',
          alignItems: 'center',
          gap: 2,
          flexWrap: 'wrap',
          bgcolor: 'background.paper',
        }}
      >
        <TextField
          select
          label="Chọn phòng làm việc"
          value={roomId}
          onChange={(e) => setRoomId(e.target.value)}
          sx={{ minWidth: { xs: '100%', sm: 320 } }}
        >
          <MenuItem value="" disabled>
            Chọn phòng làm việc…
          </MenuItem>
          {rooms
            .filter((r) => !doctor || r.room_type === 'CONSULTATION')
            .map((r) => (
              <MenuItem key={r.id} value={r.id}>
                <b>{r.code}</b> · {r.name}
              </MenuItem>
            ))}
        </TextField>

        {doctor && canWriteQueue && (
          <Button
            variant="contained"
            disabled={!roomId || action.isPending}
            onClick={() => action.mutate({ path: '/queue/rooms/' + roomId + '/call-next' })}
            sx={{ fontWeight: 700, px: 2.5, py: 1.2 }}
          >
            Gọi bệnh nhân tiếp theo
          </Button>
        )}

        <Button
          variant="outlined"
          onClick={() => queue.refetch()}
          sx={{ fontWeight: 600, py: 1.2 }}
        >
          Làm mới danh sách
        </Button>
      </Paper>

      <ErrorLine error={action.error} />
      <QueryState
        pending={departments.isPending}
        error={departments.error instanceof Error ? departments.error : null}
        retry={() => departments.refetch()}
      />
      {roomId && (
        <QueryState
          pending={queue.isPending}
          error={queue.error instanceof Error ? queue.error : null}
          retry={() => queue.refetch()}
        />
      )}

      {/* Queue items */}
      <Stack spacing={2}>
        {roomId && !queue.isPending && !queue.isError && queue.data?.length === 0 && (
          <Alert severity="info" sx={{ borderRadius: 2 }}>
            Hiện tại không có bệnh nhân nào trong hàng đợi của phòng này.
          </Alert>
        )}

        {queue.data?.map((ticket) => {
          const waitMins = waitingMinutes(ticket.created_at)
          return (
            <Card
              key={ticket.id}
              sx={{
                borderRadius: 3,
                border: '1px solid',
                borderColor: ticket.status === 'CALLED' ? 'primary.main' : 'divider',
                boxShadow: ticket.status === 'CALLED' ? '0 8px 24px -4px rgba(27, 110, 194, 0.16)' : 'none',
                transition: 'border-color 180ms ease, box-shadow 180ms ease',
              }}
            >
              <CardContent sx={{ p: 2.5 }}>
                <Stack spacing={2}>
                  <Stack
                    direction={{ xs: 'column', md: 'row' }}
                    spacing={2.5}
                    sx={{ alignItems: { md: 'center' }, justifyContent: 'space-between' }}
                  >
                    <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
                      <Box
                        sx={{
                          minWidth: 92,
                          px: 1.5,
                          height: 48,
                          flexShrink: 0,
                          borderRadius: 2.5,
                          bgcolor: ticket.priority === 'EMERGENCY' ? 'error.main' : 'primary.main',
                          color: 'white',
                          display: 'flex',
                          alignItems: 'center',
                          justifyContent: 'center',
                          fontWeight: 800,
                          fontSize: '0.95rem',
                          fontVariantNumeric: 'tabular-nums',
                          whiteSpace: 'nowrap',
                        }}
                      >
                        {ticket.ticket_number}
                      </Box>
                      <Box>
                        <Stack direction="row" spacing={1} sx={{ alignItems: 'center', flexWrap: 'wrap' }}>
                          <Typography variant="h6" sx={{ fontWeight: 800, color: 'primary.dark' }}>
                            {ticket.patient_name}
                          </Typography>
                          <Typography variant="body2" color="text.secondary">
                            ({ticket.patient_age} tuổi)
                          </Typography>
                          {ticket.priority && (
                            <Chip
                              size="small"
                              color={ticket.priority === 'EMERGENCY' ? 'error' : 'default'}
                              label={workflowLabel(ticket.priority, 'vi')}
                              sx={{ fontWeight: 700, height: 20 }}
                            />
                          )}
                        </Stack>
                        <Typography variant="body2" color="text.secondary" sx={{ mt: 0.3 }}>
                          Mã ca: <b>{ticket.encounter_code}</b> · Lý do: {ticket.reason_for_visit}
                        </Typography>
                      </Box>
                    </Box>

                    {/* Right status and actions */}
                    <Stack direction="row" spacing={1.5} sx={{ alignItems: 'center', flexWrap: 'wrap', gap: 1 }}>
                      {waitMins !== null && (
                        <Box sx={{ display: 'flex', alignItems: 'center', gap: 0.5, color: 'text.secondary' }}>
                          <IconClock sx={{ fontSize: 16 }} />
                          <Typography variant="caption" sx={{ fontWeight: 600 }}>
                            Chờ {waitMins} ph
                          </Typography>
                        </Box>
                      )}

                      <StateBadge value={ticket.status} />

                      {doctor && canWriteQueue && ticket.status === 'CALLED' && (
                        <Button
                          variant="contained"
                          color="primary"
                          size="small"
                          disabled={action.isPending}
                          onClick={() => action.mutate({ path: '/queue/tickets/' + ticket.id + '/start' })}
                          sx={{ fontWeight: 700 }}
                        >
                          Bắt đầu khám
                        </Button>
                      )}

                      {doctor && canWriteQueue && ticket.status === 'IN_SERVICE' && (
                        <Button
                          variant="contained"
                          color="success"
                          size="small"
                          disabled={action.isPending}
                          onClick={() => action.mutate({ path: '/queue/tickets/' + ticket.id + '/complete' })}
                          sx={{ fontWeight: 700 }}
                        >
                          Hoàn thành lượt
                        </Button>
                      )}

                      {canWriteQueue && ['WAITING', 'CALLED'].includes(ticket.status) && (
                        <Button
                          color="warning"
                          size="small"
                          disabled={action.isPending}
                          onClick={() =>
                            window.confirm('Bỏ qua lượt này và đưa người bệnh về cuối hàng đợi?') &&
                            action.mutate({ path: '/queue/tickets/' + ticket.id + '/skip' })
                          }
                        >
                          Bỏ qua
                        </Button>
                      )}

                      {canWriteQueue && ['WAITING', 'CALLED'].includes(ticket.status) && (
                        <Button
                          size="small"
                          variant="outlined"
                          onClick={() => {
                            setTransferId(transferId === ticket.id ? '' : ticket.id)
                            setDestinationRoomId('')
                          }}
                        >
                          Chuyển phòng
                        </Button>
                      )}

                      {doctor && ticket.encounter_id && (
                        <Button
                          component={Link}
                          to={'/doctor/encounters/' + ticket.encounter_id}
                          variant="contained"
                          size="small"
                          sx={{ fontWeight: 700 }}
                        >
                          Mở hồ sơ khám
                        </Button>
                      )}
                    </Stack>
                  </Stack>

                  {/* Transfer room panel */}
                  {transferId === ticket.id && (
                    <Box sx={{ pt: 2, borderTop: '1px dashed', borderColor: 'divider' }}>
                      <Stack direction={{ xs: 'column', md: 'row' }} spacing={2} sx={{ alignItems: 'flex-start' }}>
                        <TextField
                          select
                          required
                          label="Phòng nhận điều phối"
                          value={destinationRoomId}
                          onChange={(e) => setDestinationRoomId(e.target.value)}
                          sx={{ minWidth: 260 }}
                          size="small"
                        >
                          <MenuItem value="" disabled>
                            Chọn phòng nhận điều phối…
                          </MenuItem>
                          {rooms
                            .filter((room) => {
                              if (room.id === roomId) return false
                              const expectedType: Record<string, string> = {
                                CONSULTATION: 'CONSULTATION',
                                RECONSULTATION: 'CONSULTATION',
                                LAB: 'LAB',
                                IMAGING: 'IMAGING',
                                BILLING: 'BILLING',
                                PHARMACY: 'PHARMACY',
                              }
                              const targetType = ticket.queue_kind ? expectedType[ticket.queue_kind] : undefined
                              return !targetType || room.room_type === targetType
                            })
                            .map((room) => (
                              <MenuItem key={room.id} value={room.id}>
                                <b>{room.code}</b> · {room.name}
                              </MenuItem>
                            ))}
                        </TextField>

                        <TextField
                          required
                          label="Lý do chuyển phòng"
                          value={transferReason}
                          onChange={(e) => setTransferReason(e.target.value)}
                          fullWidth
                          size="small"
                          placeholder="Ví dụ: Chuyển khám chuyên sâu, chuyển cận lâm sàng..."
                        />

                        <Button
                          variant="contained"
                          disabled={!destinationRoomId || !transferReason.trim() || action.isPending}
                          onClick={() =>
                            action.mutate({
                              path: '/queue/tickets/' + ticket.id + '/transfer',
                              body: {
                                destination_room_id: destinationRoomId,
                                reason: transferReason.trim(),
                              },
                            })
                          }
                          sx={{ minWidth: 150, fontWeight: 700 }}
                        >
                          Xác nhận chuyển
                        </Button>
                      </Stack>
                    </Box>
                  )}
                </Stack>
              </CardContent>
            </Card>
          )
        })}
      </Stack>
    </Stack>
  )
}

/* =========================================================================
   DIAGNOSTIC QUEUE (LABORATORY & IMAGING)
   ========================================================================= */
function inferLabFlag(rawValue: string, refRange?: string): 'NORMAL' | 'HIGH' | 'LOW' | null {
  const trimmed = rawValue.trim().replace(',', '.')
  if (!trimmed || !/^-?\d+(?:\.\d+)?$/.test(trimmed)) return null
  if (!refRange) return null
  const match = refRange.match(/^\s*(-?\d+(?:\.\d+)?)\s*[-–~]\s*(-?\d+(?:\.\d+)?)\s*$/)
  if (!match) return null
  const val = Number(trimmed)
  const low = Number(match[1])
  const high = Number(match[2])
  if (Number.isNaN(val) || Number.isNaN(low) || Number.isNaN(high) || low > high) return null
  if (val < low) return 'LOW'
  if (val > high) return 'HIGH'
  return 'NORMAL'
}

export function DiagnosticQueuePage({ category }: { category: 'LAB' | 'IMAGING' }) {
  const me = useOutletContext<CurrentUser>()
  const cache = useQueryClient()
  const [values, setValues] = useState<Record<string, string>>({})
  const [touchedValues, setTouchedValues] = useState<Record<string, boolean>>({})
  const [selectedServiceIds, setSelectedServiceIds] = useState<string[]>([])
  const [statusFilter, setStatusFilter] = useState<'ALL' | 'WAITING' | 'IN_PROGRESS' | 'DONE'>('ALL')
  const [metaDrafts, setMetaDrafts] = useState<
    Record<string, { unit?: string; reference_range?: string; flag?: string; flagManual?: boolean; notes?: string; signer_name?: string }>
  >({})

  const query = useQuery({
    queryKey: ['diagnostic-queue', category],
    queryFn: () => api<DiagnosticItem[]>('/diagnostic-orders/queue?category=' + category),
    refetchInterval: 7000,
  })

  const action = useMutation({
    mutationFn: ({ path, body }: { path: string; body?: object }) =>
      api(path, { method: 'POST', body: body ? JSON.stringify(body) : undefined }),
    onSuccess: () => void cache.invalidateQueries({ queryKey: ['diagnostic-queue', category] }),
  })

  const acceptImagingItem = useMutation({
    mutationFn: async (item: DiagnosticItem) => {
      if (item.status === 'WAITING') {
        await api('/diagnostic-items/' + item.id + '/start', { method: 'POST' })
      }
      if (!item.study) {
        await api('/diagnostic-items/' + item.id + '/imaging-study', { method: 'POST' })
      }
      return item
    },
    onSuccess: (item) => {
      setValues((prev) => ({
        ...prev,
        [item.id]:
          prev[item.id] ||
          `Đã chụp ${item.service.name_vi} đạt chuẩn kỹ thuật và tải ảnh DICOM hoàn tất.`,
      }))
      void cache.invalidateQueries({ queryKey: ['diagnostic-queue', category] })
    },
  })

  const availableServices = useMemo(() => {
    const map = new Map<string, { id: string; code: string; name_vi: string; count: number }>()
    for (const item of query.data || []) {
      const existing = map.get(item.service.id)
      if (existing) existing.count += 1
      else map.set(item.service.id, { id: item.service.id, code: item.service.code, name_vi: item.service.name_vi, count: 1 })
    }
    return Array.from(map.values())
  }, [query.data])

  const filteredItems = useMemo(() => {
    return (query.data || []).filter((item) => {
      if (selectedServiceIds.length > 0 && !selectedServiceIds.includes(item.service.id)) return false
      if (statusFilter === 'WAITING') return item.status === 'WAITING'
      if (statusFilter === 'IN_PROGRESS') return item.status === 'IN_PROGRESS'
      if (statusFilter === 'DONE') return ['COMPLETED', 'VERIFIED'].includes(item.status)
      return true
    })
  }, [query.data, selectedServiceIds, statusFilter])

  const toggleServiceFilter = (serviceId: string) => {
    setSelectedServiceIds((prev) =>
      prev.includes(serviceId) ? prev.filter((id) => id !== serviceId) : [...prev, serviceId]
    )
  }

  return (
    <Stack spacing={3}>
      <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
        <Box
          sx={{
            width: 44,
            height: 44,
            borderRadius: 3,
            bgcolor: category === 'LAB' ? 'rgba(14, 116, 144, 0.10)' : 'rgba(4, 120, 87, 0.10)',
            color: category === 'LAB' ? '#0E7490' : '#047857',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
          }}
        >
          {category === 'LAB' ? <IconFlask sx={{ fontSize: 24 }} /> : <IconRadiology sx={{ fontSize: 24 }} />}
        </Box>
        <Box>
          <Typography variant="h4" component="h1" sx={{ fontWeight: 800, color: 'primary.dark' }}>
            {category === 'LAB' ? 'Hàng đợi Xét nghiệm y khoa' : 'Hàng đợi Chẩn đoán hình ảnh'}
          </Typography>
          <Typography variant="body2" color="text.secondary">
            {category === 'LAB'
              ? 'Nhận mẫu (ký rõ họ tên) → Nhập giá trị xét nghiệm theo cấu trúc chuẩn → Ký xác nhận trả kết quả về phòng khám.'
              : 'Nhận ca chụp (ký rõ họ tên) → Chụp & tải ảnh DICOM (.dcm) → Ký gửi phim về phòng khám (Bác sĩ sẽ trực tiếp chạy AI Vision E2 & Hermes).'}
          </Typography>
        </Box>
      </Box>

      <ErrorLine error={action.error || acceptImagingItem.error} />
      <QueryState
        pending={query.isPending}
        error={query.error instanceof Error ? query.error : null}
        retry={() => query.refetch()}
      />

      <Paper elevation={0} sx={{ p: 2.5, borderRadius: 3, border: '1px solid', borderColor: 'divider', bgcolor: 'background.paper' }}>
        <Stack spacing={2}>
          <Stack direction={{ xs: 'column', sm: 'row' }} spacing={1.5} sx={{ justifyContent: 'space-between', alignItems: { sm: 'center' } }}>
            <Box>
              <Typography variant="subtitle1" sx={{ fontWeight: 800, color: 'primary.dark' }}>
                {category === 'LAB'
                  ? 'Bước 1 — Chọn loại xét nghiệm theo danh mục & trạng thái'
                  : 'Bộ lọc hàng đợi chụp X-quang / Chẩn đoán hình ảnh'}
              </Typography>
              <Typography variant="caption" color="text.secondary">
                {category === 'LAB'
                  ? 'Chọn một hoặc nhiều loại xét nghiệm để hiển thị đúng danh sách chỉ số cần nhập ở Bước 2.'
                  : 'Chỉ hiển thị luồng chụp & tải ảnh DICOM riêng của KTV CĐHA (tách biệt hoàn toàn khỏi khám lâm sàng và xét nghiệm).'}
              </Typography>
            </Box>
            <Stack direction="row" spacing={1} sx={{ flexWrap: 'wrap', gap: 0.8 }}>
              {(
                [
                  ['ALL', 'Tất cả'],
                  ['WAITING', category === 'LAB' ? 'Chờ nhận mẫu' : 'Chờ nhận chụp'],
                  ['IN_PROGRESS', category === 'LAB' ? 'Đang nhập KQ' : 'Đang chụp & tải DICOM'],
                  ['DONE', 'Đã hoàn tất'],
                ] as const
              ).map(([key, label]) => (
                <Chip
                  key={key}
                  label={label}
                  size="small"
                  color={statusFilter === key ? 'primary' : 'default'}
                  variant={statusFilter === key ? 'filled' : 'outlined'}
                  onClick={() => setStatusFilter(key)}
                  sx={{ fontWeight: 700 }}
                />
              ))}
            </Stack>
          </Stack>

          {availableServices.length > 0 && (
            <Stack direction="row" spacing={1.5} sx={{ flexWrap: 'wrap', gap: 1, alignItems: 'center' }}>
              <Button
                size="small"
                variant={selectedServiceIds.length === 0 ? 'contained' : 'outlined'}
                onClick={() => setSelectedServiceIds([])}
                sx={{ fontWeight: 700 }}
              >
                Tất cả dịch vụ ({query.data?.length || 0})
              </Button>
              {availableServices.map((svc) => (
                <FormControlLabel
                  key={svc.id}
                  control={
                    <Checkbox
                      size="small"
                      checked={selectedServiceIds.includes(svc.id)}
                      onChange={() => toggleServiceFilter(svc.id)}
                    />
                  }
                  label={
                    <Typography variant="body2" sx={{ fontWeight: 600 }}>
                      {svc.name_vi} <span style={{ opacity: 0.65 }}>({svc.count})</span>
                    </Typography>
                  }
                  sx={{
                    m: 0,
                    px: 1.2,
                    py: 0.2,
                    borderRadius: 2,
                    border: '1px solid',
                    borderColor: selectedServiceIds.includes(svc.id) ? 'primary.main' : 'divider',
                    bgcolor: selectedServiceIds.includes(svc.id) ? 'rgba(36, 120, 207, 0.06)' : 'transparent',
                  }}
                />
              ))}
            </Stack>
          )}
        </Stack>
      </Paper>

      <Stack spacing={2}>
        {!query.isPending && !query.isError && filteredItems.length === 0 && (
          <Alert severity="info" sx={{ borderRadius: 2 }}>
            Hiện tại không có chỉ định nào phù hợp với bộ lọc trong danh mục này.
          </Alert>
        )}

        {filteredItems.map((item) => {
          const rawVal = values[item.id] || ''
          const trimmedVal = rawVal.trim()
          const isBlankError = Boolean(touchedValues[item.id]) && !trimmedVal
          const catalogUnit = item.service.unit || ''
          const catalogRef = item.service.reference_range || ''
          const effectiveUnit = catalogUnit || (metaDrafts[item.id]?.unit ?? '')
          const effectiveRef = catalogRef || (metaDrafts[item.id]?.reference_range ?? '')
          const currentFlag = metaDrafts[item.id]?.flag ?? (category === 'LAB' ? 'NORMAL' : '')
          const doneResult = item.result

          return (
            <Card key={item.id} sx={{ borderRadius: 3, border: '1px solid', borderColor: 'divider' }}>
              <CardContent sx={{ p: 2.5 }}>
                <Stack spacing={2}>
                  <Stack
                    direction={{ xs: 'column', sm: 'row' }}
                    spacing={2}
                    sx={{ alignItems: { sm: 'center' }, justifyContent: 'space-between' }}
                  >
                    <Box>
                      <Typography variant="h6" sx={{ fontWeight: 800, color: 'primary.dark' }}>
                        {item.service.name_vi}
                      </Typography>
                      <Typography variant="body2" color="text.secondary">
                        Bệnh nhân: <b>{item.patient_name}</b> · Mã ca khám: <b>{item.encounter_code}</b>
                        {item.order?.ordered_by_name ? ` · BS chỉ định: ${item.order.ordered_by_name}` : ''}
                      </Typography>
                      {(item.received_by_name || item.verified_by_name) && (
                        <Typography variant="caption" color="text.secondary" sx={{ display: 'block', mt: 0.25 }}>
                          {item.received_by_name ? `Người nhận ca: ${item.received_by_name}` : ''}
                          {item.received_by_name && item.verified_by_name ? ' · ' : ''}
                          {item.verified_by_name ? `Người ký trả kết quả: ${item.verified_by_name}` : ''}
                        </Typography>
                      )}
                    </Box>
                    <StateBadge value={item.status} />
                  </Stack>

                  {item.status === 'WAITING' && category === 'LAB' && (
                    <Button
                      variant="contained"
                      size="small"
                      disabled={action.isPending}
                      onClick={() => action.mutate({ path: '/diagnostic-items/' + item.id + '/start' })}
                      sx={{ alignSelf: 'flex-start', fontWeight: 700 }}
                    >
                      {`Nhận mẫu xét nghiệm (Ký nhận: ${me.display_name})`}
                    </Button>
                  )}

                  {category === 'IMAGING' && (item.status === 'WAITING' || !item.study) && (
                    <Button
                      variant="contained"
                      size="small"
                      disabled={acceptImagingItem.isPending || action.isPending}
                      onClick={() => acceptImagingItem.mutate(item)}
                      sx={{ alignSelf: 'flex-start', fontWeight: 700 }}
                    >
                      {item.status === 'WAITING'
                        ? `Nhận ca chụp & Mở khung tải DICOM (Ký nhận: ${me.display_name})`
                        : 'Khởi tạo khung tải DICOM cho ca chụp'}
                    </Button>
                  )}

                  {category === 'IMAGING' && item.study && (
                    <Stack spacing={1.5} sx={{ pt: 0.5 }}>
                      <Stack direction="row" spacing={1} sx={{ flexWrap: 'wrap', gap: 1, alignItems: 'center' }}>
                        <Chip
                          size="small"
                          color="primary"
                          label={`Mã ca ảnh: ${item.study.code} · Trạng thái ảnh: ${workflowLabel(item.study.status, 'vi')}`}
                          sx={{ fontWeight: 700 }}
                        />
                        {!['DRAFT', 'UPLOADING'].includes(item.study.status) && (
                          <Button
                            component={Link}
                            to={`/staff/studies/${item.study.id}/viewer?encounter=${item.order.encounter_id}`}
                            variant="outlined"
                            size="small"
                            sx={{ fontWeight: 600 }}
                          >
                            Kiểm tra ảnh trên trình xem DICOM
                          </Button>
                        )}
                      </Stack>

                      <DicomPanel
                        id={item.study.id}
                        editable={item.status === 'IN_PROGRESS' && ['DRAFT', 'UPLOADING'].includes(item.study.status)}
                        onChanged={() => void query.refetch()}
                      />
                    </Stack>
                  )}

                  {category === 'LAB' && item.status === 'IN_PROGRESS' && (
                    <Box sx={{ pt: 0.5 }}>
                      <LabAttachmentUploader itemId={item.id} />
                    </Box>
                  )}

                  {category === 'LAB' && item.status === 'IN_PROGRESS' && (
                    <Stack spacing={1.5} sx={{ pt: 1 }}>
                      <Typography variant="subtitle2" sx={{ fontWeight: 800, color: 'primary.dark' }}>
                        Bước 2 — Bảng nhập kết quả xét nghiệm có cấu trúc
                      </Typography>
                      <TableContainer component={Paper} variant="outlined" sx={{ borderRadius: 2 }}>
                        <Table size="small">
                          <TableHead sx={{ bgcolor: 'rgba(18, 59, 93, 0.04)' }}>
                            <TableRow>
                              <TableCell sx={{ fontWeight: 800 }}>Chỉ số / Xét nghiệm</TableCell>
                              <TableCell sx={{ fontWeight: 800, minWidth: 180 }}>Kết quả *</TableCell>
                              <TableCell sx={{ fontWeight: 800, minWidth: 110 }}>Đơn vị</TableCell>
                              <TableCell sx={{ fontWeight: 800, minWidth: 150 }}>Khoảng tham chiếu</TableCell>
                              <TableCell sx={{ fontWeight: 800, minWidth: 165 }}>Đánh giá</TableCell>
                            </TableRow>
                          </TableHead>
                          <TableBody>
                            <TableRow>
                              <TableCell sx={{ fontWeight: 700, color: 'text.primary' }}>
                                {item.service.name_vi}
                                <Typography variant="caption" sx={{ display: 'block' }} color="text.secondary">
                                  Mã: {item.service.code}
                                </Typography>
                              </TableCell>
                              <TableCell>
                                <TextField
                                  label="Giá trị kết quả xét nghiệm"
                                  value={rawVal}
                                  error={isBlankError}
                                  helperText={isBlankError ? 'Vui lòng nhập giá trị hợp lệ' : undefined}
                                  onChange={(e) => {
                                    const nextVal = e.target.value
                                    setValues({ ...values, [item.id]: nextVal })
                                    setTouchedValues({ ...touchedValues, [item.id]: true })
                                    const inferred = inferLabFlag(nextVal, effectiveRef)
                                    if (inferred && !metaDrafts[item.id]?.flagManual) {
                                      setMetaDrafts((prev) => ({
                                        ...prev,
                                        [item.id]: { ...prev[item.id], flag: inferred },
                                      }))
                                    }
                                  }}
                                  fullWidth
                                  size="small"
                                  placeholder="VD: 5.4, 14.8, Âm tính"
                                />
                              </TableCell>
                              <TableCell>
                                <TextField
                                  label="Đơn vị"
                                  size="small"
                                  value={effectiveUnit}
                                  disabled={Boolean(catalogUnit)}
                                  slotProps={{ input: { readOnly: Boolean(catalogUnit) } }}
                                  onChange={(e) =>
                                    setMetaDrafts({
                                      ...metaDrafts,
                                      [item.id]: { ...metaDrafts[item.id], unit: e.target.value },
                                    })
                                  }
                                  fullWidth
                                />
                              </TableCell>
                              <TableCell>
                                <TextField
                                  label="Khoảng tham chiếu"
                                  size="small"
                                  value={effectiveRef}
                                  disabled={Boolean(catalogRef)}
                                  slotProps={{ input: { readOnly: Boolean(catalogRef) } }}
                                  onChange={(e) =>
                                    setMetaDrafts({
                                      ...metaDrafts,
                                      [item.id]: { ...metaDrafts[item.id], reference_range: e.target.value },
                                    })
                                  }
                                  fullWidth
                                />
                              </TableCell>
                              <TableCell>
                                <TextField
                                  select
                                  label="Cờ cảnh báo"
                                  size="small"
                                  value={currentFlag}
                                  onChange={(e) =>
                                    setMetaDrafts({
                                      ...metaDrafts,
                                      [item.id]: { ...metaDrafts[item.id], flag: e.target.value, flagManual: true },
                                    })
                                  }
                                  fullWidth
                                >
                                  <MenuItem value="NORMAL">Bình thường</MenuItem>
                                  <MenuItem value="HIGH">Cao (HIGH)</MenuItem>
                                  <MenuItem value="LOW">Thấp (LOW)</MenuItem>
                                  <MenuItem value="CRITICAL">Nguy kịch (CRITICAL)</MenuItem>
                                </TextField>
                              </TableCell>
                            </TableRow>
                          </TableBody>
                        </Table>
                      </TableContainer>

                      <Stack direction={{ xs: 'column', md: 'row' }} spacing={1.5}>
                        <TextField
                          label="Ghi chú kỹ thuật viên (tùy chọn)"
                          size="small"
                          sx={{ flex: 1.4 }}
                          value={metaDrafts[item.id]?.notes ?? ''}
                          onChange={(e) =>
                            setMetaDrafts({
                              ...metaDrafts,
                              [item.id]: { ...metaDrafts[item.id], notes: e.target.value },
                            })
                          }
                        />
                        <TextField
                          label="Họ tên người ký xác nhận kết quả *"
                          size="small"
                          sx={{ flex: 1 }}
                          value={metaDrafts[item.id]?.signer_name ?? me.display_name}
                          onChange={(e) =>
                            setMetaDrafts({
                              ...metaDrafts,
                              [item.id]: { ...metaDrafts[item.id], signer_name: e.target.value },
                            })
                          }
                        />
                        <Button
                          variant="contained"
                          disabled={!trimmedVal || action.isPending}
                          onClick={() =>
                            action.mutate({
                              path: '/diagnostic-items/' + item.id + '/result',
                              body: {
                                value: trimmedVal,
                                unit: effectiveUnit,
                                reference_range: effectiveRef,
                                flag: currentFlag,
                                notes: metaDrafts[item.id]?.notes ?? '',
                                signer_name: (metaDrafts[item.id]?.signer_name ?? me.display_name).trim(),
                              },
                            })
                          }
                          sx={{ minWidth: 190, fontWeight: 700 }}
                        >
                          Ký xác nhận & Trả kết quả
                        </Button>
                      </Stack>
                    </Stack>
                  )}

                  {category === 'IMAGING' && item.status === 'IN_PROGRESS' && item.study && (
                    <Stack spacing={1.5} sx={{ pt: 1 }}>
                      {['DRAFT', 'UPLOADING'].includes(item.study.status) && (
                        <Alert severity="info" sx={{ borderRadius: 2 }}>
                          Bước tiếp theo: Bấm <b>Tải DICOM lên</b> ở khung trên để chọn tệp <code>.dcm</code>, sau đó bấm <b>Hoàn tất nhập ảnh</b> trước khi ký gửi phim về Bác sĩ.
                        </Alert>
                      )}
                      <Stack direction={{ xs: 'column', md: 'row' }} spacing={1.5}>
                        <TextField
                          label="Ghi nhận hoàn tất chụp / Mô tả kỹ thuật *"
                          value={values[item.id] ?? `Đã chụp ${item.service.name_vi} đạt chuẩn kỹ thuật và tải ảnh DICOM hoàn tất.`}
                          onChange={(e) => setValues({ ...values, [item.id]: e.target.value })}
                          fullWidth
                          size="small"
                          placeholder="Ví dụ: Đã chụp X-quang ngực thẳng PA đạt chuẩn kỹ thuật và tải ảnh DICOM..."
                        />
                      </Stack>
                      <Stack direction={{ xs: 'column', md: 'row' }} spacing={1.5}>
                        <TextField
                          label="Ghi chú kỹ thuật viên (tùy chọn)"
                          size="small"
                          sx={{ flex: 1.4 }}
                          value={metaDrafts[item.id]?.notes ?? ''}
                          onChange={(e) =>
                            setMetaDrafts({
                              ...metaDrafts,
                              [item.id]: { ...metaDrafts[item.id], notes: e.target.value },
                            })
                          }
                        />
                        <TextField
                          label="Họ tên người chụp & ký gửi kết quả *"
                          size="small"
                          sx={{ flex: 1 }}
                          value={metaDrafts[item.id]?.signer_name ?? me.display_name}
                          onChange={(e) =>
                            setMetaDrafts({
                              ...metaDrafts,
                              [item.id]: { ...metaDrafts[item.id], signer_name: e.target.value },
                            })
                          }
                        />
                        <Button
                          variant="contained"
                          disabled={
                            !(values[item.id] ?? `Đã chụp ${item.service.name_vi} đạt chuẩn kỹ thuật và tải ảnh DICOM hoàn tất.`).trim() ||
                            ['DRAFT', 'UPLOADING'].includes(item.study.status) ||
                            action.isPending
                          }
                          onClick={() =>
                            action.mutate({
                              path: '/diagnostic-items/' + item.id + '/result',
                              body: {
                                value: (
                                  values[item.id] ??
                                  `Đã chụp ${item.service.name_vi} đạt chuẩn kỹ thuật và tải ảnh DICOM hoàn tất.`
                                ).trim(),
                                unit: catalogUnit,
                                reference_range: catalogRef,
                                flag: '',
                                notes: metaDrafts[item.id]?.notes ?? '',
                                signer_name: (metaDrafts[item.id]?.signer_name ?? me.display_name).trim(),
                              },
                            })
                          }
                          sx={{ minWidth: 210, fontWeight: 700 }}
                        >
                          Ký gửi phim về Bác sĩ
                        </Button>
                      </Stack>
                    </Stack>
                  )}

                  {category === 'IMAGING' && ['COMPLETED', 'VERIFIED'].includes(item.status) && doneResult && (
                    <Alert severity="success" sx={{ borderRadius: 2 }}>
                      <b>Đã ký gửi phim về phòng khám:</b> {doneResult.value}
                      {doneResult.notes ? ` — ${doneResult.notes}` : ''}
                      {doneResult.entered_by_name ? ` · KTV thực hiện: ${doneResult.entered_by_name}` : ''}
                    </Alert>
                  )}

                  {category === 'LAB' && ['COMPLETED', 'VERIFIED'].includes(item.status) && doneResult && (
                    <TableContainer component={Paper} variant="outlined" sx={{ borderRadius: 2 }}>
                      <Table size="small">
                        <TableHead sx={{ bgcolor: 'rgba(18, 59, 93, 0.04)' }}>
                          <TableRow>
                            <TableCell sx={{ fontWeight: 700 }}>Chỉ số / Xét nghiệm</TableCell>
                            <TableCell sx={{ fontWeight: 700 }}>Kết quả</TableCell>
                            <TableCell sx={{ fontWeight: 700 }}>Đơn vị</TableCell>
                            <TableCell sx={{ fontWeight: 700 }}>Khoảng tham chiếu</TableCell>
                            <TableCell sx={{ fontWeight: 700 }}>Đánh giá</TableCell>
                          </TableRow>
                        </TableHead>
                        <TableBody>
                          <TableRow>
                            <TableCell sx={{ fontWeight: 600 }}>{item.service.name_vi}</TableCell>
                            <TableCell sx={{ fontWeight: 800, color: 'primary.dark' }}>{doneResult.value}</TableCell>
                            <TableCell>{doneResult.unit || '—'}</TableCell>
                            <TableCell>{doneResult.reference_range || '—'}</TableCell>
                            <TableCell>
                              <Chip
                                size="small"
                                label={doneResult.flag || 'NORMAL'}
                                color={
                                  doneResult.flag === 'HIGH' || doneResult.flag === 'CRITICAL'
                                    ? 'error'
                                    : doneResult.flag === 'LOW'
                                      ? 'warning'
                                      : 'success'
                                }
                                sx={{ fontWeight: 700 }}
                              />
                            </TableCell>
                          </TableRow>
                        </TableBody>
                      </Table>
                    </TableContainer>
                  )}
                </Stack>
              </CardContent>
            </Card>
          )
        })}
      </Stack>
    </Stack>
  )
}

/* =========================================================================
   BILLING & CASHIER WORKSPACE
   ========================================================================= */
export function BillingPage() {
  const cache = useQueryClient()
  const [payment, setPayment] = useState<Record<string, { method: string; reference: string; note: string }>>({})

  const query = useQuery({
    queryKey: ['billing'],
    queryFn: () => api<Invoice[]>('/billing/queue'),
    refetchInterval: 5000,
  })

  const action = useMutation({
    mutationFn: ({ path, body }: { path: string; body?: object }) =>
      api(path, { method: 'POST', body: body ? JSON.stringify(body) : undefined }),
    onSuccess: () => void cache.invalidateQueries({ queryKey: ['billing'] }),
  })

  const paymentFor = (id: string) => payment[id] || { method: 'CASH', reference: '', note: '' }

  return (
    <Stack spacing={3}>
      <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
        <Box
          sx={{
            width: 44,
            height: 44,
            borderRadius: 3,
            bgcolor: 'rgba(36, 120, 207, 0.1)',
            color: 'primary.main',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
          }}
        >
          <IconReceipt sx={{ fontSize: 24 }} />
        </Box>
        <Box>
          <Typography variant="h4" component="h1" sx={{ fontWeight: 800, color: 'primary.dark' }}>
            Thanh toán viện phí & Quyết toán
          </Typography>
          <Typography variant="body2" color="text.secondary">
            Xác nhận thanh toán hóa đơn khám bệnh, xét nghiệm và dịch vụ y tế.
          </Typography>
        </Box>
      </Box>

      <ErrorLine error={action.error} />
      <QueryState
        pending={query.isPending}
        error={query.error instanceof Error ? query.error : null}
        retry={() => query.refetch()}
      />

      <Stack spacing={2.5}>
        {!query.isPending && !query.isError && query.data?.length === 0 && (
          <Alert severity="info" sx={{ borderRadius: 2 }}>
            Hiện tại không có hóa đơn nào đang chờ thanh toán.
          </Alert>
        )}

        {query.data?.map((invoice) => {
          const location = invoice.location
          const form = paymentFor(invoice.id)
          return (
            <Card key={invoice.id} sx={{ borderRadius: 3, border: '1px solid', borderColor: 'divider' }}>
              <CardContent sx={{ p: 3 }}>
                <Stack spacing={2.5}>
                  <Stack
                    direction={{ xs: 'column', md: 'row' }}
                    spacing={2}
                    sx={{ alignItems: { md: 'center' }, justifyContent: 'space-between' }}
                  >
                    <Box>
                      <Typography variant="h5" sx={{ fontWeight: 800, color: 'primary.dark' }}>
                        {invoice.patient_name}
                      </Typography>
                      <Typography variant="body2" color="text.secondary">
                        Mã lượt khám: <b>{invoice.encounter_code}</b>
                        {location && (
                          <span>
                            {' '}
                            · {location.room} (Số phiếu: <b>{location.ticket_number}</b>)
                          </span>
                        )}
                      </Typography>
                    </Box>

                    <Box sx={{ textAlign: { xs: 'left', md: 'right' } }}>
                      <Typography variant="caption" color="text.secondary" sx={{ display: 'block' }}>
                        Tổng hóa đơn: {Number(invoice.total).toLocaleString('vi-VN')} ₫ · Đã thu:{' '}
                        {Number(invoice.paid_amount || 0).toLocaleString('vi-VN')} ₫
                      </Typography>
                      <Typography variant="h4" sx={{ fontWeight: 900, color: 'primary.main' }}>
                        {Number(invoice.outstanding_amount ?? Math.max(0, Number(invoice.total) - Number(invoice.paid_amount || 0))).toLocaleString('vi-VN')} ₫
                      </Typography>
                      <Typography variant="caption" color="text.secondary">
                        Số tiền còn phải thu
                      </Typography>
                    </Box>
                  </Stack>

                  {/* Itemized table preview */}
                  <Paper elevation={0} sx={{ p: 2, bgcolor: 'background.default', borderRadius: 2 }}>
                    <Typography variant="caption" sx={{ fontWeight: 800, color: 'text.secondary', textTransform: 'uppercase' }}>
                      Chi tiết dịch vụ trong hóa đơn
                    </Typography>
                    <Stack spacing={1} sx={{ mt: 1 }}>
                      {invoice.items?.map((item) => (
                        <Box key={item.id} sx={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.9rem' }}>
                          <Typography variant="body2">
                            {item.description} <span style={{ opacity: 0.6 }}>× {item.quantity} ({Number(item.unit_price).toLocaleString('vi-VN')} ₫)</span>
                          </Typography>
                          <Typography variant="body2" sx={{ fontWeight: 700 }}>
                            {Number(item.amount ?? Number(item.unit_price) * item.quantity).toLocaleString('vi-VN')} ₫
                          </Typography>
                        </Box>
                      ))}
                    </Stack>
                  </Paper>

                  {location?.ticket_status === 'WAITING' && (
                    <Button
                      variant="contained"
                      disabled={action.isPending}
                      onClick={() => action.mutate({ path: '/queue/rooms/' + location.room_id + '/call-next' })}
                      sx={{ alignSelf: 'flex-start', fontWeight: 700 }}
                    >
                      Gọi bệnh nhân tiếp theo
                    </Button>
                  )}

                  {location?.ticket_status === 'CALLED' && (
                    <Button
                      variant="contained"
                      disabled={action.isPending}
                      onClick={() => action.mutate({ path: '/queue/tickets/' + location.ticket_id + '/start' })}
                      sx={{ alignSelf: 'flex-start', fontWeight: 700 }}
                    >
                      Bắt đầu tiếp nhận thanh toán
                    </Button>
                  )}

                  {(!location || location.ticket_status === 'IN_SERVICE') && (
                    <Box sx={{ pt: 1, borderTop: '1px dashed', borderColor: 'divider' }}>
                      <Stack direction={{ xs: 'column', md: 'row' }} spacing={2} sx={{ alignItems: 'flex-start' }}>
                        <TextField
                          select
                          label="Phương thức"
                          value={form.method}
                          onChange={(e) =>
                            setPayment({ ...payment, [invoice.id]: { ...form, method: e.target.value } })
                          }
                          sx={{ minWidth: 160 }}
                          size="small"
                        >
                          <MenuItem value="CASH">Tiền mặt</MenuItem>
                          <MenuItem value="CARD">Thẻ ngân hàng</MenuItem>
                          <MenuItem value="TRANSFER">Chuyển khoản</MenuItem>
                        </TextField>

                        <TextField
                          label="Mã giao dịch / Tham chiếu"
                          value={form.reference}
                          onChange={(e) =>
                            setPayment({ ...payment, [invoice.id]: { ...form, reference: e.target.value } })
                          }
                          fullWidth
                          size="small"
                          placeholder="Mã POS / Ref..."
                        />

                        <TextField
                          label="Ghi chú hóa đơn"
                          value={form.note}
                          onChange={(e) =>
                            setPayment({ ...payment, [invoice.id]: { ...form, note: e.target.value } })
                          }
                          fullWidth
                          size="small"
                        />

                        <Button
                          variant="contained"
                          disabled={action.isPending}
                          onClick={() =>
                            action.mutate({
                              path: '/invoices/' + invoice.id + '/pay',
                              body: {
                                amount: invoice.total,
                                payment_method: form.method,
                                reference: form.reference,
                                note: form.note,
                              },
                            })
                          }
                          sx={{ minWidth: 180, fontWeight: 700 }}
                        >
                          Xác nhận thanh toán
                        </Button>
                      </Stack>
                    </Box>
                  )}
                </Stack>
              </CardContent>
            </Card>
          )
        })}
      </Stack>
    </Stack>
  )
}

/* =========================================================================
   PHARMACY WORKSPACE
   ========================================================================= */
export function PharmacyPage() {
  const cache = useQueryClient()
  const query = useQuery({
    queryKey: ['pharmacy'],
    queryFn: () => api<Dispense[]>('/pharmacy/queue'),
    refetchInterval: 7000,
  })

  const action = useMutation({
    mutationFn: ({ path }: { path: string }) => api(path, { method: 'POST' }),
    onSuccess: () => void cache.invalidateQueries({ queryKey: ['pharmacy'] }),
  })

  const next: Record<string, [string, string]> = {
    WAITING: ['PREPARING', 'Bắt đầu soạn thuốc'],
    PREPARING: ['READY', 'Đánh dấu sẵn sàng'],
    READY: ['DISPENSED', 'Xác nhận đã cấp thuốc'],
  }

  return (
    <Stack spacing={3}>
      <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
        <Box
          sx={{
            width: 44,
            height: 44,
            borderRadius: 3,
            bgcolor: 'rgba(4, 120, 87, 0.10)',
            color: '#047857',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
          }}
        >
          <IconPill sx={{ fontSize: 24 }} />
        </Box>
        <Box>
          <Typography variant="h4" component="h1" sx={{ fontWeight: 800, color: 'primary.dark' }}>
            Quầy Dược & Cấp phát thuốc
          </Typography>
          <Typography variant="body2" color="text.secondary">
            Soạn thuốc theo đơn bác sĩ, kiểm tra đối chiếu từng hạng mục và cấp phát cho bệnh nhân.
          </Typography>
        </Box>
      </Box>

      <ErrorLine error={action.error} />
      <QueryState
        pending={query.isPending}
        error={query.error instanceof Error ? query.error : null}
        retry={() => query.refetch()}
      />

      <Stack spacing={2.5}>
        {!query.isPending && !query.isError && query.data?.length === 0 && (
          <Alert severity="info" sx={{ borderRadius: 2 }}>
            Hiện tại không có đơn thuốc nào đang chờ cấp phát.
          </Alert>
        )}

        {query.data?.map((d) => (
          <Card key={d.id} sx={{ borderRadius: 3, border: '1px solid', borderColor: 'divider' }}>
            <CardContent sx={{ p: 3 }}>
              <Stack spacing={2.5}>
                <Stack direction="row" spacing={2} sx={{ alignItems: 'center', justifyContent: 'space-between' }}>
                  <Box>
                    <Typography variant="h6" sx={{ fontWeight: 800, color: 'primary.dark' }}>
                      {d.patient_name}
                    </Typography>
                    <Typography variant="body2" color="text.secondary">
                      Mã ca khám: <b>{d.encounter_code}</b>
                    </Typography>
                  </Box>

                  <Stack direction="row" spacing={1.5} sx={{ alignItems: 'center' }}>
                    <StateBadge value={d.status} />
                    {next[d.status] && (
                      <Button
                        variant="contained"
                        disabled={action.isPending || (d.status === 'PREPARING' && d.items.some((item) => !item.dispensed))}
                        onClick={() => action.mutate({ path: '/pharmacy/' + d.id + '/' + next[d.status][0] })}
                        sx={{ fontWeight: 700 }}
                      >
                        {next[d.status][1]}
                      </Button>
                    )}
                  </Stack>
                </Stack>

                <Stack spacing={1.2}>
                  {d.items.map((item) => (
                    <Box
                      key={item.id}
                      sx={{
                        display: 'flex',
                        flexDirection: { xs: 'column', md: 'row' },
                        alignItems: { md: 'center' },
                        justifyContent: 'space-between',
                        p: 1.8,
                        bgcolor: 'background.default',
                        borderRadius: 2.5,
                        gap: 1.5,
                      }}
                    >
                      <Box>
                        <Typography sx={{ fontWeight: 700, color: 'text.primary' }}>
                          {item.medication} {item.strength}
                        </Typography>
                        <Typography variant="body2" color="text.secondary">
                          Liều: {item.dose} · Tần suất: {item.frequency} · Thời gian: {item.duration} · <b>Số lượng: {item.quantity}</b>
                        </Typography>
                      </Box>

                      {item.dispensed ? (
                        <Chip
                          icon={<IconCheck sx={{ fontSize: 16 }} />}
                          color="success"
                          label="Đã kiểm tra"
                          size="small"
                          sx={{ fontWeight: 700 }}
                        />
                      ) : (
                        <Button
                          size="small"
                          variant="outlined"
                          disabled={action.isPending || !['PREPARING', 'READY'].includes(d.status)}
                          onClick={() => action.mutate({ path: '/pharmacy/' + d.id + '/items/' + item.id + '/dispense' })}
                          sx={{ fontWeight: 600 }}
                        >
                          Xác nhận thuốc
                        </Button>
                      )}
                    </Box>
                  ))}
                </Stack>
              </Stack>
            </CardContent>
          </Card>
        ))}
      </Stack>
    </Stack>
  )
}

/* =========================================================================
   INPATIENT ADMISSION & BED MANAGEMENT
   ========================================================================= */
export function AdmissionPage() {
  type AdmissionRow = {
    id: string
    bed_id: string | null
    patient_name: string
    encounter_code: string
    department_name: string
    reason: string
    status: string
    requested_by_name?: string
    admitted_by_name?: string
    admitted_at?: string | null
    guardian_name?: string
    guardian_phone?: string
    care_level?: string
    expected_days?: number | null
    admission_notes?: string
    available_beds: Array<{ id: string; code: string; room_name: string }>
  }

  const me = useOutletContext<CurrentUser>()
  const cache = useQueryClient()
  const [drafts, setDrafts] = useState<
    Record<string, { guardian_name: string; guardian_phone: string; care_level: string; expected_days: string; admission_notes: string; signer_name: string }>
  >({})
  const query = useQuery({
    queryKey: ['admissions'],
    queryFn: () => api<AdmissionRow[]>('/admissions/queue'),
    refetchInterval: 7000,
  })

  const action = useMutation({
    mutationFn: ({ path, body }: { path: string; body?: object }) =>
      api(path, { method: 'POST', body: body ? JSON.stringify(body) : undefined }),
    onSuccess: () => void cache.invalidateQueries({ queryKey: ['admissions'] }),
  })

  return (
    <Stack spacing={3}>
      <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
        <Box
          sx={{
            width: 44,
            height: 44,
            borderRadius: 3,
            bgcolor: 'rgba(36, 120, 207, 0.1)',
            color: 'primary.main',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
          }}
        >
          <IconBed sx={{ fontSize: 24 }} />
        </Box>
        <Box>
          <Typography variant="h4" component="h1" sx={{ fontWeight: 800, color: 'primary.dark' }}>
            Tiếp nhận nội trú & Điều phối giường bệnh
          </Typography>
          <Typography variant="body2" color="text.secondary">
            Sắp xếp phòng/giường trống, cập nhật thông tin lưu trú người bệnh, ký xác nhận tiếp nhận và quản lý xuất viện.
          </Typography>
        </Box>
      </Box>

      <ErrorLine error={action.error} />
      <QueryState
        pending={query.isPending}
        error={query.error instanceof Error ? query.error : null}
        retry={() => query.refetch()}
      />

      <Stack spacing={2.5}>
        {!query.isPending && !query.isError && query.data?.length === 0 && (
          <Alert severity="info" sx={{ borderRadius: 2 }}>
            Hiện tại không có yêu cầu nhập viện nào đang chờ xử lý.
          </Alert>
        )}

        {query.data?.map((row) => {
          const draft = drafts[row.id] ?? {
            guardian_name: row.guardian_name || '',
            guardian_phone: row.guardian_phone || '',
            care_level: row.care_level || 'STANDARD',
            expected_days: row.expected_days ? String(row.expected_days) : '',
            admission_notes: row.admission_notes || '',
            signer_name: me.display_name,
          }
          const setField = (key: keyof typeof draft, val: string) =>
            setDrafts((prev) => ({ ...prev, [row.id]: { ...draft, [key]: val } }))

          return (
            <Card key={row.id} sx={{ borderRadius: 3, border: '1px solid', borderColor: 'divider' }}>
              <CardContent sx={{ p: 3 }}>
                <Stack spacing={2.5}>
                  <Stack direction="row" spacing={2} sx={{ alignItems: 'center', justifyContent: 'space-between' }}>
                    <Box>
                      <Typography variant="h6" sx={{ fontWeight: 800, color: 'primary.dark' }}>
                        {row.patient_name}
                      </Typography>
                      <Typography variant="body2" color="text.secondary">
                        Mã ca: <b>{row.encounter_code}</b> · Khoa tiếp nhận: <b>{row.department_name}</b>
                        {row.requested_by_name ? ` · BS chỉ định: ${row.requested_by_name}` : ''}
                      </Typography>
                      <Typography variant="caption" sx={{ color: 'text.secondary', display: 'block', mt: 0.5 }}>
                        Lý do nhập viện: {row.reason}
                      </Typography>
                      {row.admitted_by_name && (
                        <Typography variant="caption" color="success.dark" sx={{ display: 'block', mt: 0.5, fontWeight: 700 }}>
                          Người ký tiếp nhận nội trú: {row.admitted_by_name}
                          {row.admitted_at ? ` (${new Date(row.admitted_at).toLocaleString('vi-VN')})` : ''}
                          {row.guardian_name ? ` · Người nhà: ${row.guardian_name} (${row.guardian_phone || '—'})` : ''}
                        </Typography>
                      )}
                    </Box>
                    <StateBadge value={row.status} />
                  </Stack>

                  {row.status !== 'ADMITTED' && (
                    <Box sx={{ display: 'grid', gridTemplateColumns: { xs: '1fr', sm: '1fr 1fr', md: 'repeat(3, 1fr)' }, gap: 1.5 }}>
                      <TextField size="small" label="Họ tên người nhà liên hệ" value={draft.guardian_name} onChange={(e) => setField('guardian_name', e.target.value)} />
                      <TextField size="small" label="SĐT người nhà" value={draft.guardian_phone} onChange={(e) => setField('guardian_phone', e.target.value)} />
                      <TextField select size="small" label="Mức độ chăm sóc" value={draft.care_level} onChange={(e) => setField('care_level', e.target.value)}>
                        <MenuItem value="STANDARD">Chăm sóc thường quy</MenuItem>
                        <MenuItem value="CLOSE_MONITORING">Theo dõi sát (Cấp II)</MenuItem>
                        <MenuItem value="INTENSIVE">Hồi sức tích cực (Cấp I)</MenuItem>
                      </TextField>
                      <TextField size="small" type="number" label="Dự kiến số ngày nằm viện" value={draft.expected_days} onChange={(e) => setField('expected_days', e.target.value)} />
                      <TextField size="small" label="Ghi chú tiếp nhận nội trú" value={draft.admission_notes} onChange={(e) => setField('admission_notes', e.target.value)} />
                      <TextField size="small" label="Họ tên người ký tiếp nhận *" value={draft.signer_name} onChange={(e) => setField('signer_name', e.target.value)} />
                    </Box>
                  )}

                  <Typography variant="subtitle2" sx={{ fontWeight: 700 }}>
                    {row.status === 'ADMITTED'
                      ? 'Chọn giường trống để chuyển giường:'
                      : 'Chọn phòng & giường trống để khóa giường và xác nhận nhập viện:'}
                  </Typography>

                  <Stack direction="row" spacing={1} sx={{ flexWrap: 'wrap', gap: 1 }}>
                    {row.available_beds.map((bed, index) => (
                      <Button
                        key={bed.id}
                        variant={index === 0 ? 'contained' : 'outlined'}
                        size="small"
                        disabled={action.isPending}
                        onClick={() =>
                          action.mutate({
                            path: '/admissions/' + row.id + (row.status === 'ADMITTED' ? '/transfer-bed' : '/assign-bed'),
                            body: row.status === 'ADMITTED'
                              ? { bed_id: bed.id }
                              : {
                                  bed_id: bed.id,
                                  guardian_name: draft.guardian_name,
                                  guardian_phone: draft.guardian_phone,
                                  care_level: draft.care_level,
                                  expected_days: draft.expected_days ? Number(draft.expected_days) : null,
                                  admission_notes: draft.admission_notes,
                                  signer_name: draft.signer_name.trim() || me.display_name,
                                },
                          })
                        }
                        sx={{ fontWeight: 700, borderRadius: 2 }}
                      >
                        {bed.room_name} · Giường {bed.code}
                      </Button>
                    ))}
                  </Stack>

                  {!row.available_beds.length && (
                    <Alert severity="warning" sx={{ borderRadius: 2 }}>
                      Chưa có giường trống nào trong khoa này.
                    </Alert>
                  )}

                  {row.status === 'ADMITTED' && (
                    <Box sx={{ pt: 1, borderTop: '1px dashed', borderColor: 'divider' }}>
                      <Button
                        color="error"
                        variant="outlined"
                        size="small"
                        disabled={action.isPending}
                        onClick={() =>
                          window.confirm('Xác nhận hoàn tất xuất viện cho bệnh nhân này?') &&
                          action.mutate({ path: '/admissions/' + row.id + '/discharge' })
                        }
                        sx={{ fontWeight: 700 }}
                      >
                        Xác nhận xuất viện
                      </Button>
                    </Box>
                  )}
                </Stack>
              </CardContent>
            </Card>
          )
        })}
      </Stack>
    </Stack>
  )
}

/* =========================================================================
   PATIENT PORTAL: TODAY & VISITS
   ========================================================================= */
export function PatientVisitsPage() {
  const [selectedId, setSelectedId] = useState<string>('')
  const query = useQuery({
    queryKey: ['patient-visits'],
    queryFn: () => api<Encounter[]>('/patient/visits'),
  })
  const detail = useQuery({
    queryKey: ['patient-visit-detail', selectedId],
    queryFn: () => api<Encounter>('/encounters/' + selectedId),
    enabled: !!selectedId,
  })
  const downloadLabFile = useMutation({
    mutationFn: async (att: { id: string; title: string; mime_type: string }) => {
      const content = await api<ArrayBuffer>('/diagnostic-attachments/' + att.id + '/file', {}, true, 'binary')
      const url = URL.createObjectURL(new Blob([content], { type: att.mime_type }))
      const anchor = document.createElement('a')
      anchor.href = url
      anchor.download = att.title
      anchor.click()
      URL.revokeObjectURL(url)
    },
  })

  return (
    <Stack spacing={3}>
      <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
        <Box
          sx={{
            width: 44,
            height: 44,
            borderRadius: 3,
            bgcolor: 'rgba(36, 120, 207, 0.1)',
            color: 'primary.main',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
          }}
        >
          <IconUser sx={{ fontSize: 24 }} />
        </Box>
        <Box>
          <Typography variant="h4" component="h1" sx={{ fontWeight: 800, color: 'primary.dark' }}>
            Lịch sử các lần khám của tôi
          </Typography>
          <Typography variant="body2" color="text.secondary">
            Danh sách tất cả các đợt khám bệnh, kết quả xét nghiệm, đơn thuốc và chi phí tại bệnh viện MedVision.
          </Typography>
        </Box>
      </Box>

      <ErrorLine error={downloadLabFile.error} />
      <QueryState
        pending={query.isPending}
        error={query.error instanceof Error ? query.error : null}
        retry={() => query.refetch()}
      />

      <Stack spacing={2}>
        {!query.isPending && !query.isError && query.data?.length === 0 && (
          <Alert severity="info" sx={{ borderRadius: 2 }}>
            Bạn chưa có lần khám nào được ghi nhận trên hệ thống.
          </Alert>
        )}

        {query.data?.map((visit) => {
          const isOpen = selectedId === visit.id
          return (
            <Card key={visit.id} sx={{ borderRadius: 3, border: '1px solid', borderColor: isOpen ? 'primary.main' : 'divider' }}>
              <CardContent sx={{ p: 2.5 }}>
                <Stack spacing={2}>
                  <Stack
                    direction={{ xs: 'column', sm: 'row' }}
                    spacing={2}
                    sx={{ alignItems: { sm: 'center' }, justifyContent: 'space-between' }}
                  >
                    <Box>
                      <Typography variant="h6" sx={{ fontWeight: 800, color: 'primary.dark' }}>
                        {visit.code}
                      </Typography>
                      <Typography variant="body2" color="text.secondary">
                        Lý do khám: <b>{visit.reason_for_visit}</b>
                      </Typography>
                    </Box>
                    <Stack direction="row" spacing={1.5} sx={{ alignItems: 'center' }}>
                      <StateBadge value={visit.status} />
                      <Button
                        size="small"
                        variant={isOpen ? 'contained' : 'outlined'}
                        onClick={() => setSelectedId(isOpen ? '' : visit.id)}
                        sx={{ fontWeight: 700 }}
                      >
                        {isOpen ? 'Thu gọn' : 'Xem chi tiết & Đơn thuốc'}
                      </Button>
                    </Stack>
                  </Stack>

                  {isOpen && (
                    <QueryState
                      pending={detail.isPending}
                      error={detail.error instanceof Error ? detail.error : null}
                      retry={() => detail.refetch()}
                    />
                  )}

                  {isOpen && detail.data && (
                    <Box sx={{ pt: 2, borderTop: '1px dashed', borderColor: 'divider' }}>
                      <Stack spacing={2}>
                        {/* Diagnoses */}
                        <Box>
                          <Typography variant="subtitle2" sx={{ fontWeight: 800, color: 'primary.dark', mb: 0.5 }}>
                            Chẩn đoán của bác sĩ
                          </Typography>
                          {detail.data.diagnoses?.length ? (
                            detail.data.diagnoses.map((d) => (
                              <Typography key={d.id} variant="body2">
                                • {d.code ? `[${d.code}] ` : ''}
                                <b>{d.name}</b>
                                {d.notes ? ` — ${d.notes}` : ''}
                              </Typography>
                            ))
                          ) : (
                            <Typography variant="body2" color="text.secondary">
                              Chưa có chẩn đoán xác định.
                            </Typography>
                          )}
                        </Box>

                        {/* Diagnostic Results */}
                        <Box>
                          <Typography variant="subtitle2" sx={{ fontWeight: 800, color: 'primary.dark', mb: 0.5 }}>
                            Kết quả xét nghiệm & Cận lâm sàng
                          </Typography>
                          {detail.data.diagnostic_items?.length ? (
                            <Stack spacing={1}>
                              {detail.data.diagnostic_items.map((di) => (
                                <Paper key={di.id} elevation={0} sx={{ p: 1.5, bgcolor: 'background.default', borderRadius: 2 }}>
                                  <Stack direction={{ xs: 'column', sm: 'row' }} sx={{ justifyContent: 'space-between', gap: 1 }}>
                                    <Typography variant="body2" sx={{ fontWeight: 700 }}>
                                      {di.service.name_vi}
                                    </Typography>
                                    {di.result ? (
                                      <Typography variant="body2" color="success.main" sx={{ fontWeight: 700 }}>
                                        Kết quả: {di.result.value} {di.result.unit}
                                        {di.result.reference_range ? ` (Tham chiếu: ${di.result.reference_range})` : ''}
                                      </Typography>
                                    ) : (
                                      <StateBadge value={di.status} />
                                    )}
                                  </Stack>
                                  {di.attachments && di.attachments.length > 0 && (
                                    <Stack direction="row" spacing={1} useFlexGap sx={{ mt: 1, flexWrap: 'wrap' }}>
                                      {di.attachments.map((att) => (
                                        <Button
                                          key={att.id}
                                          size="small"
                                          variant="outlined"
                                          disabled={downloadLabFile.isPending}
                                          onClick={() => downloadLabFile.mutate(att)}
                                        >
                                          Tải tệp XN: {att.title}
                                        </Button>
                                      ))}
                                    </Stack>
                                  )}
                                </Paper>
                              ))}
                            </Stack>
                          ) : (
                            <Typography variant="body2" color="text.secondary">
                              Không có chỉ định cận lâm sàng trong lượt khám này.
                            </Typography>
                          )}
                        </Box>

                        {/* Released Radiology Reports */}
                        {detail.data.studies && detail.data.studies.some((st) => st.report_version?.released_at) && (
                          <Box>
                            <Typography variant="subtitle2" sx={{ fontWeight: 800, color: 'primary.dark', mb: 0.5 }}>
                              Báo cáo Chẩn đoán hình ảnh đã phát hành
                            </Typography>
                            <Stack spacing={1}>
                              {detail.data.studies
                                .filter((st) => st.report_version?.released_at)
                                .map((st) => (
                                  <Paper key={st.id} elevation={0} sx={{ p: 1.5, bgcolor: 'background.default', borderRadius: 2 }}>
                                    <Stack direction={{ xs: 'column', sm: 'row' }} sx={{ justifyContent: 'space-between', alignItems: { sm: 'center' }, gap: 1 }}>
                                      <Typography variant="body2" sx={{ fontWeight: 700 }}>
                                        {st.code} · {st.description}
                                      </Typography>
                                      {st.report_version && (
                                        <Button
                                          component={Link}
                                          to={'/patient/reports/' + st.report_version.id}
                                          size="small"
                                          variant="outlined"
                                        >
                                          Mở chi tiết báo cáo
                                        </Button>
                                      )}
                                    </Stack>
                                    {st.report_version?.content && (
                                      <Typography variant="body2" sx={{ mt: 1, whiteSpace: 'pre-wrap' }}>
                                        {st.report_version.content}
                                      </Typography>
                                    )}
                                  </Paper>
                                ))}
                            </Stack>
                          </Box>
                        )}

                        {/* Prescriptions & Care Instructions */}
                        <Box>
                          <Typography variant="subtitle2" sx={{ fontWeight: 800, color: 'primary.dark', mb: 0.5 }}>
                            Đơn thuốc & Hướng dẫn điều trị
                          </Typography>
                          {detail.data.prescription_items?.length ? (
                            <Stack spacing={1}>
                              {detail.data.prescription_items.map((med) => (
                                <Paper key={med.id} elevation={0} sx={{ p: 1.5, bgcolor: 'background.default', borderRadius: 2 }}>
                                  <Typography variant="body2" sx={{ fontWeight: 700 }}>
                                    {med.medication} {med.strength} — Số lượng: {med.quantity} {med.form || ''}
                                  </Typography>
                                  <Typography variant="caption" color="text.secondary">
                                    Liều dùng: {med.dose} · {med.frequency} · {med.duration}
                                    {med.instructions ? ` · Hướng dẫn: ${med.instructions}` : ''}
                                  </Typography>
                                </Paper>
                              ))}
                            </Stack>
                          ) : (
                            <Typography variant="body2" color="text.secondary">
                              Không có đơn thuốc.
                            </Typography>
                          )}
                          {detail.data.care_instruction && (
                            <Alert severity="info" sx={{ mt: 1, borderRadius: 2 }}>
                              {detail.data.care_instruction.activity_advice && (
                                <div><b>Chế độ sinh hoạt:</b> {detail.data.care_instruction.activity_advice}</div>
                              )}
                              {detail.data.care_instruction.diet_advice && (
                                <div><b>Dinh dưỡng:</b> {detail.data.care_instruction.diet_advice}</div>
                              )}
                              {detail.data.care_instruction.follow_up && (
                                <div><b>Hẹn tái khám:</b> {detail.data.care_instruction.follow_up}</div>
                              )}
                              {detail.data.care_instruction.warning_signs && (
                                <div><b>Dấu hiệu cần tái khám ngay:</b> {detail.data.care_instruction.warning_signs}</div>
                              )}
                            </Alert>
                          )}
                        </Box>

                        {/* Invoice Summary */}
                        {detail.data.invoice && (
                          <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', pt: 1 }}>
                            <Typography variant="body2" color="text.secondary">
                              Chi phí khám & CLS: <b>{Number(detail.data.invoice.total).toLocaleString('vi-VN')} ₫</b>
                            </Typography>
                            <StateBadge value={detail.data.invoice.status} />
                          </Box>
                        )}
                      </Stack>
                    </Box>
                  )}
                </Stack>
              </CardContent>
            </Card>
          )
        })}
      </Stack>
    </Stack>
  )
}

export function PatientTodayPage() {
  const query = useQuery({
    queryKey: ['patient-today'],
    queryFn: () =>
      api<{
        encounter: Encounter | null
        next_step: {
          department: string
          floor: string
          room: string
          queue_number: string
          currently_serving: string | null
          people_ahead: number | null
          status: string
          is_your_turn: boolean
        } | null
        diagnostic_progress: { id: string; name: string; status: string }[]
        notifications: {
          id: string
          title: string
          message: string
          is_read: boolean
          type?: string
          created_at?: string
        }[]
        inpatient: {
          status: string
          department: string
          floor?: string | null
          room?: string | null
          bed?: string | null
          discharged_at?: string | null
        } | null
      }>('/patient/today'),
    refetchInterval: 5000,
  })

  const step = query.data?.next_step
  const markRead = useMutation({
    mutationFn: (id: string) => api('/notifications/' + id + '/read', { method: 'POST' }),
    onSuccess: () => void query.refetch(),
  })

  const [soundEnabled, setSoundEnabled] = useState(() => localStorage.getItem('medvision-queue-sound') === 'on')

  useEffect(() => {
    if (!soundEnabled || !step?.is_your_turn || !query.data?.encounter) return
    const key = 'medvision-called-' + query.data.encounter.id
    if (sessionStorage.getItem(key)) return
    sessionStorage.setItem(key, 'played')
    const context = new AudioContext()
    const oscillator = context.createOscillator()
    const gain = context.createGain()
    oscillator.connect(gain)
    gain.connect(context.destination)
    oscillator.frequency.value = 660
    gain.gain.value = 0.08
    oscillator.start()
    oscillator.stop(context.currentTime + 0.35)
    oscillator.addEventListener('ended', () => context.close())
  }, [query.data?.encounter, soundEnabled, step?.is_your_turn])

  return (
    <Stack spacing={3}>
      <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: 2 }}>
        <Box>
          <Typography variant="h4" component="h1" sx={{ fontWeight: 800, color: 'primary.dark' }}>
            Hôm nay tôi cần làm gì?
          </Typography>
          <Typography variant="body2" color="text.secondary">
            Chỉ dẫn từng bước quy trình khám, vị trí phòng khám và gọi số thời gian thực.
          </Typography>
        </Box>

        <Button
          variant={soundEnabled ? 'contained' : 'outlined'}
          color={soundEnabled ? 'primary' : 'inherit'}
          size="small"
          aria-pressed={soundEnabled}
          startIcon={soundEnabled ? <IconBell sx={{ fontSize: 18 }} /> : <IconBellOff sx={{ fontSize: 18 }} />}
          onClick={() => {
            const enabled = !soundEnabled
            setSoundEnabled(enabled)
            localStorage.setItem('medvision-queue-sound', enabled ? 'on' : 'off')
          }}
          sx={{ fontWeight: 700, borderRadius: 2.5 }}
        >
          {soundEnabled ? 'Đã bật âm báo' : 'Bật âm báo số'}
        </Button>
      </Box>

      <ErrorLine error={markRead.error} />
      <QueryState
        pending={query.isPending}
        error={query.error instanceof Error ? query.error : null}
        retry={() => query.refetch()}
      />

      {!query.isPending && !query.isError && !query.data?.encounter && (
        <Alert severity="info" sx={{ borderRadius: 2.5 }}>
          Bạn hiện không có lượt khám nào đang diễn ra hôm nay. Khi đăng ký tại quầy tiếp nhận, quy trình khám sẽ tự động xuất hiện tại đây.
        </Alert>
      )}

      {/* Next Step Hero Destination Card */}
      {step && (
        <Card
          sx={{
            borderRadius: 4,
            border: step.is_your_turn ? '2px solid' : '1px solid',
            borderColor: step.is_your_turn ? 'success.main' : 'divider',
            background: step.is_your_turn
              ? 'linear-gradient(135deg, rgba(5, 150, 105, 0.08) 0%, rgba(255, 255, 255, 0.98) 100%)'
              : 'linear-gradient(135deg, rgba(230, 241, 250, 0.6) 0%, rgba(255, 255, 255, 0.98) 100%)',
            boxShadow: step.is_your_turn
              ? '0 14px 36px -8px rgba(5, 150, 105, 0.22)'
              : '0 6px 24px -4px rgba(15, 52, 84, 0.06)',
            position: 'relative',
            overflow: 'hidden',
          }}
        >
          <CardContent sx={{ p: { xs: 2.5, sm: 4 } }}>
            <Stack direction="row" spacing={1} sx={{ alignItems: 'center', mb: 1 }}>
              <PulseDot color={step.is_your_turn ? '#047857' : '#1B6EC2'} ping={step.is_your_turn} />
              <Chip
                size="small"
                color={step.is_your_turn ? 'success' : 'primary'}
                label="Điểm đến tiếp theo"
              />
            </Stack>

            <Typography variant="h3" component="h2" sx={{ fontWeight: 800, color: 'primary.dark', mb: 0.5 }}>
              {step.room}
            </Typography>
            <Typography variant="h6" component="p" color="text.secondary" sx={{ fontWeight: 600 }}>
              {step.department} · {step.floor}
            </Typography>

            <Divider sx={{ my: 2.5 }} />

            <Grid container spacing={2}>
              <Grid size={{ xs: 12, sm: 4 }}>
                <Paper elevation={0} sx={{ p: 2, borderRadius: 2.5, bgcolor: 'background.paper', border: '1px solid', borderColor: 'divider' }}>
                  <Typography variant="caption" color="text.secondary" sx={{ fontWeight: 700 }}>
                    SỐ CỦA BẠN
                  </Typography>
                  <Typography variant="h4" sx={{ fontWeight: 900, color: 'primary.main', mt: 0.5 }}>
                    {step.queue_number}
                  </Typography>
                </Paper>
              </Grid>

              <Grid size={{ xs: 12, sm: 4 }}>
                <Paper elevation={0} sx={{ p: 2, borderRadius: 2.5, bgcolor: 'background.paper', border: '1px solid', borderColor: 'divider' }}>
                  <Typography variant="caption" color="text.secondary" sx={{ fontWeight: 700 }}>
                    ĐANG PHỤC VỤ
                  </Typography>
                  <Typography variant="h4" sx={{ fontWeight: 900, color: 'text.primary', mt: 0.5 }}>
                    {step.currently_serving || 'Chưa gọi'}
                  </Typography>
                </Paper>
              </Grid>

              <Grid size={{ xs: 12, sm: 4 }}>
                <Paper elevation={0} sx={{ p: 2, borderRadius: 2.5, bgcolor: 'background.paper', border: '1px solid', borderColor: 'divider' }}>
                  <Typography variant="caption" color="text.secondary" sx={{ fontWeight: 700 }}>
                    LƯỢT PHÍA TRƯỚC
                  </Typography>
                  <Typography variant="h4" sx={{ fontWeight: 900, color: 'warning.main', mt: 0.5 }}>
                    {step.people_ahead ?? 0}
                  </Typography>
                </Paper>
              </Grid>
            </Grid>

            {step.is_your_turn && (
              <Alert severity="success" sx={{ mt: 3, borderRadius: 2, fontWeight: 700 }}>
                Đã đến lượt của bạn! Vui lòng vào phòng {step.room} để được phục vụ.
              </Alert>
            )}
          </CardContent>
        </Card>
      )}

      {/* Inpatient Information */}
      {query.data?.inpatient && (
        <Card sx={{ borderRadius: 3, border: '1px solid', borderColor: 'divider' }}>
          <CardContent sx={{ p: 3 }}>
            <Chip size="small" variant="outlined" label="Thông tin điều trị nội trú" sx={{ mb: 1 }} />
            <Typography variant="h5" component="h2" sx={{ fontWeight: 800, mt: 0.5 }}>
              {query.data.inpatient.status === 'REQUESTED'
                ? 'Đang chờ xếp giường nội trú'
                : query.data.inpatient.status === 'ADMITTED'
                  ? 'Đang điều trị nội trú'
                  : 'Đã hoàn tất xuất viện'}
            </Typography>
            <Typography variant="body1" sx={{ mt: 1 }}>
              Khoa: <b>{query.data.inpatient.department}</b>
            </Typography>
            {query.data.inpatient.room && (
              <Typography variant="h6" color="primary.main" sx={{ mt: 0.5, fontWeight: 700 }}>
                {query.data.inpatient.floor} · {query.data.inpatient.room} · Giường {query.data.inpatient.bed}
              </Typography>
            )}
            {query.data.inpatient.discharged_at && (
              <Alert severity="success" sx={{ mt: 2, borderRadius: 2 }}>
                Xuất viện lúc {new Date(query.data.inpatient.discharged_at).toLocaleString('vi-VN')}. Vui lòng làm theo hướng dẫn tái khám của bác sĩ.
              </Alert>
            )}
          </CardContent>
        </Card>
      )}

      {/* Diagnostic Progress */}
      {!!query.data?.diagnostic_progress?.length && (
        <Card sx={{ borderRadius: 3, border: '1px solid', borderColor: 'divider' }}>
          <CardContent sx={{ p: 3 }}>
            <Typography variant="h6" sx={{ fontWeight: 800, color: 'primary.dark', mb: 2 }}>
              Tiến độ chỉ định cận lâm sàng
            </Typography>
            <Stack spacing={1.5}>
              {query.data.diagnostic_progress.map((item) => (
                <Box
                  key={item.id}
                  sx={{
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'space-between',
                    p: 1.5,
                    bgcolor: 'background.default',
                    borderRadius: 2,
                  }}
                >
                  <Stack direction="row" spacing={1} sx={{ alignItems: 'center' }}>
                    {item.status === 'VERIFIED' ? (
                      <IconCheck sx={{ fontSize: 18, color: 'success.main' }} />
                    ) : (
                      <PulseDot color="#1B6EC2" size={8} />
                    )}
                    <Typography variant="body2" sx={{ fontWeight: 700, color: 'text.primary' }}>
                      {item.name}
                    </Typography>
                  </Stack>
                  <StateBadge value={item.status} />
                </Box>
              ))}
            </Stack>
          </CardContent>
        </Card>
      )}

      {/* Notifications */}
      <Box>
        <Typography variant="h6" sx={{ fontWeight: 800, color: 'primary.dark', mb: 1.5 }}>
          Thông báo từ bệnh viện
        </Typography>
        <Stack spacing={1.5}>
          {query.data?.notifications?.length === 0 && (
            <Typography variant="body2" color="text.secondary">
              Không có thông báo mới.
            </Typography>
          )}
          {query.data?.notifications.map((n) => (
            <Alert
              key={n.id}
              severity={n.is_read ? 'info' : 'success'}
              action={
                !n.is_read ? (
                  <Button size="small" disabled={markRead.isPending} onClick={() => markRead.mutate(n.id)}>
                    Đã đọc
                  </Button>
                ) : undefined
              }
              sx={{ borderRadius: 2 }}
            >
              <Stack>
                <b>{n.title}</b>
                <span>{n.message}</span>
                {n.created_at && <small>{new Date(n.created_at).toLocaleString('vi-VN')}</small>}
              </Stack>
            </Alert>
          ))}
        </Stack>
      </Box>
    </Stack>
  )
}
