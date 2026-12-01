import { useMemo, useState } from 'react'
import { useQuery } from '@tanstack/react-query'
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
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TablePagination,
  TableRow,
  TextField,
  Typography,
} from '@mui/material'
import { useTranslation } from 'react-i18next'
import { api } from '../../services/api/client'
import type { Page } from '../../services/api/types'
import { QueryState } from '../../components/common/QueryState'
import { StatusChip } from '../../components/common/StatusChip'
import { vnTodayIso } from '../../utils/vnMedicalValidation'
import { workflowLabel } from './labels'
import type { Department, Encounter } from './types'

const ENCOUNTER_STATUSES = [
  'WAITING_CONSULTATION',
  'IN_CONSULTATION',
  'WAITING_DIAGNOSTICS',
  'WAITING_RECONSULTATION',
  'IN_RECONSULTATION',
  'DIAGNOSED',
  'TREATMENT_PLANNED',
  'ADMISSION_REQUESTED',
  'COMPLETED',
] as const

function shiftVnDateIso(baseIso: string, deltaDays: number): string {
  const [y, m, d] = baseIso.split('-').map(Number)
  const dt = new Date(Date.UTC(y, m - 1, d + deltaDays))
  return dt.toISOString().slice(0, 10)
}

export function ReceptionEncountersPanel({ departments }: { departments: Department[] }) {
  const { i18n } = useTranslation()
  const today = vnTodayIso()
  const [datePreset, setDatePreset] = useState<'TODAY' | 'YESTERDAY' | 'LAST_7' | 'SINGLE' | 'RANGE' | 'ALL'>('TODAY')
  const [fromDate, setFromDate] = useState(today)
  const [toDate, setToDate] = useState(today)
  const [search, setSearch] = useState('')
  const [departmentId, setDepartmentId] = useState('')
  const [status, setStatus] = useState('')
  const [page, setPage] = useState(1)
  const pageSize = 20

  const applyPreset = (preset: 'TODAY' | 'YESTERDAY' | 'LAST_7' | 'ALL') => {
    setDatePreset(preset)
    setPage(1)
    if (preset === 'TODAY') {
      setFromDate(today)
      setToDate(today)
    } else if (preset === 'YESTERDAY') {
      const y = shiftVnDateIso(today, -1)
      setFromDate(y)
      setToDate(y)
    } else if (preset === 'LAST_7') {
      setFromDate(shiftVnDateIso(today, -6))
      setToDate(today)
    } else {
      setFromDate('')
      setToDate('')
    }
  }

  const params = new URLSearchParams({
    page: String(page),
    page_size: String(pageSize),
  })
  if (search.trim()) params.set('q', search.trim())
  if (departmentId) params.set('department_id', departmentId)
  if (status) params.set('status', status)
  if (fromDate) params.set('from_date', fromDate)
  if (toDate) params.set('to_date', toDate)

  const encounters = useQuery({
    queryKey: ['reception-encounters', params.toString()],
    queryFn: () => api<Page<Encounter>>('/encounters?' + params.toString()),
    refetchInterval: 10_000,
  })

  const stats = useMemo(() => {
    const items = encounters.data?.items || []
    return {
      total: encounters.data?.total ?? 0,
      waiting: items.filter((e) => ['WAITING_CONSULTATION', 'WAITING_RECONSULTATION'].includes(e.status)).length,
      inProgress: items.filter((e) =>
        ['IN_CONSULTATION', 'WAITING_DIAGNOSTICS', 'IN_RECONSULTATION', 'DIAGNOSED', 'TREATMENT_PLANNED', 'ADMISSION_REQUESTED'].includes(
          e.status
        )
      ).length,
      completed: items.filter((e) => e.status === 'COMPLETED').length,
    }
  }, [encounters.data])

  const dateCaption =
    datePreset === 'ALL'
      ? 'Tất cả các ngày'
      : fromDate && toDate && fromDate === toDate
        ? `Ngày ${fromDate.split('-').reverse().join('/')}`
        : `Từ ${fromDate || '…'} đến ${toDate || '…'}`

  return (
    <Card variant="outlined" sx={{ borderRadius: 3.5 }}>
      <CardContent sx={{ p: { xs: 2, sm: 3 } }}>
        <Stack spacing={2.5}>
          {/* Header & Date Presets */}
          <Stack
            direction={{ xs: 'column', md: 'row' }}
            spacing={2}
            sx={{ justifyContent: 'space-between', alignItems: { md: 'center' } }}
          >
            <Box>
              <Stack direction="row" spacing={1} sx={{ alignItems: 'center', flexWrap: 'wrap', gap: 0.75 }}>
                <Typography variant="h6" sx={{ fontWeight: 800, color: 'primary.dark' }}>
                  Danh sách Ca khám Đã Tiếp nhận
                </Typography>
                <Chip size="small" color="primary" label={`${stats.total} ca · ${dateCaption}`} sx={{ fontWeight: 700 }} />
              </Stack>
              <Typography variant="body2" color="text.secondary" sx={{ mt: 0.25 }}>
                Mặc định hiển thị toàn bộ ca khám tiếp nhận trong ngày hôm nay; chọn ngày bất kỳ hoặc khoảng ngày để tra cứu lịch sử tiếp đón.
              </Typography>
            </Box>

            <Stack direction="row" spacing={1} sx={{ flexWrap: 'wrap', gap: 0.75 }}>
              {(
                [
                  ['TODAY', 'Hôm nay'],
                  ['YESTERDAY', 'Hôm qua'],
                  ['LAST_7', '7 ngày qua'],
                  ['ALL', 'Tất cả các ngày'],
                ] as const
              ).map(([key, label]) => (
                <Chip
                  key={key}
                  label={label}
                  color={datePreset === key ? 'primary' : 'default'}
                  variant={datePreset === key ? 'filled' : 'outlined'}
                  onClick={() => applyPreset(key)}
                  sx={{ fontWeight: 700 }}
                />
              ))}
            </Stack>
          </Stack>

          {/* Summary KPI strip */}
          <Box
            sx={{
              display: 'grid',
              gridTemplateColumns: { xs: 'repeat(2, 1fr)', md: 'repeat(4, 1fr)' },
              gap: 1.5,
            }}
          >
            {[
              ['Tổng ca theo bộ lọc', stats.total, 'primary.dark'],
              ['Đang chờ bác sĩ gọi (trang này)', stats.waiting, 'warning.dark'],
              ['Đang khám / CLS / Điều trị (trang này)', stats.inProgress, 'primary.main'],
              ['Đã hoàn tất (trang này)', stats.completed, 'success.dark'],
            ].map(([label, val, color]) => (
              <Paper
                key={String(label)}
                elevation={0}
                sx={{
                  p: 1.75,
                  borderRadius: 2.5,
                  bgcolor: 'background.default',
                  border: '1px solid',
                  borderColor: 'divider',
                }}
              >
                <Typography variant="caption" color="text.secondary" sx={{ fontWeight: 700, display: 'block' }}>
                  {label}
                </Typography>
                <Typography variant="h5" sx={{ fontWeight: 900, color: String(color), mt: 0.4, fontVariantNumeric: 'tabular-nums' }}>
                  {val}
                </Typography>
              </Paper>
            ))}
          </Box>

          {/* Date Pickers + Search + Department + Status Filter */}
          <Stack direction="row" sx={{ flexWrap: 'wrap', gap: 1.5, alignItems: 'center' }}>
            <TextField
              size="small"
              type="date"
              label="Chọn 1 ngày cụ thể"
              value={fromDate && fromDate === toDate ? fromDate : ''}
              onChange={(e) => {
                const chosen = e.target.value
                setDatePreset(chosen === today ? 'TODAY' : 'SINGLE')
                setFromDate(chosen)
                setToDate(chosen)
                setPage(1)
              }}
              slotProps={{ inputLabel: { shrink: true }, htmlInput: { max: today } }}
              sx={{ width: { xs: '100%', sm: 175 } }}
            />
            <TextField
              size="small"
              type="date"
              label="Từ ngày"
              value={fromDate}
              onChange={(e) => {
                const nextFrom = e.target.value
                setDatePreset('RANGE')
                setFromDate(nextFrom)
                if (toDate && nextFrom && toDate < nextFrom) {
                  setToDate(nextFrom)
                }
                setPage(1)
              }}
              slotProps={{ inputLabel: { shrink: true }, htmlInput: { max: today } }}
              sx={{ width: { xs: '48%', sm: 160 } }}
            />
            <TextField
              size="small"
              type="date"
              label="Đến ngày"
              value={toDate}
              onChange={(e) => {
                setDatePreset('RANGE')
                setToDate(e.target.value)
                setPage(1)
              }}
              slotProps={{ inputLabel: { shrink: true }, htmlInput: { min: fromDate || undefined, max: today } }}
              sx={{ width: { xs: '48%', sm: 160 } }}
            />
            <TextField
              size="small"
              label="Tìm mã ca, họ tên, mã BN hoặc SĐT"
              value={search}
              onChange={(e) => {
                setSearch(e.target.value)
                setPage(1)
              }}
              sx={{ minWidth: { xs: '100%', md: 250 }, flex: 1 }}
            />
            <TextField
              select
              size="small"
              label="Khoa điều phối"
              value={departmentId}
              onChange={(e) => {
                setDepartmentId(e.target.value)
                setPage(1)
              }}
              sx={{ minWidth: { xs: '48%', sm: 185 } }}
            >
              <MenuItem value="">Tất cả khoa</MenuItem>
              {departments.map((dept) => (
                <MenuItem key={dept.id} value={dept.id}>
                  {dept.name_vi}
                </MenuItem>
              ))}
            </TextField>
            <TextField
              select
              size="small"
              label="Trạng thái ca khám"
              value={status}
              onChange={(e) => {
                setStatus(e.target.value)
                setPage(1)
              }}
              sx={{ minWidth: { xs: '48%', sm: 195 } }}
            >
              <MenuItem value="">Tất cả trạng thái</MenuItem>
              {ENCOUNTER_STATUSES.map((st) => (
                <MenuItem key={st} value={st}>
                  {workflowLabel(st, i18n.language)}
                </MenuItem>
              ))}
            </TextField>
            <Button variant="outlined" onClick={() => void encounters.refetch()} disabled={encounters.isFetching} sx={{ fontWeight: 700 }}>
              Làm mới
            </Button>
          </Stack>

          <QueryState
            pending={encounters.isPending}
            error={encounters.error instanceof Error ? encounters.error : null}
            retry={() => encounters.refetch()}
          />

          {!encounters.isPending && !encounters.isError && (encounters.data?.items.length ?? 0) === 0 && (
            <Alert severity="info" sx={{ borderRadius: 2 }}>
              Chưa có ca khám nào được tiếp nhận trong khoảng thời gian / bộ lọc đang chọn ({dateCaption}).
            </Alert>
          )}

          {(encounters.data?.items.length ?? 0) > 0 && (
            <>
              <TableContainer component={Paper} variant="outlined" sx={{ borderRadius: 2.5 }}>
                <Table size="small">
                  <TableHead sx={{ bgcolor: 'rgba(18, 59, 93, 0.04)' }}>
                    <TableRow>
                      <TableCell sx={{ fontWeight: 800 }}>Thời gian</TableCell>
                      <TableCell sx={{ fontWeight: 800 }}>Mã ca & Số thứ tự</TableCell>
                      <TableCell sx={{ fontWeight: 800 }}>Người bệnh</TableCell>
                      <TableCell sx={{ fontWeight: 800 }}>Lý do đến khám</TableCell>
                      <TableCell sx={{ fontWeight: 800 }}>Khoa / Phòng điều phối</TableCell>
                      <TableCell sx={{ fontWeight: 800 }}>Tiếp nhận / Bác sĩ khám</TableCell>
                      <TableCell sx={{ fontWeight: 800 }}>Ưu tiên & Trạng thái</TableCell>
                    </TableRow>
                  </TableHead>
                  <TableBody>
                    {encounters.data?.items.map((enc) => (
                      <TableRow key={enc.id} hover>
                        <TableCell sx={{ whiteSpace: 'nowrap', fontVariantNumeric: 'tabular-nums' }}>
                          {enc.created_at ? new Date(enc.created_at).toLocaleString('vi-VN') : '—'}
                        </TableCell>
                        <TableCell>
                          <Typography variant="body2" sx={{ fontWeight: 800, color: 'primary.dark' }}>
                            {enc.code}
                          </Typography>
                          {enc.ticket_number && (
                            <Chip
                              size="small"
                              label={`STT: ${enc.ticket_number}`}
                              color="primary"
                              variant="outlined"
                              sx={{ mt: 0.4, height: 20, fontSize: '0.7rem', fontWeight: 700 }}
                            />
                          )}
                        </TableCell>
                        <TableCell>
                          <Typography variant="body2" sx={{ fontWeight: 700 }}>
                            {enc.patient_name || '—'}
                          </Typography>
                          <Typography variant="caption" color="text.secondary" sx={{ display: 'block' }}>
                            {enc.patient_code || ''}
                            {enc.patient_phone ? ` · SĐT: ${enc.patient_phone}` : ''}
                          </Typography>
                        </TableCell>
                        <TableCell sx={{ maxWidth: 260 }}>
                          <Typography variant="body2">{enc.reason_for_visit || '—'}</Typography>
                        </TableCell>
                        <TableCell>
                          <Typography variant="body2" sx={{ fontWeight: 600 }}>
                            {enc.department_name || '—'}
                          </Typography>
                          {(enc.room_code || enc.room_name) && (
                            <Typography variant="caption" color="text.secondary" sx={{ display: 'block' }}>
                              {[enc.room_code, enc.room_name].filter(Boolean).join(' · ')}
                            </Typography>
                          )}
                        </TableCell>
                        <TableCell>
                          <Typography variant="caption" sx={{ display: 'block' }}>
                            Lễ tân: <b>{enc.registered_by_name || '—'}</b>
                          </Typography>
                          <Typography variant="caption" color="text.secondary" sx={{ display: 'block' }}>
                            Bác sĩ: <b>{enc.attending_doctor_name || 'Chưa nhận ca'}</b>
                          </Typography>
                        </TableCell>
                        <TableCell>
                          <Stack direction="row" spacing={0.75} sx={{ flexWrap: 'wrap', gap: 0.5, alignItems: 'center' }}>
                            <StatusChip status={enc.priority} />
                            <Chip
                              size="small"
                              label={workflowLabel(enc.status, i18n.language)}
                              color={
                                enc.status === 'COMPLETED'
                                  ? 'success'
                                  : ['WAITING_CONSULTATION', 'WAITING_RECONSULTATION'].includes(enc.status)
                                    ? 'warning'
                                    : 'primary'
                              }
                              sx={{ fontWeight: 700 }}
                            />
                          </Stack>
                        </TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              </TableContainer>
              <TablePagination
                component="div"
                count={encounters.data?.total || 0}
                page={page - 1}
                onPageChange={(_e, nextPage) => setPage(nextPage + 1)}
                rowsPerPage={pageSize}
                rowsPerPageOptions={[pageSize]}
                labelDisplayedRows={({ from, to, count }) => `${from}–${to} / ${count} ca khám`}
              />
            </>
          )}
        </Stack>
      </CardContent>
    </Card>
  )
}
