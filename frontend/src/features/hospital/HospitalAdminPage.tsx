import { useMemo, useState } from 'react'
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
  Tab,
  Tabs,
  TextField,
  Typography,
} from '@mui/material'
import { api } from '../../services/api/client'
import { Page } from '../../services/api/types'
import { Department, Service } from './types'
import { useToast } from '../../components/common/ToastProvider'

type UserRow = { id: string; display_name: string; email: string; roles: string[] }

export function HospitalAdminPage() {
  const [tab, setTab] = useState(0)
  const [roomSearch, setRoomSearch] = useState('')
  const [serviceSearch, setServiceSearch] = useState('')
  const cache = useQueryClient()
  const toast = useToast()

  const departments = useQuery({ queryKey: ['hospital-departments'], queryFn: () => api<Department[]>('/hospital/departments') })
  const floors = useQuery({ queryKey: ['hospital-floors'], queryFn: () => api<Array<{ id: string; code: string; name: string }>>('/hospital/floors') })
  const servicesList = useQuery({ queryKey: ['hospital-services'], queryFn: () => api<Service[]>('/hospital/services') })
  const users = useQuery({ queryKey: ['admin-users'], queryFn: () => api<Page<UserRow>>('/admin/users?page_size=100') })
  const assignments = useQuery({
    queryKey: ['staff-assignments'],
    queryFn: () => api<Array<{ id: string; user_name: string; department_name: string; room_name?: string; role_context: string }>>('/admin/staff-assignments'),
  })

  const save = useMutation({
    mutationFn: ({ path, form }: { path: string; form: FormData; formEl: HTMLFormElement }) => {
      const payload = Object.fromEntries(form) as Record<string, unknown>
      for (const key of Object.keys(payload)) {
        if (payload[key] === '') delete payload[key]
      }
      return api(path, { method: 'POST', body: JSON.stringify(payload) })
    },
    onSuccess: (_data, vars) => {
      vars.formEl.reset()
      toast.success('Đã lưu cấu hình danh mục bệnh viện thành công.')
      void cache.invalidateQueries({ queryKey: ['hospital-departments'] })
      void cache.invalidateQueries({ queryKey: ['hospital-floors'] })
      void cache.invalidateQueries({ queryKey: ['hospital-services'] })
      void cache.invalidateQueries({ queryKey: ['clinical-systems'] })
      void cache.invalidateQueries({ queryKey: ['staff-assignments'] })
    },
  })

  const handleSubmit = (event: React.FormEvent<HTMLFormElement>, path: string) => {
    event.preventDefault()
    const formEl = event.currentTarget
    save.mutate({ path, form: new FormData(formEl), formEl })
  }

  const loadError = departments.error || floors.error || servicesList.error || users.error || assignments.error
  const rooms = useMemo(
    () => departments.data?.flatMap((d) => d.rooms.map((room) => ({ ...room, departmentName: d.name_vi }))) || [],
    [departments.data],
  )
  const wardRooms = useMemo(() => rooms.filter((r) => r.room_type === 'WARD'), [rooms])

  const filteredRooms = useMemo(() => {
    const q = roomSearch.trim().toLowerCase()
    if (!q) return rooms
    return rooms.filter((r) => `${r.code} ${r.name} ${r.room_type} ${r.departmentName}`.toLowerCase().includes(q))
  }, [rooms, roomSearch])

  const filteredServices = useMemo(() => {
    const q = serviceSearch.trim().toLowerCase()
    if (!q) return servicesList.data || []
    return (servicesList.data || []).filter((s) => `${s.code} ${s.name_vi} ${s.category}`.toLowerCase().includes(q))
  }, [servicesList.data, serviceSearch])

  return (
    <Stack spacing={3}>
      <Box>
        <Typography variant="h4" component="h1" sx={{ fontWeight: 800, color: 'primary.dark' }}>
          Cấu hình bệnh viện
        </Typography>
        <Typography color="text.secondary">
          Danh mục khoa, tầng, phòng, giường nội trú, dịch vụ CLS và phân công nhân sự; mọi thay đổi đều được ghi nhật ký audit.
        </Typography>
      </Box>

      <Tabs value={tab} onChange={(_, value) => setTab(value)} variant="scrollable" sx={{ borderBottom: '1px solid', borderColor: 'divider' }}>
        <Tab label="Khoa & tầng" sx={{ fontWeight: 700 }} />
        <Tab label="Phòng & giường" sx={{ fontWeight: 700 }} />
        <Tab label="Dịch vụ" sx={{ fontWeight: 700 }} />
        <Tab label="Hệ cơ quan" sx={{ fontWeight: 700 }} />
        <Tab label="Phân công" sx={{ fontWeight: 700 }} />
      </Tabs>

      {loadError instanceof Error && <Alert severity="error">{loadError.message}</Alert>}
      {save.error instanceof Error && <Alert severity="error">{save.error.message}</Alert>}

      {tab === 0 && (
        <Stack spacing={2}>
          <Stack direction={{ xs: 'column', md: 'row' }} spacing={2}>
            <Card sx={{ flex: 1 }}>
              <CardContent>
                <Typography variant="h6" sx={{ fontWeight: 700 }}>Thêm khoa</Typography>
                <Box component="form" onSubmit={(e) => handleSubmit(e, '/admin/departments')}>
                  <Stack spacing={2} sx={{ mt: 2 }}>
                    <TextField name="code" label="Mã khoa" required />
                    <TextField name="name_vi" label="Tên tiếng Việt" required />
                    <TextField name="name_en" label="Tên tiếng Anh" />
                    <TextField name="kind" select label="Loại khoa" defaultValue="CLINICAL">
                      {['CLINICAL', 'DIAGNOSTIC', 'INPATIENT', 'SUPPORT'].map((v) => (
                        <MenuItem key={v} value={v}>{v}</MenuItem>
                      ))}
                    </TextField>
                    <Button type="submit" variant="contained" disabled={save.isPending}>Lưu khoa</Button>
                  </Stack>
                </Box>
              </CardContent>
            </Card>
            <Card sx={{ flex: 1 }}>
              <CardContent>
                <Typography variant="h6" sx={{ fontWeight: 700 }}>Thêm tầng</Typography>
                <Box component="form" onSubmit={(e) => handleSubmit(e, '/admin/floors')}>
                  <Stack spacing={2} sx={{ mt: 2 }}>
                    <TextField name="code" label="Mã tầng" required />
                    <TextField name="name" label="Tên tầng" required />
                    <TextField name="sort_order" type="number" label="Thứ tự" defaultValue="0" />
                    <Button type="submit" variant="contained" disabled={save.isPending}>Lưu tầng</Button>
                  </Stack>
                </Box>
              </CardContent>
            </Card>
          </Stack>
          <Paper elevation={0} sx={{ p: 2.5, borderRadius: 2.5, border: '1px solid', borderColor: 'divider' }}>
            <Typography variant="subtitle2" sx={{ fontWeight: 700, mb: 1.5 }}>
              Khoa hiện có ({departments.data?.length || 0})
            </Typography>
            <Stack direction="row" spacing={1} useFlexGap sx={{ flexWrap: 'wrap' }}>
              {departments.data?.map((d) => (
                <Chip key={d.id} label={`${d.code} · ${d.name_vi} (${d.rooms.length} phòng)`} variant="outlined" />
              ))}
            </Stack>
          </Paper>
        </Stack>
      )}

      {tab === 1 && (
        <Stack spacing={2}>
          <Stack direction={{ xs: 'column', md: 'row' }} spacing={2}>
            <Card sx={{ flex: 1 }}>
              <CardContent>
                <Typography variant="h6" sx={{ fontWeight: 700 }}>Thêm phòng</Typography>
                <Box component="form" onSubmit={(e) => handleSubmit(e, '/admin/rooms')}>
                  <Stack spacing={2} sx={{ mt: 2 }}>
                    <TextField name="department_id" select label="Khoa" required defaultValue="">
                      {departments.data?.map((d) => (
                        <MenuItem key={d.id} value={d.id}>{d.name_vi}</MenuItem>
                      ))}
                    </TextField>
                    <TextField name="floor_id" select label="Tầng" required defaultValue="">
                      {floors.data?.map((floor) => (
                        <MenuItem key={floor.id} value={floor.id}>{floor.name}</MenuItem>
                      ))}
                    </TextField>
                    <TextField name="code" label="Mã phòng" required />
                    <TextField name="name" label="Tên phòng" required />
                    <TextField name="room_type" select label="Loại phòng" defaultValue="CONSULTATION">
                      {['CONSULTATION', 'LAB', 'IMAGING', 'BILLING', 'PHARMACY', 'WARD'].map((v) => (
                        <MenuItem key={v} value={v}>{v}</MenuItem>
                      ))}
                    </TextField>
                    <Button type="submit" variant="contained" disabled={save.isPending}>Lưu phòng</Button>
                  </Stack>
                </Box>
              </CardContent>
            </Card>
            <Card sx={{ flex: 1 }}>
              <CardContent>
                <Typography variant="h6" sx={{ fontWeight: 700 }}>Thêm giường bệnh nội trú</Typography>
                <Box component="form" onSubmit={(e) => handleSubmit(e, '/admin/beds')}>
                  <Stack spacing={2} sx={{ mt: 2 }}>
                    <TextField name="room_id" select label="Phòng bệnh nội trú (WARD)" required defaultValue="">
                      {(wardRooms.length ? wardRooms : rooms).map((r) => (
                        <MenuItem key={r.id} value={r.id}>{r.departmentName} · {r.name} ({r.code})</MenuItem>
                      ))}
                    </TextField>
                    <TextField name="code" label="Mã giường (Ví dụ: G01, A1...)" required />
                    <Button type="submit" variant="contained" disabled={save.isPending}>Lưu giường nội trú</Button>
                  </Stack>
                </Box>
              </CardContent>
            </Card>
          </Stack>
          <Paper elevation={0} sx={{ p: 2.5, borderRadius: 2.5, border: '1px solid', borderColor: 'divider' }}>
            <Stack direction={{ xs: 'column', sm: 'row' }} spacing={1.5} sx={{ justifyContent: 'space-between', alignItems: { sm: 'center' }, mb: 1.5 }}>
              <Typography variant="subtitle2" sx={{ fontWeight: 700 }}>
                Danh sách phòng ({filteredRooms.length}/{rooms.length})
              </Typography>
              <TextField
                size="small"
                label="Lọc phòng theo mã / tên / loại"
                value={roomSearch}
                onChange={(e) => setRoomSearch(e.target.value)}
                sx={{ minWidth: 260 }}
              />
            </Stack>
            <Stack direction="row" spacing={1} useFlexGap sx={{ flexWrap: 'wrap' }}>
              {filteredRooms.map((r) => (
                <Chip key={r.id} size="small" label={`${r.code} · ${r.name} (${r.room_type})`} />
              ))}
            </Stack>
          </Paper>
        </Stack>
      )}

      {tab === 2 && (
        <Stack spacing={2}>
          <Card>
            <CardContent>
              <Typography variant="h6" sx={{ fontWeight: 700 }}>Thêm dịch vụ cận lâm sàng</Typography>
              <Box component="form" onSubmit={(e) => handleSubmit(e, '/admin/services')}>
                <Stack spacing={2} sx={{ mt: 2 }}>
                  <TextField name="code" label="Mã dịch vụ" required />
                  <TextField name="name_vi" label="Tên tiếng Việt" required />
                  <TextField name="name_en" label="Tên tiếng Anh" />
                  <TextField name="category" select label="Nhóm" defaultValue="LAB">
                    {['LAB', 'IMAGING', 'FUNCTIONAL_TEST', 'OTHER'].map((v) => (
                      <MenuItem key={v} value={v}>{v}</MenuItem>
                    ))}
                  </TextField>
                  <TextField name="default_department_id" select label="Khoa phụ trách mặc định" defaultValue="">
                    <MenuItem value="">Tự động lấy theo phòng mặc định</MenuItem>
                    {departments.data?.map((d) => (
                      <MenuItem key={d.id} value={d.id}>{d.name_vi}</MenuItem>
                    ))}
                  </TextField>
                  <TextField name="default_room_id" select label="Phòng mặc định" defaultValue="">
                    <MenuItem value="">Không chọn</MenuItem>
                    {rooms.map((r) => (
                      <MenuItem key={r.id} value={r.id}>{r.departmentName} · {r.name}</MenuItem>
                    ))}
                  </TextField>
                  <TextField name="unit" label="Đơn vị (nếu có)" />
                  <TextField name="reference_range" label="Khoảng tham chiếu được cấu hình" />
                  <TextField name="price" type="number" label="Đơn giá" defaultValue="0" />
                  <Button type="submit" variant="contained" disabled={save.isPending}>Lưu dịch vụ</Button>
                </Stack>
              </Box>
            </CardContent>
          </Card>
          <Paper elevation={0} sx={{ p: 2.5, borderRadius: 2.5, border: '1px solid', borderColor: 'divider' }}>
            <Stack direction={{ xs: 'column', sm: 'row' }} spacing={1.5} sx={{ justifyContent: 'space-between', alignItems: { sm: 'center' }, mb: 1.5 }}>
              <Typography variant="subtitle2" sx={{ fontWeight: 700 }}>
                Dịch vụ CLS hiện có ({filteredServices.length}/{servicesList.data?.length || 0})
              </Typography>
              <TextField
                size="small"
                label="Tìm dịch vụ theo mã / tên / nhóm"
                value={serviceSearch}
                onChange={(e) => setServiceSearch(e.target.value)}
                sx={{ minWidth: 260 }}
              />
            </Stack>
            <Stack direction="row" spacing={1} useFlexGap sx={{ flexWrap: 'wrap' }}>
              {filteredServices.map((s) => (
                <Chip
                  key={s.id}
                  size="small"
                  label={`${s.code} · ${s.name_vi} (${s.category}) — ${Number(s.price).toLocaleString('vi-VN')} ₫`}
                />
              ))}
            </Stack>
          </Paper>
        </Stack>
      )}

      {tab === 3 && (
        <Card>
          <CardContent>
            <Typography variant="h6" sx={{ fontWeight: 700 }}>Thêm hệ cơ quan lâm sàng</Typography>
            <Box component="form" onSubmit={(e) => handleSubmit(e, '/admin/clinical-systems')}>
              <Stack spacing={2} sx={{ mt: 2 }}>
                <TextField name="code" label="Mã" required />
                <TextField name="name_vi" label="Tên tiếng Việt" required />
                <TextField name="name_en" label="Tên tiếng Anh" />
                <Button type="submit" variant="contained" disabled={save.isPending}>Lưu danh mục</Button>
              </Stack>
            </Box>
          </CardContent>
        </Card>
      )}

      {tab === 4 && (
        <Stack spacing={2}>
          <Card>
            <CardContent>
              <Typography variant="h6" sx={{ fontWeight: 700 }}>Phân công nhân viên</Typography>
              <Box component="form" onSubmit={(e) => handleSubmit(e, '/admin/staff-assignments')}>
                <Stack spacing={2} sx={{ mt: 2 }}>
                  <TextField name="user_id" select label="Nhân viên" required defaultValue="">
                    {users.data?.items.map((u) => (
                      <MenuItem key={u.id} value={u.id}>{u.display_name} · {u.roles.join(', ')}</MenuItem>
                    ))}
                  </TextField>
                  <TextField name="department_id" select label="Khoa" required defaultValue="">
                    {departments.data?.map((d) => (
                      <MenuItem key={d.id} value={d.id}>{d.name_vi}</MenuItem>
                    ))}
                  </TextField>
                  <TextField name="room_id" select label="Phòng cụ thể (tùy chọn)" defaultValue="">
                    <MenuItem value="">Toàn khoa</MenuItem>
                    {rooms.map((r) => (
                      <MenuItem key={r.id} value={r.id}>{r.name}</MenuItem>
                    ))}
                  </TextField>
                  <TextField name="role_context" label="Vai trò tại đơn vị" />
                  <Button type="submit" variant="contained" disabled={save.isPending}>Lưu phân công</Button>
                </Stack>
              </Box>
            </CardContent>
          </Card>
          {assignments.data?.map((a) => (
            <Alert key={a.id} severity="info">
              {a.user_name} · {a.department_name} · {a.room_name || 'Toàn khoa'} · {a.role_context}
            </Alert>
          ))}
        </Stack>
      )}
    </Stack>
  )
}
