import { useQueries, useQuery } from '@tanstack/react-query'
import {
  Alert,
  Box,
  Button,
  Card,
  CardContent,
  Chip,
  Paper,
  Stack,
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableRow,
  Typography,
} from '@mui/material'
import { Link, useLocation, useOutletContext } from 'react-router-dom'
import { api, type CurrentUser } from '../../services/api/client'
import type { Page, Study } from '../../services/api/types'
import type { Department, Service } from '../hospital/types'
import { PageTitle, QueryState } from '../../components/common/QueryState'
import { useTranslation } from 'react-i18next'
import {
  IconActivity,
  IconHospital,
  IconRadiology,
  IconReceipt,
  IconStethoscope,
  IconUser,
} from '../../components/common/MedicalIcons'

interface FloorItem {
  id: string
  code: string
  name: string
  sort_order: number
}

function StaffGuidanceDashboard({ me }: { me: CurrentUser }) {
  const departments = useQuery({
    queryKey: ['guidance-departments'],
    queryFn: () => api<Department[]>('/hospital/departments'),
  })
  const floors = useQuery({
    queryKey: ['guidance-floors'],
    queryFn: () => api<FloorItem[]>('/hospital/floors'),
  })
  const services = useQuery({
    queryKey: ['guidance-services'],
    queryFn: () => api<Service[]>('/hospital/services'),
  })

  const pending = departments.isPending || floors.isPending || services.isPending
  const error = departments.error || floors.error || services.error || null
  const floorMap = new Map((floors.data || []).map((f) => [f.id, `${f.code} - ${f.name}`]))
  const allRooms = (departments.data || []).flatMap((d) =>
    d.rooms.map((r) => ({ ...r, departmentName: d.name_vi, floorLabel: floorMap.get(r.floor_id) || '—' }))
  )

  return (
    <Stack spacing={3}>
      <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: 2 }}>
        <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
          <Box
            sx={{
              width: 46,
              height: 46,
              borderRadius: 3,
              bgcolor: 'rgba(36, 120, 207, 0.1)',
              color: 'primary.main',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
            }}
          >
            <IconHospital sx={{ fontSize: 24 }} />
          </Box>
          <Box>
            <PageTitle
              title="Bàn Hướng Dẫn & Điều Phối Sảnh"
              subtitle={`Xin chào ${me.display_name} — Tra cứu sơ đồ khoa phòng, tình trạng hàng đợi và hỗ trợ chỉ dẫn người bệnh (Chế độ chỉ đọc).`}
            />
          </Box>
        </Box>

        <Button
          variant="outlined"
          size="small"
          onClick={() => {
            void departments.refetch()
            void floors.refetch()
            void services.refetch()
          }}
          disabled={departments.isFetching || floors.isFetching || services.isFetching}
          sx={{ borderRadius: 2, fontWeight: 700 }}
        >
          Làm mới dữ liệu
        </Button>
      </Box>

      <QueryState
        pending={pending}
        error={error}
        retry={() => {
          void departments.refetch()
          void floors.refetch()
          void services.refetch()
        }}
      />

      {!error && (
        <>
          <Box
            sx={{
              display: 'grid',
              gridTemplateColumns: { xs: '1fr', sm: 'repeat(3, 1fr)' },
              gap: 2.5,
            }}
          >
            {[
              ['Khoa chuyên môn hoạt động', departments.data?.length ?? '—', '/reception/queue'],
              ['Phòng khám & Cận lâm sàng', allRooms.length, '/reception/queue'],
              ['Danh mục dịch vụ kỹ thuật', services.data?.length ?? '—', '/reception/patients'],
            ].map(([label, val, link]) => (
              <Card
                key={String(label)}
                sx={{
                  borderRadius: 3.5,
                  border: '1px solid',
                  borderColor: 'divider',
                  boxShadow: '0 8px 24px -4px rgba(18, 59, 93, 0.05)',
                }}
              >
                <CardContent sx={{ p: 3 }}>
                  <Typography variant="body2" sx={{ fontWeight: 700, color: 'text.secondary' }}>
                    {label}
                  </Typography>
                  <Typography variant="h3" sx={{ fontWeight: 900, color: 'primary.dark', my: 1.5 }}>
                    {val}
                  </Typography>
                  <Button component={Link} to={String(link)} variant="text" size="small" sx={{ px: 0, fontWeight: 700 }}>
                    Mở tra cứu →
                  </Button>
                </CardContent>
              </Card>
            ))}
          </Box>

          <Stack direction="row" spacing={2} sx={{ flexWrap: 'wrap', gap: 1.5 }}>
            <Button variant="contained" component={Link} to="/reception/patients" sx={{ fontWeight: 700, borderRadius: 2 }}>
              Tra cứu & Chỉ dẫn người bệnh
            </Button>
            <Button variant="outlined" component={Link} to="/reception/queue" sx={{ fontWeight: 700, borderRadius: 2 }}>
              Xem bảng hàng đợi các phòng
            </Button>
          </Stack>

          <Paper sx={{ p: 3, borderRadius: 3 }}>
            <Typography variant="h6" sx={{ fontWeight: 800, mb: 0.5 }}>
              Sơ đồ Tầng – Khoa – Phòng hướng dẫn người bệnh
            </Typography>
            <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
              Dùng bảng dưới đây để hướng dẫn vị trí phòng khám, phòng xét nghiệm, phòng chụp X-quang, quầy thu ngân và nhà thuốc.
            </Typography>
            <Table size="small">
              <TableHead>
                <TableRow>
                  <TableCell sx={{ fontWeight: 700 }}>Mã phòng</TableCell>
                  <TableCell sx={{ fontWeight: 700 }}>Tên phòng</TableCell>
                  <TableCell sx={{ fontWeight: 700 }}>Khoa / Bộ phận</TableCell>
                  <TableCell sx={{ fontWeight: 700 }}>Vị trí tầng</TableCell>
                  <TableCell sx={{ fontWeight: 700 }}>Loại phòng</TableCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {allRooms.map((room) => (
                  <TableRow key={room.id} hover>
                    <TableCell sx={{ fontWeight: 800, color: 'primary.main' }}>{room.code}</TableCell>
                    <TableCell sx={{ fontWeight: 600 }}>{room.name}</TableCell>
                    <TableCell>{room.departmentName}</TableCell>
                    <TableCell>{room.floorLabel}</TableCell>
                    <TableCell>
                      <Chip size="small" label={room.room_type} variant="outlined" />
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </Paper>
        </>
      )}
    </Stack>
  )
}

export function DashboardPage() {
  const { t } = useTranslation('dashboard')
  const me = useOutletContext<CurrentUser>()
  const role = useLocation().pathname.split('/')[1]

  if (role === 'staff') {
    return <StaffGuidanceDashboard me={me} />
  }

  const cards =
    role === 'doctor'
      ? [
          ['Ca chờ khám lâm sàng mới', 'WAITING_CONSULTATION'],
          ['Ca đang chờ kết quả CLS', 'WAITING_DIAGNOSTICS'],
          ['Đã có CLS · Chờ đọc phim & Kết luận', 'WAITING_RECONSULTATION'],
          ['Ca đã chốt chẩn đoán', 'DIAGNOSED'],
        ]
      : [
          [t('cards.myStudies'), ''],
          [t('cards.releasedReports'), 'REPORTS'],
        ]

  const counts = useQueries({
    queries: cards.map(([, status]) => ({
      queryKey: ['dashboard', role, status],
      queryFn: () =>
        api<Page<Study>>(
          status === 'REPORTS'
            ? '/reports/released?page_size=1'
            : role === 'doctor'
              ? '/encounters?page_size=1' + (status ? '&status=' + status : '')
              : '/studies?page_size=1' +
                  (role === 'patient' ? '&own=true' : '') +
                  (status ? '&status=' + status : '')
        ),
      refetchInterval: 15000,
    })),
  })

  const error = counts.find((q) => q.error)?.error || null

  const getRoleIcon = () => {
    if (role === 'doctor') return <IconStethoscope sx={{ fontSize: 24 }} />
    return <IconUser sx={{ fontSize: 24 }} />
  }

  return (
    <Stack spacing={3}>
      <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: 2 }}>
        <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
          <Box
            sx={{
              width: 46,
              height: 46,
              borderRadius: 3,
              bgcolor: 'rgba(36, 120, 207, 0.1)',
              color: 'primary.main',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
            }}
          >
            {getRoleIcon()}
          </Box>
          <Box>
            <PageTitle
              title={role === 'patient' ? t('titlePatient') : t('titleDoctor')}
              subtitle={t('subtitle', { name: me.display_name })}
            />
          </Box>
        </Box>

        <Button
          variant="outlined"
          size="small"
          onClick={() => counts.forEach((q) => void q.refetch())}
          disabled={counts.some((q) => q.isFetching)}
          sx={{ borderRadius: 2, fontWeight: 700 }}
        >
          {t('refresh')}
        </Button>
      </Box>

      <QueryState
        pending={counts.some((q) => q.isPending)}
        error={error}
        retry={() => counts.forEach((q) => void q.refetch())}
      />

      {!error && (
        <Box
          sx={{
            display: 'grid',
            gridTemplateColumns: { xs: '1fr', sm: 'repeat(2, 1fr)', md: `repeat(${cards.length}, 1fr)` },
            gap: 2.5,
          }}
        >
          {cards.map(([label, status], index) => {
            const countVal = counts[index].data?.total
            const isReports = status === 'REPORTS'
            const targetUrl = isReports
              ? '/patient/reports'
              : '/' + role + (role === 'doctor' ? '/worklist' : '/studies') + (status ? '?status=' + status : '')

            return (
              <Card
                key={label}
                sx={{
                  borderRadius: 3.5,
                  border: '1px solid',
                  borderColor: 'divider',
                  boxShadow: '0 8px 24px -4px rgba(18, 59, 93, 0.05)',
                  transition: 'transform 0.2s ease, box-shadow 0.2s ease',
                  '&:hover': {
                    transform: 'translateY(-2px)',
                    boxShadow: '0 12px 32px -4px rgba(18, 59, 93, 0.1)',
                  },
                }}
              >
                <CardContent sx={{ p: 3 }}>
                  <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', mb: 1.5 }}>
                    <Typography variant="body2" sx={{ fontWeight: 700, color: 'text.secondary' }}>
                      {label}
                    </Typography>
                    <Box
                      sx={{
                        width: 32,
                        height: 32,
                        borderRadius: 2,
                        bgcolor: 'background.default',
                        display: 'flex',
                        alignItems: 'center',
                        justifyContent: 'center',
                        color: 'primary.main',
                      }}
                    >
                      {isReports ? (
                        <IconReceipt sx={{ fontSize: 18 }} />
                      ) : role === 'doctor' ? (
                        <IconActivity sx={{ fontSize: 18 }} />
                      ) : (
                        <IconRadiology sx={{ fontSize: 18 }} />
                      )}
                    </Box>
                  </Box>

                  <Typography
                    variant="h3"
                    sx={{
                      fontWeight: 900,
                      color: 'primary.dark',
                      letterSpacing: -0.5,
                      fontVariantNumeric: 'tabular-nums',
                      my: 1.5,
                    }}
                  >
                    {countVal !== undefined ? countVal : t('noData', { defaultValue: '—' })}
                  </Typography>

                  <Button
                    component={Link}
                    to={targetUrl}
                    variant="text"
                    size="small"
                    sx={{ px: 0, fontWeight: 700, color: 'primary.main' }}
                  >
                    {isReports ? t('viewReports') : t('viewStudies')} →
                  </Button>
                </CardContent>
              </Card>
            )
          })}
        </Box>
      )}

      <Stack direction="row" spacing={2} sx={{ pt: 1, flexWrap: 'wrap', gap: 1.5 }}>
        {role === 'doctor' && (
          <>
            <Button
              variant="contained"
              component={Link}
              to="/doctor/queue"
              sx={{ fontWeight: 700, borderRadius: 2 }}
            >
              Mở Hàng đợi Phòng khám
            </Button>
            <Button
              variant="outlined"
              component={Link}
              to="/doctor/worklist"
              sx={{ fontWeight: 700, borderRadius: 2 }}
            >
              Danh sách Hồ sơ Ca khám
            </Button>
          </>
        )}
      </Stack>

      {role === 'patient' && (
        <Alert severity="info" sx={{ borderRadius: 2.5 }}>
          {t('patientAlert')}
        </Alert>
      )}
    </Stack>
  )
}
