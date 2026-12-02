import { useMemo, useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import {
  Alert,
  Box,
  Button,
  Card,
  CardContent,
  Chip,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
  Divider,
  Stack,
  Tab,
  Tabs,
  TextField,
  Typography,
} from '@mui/material'
import { api } from '../../services/api/client'
import { Dispense } from './types'
import { QueryState } from '../../components/common/QueryState'
import { useToast } from '../../components/common/ToastProvider'
import { IconCheck, IconPill } from '../../components/common/MedicalIcons'
import { ErrorLine, StateBadge } from './hospitalShared'

export function PharmacyPage() {
  const cache = useQueryClient()
  const toast = useToast()
  const [tab, setTab] = useState<'ACTIVE' | 'DISPENSED'>('ACTIVE')
  const [searchText, setSearchText] = useState('')
  const [printDispense, setPrintDispense] = useState<Dispense | null>(null)

  const query = useQuery({
    queryKey: ['pharmacy', tab],
    queryFn: () => api<Dispense[]>('/pharmacy/queue' + (tab === 'DISPENSED' ? '?include_dispensed=true' : '')),
    refetchInterval: 7000,
  })

  const action = useMutation({
    mutationFn: ({ path }: { path: string }) => api(path, { method: 'POST' }),
    onSuccess: (_data, vars) => {
      void cache.invalidateQueries({ queryKey: ['pharmacy'] })
      if (vars.path.endsWith('/PREPARING')) toast.info('Đã bắt đầu soạn thuốc theo đơn.')
      else if (vars.path.endsWith('/READY')) toast.success('Đơn thuốc đã sẵn sàng gọi bệnh nhân.')
      else if (vars.path.endsWith('/DISPENSED')) toast.success('Đã xác nhận cấp phát thuốc hoàn tất!')
      else if (vars.path.includes('/dispense')) toast.success('Đã xác nhận kiểm tra thuốc.')
    },
  })

  const confirmAllItems = useMutation({
    mutationFn: async (d: Dispense) => {
      const remaining = d.items.filter((item) => !item.dispensed)
      for (const item of remaining) {
        await api('/pharmacy/' + d.id + '/items/' + item.id + '/dispense', { method: 'POST' })
      }
      return remaining.length
    },
    onSuccess: (count) => {
      void cache.invalidateQueries({ queryKey: ['pharmacy'] })
      toast.success(`Đã xác nhận kiểm tra toàn bộ ${count} loại thuốc trong đơn.`)
    },
  })

  const next: Record<string, [string, string]> = {
    WAITING: ['PREPARING', 'Bắt đầu soạn thuốc'],
    PREPARING: ['READY', 'Đánh dấu sẵn sàng'],
    READY: ['DISPENSED', 'Xác nhận đã cấp thuốc'],
  }

  const filteredDispenses = useMemo(() => {
    const q = searchText.trim().toLowerCase()
    return (query.data || []).filter((d) => {
      if (tab === 'ACTIVE' && d.status === 'DISPENSED') return false
      if (tab === 'DISPENSED' && d.status !== 'DISPENSED') return false
      if (q) {
        const hay = `${d.patient_name} ${d.encounter_code} ${d.pharmacist_name || ''}`.toLowerCase()
        if (!hay.includes(q)) return false
      }
      return true
    })
  }, [query.data, tab, searchText])

  return (
    <Stack spacing={3}>
      <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: 2 }}>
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
        <TextField
          size="small"
          label="Tìm tên bệnh nhân / Mã ca"
          placeholder="Nhập tên BN hoặc mã E-..."
          value={searchText}
          onChange={(e) => setSearchText(e.target.value)}
          sx={{ minWidth: { xs: '100%', sm: 270 }, bgcolor: 'background.paper' }}
        />
      </Box>

      <Tabs value={tab} onChange={(_, v) => setTab(v)} sx={{ borderBottom: '1px solid', borderColor: 'divider' }}>
        <Tab value="ACTIVE" label="Đang chờ / Đang soạn thuốc" sx={{ fontWeight: 700 }} />
        <Tab value="DISPENSED" label="Đã cấp phát / In hướng dẫn" sx={{ fontWeight: 700 }} />
      </Tabs>

      <ErrorLine error={action.error || confirmAllItems.error} />
      <QueryState
        pending={query.isPending}
        error={query.error instanceof Error ? query.error : null}
        retry={() => query.refetch()}
      />

      <Stack spacing={2.5}>
        {!query.isPending && !query.isError && filteredDispenses.length === 0 && (
          <Alert severity="info" sx={{ borderRadius: 2 }}>
            {tab === 'ACTIVE'
              ? 'Hiện tại không có đơn thuốc nào đang chờ cấp phát.'
              : 'Chưa có đơn thuốc đã cấp phát phù hợp bộ lọc.'}
          </Alert>
        )}

        {filteredDispenses.map((d) => {
          const pendingCount = d.items.filter((item) => !item.dispensed).length
          return (
            <Card key={d.id} sx={{ borderRadius: 3, border: '1px solid', borderColor: 'divider' }}>
              <CardContent sx={{ p: 3 }}>
                <Stack spacing={2.5}>
                  <Stack
                    direction={{ xs: 'column', sm: 'row' }}
                    spacing={2}
                    sx={{ alignItems: { sm: 'center' }, justifyContent: 'space-between' }}
                  >
                    <Box>
                      <Typography variant="h6" sx={{ fontWeight: 800, color: 'primary.dark' }}>
                        {d.patient_name}
                      </Typography>
                      <Typography variant="body2" color="text.secondary">
                        Mã ca khám: <b>{d.encounter_code}</b>
                      </Typography>
                      {d.pharmacist_name && (
                        <Typography variant="caption" color="success.dark" sx={{ display: 'block', mt: 0.4, fontWeight: 700 }}>
                          Dược sĩ phụ trách: {d.pharmacist_name}
                          {d.dispensed_at ? ` · Cấp phát lúc ${new Date(d.dispensed_at).toLocaleString('vi-VN')}` : ''}
                        </Typography>
                      )}
                    </Box>

                    <Stack direction="row" spacing={1.25} useFlexGap sx={{ alignItems: 'center', flexWrap: 'wrap' }}>
                      <StateBadge value={d.status} />
                      {['PREPARING', 'READY'].includes(d.status) && pendingCount > 1 && (
                        <Button
                          variant="outlined"
                          color="success"
                          disabled={confirmAllItems.isPending || action.isPending}
                          onClick={() => confirmAllItems.mutate(d)}
                          sx={{ fontWeight: 700 }}
                        >
                          {confirmAllItems.isPending ? 'Đang xác nhận…' : `Xác nhận tất cả (${pendingCount})`}
                        </Button>
                      )}
                      {next[d.status] && (
                        <Button
                          variant="contained"
                          disabled={action.isPending || confirmAllItems.isPending || (d.status === 'PREPARING' && pendingCount > 0)}
                          onClick={() => action.mutate({ path: '/pharmacy/' + d.id + '/' + next[d.status][0] })}
                          sx={{ fontWeight: 700 }}
                        >
                          {next[d.status][1]}
                        </Button>
                      )}
                      {d.status === 'DISPENSED' && (
                        <Button variant="outlined" onClick={() => setPrintDispense(d)} sx={{ fontWeight: 700 }}>
                          In hướng dẫn dùng thuốc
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
                            disabled={action.isPending || confirmAllItems.isPending || !['PREPARING', 'READY'].includes(d.status)}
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
          )
        })}
      </Stack>

      <Dialog open={printDispense !== null} onClose={() => setPrintDispense(null)} fullWidth maxWidth="sm">
        <DialogTitle sx={{ fontWeight: 800 }}>Phiếu hướng dẫn sử dụng thuốc · MedVision</DialogTitle>
        <DialogContent dividers>
          {printDispense && (
            <Stack spacing={1.5}>
              <Typography variant="body2">
                <b>Bệnh nhân:</b> {printDispense.patient_name} · <b>Mã ca:</b> {printDispense.encounter_code}
              </Typography>
              <Typography variant="body2">
                <b>Dược sĩ cấp phát:</b> {printDispense.pharmacist_name || '—'}
              </Typography>
              <Divider />
              {printDispense.items.map((item, idx) => (
                <Box key={item.id} sx={{ p: 1.25, bgcolor: 'background.default', borderRadius: 2 }}>
                  <Typography variant="body2" sx={{ fontWeight: 700 }}>
                    {idx + 1}. {item.medication} {item.strength} (SL: {item.quantity})
                  </Typography>
                  <Typography variant="caption" color="text.secondary" sx={{ display: 'block' }}>
                    Liều: {item.dose} · {item.frequency} · {item.duration}
                    {item.instructions ? ` · Ghi chú: ${item.instructions}` : ''}
                  </Typography>
                </Box>
              ))}
            </Stack>
          )}
        </DialogContent>
        <DialogActions sx={{ px: 3, pb: 2 }}>
          <Button onClick={() => setPrintDispense(null)}>Đóng</Button>
          <Button
            variant="contained"
            onClick={() => {
              window.print()
              toast.info('Đã mở hộp thoại in phiếu hướng dẫn dùng thuốc.')
            }}
          >
            In phiếu hướng dẫn
          </Button>
        </DialogActions>
      </Dialog>
    </Stack>
  )
}

