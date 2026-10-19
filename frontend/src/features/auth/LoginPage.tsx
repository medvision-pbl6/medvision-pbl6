import { useState } from 'react'
import { Alert, Box, Button, Dialog, DialogActions, DialogContent, DialogTitle, Paper, Stack, TextField, Typography } from '@mui/material'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { useNavigate } from 'react-router-dom'
import { requestPasswordRecovery, signIn, takeSessionNotice } from '../../services/api/client'
import { useTranslation } from 'react-i18next'
import { LanguageSwitcher } from '../../components/common/LanguageSwitcher'

export const roleHome = (roles: string[]) => roles.includes('ADMIN') ? '/admin/dashboard'
  : roles.includes('RECEPTIONIST') ? '/reception/dashboard'
  : roles.includes('DOCTOR') ? '/doctor/queue'
  : roles.includes('LAB_STAFF') ? '/lab/queue'
  : roles.includes('IMAGING_STAFF') ? '/imaging/queue'
  : roles.includes('CASHIER') ? '/cashier/queue'
  : roles.includes('PHARMACIST') ? '/pharmacy/queue'
  : roles.includes('INPATIENT_STAFF') ? '/inpatient/admissions'
  : roles.includes('STAFF') ? '/staff/dashboard' : '/patient/today'
export function LoginPage() {
  const { t } = useTranslation('auth')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [recoveryOpen, setRecoveryOpen] = useState(false)
  const [recoveryIdentity, setRecoveryIdentity] = useState('')
  const [recoveryCitizenId, setRecoveryCitizenId] = useState('')
  const [recoveryBirthDate, setRecoveryBirthDate] = useState('')
  const [sessionNotice] = useState(takeSessionNotice)
  const queryClient = useQueryClient()
  const navigate = useNavigate()
  const login = useMutation({ mutationFn: () => signIn(email, password),
    onSuccess: user => { queryClient.clear(); queryClient.setQueryData(['me'], user); navigate(roleHome(user.roles), { replace: true }) } })
  const recovery = useMutation({ mutationFn: () => requestPasswordRecovery(recoveryIdentity, recoveryCitizenId, recoveryBirthDate) })
  return <Box sx={{ minHeight: '100vh', display: 'grid', gridTemplateColumns: { xs: '1fr', md: 'minmax(440px, 42%) 1fr' }, bgcolor: '#f3f9fc' }}>
    <Box sx={{ display: 'grid', placeItems: 'center', p: { xs: 3, md: 7 } }}><Paper sx={{ p: { xs: 3, md: 5 }, width: '100%', maxWidth: 480 }} elevation={0}>
      <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 2 }}><Typography variant="h6" color="primary" sx={{ fontWeight: 900, letterSpacing: 2 }}>MEDVISION</Typography><LanguageSwitcher /></Box>
      <Typography variant="h3" sx={{ mb: 1, fontWeight: 800 }}>{t('welcomeBack')}</Typography><Typography color="text.secondary" sx={{ mb: 4, fontSize: 18 }}>{t('signInSubtitle')}</Typography>
      <form onSubmit={event => { event.preventDefault(); login.mutate() }}><Stack spacing={3}>{sessionNotice && <Alert severity="warning">{sessionNotice}</Alert>}<TextField label={t('identity')} autoComplete="username" required value={email} onChange={e => setEmail(e.target.value)} /><TextField label={t('password')} type="password" autoComplete="current-password" required value={password} onChange={e => setPassword(e.target.value)} />{login.isError && <Alert severity="error">{login.error.message}</Alert>}<Button variant="contained" size="large" type="submit" disabled={login.isPending}>{login.isPending ? t('signingIn') : t('signIn')}</Button><Button type="button" onClick={() => { recovery.reset(); setRecoveryOpen(true) }}>Quên mật khẩu?</Button></Stack></form>
    </Paper></Box>
    <Box aria-label="Không gian bệnh viện hiện đại" sx={{ display: { xs: 'none', md: 'block' }, backgroundImage: 'linear-gradient(90deg, rgba(243,249,252,.25), rgba(255,255,255,0)), url(/hospital-hero.png)', backgroundSize: 'cover', backgroundPosition: 'center' }} />
    <Dialog open={recoveryOpen} onClose={() => setRecoveryOpen(false)} fullWidth maxWidth="xs"><DialogTitle>Yêu cầu cấp lại mật khẩu</DialogTitle><DialogContent><Stack spacing={2} sx={{ pt: 1 }}><Typography color="text.secondary">Nhập tên đăng nhập hoặc email, CCCD và ngày sinh. Yêu cầu hợp lệ được gửi đến quầy tiếp nhận; nhân viên sẽ đối chiếu giấy tờ và cấp mật khẩu tạm.</Typography><TextField label="Tên đăng nhập hoặc email" value={recoveryIdentity} onChange={event => setRecoveryIdentity(event.target.value)} autoComplete="username" required /><TextField label="Số CCCD" value={recoveryCitizenId} onChange={event => setRecoveryCitizenId(event.target.value)} slotProps={{ htmlInput: { inputMode: 'numeric' } }} required /><TextField label="Ngày sinh" type="date" value={recoveryBirthDate} onChange={event => setRecoveryBirthDate(event.target.value)} slotProps={{ inputLabel: { shrink: true } }} required />{recovery.isSuccess && <Alert severity="success">Nếu thông tin khớp với tài khoản đang hoạt động, yêu cầu đã được ghi nhận. Vui lòng đến quầy tiếp nhận cùng CCCD để nhận mật khẩu tạm.</Alert>}{recovery.isError && <Alert severity="error">{recovery.error.message}</Alert>}</Stack></DialogContent><DialogActions><Button onClick={() => setRecoveryOpen(false)}>Đóng</Button><Button variant="contained" disabled={recovery.isPending || recovery.isSuccess || !recoveryIdentity || !recoveryCitizenId || !recoveryBirthDate} onClick={() => recovery.mutate()}>Gửi yêu cầu</Button></DialogActions></Dialog>
  </Box>}
