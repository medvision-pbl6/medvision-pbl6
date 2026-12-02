import { useMemo, useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import {
  Alert,
  Box,
  Button,
  Card,
  CardContent,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
  Divider,
  MenuItem,
  Paper,
  Stack,
  Tab,
  Tabs,
  TextField,
  Typography,
} from '@mui/material'
import { api } from '../../services/api/client'
import { Invoice } from './types'
import { QueryState } from '../../components/common/QueryState'
import { useToast } from '../../components/common/ToastProvider'
import { IconReceipt } from '../../components/common/MedicalIcons'
import { ErrorLine, StateBadge } from './hospitalShared'

export function BillingPage() {
  const cache = useQueryClient()
  const toast = useToast()
  const [tab, setTab] = useState<'PENDING' | 'PAID'>('PENDING')
  const [searchText, setSearchText] = useState('')
  const [receiptInvoice, setReceiptInvoice] = useState<Invoice | null>(null)
  const [payment, setPayment] = useState<Record<string, { method: string; reference: string; note: string }>>({})

  const query = useQuery({
    queryKey: ['billing', tab],
    queryFn: () => api<Invoice[]>('/billing/queue' + (tab === 'PAID' ? '?include_paid=true' : '')),
    refetchInterval: 5000,
  })

  const action = useMutation({
    mutationFn: ({ path, body }: { path: string; body?: object }) =>
      api(path, { method: 'POST', body: body ? JSON.stringify(body) : undefined }),
    onSuccess: (_data, vars) => {
      void cache.invalidateQueries({ queryKey: ['billing'] })
      if (vars.path.includes('/call-next')) toast.success('Đã gọi bệnh nhân tiếp theo đến quầy thu ngân.')
      else if (vars.path.includes('/start')) toast.success('Đã bắt đầu tiếp nhận thanh toán.')
      else if (vars.path.includes('/pay')) toast.success('Đã xác nhận thanh toán hóa đơn thành công!')
    },
  })

  const paymentFor = (id: string) => payment[id] || { method: 'CASH', reference: '', note: '' }

  const filteredInvoices = useMemo(() => {
    const q = searchText.trim().toLowerCase()
    return (query.data || []).filter((inv) => {
      if (tab === 'PENDING' && inv.status !== 'PENDING') return false
      if (tab === 'PAID' && inv.status !== 'PAID') return false
      if (q) {
        const hay = `${inv.patient_name} ${inv.encounter_code} ${inv.cashier_name || ''}`.toLowerCase()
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
              Xác nhận thanh toán hóa đơn khám bệnh, xét nghiệm, dịch vụ y tế và in biên lai quyết toán.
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

      <Tabs
        value={tab}
        onChange={(_, v) => setTab(v)}
        sx={{ borderBottom: '1px solid', borderColor: 'divider' }}
      >
        <Tab value="PENDING" label="Chờ thanh toán" sx={{ fontWeight: 700 }} />
        <Tab value="PAID" label="Đã thanh toán / In biên lai" sx={{ fontWeight: 700 }} />
      </Tabs>

      <ErrorLine error={action.error} />
      <QueryState
        pending={query.isPending}
        error={query.error instanceof Error ? query.error : null}
        retry={() => query.refetch()}
      />

      <Stack spacing={2.5}>
        {!query.isPending && !query.isError && filteredInvoices.length === 0 && (
          <Alert severity="info" sx={{ borderRadius: 2 }}>
            {tab === 'PENDING'
              ? 'Hiện tại không có hóa đơn nào đang chờ thanh toán.'
              : 'Chưa có hóa đơn đã thanh toán phù hợp bộ lọc.'}
          </Alert>
        )}

        {filteredInvoices.map((invoice) => {
          const location = invoice.location
          const form = paymentFor(invoice.id)
          const amountDue = invoice.outstanding_amount ?? invoice.total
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
                      <Stack direction="row" spacing={1} sx={{ alignItems: 'center', flexWrap: 'wrap' }}>
                        <Typography variant="h5" sx={{ fontWeight: 800, color: 'primary.dark' }}>
                          {invoice.patient_name}
                        </Typography>
                        <StateBadge value={invoice.status} />
                      </Stack>
                      <Typography variant="body2" color="text.secondary">
                        Mã lượt khám: <b>{invoice.encounter_code}</b>
                        {location && (
                          <span>
                            {' '}
                            · {location.room} (Số phiếu: <b>{location.ticket_number}</b>)
                          </span>
                        )}
                      </Typography>
                      {invoice.status === 'PAID' && (
                        <Typography variant="caption" color="success.dark" sx={{ display: 'block', mt: 0.5, fontWeight: 700 }}>
                          Thu ngân xác nhận: {invoice.cashier_name || 'Nhân viên thu ngân'}
                          {invoice.paid_at ? ` · Lúc ${new Date(invoice.paid_at).toLocaleString('vi-VN')}` : ''}
                          {invoice.payment_method ? ` · Hình thức: ${invoice.payment_method}` : ''}
                        </Typography>
                      )}
                    </Box>

                    <Box sx={{ textAlign: { xs: 'left', md: 'right' } }}>
                      <Typography variant="caption" color="text.secondary" sx={{ display: 'block' }}>
                        Tổng hóa đơn: {Number(invoice.total).toLocaleString('vi-VN')} ₫ · Đã thu:{' '}
                        {Number(invoice.paid_amount || 0).toLocaleString('vi-VN')} ₫
                      </Typography>
                      <Typography
                        variant="h4"
                        sx={{
                          fontWeight: 900,
                          color: invoice.status === 'PAID' ? 'success.main' : 'primary.main',
                          fontVariantNumeric: 'tabular-nums',
                        }}
                      >
                        {invoice.status === 'PAID'
                          ? `${Number(invoice.paid_amount || invoice.total).toLocaleString('vi-VN')} ₫`
                          : `${Number(amountDue).toLocaleString('vi-VN')} ₫`}
                      </Typography>
                      <Typography variant="caption" color="text.secondary">
                        {invoice.status === 'PAID' ? 'Đã quyết toán đủ' : 'Số tiền còn phải thu'}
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
                            {item.description}{' '}
                            <span style={{ opacity: 0.6 }}>
                              × {item.quantity} ({Number(item.unit_price).toLocaleString('vi-VN')} ₫)
                            </span>
                          </Typography>
                          <Typography variant="body2" sx={{ fontWeight: 700, fontVariantNumeric: 'tabular-nums' }}>
                            {Number(item.amount ?? Number(item.unit_price) * item.quantity).toLocaleString('vi-VN')} ₫
                          </Typography>
                        </Box>
                      ))}
                    </Stack>
                  </Paper>

                  {invoice.status === 'PAID' && (
                    <Box>
                      <Button variant="outlined" onClick={() => setReceiptInvoice(invoice)} sx={{ fontWeight: 700 }}>
                        Xem & In biên lai thu phí
                      </Button>
                    </Box>
                  )}

                  {invoice.status === 'PENDING' && location?.ticket_status === 'WAITING' && (
                    <Button
                      variant="contained"
                      disabled={action.isPending}
                      onClick={() => action.mutate({ path: '/queue/rooms/' + location.room_id + '/call-next' })}
                      sx={{ alignSelf: 'flex-start', fontWeight: 700 }}
                    >
                      Gọi bệnh nhân tiếp theo
                    </Button>
                  )}

                  {invoice.status === 'PENDING' && location?.ticket_status === 'CALLED' && (
                    <Button
                      variant="contained"
                      disabled={action.isPending}
                      onClick={() => action.mutate({ path: '/queue/tickets/' + location.ticket_id + '/start' })}
                      sx={{ alignSelf: 'flex-start', fontWeight: 700 }}
                    >
                      Bắt đầu tiếp nhận thanh toán
                    </Button>
                  )}

                  {invoice.status === 'PENDING' && (!location || location.ticket_status === 'IN_SERVICE') && (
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
                                amount: amountDue,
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

      <Dialog open={receiptInvoice !== null} onClose={() => setReceiptInvoice(null)} fullWidth maxWidth="sm">
        <DialogTitle sx={{ fontWeight: 800 }}>Biên lai thu viện phí · MedVision</DialogTitle>
        <DialogContent dividers>
          {receiptInvoice && (
            <Stack spacing={1.5}>
              <Typography variant="body2">
                <b>Bệnh nhân:</b> {receiptInvoice.patient_name}
              </Typography>
              <Typography variant="body2">
                <b>Mã lượt khám:</b> {receiptInvoice.encounter_code}
              </Typography>
              <Typography variant="body2">
                <b>Thu ngân xác nhận:</b> {receiptInvoice.cashier_name || '—'} ·{' '}
                {receiptInvoice.paid_at ? new Date(receiptInvoice.paid_at).toLocaleString('vi-VN') : ''}
              </Typography>
              <Typography variant="body2">
                <b>Phương thức:</b> {receiptInvoice.payment_method || 'CASH'}
                {receiptInvoice.payment_reference ? ` · Mã GD: ${receiptInvoice.payment_reference}` : ''}
              </Typography>
              <Divider />
              {receiptInvoice.items?.map((item) => (
                <Box key={item.id} sx={{ display: 'flex', justifyContent: 'space-between' }}>
                  <Typography variant="body2">
                    {item.description} × {item.quantity}
                  </Typography>
                  <Typography variant="body2" sx={{ fontWeight: 700, fontVariantNumeric: 'tabular-nums' }}>
                    {Number(item.amount ?? Number(item.unit_price) * item.quantity).toLocaleString('vi-VN')} ₫
                  </Typography>
                </Box>
              ))}
              <Divider />
              <Box sx={{ display: 'flex', justifyContent: 'space-between' }}>
                <Typography variant="subtitle1" sx={{ fontWeight: 800 }}>
                  Tổng đã thanh toán
                </Typography>
                <Typography variant="subtitle1" sx={{ fontWeight: 800, color: 'success.main', fontVariantNumeric: 'tabular-nums' }}>
                  {Number(receiptInvoice.paid_amount || receiptInvoice.total).toLocaleString('vi-VN')} ₫
                </Typography>
              </Box>
            </Stack>
          )}
        </DialogContent>
        <DialogActions sx={{ px: 3, pb: 2 }}>
          <Button onClick={() => setReceiptInvoice(null)}>Đóng</Button>
          <Button
            variant="contained"
            onClick={() => {
              window.print()
              toast.info('Đã mở hộp thoại in biên lai.')
            }}
          >
            In biên lai
          </Button>
        </DialogActions>
      </Dialog>
    </Stack>
  )
}

