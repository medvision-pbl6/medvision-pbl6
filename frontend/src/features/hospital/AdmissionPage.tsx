import { useMemo, useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import {
  Alert,
  Box,
  Button,
  Card,
  CardContent,
  MenuItem,
  Stack,
  Tab,
  Tabs,
  TextField,
  Typography,
} from '@mui/material'
import { useOutletContext } from 'react-router-dom'
import { api, type CurrentUser } from '../../services/api/client'
import { QueryState } from '../../components/common/QueryState'
import { ConfirmDialog } from '../../components/common/ConfirmDialog'
import { useToast } from '../../components/common/ToastProvider'
import { validateVnPhone } from '../../utils/vnMedicalValidation'
import { IconBed } from '../../components/common/MedicalIcons'
import { ErrorLine, StateBadge } from './hospitalShared'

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
    discharged_at?: string | null
    guardian_name?: string
    guardian_phone?: string
    care_level?: string
    expected_days?: number | null
    admission_notes?: string
    available_beds: Array<{ id: string; code: string; room_name: string }>
  }

  const me = useOutletContext<CurrentUser>()
  const cache = useQueryClient()
  const toast = useToast()
  const [statusTab, setStatusTab] = useState<'WAITING' | 'ADMITTED' | 'DISCHARGED'>('WAITING')
  const [selectedBeds, setSelectedBeds] = useState<Record<string, string>>({})
  const [confirmBedAction, setConfirmBedAction] = useState<{
    row: AdmissionRow
    bed: { id: string; code: string; room_name: string }
    mode: 'assign' | 'transfer'
    payload: object
  } | null>(null)
  const [dischargeRow, setDischargeRow] = useState<AdmissionRow | null>(null)
  const [drafts, setDrafts] = useState<
    Record<string, { guardian_name: string; guardian_phone: string; care_level: string; expected_days: string; admission_notes: string; signer_name: string }>
  >({})

  const query = useQuery({
    queryKey: ['admissions', statusTab],
    queryFn: () => api<AdmissionRow[]>('/admissions/queue' + (statusTab === 'DISCHARGED' ? '?include_discharged=true' : '')),
    refetchInterval: 7000,
  })

  const action = useMutation({
    mutationFn: ({ path, body }: { path: string; body?: object }) =>
      api(path, { method: 'POST', body: body ? JSON.stringify(body) : undefined }),
    onSuccess: (_data, vars) => {
      setConfirmBedAction(null)
      setDischargeRow(null)
      void cache.invalidateQueries({ queryKey: ['admissions'] })
      if (vars.path.includes('/assign-bed')) toast.success('Đã khóa giường và xác nhận nhập viện nội trú.')
      else if (vars.path.includes('/transfer-bed')) toast.success('Đã chuyển giường nội trú thành công.')
      else if (vars.path.includes('/discharge')) toast.success('Đã hoàn tất xuất viện cho bệnh nhân.')
    },
  })

  const filteredRows = useMemo(() => {
    return (query.data || []).filter((row) => {
      if (statusTab === 'WAITING') return ['REQUESTED', 'BED_ASSIGNMENT'].includes(row.status)
      if (statusTab === 'ADMITTED') return row.status === 'ADMITTED'
      return row.status === 'DISCHARGED'
    })
  }, [query.data, statusTab])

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

      <Tabs value={statusTab} onChange={(_, v) => setStatusTab(v)} sx={{ borderBottom: '1px solid', borderColor: 'divider' }}>
        <Tab value="WAITING" label="Chờ xếp giường" sx={{ fontWeight: 700 }} />
        <Tab value="ADMITTED" label="Đang điều trị nội trú" sx={{ fontWeight: 700 }} />
        <Tab value="DISCHARGED" label="Đã xuất viện" sx={{ fontWeight: 700 }} />
      </Tabs>

      <ErrorLine error={action.error} />
      <QueryState
        pending={query.isPending}
        error={query.error instanceof Error ? query.error : null}
        retry={() => query.refetch()}
      />

      <Stack spacing={2.5}>
        {!query.isPending && !query.isError && filteredRows.length === 0 && (
          <Alert severity="info" sx={{ borderRadius: 2 }}>
            {statusTab === 'WAITING'
              ? 'Hiện tại không có yêu cầu nhập viện nào đang chờ xếp giường.'
              : statusTab === 'ADMITTED'
                ? 'Hiện tại không có bệnh nhân nào đang điều trị nội trú.'
                : 'Chưa có hồ sơ đã xuất viện.'}
          </Alert>
        )}

        {filteredRows.map((row) => {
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
          const phoneError = draft.guardian_phone.trim() ? validateVnPhone(draft.guardian_phone, false) : ''
          const selectedBedId = selectedBeds[row.id] || ''
          const selectedBed = row.available_beds.find((b) => b.id === selectedBedId) || null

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
                      {row.discharged_at && (
                        <Typography variant="caption" color="text.secondary" sx={{ display: 'block', mt: 0.4 }}>
                          Thời gian xuất viện: {new Date(row.discharged_at).toLocaleString('vi-VN')}
                        </Typography>
                      )}
                    </Box>
                    <StateBadge value={row.status} />
                  </Stack>

                  {['REQUESTED', 'BED_ASSIGNMENT'].includes(row.status) && (
                    <Box sx={{ display: 'grid', gridTemplateColumns: { xs: '1fr', sm: '1fr 1fr', md: 'repeat(3, 1fr)' }, gap: 1.5 }}>
                      <TextField
                        size="small"
                        label="Họ tên người nhà liên hệ"
                        value={draft.guardian_name}
                        onChange={(e) => setField('guardian_name', e.target.value)}
                      />
                      <TextField
                        size="small"
                        type="tel"
                        autoComplete="tel"
                        label="SĐT người nhà"
                        placeholder="09xx xxx xxx"
                        value={draft.guardian_phone}
                        onChange={(e) => setField('guardian_phone', e.target.value)}
                        error={Boolean(phoneError)}
                        helperText={phoneError || undefined}
                        slotProps={{ htmlInput: { inputMode: 'tel' } }}
                      />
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

                  {row.status !== 'DISCHARGED' && (
                    <>
                      <Typography variant="subtitle2" sx={{ fontWeight: 700 }}>
                        {row.status === 'ADMITTED'
                          ? 'Chọn giường trống mới rồi bấm xác nhận chuyển giường:'
                          : 'Bước 1: Chọn phòng & giường trống → Bước 2: Bấm xác nhận khóa giường:'}
                      </Typography>

                      <Stack direction="row" spacing={1} useFlexGap sx={{ flexWrap: 'wrap' }}>
                        {row.available_beds.map((bed) => {
                          const isPicked = selectedBedId === bed.id
                          return (
                            <Button
                              key={bed.id}
                              variant={isPicked ? 'contained' : 'outlined'}
                              color={isPicked ? 'primary' : 'inherit'}
                              disabled={action.isPending}
                              onClick={() => setSelectedBeds((prev) => ({ ...prev, [row.id]: bed.id }))}
                              sx={{ fontWeight: 700, borderRadius: 2, minHeight: 44 }}
                            >
                              {bed.room_name} · Giường {bed.code}
                            </Button>
                          )
                        })}
                      </Stack>

                      {selectedBed && (
                        <Box>
                          <Button
                            variant="contained"
                            color="success"
                            disabled={action.isPending || Boolean(phoneError)}
                            onClick={() =>
                              setConfirmBedAction({
                                row,
                                bed: selectedBed,
                                mode: row.status === 'ADMITTED' ? 'transfer' : 'assign',
                                payload:
                                  row.status === 'ADMITTED'
                                    ? { bed_id: selectedBed.id }
                                    : {
                                        bed_id: selectedBed.id,
                                        guardian_name: draft.guardian_name,
                                        guardian_phone: draft.guardian_phone,
                                        care_level: draft.care_level,
                                        expected_days: draft.expected_days ? Number(draft.expected_days) : null,
                                        admission_notes: draft.admission_notes,
                                        signer_name: draft.signer_name.trim() || me.display_name,
                                      },
                              })
                            }
                            sx={{ fontWeight: 700 }}
                          >
                            {row.status === 'ADMITTED'
                              ? `Xác nhận chuyển sang ${selectedBed.room_name} · Giường ${selectedBed.code}`
                              : `Xác nhận xếp ${selectedBed.room_name} · Giường ${selectedBed.code}`}
                          </Button>
                        </Box>
                      )}

                      {!row.available_beds.length && (
                        <Alert severity="warning" sx={{ borderRadius: 2 }}>
                          Chưa có giường trống nào trong khoa này.
                        </Alert>
                      )}
                    </>
                  )}

                  {row.status === 'ADMITTED' && (
                    <Box sx={{ pt: 1, borderTop: '1px dashed', borderColor: 'divider' }}>
                      <Button
                        color="error"
                        variant="outlined"
                        disabled={action.isPending}
                        onClick={() => setDischargeRow(row)}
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

      <ConfirmDialog
        open={confirmBedAction !== null}
        title={confirmBedAction?.mode === 'transfer' ? 'Xác nhận chuyển giường nội trú' : 'Xác nhận xếp giường nhập viện'}
        confirmLabel={confirmBedAction?.mode === 'transfer' ? 'Chuyển giường' : 'Khóa giường & Nhập viện'}
        confirmColor="success"
        pending={action.isPending}
        error={action.error instanceof Error ? action.error : null}
        onClose={() => setConfirmBedAction(null)}
        onConfirm={() => {
          if (!confirmBedAction) return
          action.mutate({
            path:
              '/admissions/' +
              confirmBedAction.row.id +
              (confirmBedAction.mode === 'transfer' ? '/transfer-bed' : '/assign-bed'),
            body: confirmBedAction.payload,
          })
        }}
      >
        {confirmBedAction && (
          <Typography>
            {confirmBedAction.mode === 'transfer' ? 'Chuyển' : 'Xếp'} bệnh nhân <b>{confirmBedAction.row.patient_name}</b>{' '}
            (mã ca <b>{confirmBedAction.row.encounter_code}</b>) vào <b>{confirmBedAction.bed.room_name} · Giường {confirmBedAction.bed.code}</b>?
          </Typography>
        )}
      </ConfirmDialog>

      <ConfirmDialog
        open={dischargeRow !== null}
        title="Xác nhận hoàn tất xuất viện"
        confirmLabel="Hoàn tất xuất viện"
        confirmColor="error"
        pending={action.isPending}
        error={action.error instanceof Error ? action.error : null}
        onClose={() => setDischargeRow(null)}
        onConfirm={() => dischargeRow && action.mutate({ path: '/admissions/' + dischargeRow.id + '/discharge' })}
      >
        <Typography>
          Xác nhận hoàn tất xuất viện cho bệnh nhân <b>{dischargeRow?.patient_name}</b> (mã ca{' '}
          <b>{dischargeRow?.encounter_code}</b>)? Giường bệnh hiện tại sẽ được giải phóng về trạng thái trống.
        </Typography>
      </ConfirmDialog>
    </Stack>
  )
}
