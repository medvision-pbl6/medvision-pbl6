import { useMemo, useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import {
  Alert,
  Box,
  Button,
  Card,
  CardContent,
  Checkbox,
  Chip,
  FormControlLabel,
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
import { DiagnosticItem } from './types'
import { workflowLabel } from './labels'
import { LabAttachmentUploader } from './LabAttachmentUploader'
import { DicomPanel } from '../imaging/DicomPanel'
import { QueryState } from '../../components/common/QueryState'
import { useToast } from '../../components/common/ToastProvider'
import { IconFlask, IconRadiology } from '../../components/common/MedicalIcons'
import { ErrorLine, StateBadge } from './hospitalShared'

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
  const toast = useToast()
  const [searchText, setSearchText] = useState('')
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
    onSuccess: (_data, vars) => {
      void cache.invalidateQueries({ queryKey: ['diagnostic-queue', category] })
      if (vars.path.includes('/start')) toast.success('Đã tiếp nhận chỉ định cận lâm sàng.')
      else if (vars.path.includes('/verify')) toast.success('Đã ký duyệt và trả kết quả về phòng khám.')
      else if (vars.path.includes('/result')) toast.success('Đã lưu kết quả cận lâm sàng.')
      else toast.success('Đã cập nhật trạng thái chỉ định.')
    },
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
      toast.success('Đã tiếp nhận ca chụp & mở khung tải ảnh DICOM.')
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
    const q = searchText.trim().toLowerCase()
    return (query.data || []).filter((item) => {
      if (q) {
        const hay = `${item.patient_name} ${item.encounter_code} ${item.service.name_vi} ${item.service.code}`.toLowerCase()
        if (!hay.includes(q)) return false
      }
      if (selectedServiceIds.length > 0 && !selectedServiceIds.includes(item.service.id)) return false
      if (statusFilter === 'WAITING') return item.status === 'WAITING'
      if (statusFilter === 'IN_PROGRESS') return item.status === 'IN_PROGRESS'
      if (statusFilter === 'DONE') return ['COMPLETED', 'VERIFIED'].includes(item.status)
      return true
    })
  }, [query.data, searchText, selectedServiceIds, statusFilter])

  const toggleServiceFilter = (serviceId: string) => {
    setSelectedServiceIds((prev) =>
      prev.includes(serviceId) ? prev.filter((id) => id !== serviceId) : [...prev, serviceId]
    )
  }

  return (
    <Stack spacing={3}>
      <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: 2 }}>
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
        <TextField
          size="small"
          label="Tìm nhanh tên BN / Mã ca / Dịch vụ"
          placeholder="Nhập hoặc dán mã ca E-..."
          value={searchText}
          onChange={(e) => setSearchText(e.target.value)}
          sx={{ minWidth: { xs: '100%', sm: 290 }, bgcolor: 'background.paper' }}
        />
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

