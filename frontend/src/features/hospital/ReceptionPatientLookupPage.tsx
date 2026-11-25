import { useState } from 'react'
import {
  Alert, Box, Button, Chip, Divider, Grid, IconButton, InputAdornment,
  Paper, Stack, Table, TableBody, TableCell, TableContainer, TableHead, TableRow, TextField, Typography,
} from '@mui/material'
import { useQuery } from '@tanstack/react-query'
import { Link, useOutletContext } from 'react-router-dom'
import { api, type CurrentUser } from '../../services/api/client'
import type { Page, Patient } from '../../services/api/types'
import { PageTitle, QueryState } from '../../components/common/QueryState'
import { useTranslation } from 'react-i18next'
import { IconClose, IconSearch, IconUser } from '../../components/common/MedicalIcons'
import { useDebouncedValue } from '../../utils/vnMedicalValidation'

interface ReceptionPatientSummary {
  id: string; code: string; full_name: string; date_of_birth: string; sex: string
  phone: string; address: string; citizen_id_masked: string; insurance_number_masked: string
  emergency_contact_name: string; emergency_contact_phone: string; is_active: boolean
  recent_encounters: Array<{ id: string; code: string; status: string; reason_for_visit: string; created_at: string }>
}

export function ReceptionPatientLookupPage() {
  const { t } = useTranslation()
  const me = useOutletContext<CurrentUser>()
  const canWritePatient = me.permissions.includes('patients.write')
  const [query, setQuery] = useState('')
  const [selectedId, setSelectedId] = useState<string | null>(null)

  const debouncedQuery = useDebouncedValue(query.trim(), 300)
  const hasSearchTerm = debouncedQuery.length >= 2
  const patients = useQuery({
    queryKey: ['reception-patient-lookup', debouncedQuery],
    queryFn: () =>
      api<Page<Patient>>('/patients/lookup', {
        method: 'POST',
        body: JSON.stringify({ q: debouncedQuery, page: 1, page_size: 20 }),
      }),
    enabled: hasSearchTerm,
  })

  const summary = useQuery({
    queryKey: ['reception-patient-summary', selectedId],
    queryFn: () => api<ReceptionPatientSummary>('/reception/patients/' + selectedId + '/summary'),
    enabled: selectedId !== null,
  })

  return (
    <>
      <PageTitle
        title={t('hospital.patientLookup')}
        subtitle="Xác minh hồ sơ trước khi tiếp nhận. CCCD và BHYT luôn được che trên màn hình này."
      />

      <Paper elevation={0} sx={{ p: 3, mb: 3, borderRadius: 3, border: '1px solid', borderColor: 'divider' }}>
        <TextField
          fullWidth
          label="Tìm theo mã người bệnh, họ tên, điện thoại, CCCD hoặc BHYT"
          placeholder="Nhập hoặc dán mã người bệnh, SĐT, số CCCD, mã BHYT…"
          autoComplete="off"
          spellCheck={false}
          value={query}
          onChange={event => {
            setQuery(event.target.value)
            setSelectedId(null)
          }}
          slotProps={{
            input: {
              startAdornment: (
                <InputAdornment position="start">
                  <IconSearch sx={{ color: 'text.secondary', mr: 0.5 }} />
                </InputAdornment>
              ),
              endAdornment: query ? (
                <InputAdornment position="end">
                  <IconButton
                    size="small"
                    aria-label="Xóa tìm kiếm"
                    onClick={() => {
                      setQuery('')
                      setSelectedId(null)
                    }}
                  >
                    <IconClose fontSize="small" />
                  </IconButton>
                </InputAdornment>
              ) : null,
            },
          }}
        />

        {query.trim().length > 0 && query.trim().length < 2 && (
          <Typography color="text.secondary" sx={{ mt: 2, fontSize: '0.9rem' }}>
            Nhập ít nhất 2 ký tự để hệ thống bắt đầu tìm kiếm.
          </Typography>
        )}

        {/* Empty state guidance when no search has been entered */}
        {query.trim().length === 0 && (
          <Box sx={{ py: 5, textAlign: 'center', color: 'text.secondary' }}>
            <Box
              sx={{
                width: 56,
                height: 56,
                borderRadius: '50%',
                bgcolor: 'rgba(27, 110, 194, 0.10)',
                color: 'primary.main',
                display: 'inline-flex',
                alignItems: 'center',
                justifyContent: 'center',
                mb: 1.5,
              }}
            >
              <IconUser sx={{ fontSize: 28 }} />
            </Box>
            <Typography variant="body1" sx={{ fontWeight: 700, color: 'text.primary' }}>
              Nhập từ khóa để tra cứu hồ sơ người bệnh
            </Typography>
            <Typography variant="body2" color="text.secondary" sx={{ mt: 0.5 }}>
              Hỗ trợ tìm kiếm hoặc dán nhanh theo Mã người bệnh (VD: P001), Họ và tên, Số điện thoại, CCCD hoặc Mã BHYT.
            </Typography>
          </Box>
        )}

        {/* Loading and Error states only when active search is executed */}
        {hasSearchTerm && (
          <QueryState
            pending={patients.isLoading}
            error={patients.error}
            retry={patients.refetch}
          />
        )}

        {/* Results Table */}
        {hasSearchTerm && patients.data && patients.data.items.length > 0 && (
          <TableContainer sx={{ mt: 3 }}>
            <Table size="small">
            <TableHead>
              <TableRow>
                <TableCell sx={{ fontWeight: 700 }}>Họ và tên người bệnh</TableCell>
                <TableCell sx={{ fontWeight: 700 }}>Mã hồ sơ</TableCell>
                <TableCell sx={{ fontWeight: 700 }}>Ngày sinh</TableCell>
                <TableCell sx={{ fontWeight: 700 }}>CCCD (Mã hóa)</TableCell>
                <TableCell align="right" sx={{ fontWeight: 700 }}>Thao tác</TableCell>
              </TableRow>
            </TableHead>
            <TableBody>
              {patients.data.items.map(patient => {
                const isSelected = patient.id === selectedId
                return (
                  <TableRow
                    key={patient.id}
                    selected={isSelected}
                    hover
                    sx={{
                      cursor: 'pointer',
                      bgcolor: isSelected ? 'action.selected' : undefined,
                    }}
                  >
                    <TableCell sx={{ fontWeight: 650 }}>{patient.full_name}</TableCell>
                    <TableCell>
                      <Chip label={patient.code} size="small" variant="outlined" color="primary" />
                    </TableCell>
                    <TableCell>{patient.date_of_birth}</TableCell>
                    <TableCell>{patient.citizen_id_masked || '—'}</TableCell>
                    <TableCell align="right">
                      <Button
                        size="small"
                        variant={isSelected ? 'contained' : 'outlined'}
                        onClick={() => setSelectedId(patient.id)}
                      >
                        {isSelected ? 'Đang xem' : 'Xem thông tin'}
                      </Button>
                    </TableCell>
                  </TableRow>
                )
              })}
            </TableBody>
          </Table>
          </TableContainer>
        )}

        {/* No results notice */}
        {hasSearchTerm && patients.data && patients.data.items.length === 0 && !patients.isLoading && (
          <Alert severity="info" sx={{ mt: 2.5 }}>
            Không tìm thấy hồ sơ người bệnh phù hợp với từ khóa &ldquo;{query}&rdquo;.
          </Alert>
        )}
      </Paper>

      {/* Patient Detail Summary (Only rendered when a patient is selected) */}
      {selectedId !== null && (
        <>
          <QueryState
            pending={summary.isLoading}
            error={summary.error}
            retry={summary.refetch}
          />

          {summary.data && (
            <Paper sx={{ p: 3.5, borderRadius: 3, border: '1px solid rgba(36, 120, 207, 0.18)', boxShadow: '0 8px 30px rgba(18, 59, 93, 0.08)', bgcolor: 'background.paper' }}>
              <Stack direction="row" sx={{ justifyContent: 'space-between', alignItems: 'flex-start', mb: 2 }}>
                <Box>
                  <Stack direction="row" spacing={1.5} sx={{ alignItems: 'center', flexWrap: 'wrap', gap: 1 }}>
                    <Typography variant="h5" sx={{ fontWeight: 800 }}>
                      {summary.data.full_name}
                    </Typography>
                    <Chip label={summary.data.code} color="primary" size="small" sx={{ fontWeight: 700 }} />
                    <Chip
                      label={
                        summary.data.sex === 'MALE' || summary.data.sex === 'M'
                          ? 'Nam'
                          : summary.data.sex === 'FEMALE' || summary.data.sex === 'F'
                            ? 'Nữ'
                            : summary.data.sex === 'OTHER'
                              ? 'Khác'
                              : 'Chưa xác định'
                      }
                      size="small"
                      variant="outlined"
                    />
                    {summary.data.is_active && (
                      <Chip label="Đang hoạt động" color="success" size="small" />
                    )}
                  </Stack>
                  <Typography color="text.secondary" sx={{ mt: 0.5, fontSize: '0.92rem' }}>
                    Ngày sinh: {summary.data.date_of_birth}
                  </Typography>
                </Box>
                <Stack direction="row" spacing={1}>
                  {canWritePatient && (
                    <Button
                      size="small"
                      variant="outlined"
                      component={Link}
                      to={'/staff/patients/' + summary.data.id}
                      sx={{ fontWeight: 700 }}
                    >
                      Chỉnh sửa liên hệ & Cổng BN
                    </Button>
                  )}
                  <Button size="small" color="inherit" onClick={() => setSelectedId(null)}>
                    Đóng chi tiết
                  </Button>
                </Stack>
              </Stack>

              <Divider sx={{ my: 2.5 }} />

              <Grid container spacing={2.5}>
                <Grid size={{ xs: 12, sm: 6, md: 4 }}>
                  <Typography variant="caption" color="text.secondary" sx={{ fontWeight: 700 }}>
                    CCCD (ĐÃ MÃ HÓA)
                  </Typography>
                  <Typography sx={{ fontWeight: 650, mt: 0.25 }}>
                    {summary.data.citizen_id_masked || 'Chưa cập nhật'}
                  </Typography>
                </Grid>
                <Grid size={{ xs: 12, sm: 6, md: 4 }}>
                  <Typography variant="caption" color="text.secondary" sx={{ fontWeight: 700 }}>
                    MÃ THẺ BHYT
                  </Typography>
                  <Typography sx={{ fontWeight: 650, mt: 0.25 }}>
                    {summary.data.insurance_number_masked || 'Chưa cập nhật'}
                  </Typography>
                </Grid>
                <Grid size={{ xs: 12, sm: 6, md: 4 }}>
                  <Typography variant="caption" color="text.secondary" sx={{ fontWeight: 700 }}>
                    SỐ ĐIỆN THOẠI
                  </Typography>
                  <Typography sx={{ fontWeight: 650, mt: 0.25 }}>
                    {summary.data.phone || 'Chưa cập nhật'}
                  </Typography>
                </Grid>
                <Grid size={{ xs: 12, sm: 8 }}>
                  <Typography variant="caption" color="text.secondary" sx={{ fontWeight: 700 }}>
                    ĐỊA CHỈ THƯỜNG TRÚ
                  </Typography>
                  <Typography sx={{ fontWeight: 650, mt: 0.25 }}>
                    {summary.data.address || 'Chưa cập nhật'}
                  </Typography>
                </Grid>
                <Grid size={{ xs: 12, sm: 4 }}>
                  <Typography variant="caption" color="text.secondary" sx={{ fontWeight: 700 }}>
                    LIÊN HỆ KHẨN CẤP
                  </Typography>
                  <Typography sx={{ fontWeight: 650, mt: 0.25 }}>
                    {[summary.data.emergency_contact_name, summary.data.emergency_contact_phone].filter(Boolean).join(' · ') || 'Chưa cập nhật'}
                  </Typography>
                </Grid>
              </Grid>

              <Typography variant="h6" sx={{ mt: 4, mb: 1.5, fontWeight: 750 }}>
                Lượt khám gần đây
              </Typography>
              {!summary.data.recent_encounters.length ? (
                <Alert severity="info" sx={{ mt: 1 }}>
                  Chưa có lịch sử lượt khám nào được ghi nhận cho người bệnh này.
                </Alert>
              ) : (
                <TableContainer>
                  <Table size="small">
                    <TableHead>
                      <TableRow>
                        <TableCell sx={{ fontWeight: 700 }}>Mã ca khám</TableCell>
                        <TableCell sx={{ fontWeight: 700 }}>Lý do khám</TableCell>
                        <TableCell sx={{ fontWeight: 700 }}>Trạng thái</TableCell>
                        <TableCell sx={{ fontWeight: 700 }}>Thời gian</TableCell>
                      </TableRow>
                    </TableHead>
                    <TableBody>
                      {summary.data.recent_encounters.map(encounter => (
                        <TableRow key={encounter.id} hover>
                          <TableCell sx={{ fontWeight: 650 }}>{encounter.code}</TableCell>
                          <TableCell>{encounter.reason_for_visit}</TableCell>
                          <TableCell>
                            <Chip label={encounter.status} size="small" variant="outlined" />
                          </TableCell>
                          <TableCell>{new Date(encounter.created_at).toLocaleString('vi-VN')}</TableCell>
                        </TableRow>
                      ))}
                    </TableBody>
                  </Table>
                </TableContainer>
              )}
            </Paper>
          )}
        </>
      )}
    </>
  )
}
