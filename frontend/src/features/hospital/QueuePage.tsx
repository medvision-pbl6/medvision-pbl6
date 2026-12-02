import { useEffect, useMemo, useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import {
  Alert,
  Box,
  Button,
  Card,
  CardContent,
  Chip,
  MenuItem,
  Paper,
  Stack,
  TextField,
  Typography,
} from '@mui/material'
import { Link, useOutletContext } from 'react-router-dom'
import { api, type CurrentUser } from '../../services/api/client'
import { Department, QueueTicket } from './types'
import { workflowLabel } from './labels'
import { QueryState } from '../../components/common/QueryState'
import { ConfirmDialog } from '../../components/common/ConfirmDialog'
import { useToast } from '../../components/common/ToastProvider'
import { IconClock, IconHospital, IconStethoscope } from '../../components/common/MedicalIcons'
import { PulseDot } from '../../components/common/LivingMotion'
import { ErrorLine, StateBadge } from './hospitalShared'

export function QueuePage({ doctor = false }: { doctor?: boolean }) {
  const me = useOutletContext<CurrentUser>()
  const canWriteQueue = me.permissions.includes('queues.write')
  const cache = useQueryClient()
  const toast = useToast()
  const roomStorageKey = `medvision-last-room-${doctor ? 'doctor' : 'staff'}-${me.id}`
  const [roomId, setRoomId] = useState(() => {
    try {
      return localStorage.getItem(roomStorageKey) || ''
    } catch {
      return ''
    }
  })
  const [transferId, setTransferId] = useState('')
  const [destinationRoomId, setDestinationRoomId] = useState('')
  const [transferReason, setTransferReason] = useState('')
  const [skipTicket, setSkipTicket] = useState<QueueTicket | null>(null)

  const departments = useQuery({
    queryKey: ['hospital-departments'],
    queryFn: () => api<Department[]>('/hospital/departments'),
  })
  const rooms = useMemo(() => departments.data?.flatMap((d) => d.rooms) || [], [departments.data])

  // Auto-select remembered room or first consultation room when rooms load
  useEffect(() => {
    if (!rooms.length) return
    if (roomId && rooms.some((r) => r.id === roomId)) return
    const preferred = doctor ? rooms.find((r) => r.room_type === 'CONSULTATION') || rooms[0] : rooms[0]
    if (preferred) {
      setRoomId(preferred.id)
    }
  }, [rooms, roomId, doctor])

  useEffect(() => {
    if (!roomId) return
    try {
      localStorage.setItem(roomStorageKey, roomId)
    } catch {
      // ignore storage errors
    }
  }, [roomId, roomStorageKey])

  const queue = useQuery({
    queryKey: ['room-queue', roomId],
    queryFn: () => api<QueueTicket[]>('/queue/rooms/' + roomId),
    enabled: !!roomId,
    refetchInterval: 5000,
  })

  const action = useMutation({
    mutationFn: ({ path, body }: { path: string; body?: object }) =>
      api(path, { method: 'POST', body: body ? JSON.stringify(body) : undefined }),
    onSuccess: (_data, vars) => {
      setTransferId('')
      setDestinationRoomId('')
      setTransferReason('')
      setSkipTicket(null)
      void cache.invalidateQueries({ queryKey: ['room-queue', roomId] })
      if (vars.path.includes('/call-next')) toast.success('Đã gọi bệnh nhân tiếp theo.')
      else if (vars.path.includes('/start')) toast.success('Đã bắt đầu lượt khám.')
      else if (vars.path.includes('/complete')) toast.success('Đã hoàn thành lượt khám.')
      else if (vars.path.includes('/skip')) toast.info('Đã đưa bệnh nhân về cuối hàng đợi.')
      else if (vars.path.includes('/transfer')) toast.success('Đã chuyển phòng thành công.')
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
                          onClick={() => setSkipTicket(ticket)}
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
      <ConfirmDialog
        open={skipTicket !== null}
        title="Bỏ qua lượt gọi số?"
        confirmLabel="Xác nhận bỏ qua"
        confirmColor="warning"
        pending={action.isPending}
        error={action.error instanceof Error ? action.error : null}
        onClose={() => setSkipTicket(null)}
        onConfirm={() => skipTicket && action.mutate({ path: '/queue/tickets/' + skipTicket.id + '/skip' })}
      >
        <Typography>
          Đưa bệnh nhân <b>{skipTicket?.patient_name || skipTicket?.ticket_number}</b> (Số thứ tự{' '}
          <b>{skipTicket?.ticket_number}</b>) về cuối hàng đợi?
        </Typography>
      </ConfirmDialog>
    </Stack>
  )
}

