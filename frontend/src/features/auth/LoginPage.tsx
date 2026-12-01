import { useState } from 'react'
import {
  Alert,
  Box,
  Button,
  Chip,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
  Paper,
  Stack,
  TextField,
  Typography,
} from '@mui/material'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { Link, useNavigate } from 'react-router-dom'
import { requestPasswordRecovery, signIn, takeSessionNotice } from '../../services/api/client'
import { useTranslation } from 'react-i18next'
import { LanguageSwitcher } from '../../components/common/LanguageSwitcher'
import { AmbientOrbs, FloatingBadge, PulseDot } from '../../components/common/LivingMotion'
import { IconHospital, IconShield, IconBrain, IconStethoscope, IconArrowRight } from '../../components/common/MedicalIcons'
import { SeoHead } from '../../components/common/SeoHead'

export const roleHome = (roles: string[]) =>
  roles.includes('ADMIN')
    ? '/admin/dashboard'
    : roles.includes('RECEPTIONIST')
      ? '/reception/dashboard'
      : roles.includes('DOCTOR')
        ? '/doctor/queue'
        : roles.includes('LAB_STAFF')
          ? '/lab/queue'
          : roles.includes('IMAGING_STAFF')
            ? '/imaging/queue'
            : roles.includes('CASHIER')
              ? '/cashier/queue'
              : roles.includes('PHARMACIST')
                ? '/pharmacy/queue'
                : roles.includes('INPATIENT_STAFF')
                  ? '/inpatient/admissions'
                  : roles.includes('STAFF')
                    ? '/staff/dashboard'
                    : '/patient/today'

export function LoginPage() {
  const { t, i18n } = useTranslation('auth')
  const isEn = i18n.language.startsWith('en')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [recoveryOpen, setRecoveryOpen] = useState(false)
  const [recoveryIdentity, setRecoveryIdentity] = useState('')
  const [recoveryCitizenId, setRecoveryCitizenId] = useState('')
  const [recoveryBirthDate, setRecoveryBirthDate] = useState('')
  const [sessionNotice] = useState(takeSessionNotice)
  const queryClient = useQueryClient()
  const navigate = useNavigate()

  const login = useMutation({
    mutationFn: () => signIn(email, password),
    onSuccess: (user) => {
      queryClient.clear()
      queryClient.setQueryData(['me'], user)
      navigate(roleHome(user.roles), { replace: true })
    },
  })

  const recovery = useMutation({
    mutationFn: () => requestPasswordRecovery(recoveryIdentity, recoveryCitizenId, recoveryBirthDate),
  })

  return (
    <Box
      sx={{
        minHeight: '100vh',
        display: 'grid',
        gridTemplateColumns: { xs: '1fr', lg: 'minmax(520px, 46%) 1fr' },
        bgcolor: 'background.default',
        position: 'relative',
        overflow: 'hidden',
      }}
    >
      <SeoHead
        title={isEn ? 'Sign In — MedVision Digital Hospital' : 'Đăng nhập — Bệnh viện Số MedVision'}
        description="Cổng xác thực dành cho bệnh nhân, bác sĩ, nhân viên y tế và quản trị viên hệ thống bệnh viện số MedVision."
        noindex
      />
      <a href="#main-content" className="mv-skip-link">
        {isEn ? 'Skip to sign-in form' : 'Chuyển đến biểu mẫu đăng nhập'}
      </a>

      {/* Left Column: Login Form & Navigation */}
      <Box
        component="main"
        id="main-content"
        sx={{
          display: 'flex',
          flexDirection: 'column',
          justifyContent: 'center',
          alignItems: 'center',
          p: { xs: 2.5, sm: 4, md: 6, lg: 8 },
          position: 'relative',
          zIndex: 2,
        }}
      >
        <Paper
          elevation={0}
          sx={{
            p: { xs: 3, sm: 4.5, md: 5 },
            width: '100%',
            maxWidth: 520,
            borderRadius: 4,
            border: '1px solid',
            borderColor: 'divider',
            boxShadow: '0 16px 44px -12px rgba(15, 52, 84, 0.10)',
            bgcolor: 'background.paper',
          }}
        >
          {/* Header row */}
          <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 3.5 }}>
            <Link to="/" style={{ textDecoration: 'none', display: 'flex', alignItems: 'center', gap: 12 }}>
              <Box
                sx={{
                  width: 40,
                  height: 40,
                  borderRadius: 2.5,
                  bgcolor: 'primary.main',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  color: 'white',
                  boxShadow: '0 4px 12px rgba(27, 110, 194, 0.25)',
                }}
              >
                <IconHospital sx={{ fontSize: 22 }} />
              </Box>
              <Box>
                <Typography variant="h6" component="span" sx={{ display: 'block', fontWeight: 800, color: 'primary.dark', letterSpacing: '0.04em', lineHeight: 1.1 }}>
                  MEDVISION
                </Typography>
                <Typography variant="caption" sx={{ color: 'text.secondary', fontWeight: 600, fontSize: '0.72rem', letterSpacing: '0.04em' }}>
                  DIGITAL HOSPITAL
                </Typography>
              </Box>
            </Link>
            <LanguageSwitcher />
          </Box>

          <Typography
            variant="h3"
            component="h1"
            sx={{ fontWeight: 800, mb: 1, color: 'primary.dark', fontSize: { xs: '1.75rem', sm: '2rem' } }}
          >
            {t('welcomeBack')}
          </Typography>
          <Typography color="text.secondary" sx={{ mb: 3.5, fontSize: '1rem', lineHeight: 1.55 }}>
            {t('signInSubtitle')}
          </Typography>

          <form
            noValidate
            onSubmit={(event) => {
              event.preventDefault()
              login.mutate()
            }}
          >
            <Stack spacing={2.5}>
              {sessionNotice && (
                <Alert severity="warning" role="status" aria-live="polite">
                  {sessionNotice}
                </Alert>
              )}

              <TextField
                name="identity"
                label={t('identity')}
                placeholder="Số CCCD (bệnh nhân), SĐT (09xx) hoặc Email nhân viên"
                type="text"
                autoComplete="username"
                spellCheck={false}
                required
                fullWidth
                error={login.isError}
                value={email}
                onChange={(e) => setEmail(e.target.value)}
              />

              <TextField
                name="password"
                label={t('password')}
                type="password"
                placeholder="Nhập mật khẩu (mặc định ban đầu của BN là SĐT)…"
                autoComplete="current-password"
                required
                fullWidth
                error={login.isError}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
              />

              {login.isError && (
                <Alert severity="error" role="alert" aria-live="polite">
                  {login.error.message}
                </Alert>
              )}

              <Button
                variant="contained"
                size="large"
                type="submit"
                disabled={login.isPending}
                sx={{
                  fontWeight: 700,
                }}
              >
                {login.isPending ? t('signingIn') : t('signIn')}
              </Button>

              <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 1 }}>
                <Button
                  type="button"
                  color="primary"
                  variant="text"
                  sx={{ px: 1.25, fontWeight: 600 }}
                  onClick={() => {
                    recovery.reset()
                    setRecoveryOpen(true)
                  }}
                >
                  {isEn ? 'Forgot password?' : 'Quên mật khẩu?'}
                </Button>

                <Button
                  component={Link}
                  to="/"
                  color="inherit"
                  variant="text"
                  sx={{ px: 1.25, color: 'text.secondary', '&:hover': { color: 'primary.main' } }}
                  endIcon={<IconArrowRight sx={{ fontSize: 16 }} />}
                >
                  {isEn ? 'Back to homepage' : 'Về trang chủ'}
                </Button>
              </Box>
            </Stack>
          </form>

          {/* Role badges */}
          <Box sx={{ mt: 3.5, pt: 3, borderTop: '1px solid', borderColor: 'divider' }}>
            <Typography variant="caption" sx={{ color: 'text.secondary', fontWeight: 700, display: 'block', mb: 1.2 }}>
              {isEn ? 'Authorized clinical & patient workspaces' : 'Không gian làm việc phân quyền theo vai trò'}
            </Typography>
            <Stack direction="row" sx={{ flexWrap: 'wrap', gap: 1 }}>
              <Chip size="small" icon={<IconStethoscope sx={{ fontSize: '15px !important' }} />} label={isEn ? 'Physician' : 'Bác sĩ điều trị'} variant="outlined" />
              <Chip size="small" icon={<IconHospital sx={{ fontSize: '15px !important' }} />} label={isEn ? 'Reception' : 'Tiếp đón bệnh nhân'} variant="outlined" />
              <Chip size="small" icon={<IconBrain sx={{ fontSize: '15px !important' }} />} label={isEn ? 'Imaging & Lab' : 'Chẩn đoán & Xét nghiệm'} variant="outlined" />
              <Chip size="small" icon={<IconShield sx={{ fontSize: '15px !important' }} />} label={isEn ? 'Patient Portal' : 'Cổng bệnh nhân'} variant="outlined" />
            </Stack>
          </Box>
        </Paper>
      </Box>

      {/* Right Column: Calm Hospital Visual Showcase */}
      <Box
        role="img"
        aria-label="Không gian bệnh viện thông minh MedVision"
        sx={{
          display: { xs: 'none', lg: 'block' },
          position: 'relative',
          overflow: 'hidden',
          backgroundImage: 'linear-gradient(155deg, rgba(15, 52, 84, 0.52) 0%, rgba(27, 110, 194, 0.28) 100%), url(/hospital-hero.png)',
          backgroundSize: 'cover',
          backgroundPosition: 'center',
        }}
      >
        <AmbientOrbs />

        <Box sx={{ position: 'absolute', top: 48, right: 48, zIndex: 3 }}>
          <FloatingBadge
            icon={<IconShield sx={{ fontSize: 20 }} />}
            title="Chuẩn mực Bảo mật Y tế"
            subtitle="Phân quyền RBAC & Nhật ký kiểm toán"
            delay="0.4s"
          />
        </Box>

        <Box sx={{ position: 'absolute', top: 148, right: 96, zIndex: 3 }}>
          <FloatingBadge
            icon={<IconBrain sx={{ fontSize: 20 }} />}
            title="Hỗ trợ Chẩn đoán AI"
            subtitle="DenseNet121 & Grad-CAM lâm sàng"
            delay="1.1s"
          />
        </Box>

        {/* Bottom narrative card */}
        <Box
          sx={{
            position: 'absolute',
            left: 48,
            bottom: 48,
            right: 48,
            maxWidth: 580,
            p: 3.5,
            borderRadius: 4,
            color: 'white',
            bgcolor: 'rgba(15, 52, 84, 0.90)',
            backdropFilter: 'blur(16px)',
            border: '1px solid rgba(255, 255, 255, 0.16)',
            boxShadow: '0 24px 56px rgba(0, 0, 0, 0.28)',
            zIndex: 3,
          }}
        >
          <Stack direction="row" spacing={1.2} sx={{ alignItems: 'center', mb: 1.2 }}>
            <PulseDot color="#34D399" size={9} />
            <Typography variant="body2" sx={{ color: '#E0F2FE', fontWeight: 600 }}>
              Bệnh viện Số MedVision
            </Typography>
          </Stack>
          <Typography variant="h4" component="h2" sx={{ color: '#FFFFFF', fontWeight: 800, mb: 1, lineHeight: 1.3 }}>
            Chăm sóc toàn diện, chẩn đoán chính xác và liền mạch
          </Typography>
          <Typography sx={{ color: '#E2E8F0', fontSize: '0.95rem', lineHeight: 1.6 }}>
            Nền tảng số hóa quy trình bệnh viện thông minh, kết nối bác sĩ, người bệnh, điều dưỡng và các khoa cận lâm sàng trên một hệ thống bảo mật đồng nhất.
          </Typography>
        </Box>
      </Box>

      {/* Password Recovery Dialog */}
      <Dialog
        open={recoveryOpen}
        onClose={() => setRecoveryOpen(false)}
        fullWidth
        maxWidth="sm"
      >
        <DialogTitle>
          Yêu cầu cấp lại mật khẩu
        </DialogTitle>
        <DialogContent>
          <Stack spacing={2.5} sx={{ pt: 1 }}>
            <Typography color="text.secondary" sx={{ fontSize: '0.95rem' }}>
              Nhập email, số điện thoại hoặc tên đăng nhập, số CCCD (hỗ trợ dán trực tiếp) và ngày sinh. Yêu cầu hợp lệ được chuyển đến quầy tiếp đón để nhân viên đối chiếu giấy tờ và cấp mật khẩu tạm.
            </Typography>

            <TextField
              name="recovery_identity"
              label="Email, SĐT hoặc tên đăng nhập"
              placeholder="Ví dụ: 0901234567, BN0001 hoặc email@example.com…"
              value={recoveryIdentity}
              onChange={(event) => setRecoveryIdentity(event.target.value)}
              autoComplete="username"
              spellCheck={false}
              required
              fullWidth
            />

            <TextField
              name="recovery_citizen_id"
              label="Số CCCD"
              placeholder="Nhập hoặc dán 12 chữ số CCCD…"
              value={recoveryCitizenId}
              onChange={(event) => setRecoveryCitizenId(event.target.value)}
              autoComplete="off"
              spellCheck={false}
              slotProps={{ htmlInput: { inputMode: 'numeric' } }}
              required
              fullWidth
            />

            <TextField
              name="recovery_birth_date"
              label="Ngày sinh"
              type="date"
              value={recoveryBirthDate}
              onChange={(event) => setRecoveryBirthDate(event.target.value)}
              slotProps={{ inputLabel: { shrink: true } }}
              required
              fullWidth
            />

            {recovery.isSuccess && (
              <Alert severity="success" role="status" aria-live="polite">
                Nếu thông tin khớp với tài khoản đang hoạt động, yêu cầu đã được ghi nhận. Vui lòng đến quầy tiếp nhận cùng CCCD bản gốc để nhận mật khẩu tạm.
              </Alert>
            )}

            {recovery.isError && (
              <Alert severity="error" role="alert" aria-live="polite">
                {recovery.error.message}
              </Alert>
            )}
          </Stack>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setRecoveryOpen(false)}>
            Đóng
          </Button>
          <Button
            variant="contained"
            disabled={recovery.isPending || recovery.isSuccess || !recoveryIdentity || !recoveryCitizenId || !recoveryBirthDate}
            onClick={() => recovery.mutate()}
          >
            {recovery.isPending ? 'Đang gửi…' : 'Gửi yêu cầu'}
          </Button>
        </DialogActions>
      </Dialog>
    </Box>
  )
}
