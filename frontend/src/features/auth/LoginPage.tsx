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
import { AmbientOrbs, FloatingBadge } from '../../components/common/LivingMotion'
import { IconHospital, IconShield, IconBrain, IconStethoscope, IconArrowRight } from '../../components/common/MedicalIcons'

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
        gridTemplateColumns: { xs: '1fr', lg: 'minmax(520px, 45%) 1fr' },
        bgcolor: 'background.default',
        position: 'relative',
        overflow: 'hidden',
      }}
    >
      {/* Left Column: Login Form & Navigation */}
      <Box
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
            p: { xs: 3, sm: 4.5, md: 5.5 },
            width: '100%',
            maxWidth: 520,
            borderRadius: 4,
            border: '1px solid',
            borderColor: 'divider',
            boxShadow: '0 20px 48px -12px rgba(18, 59, 93, 0.08)',
            background: 'rgba(255, 255, 255, 0.95)',
            backdropFilter: 'blur(16px)',
          }}
        >
          {/* Header row */}
          <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 3 }}>
            <Link to="/" style={{ textDecoration: 'none', display: 'flex', alignItems: 'center', gap: 10 }}>
              <Box
                sx={{
                  width: 36,
                  height: 36,
                  borderRadius: 2.5,
                  background: 'linear-gradient(135deg, #2478CF 0%, #15B8C8 100%)',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  color: 'white',
                  boxShadow: '0 6px 14px rgba(36, 120, 207, 0.3)',
                }}
              >
                <IconHospital sx={{ fontSize: 20 }} />
              </Box>
              <Box>
                <Typography variant="h6" sx={{ fontWeight: 900, color: 'primary.dark', letterSpacing: 1.2, lineHeight: 1 }}>
                  MEDVISION
                </Typography>
                <Typography variant="caption" sx={{ color: 'text.secondary', fontWeight: 600, fontSize: '0.68rem', letterSpacing: 0.5 }}>
                  DIGITAL HOSPITAL
                </Typography>
              </Box>
            </Link>
            <LanguageSwitcher />
          </Box>

          <Typography variant="h3" sx={{ fontWeight: 800, mb: 1, color: 'primary.dark', fontSize: { xs: '1.75rem', sm: '2.1rem' } }}>
            {t('welcomeBack')}
          </Typography>
          <Typography color="text.secondary" sx={{ mb: 3.5, fontSize: { xs: '0.95rem', sm: '1.05rem' }, lineHeight: 1.5 }}>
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
                <Alert severity="warning" sx={{ borderRadius: 2 }}>
                  {sessionNotice}
                </Alert>
              )}

              <TextField
                label={t('identity')}
                placeholder="Email, SĐT (09xx) hoặc tên đăng nhập"
                type="text"
                autoComplete="username"
                required
                fullWidth
                value={email}
                onChange={(e) => setEmail(e.target.value)}
              />

              <TextField
                label={t('password')}
                type="password"
                placeholder="••••••••••••"
                autoComplete="current-password"
                required
                fullWidth
                value={password}
                onChange={(e) => setPassword(e.target.value)}
              />

              {login.isError && (
                <Alert severity="error" sx={{ borderRadius: 2 }}>
                  {login.error.message}
                </Alert>
              )}

              <Button
                variant="contained"
                size="large"
                type="submit"
                disabled={login.isPending}
                sx={{
                  py: 1.5,
                  fontSize: '1rem',
                  fontWeight: 700,
                  boxShadow: '0 8px 24px rgba(36, 120, 207, 0.28)',
                }}
              >
                {login.isPending ? t('signingIn') : t('signIn')}
              </Button>

              <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', pt: 0.5 }}>
                <Button
                  type="button"
                  color="primary"
                  sx={{ px: 0.5, minHeight: 32, fontSize: '0.88rem', fontWeight: 600 }}
                  onClick={() => {
                    recovery.reset()
                    setRecoveryOpen(true)
                  }}
                >
                  Quên mật khẩu?
                </Button>

                <Button
                  component={Link}
                  to="/"
                  color="inherit"
                  sx={{ px: 0.5, minHeight: 32, fontSize: '0.88rem', color: 'text.secondary', '&:hover': { color: 'primary.main' } }}
                  endIcon={<IconArrowRight sx={{ fontSize: 16 }} />}
                >
                  Về trang chủ
                </Button>
              </Box>
            </Stack>
          </form>

          {/* Quick hospital role tags for reference */}
          <Box sx={{ mt: 4, pt: 3, borderTop: '1px dashed', borderColor: 'divider' }}>
            <Typography variant="caption" sx={{ color: 'text.secondary', fontWeight: 700, display: 'block', mb: 1.2, textTransform: 'uppercase', letterSpacing: 0.5 }}>
              Cổng truy cập phân quyền
            </Typography>
            <Stack direction="row" spacing={0.8} sx={{ flexWrap: 'wrap', gap: 0.8 }}>
              <Chip size="small" icon={<IconStethoscope sx={{ fontSize: '15px !important' }} />} label="Bác sĩ điều trị" variant="outlined" sx={{ borderRadius: 1.5 }} />
              <Chip size="small" icon={<IconHospital sx={{ fontSize: '15px !important' }} />} label="Tiếp nhận bệnh nhân" variant="outlined" sx={{ borderRadius: 1.5 }} />
              <Chip size="small" icon={<IconBrain sx={{ fontSize: '15px !important' }} />} label="Chẩn đoán & Lab" variant="outlined" sx={{ borderRadius: 1.5 }} />
              <Chip size="small" icon={<IconShield sx={{ fontSize: '15px !important' }} />} label="Quản trị số" variant="outlined" sx={{ borderRadius: 1.5 }} />
            </Stack>
          </Box>
        </Paper>
      </Box>

      {/* Right Column: Premium Living Visual Showcase */}
      <Box
        aria-label="Không gian bệnh viện thông minh MedVision"
        sx={{
          display: { xs: 'none', lg: 'block' },
          position: 'relative',
          overflow: 'hidden',
          backgroundImage: 'linear-gradient(135deg, rgba(18, 59, 93, 0.45) 0%, rgba(36, 120, 207, 0.3) 100%), url(/hospital-hero.png)',
          backgroundSize: 'cover',
          backgroundPosition: 'center',
        }}
      >
        <AmbientOrbs />

        {/* Ambient floating cards showcasing hospital systems */}
        <Box sx={{ position: 'absolute', top: 56, right: 56, zIndex: 3 }}>
          <FloatingBadge
            icon={<IconShield sx={{ fontSize: 20, color: '#56CFAE' }} />}
            title="Chuẩn mực Bảo mật Y tế"
            subtitle="Phân quyền RBAC & Mã hóa hồ sơ"
            delay="0.5s"
          />
        </Box>

        <Box sx={{ position: 'absolute', top: 160, right: 120, zIndex: 3 }}>
          <FloatingBadge
            icon={<IconBrain sx={{ fontSize: 20, color: '#15B8C8' }} />}
            title="Hỗ trợ Chẩn đoán AI"
            subtitle="DenseNet121 & Heatmap lâm sàng"
            delay="1.2s"
          />
        </Box>

        {/* Bottom narrative glassmorphic card */}
        <Box
          sx={{
            position: 'absolute',
            left: 56,
            bottom: 56,
            right: 56,
            maxWidth: 580,
            p: 3.5,
            borderRadius: 4,
            color: 'white',
            bgcolor: 'rgba(18, 59, 93, 0.85)',
            backdropFilter: 'blur(20px)',
            border: '1px solid rgba(255, 255, 255, 0.15)',
            boxShadow: '0 24px 60px rgba(0, 0, 0, 0.3)',
            zIndex: 3,
          }}
        >
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 1.5, mb: 1.5 }}>
            <Box
              sx={{
                width: 10,
                height: 10,
                borderRadius: '50%',
                bgcolor: '#56CFAE',
                boxShadow: '0 0 12px #56CFAE',
                animation: 'mv-pulse-glow 2s ease-in-out infinite',
              }}
            />
            <Typography variant="overline" sx={{ letterSpacing: 1.5, color: '#56CFAE', fontWeight: 800 }}>
              MEDVISION LIVING HEALTHCARE PLATFORM
            </Typography>
          </Box>
          <Typography variant="h4" sx={{ fontWeight: 800, mb: 1, lineHeight: 1.3, color: '#FFFFFF' }}>
            Chăm sóc toàn diện, chẩn đoán chính xác và liền mạch
          </Typography>
          <Typography sx={{ fontSize: '0.95rem', lineHeight: 1.6, color: 'rgba(255, 255, 255, 0.92)' }}>
            Nền tảng số hóa quy trình bệnh viện thông minh, kết nối bác sĩ, bệnh nhân, điều dưỡng và các khoa cận lâm sàng trên một hệ thống bảo mật cao cấp.
          </Typography>
        </Box>
      </Box>

      {/* Password Recovery Dialog */}
      <Dialog
        open={recoveryOpen}
        onClose={() => setRecoveryOpen(false)}
        fullWidth
        maxWidth="sm"
        slotProps={{
          paper: {
            sx: {
              borderRadius: 3.5,
              p: 1,
            },
          },
        }}
      >
        <DialogTitle sx={{ fontWeight: 800, color: 'primary.dark', pb: 1 }}>
          Yêu cầu cấp lại mật khẩu
        </DialogTitle>
        <DialogContent>
          <Stack spacing={2.5} sx={{ pt: 1 }}>
            <Typography color="text.secondary" sx={{ fontSize: '0.95rem' }}>
              Nhập email, số điện thoại hoặc tên đăng nhập, số CCCD và ngày sinh. Yêu cầu hợp lệ được gửi đến quầy tiếp nhận; nhân viên sẽ đối chiếu giấy tờ và cấp mật khẩu tạm.
            </Typography>

            <TextField
              label="Email, SĐT hoặc tên đăng nhập"
              placeholder="VD: 0901234567, email@domain.com, username"
              value={recoveryIdentity}
              onChange={(event) => setRecoveryIdentity(event.target.value)}
              autoComplete="username"
              required
              fullWidth
            />

            <TextField
              label="Số CCCD"
              value={recoveryCitizenId}
              onChange={(event) => setRecoveryCitizenId(event.target.value)}
              slotProps={{ htmlInput: { inputMode: 'numeric' } }}
              required
              fullWidth
            />

            <TextField
              label="Ngày sinh"
              type="date"
              value={recoveryBirthDate}
              onChange={(event) => setRecoveryBirthDate(event.target.value)}
              slotProps={{ inputLabel: { shrink: true } }}
              required
              fullWidth
            />

            {recovery.isSuccess && (
              <Alert severity="success" sx={{ borderRadius: 2 }}>
                Nếu thông tin khớp với tài khoản đang hoạt động, yêu cầu đã được ghi nhận. Vui lòng đến quầy tiếp nhận cùng CCCD để nhận mật khẩu tạm.
              </Alert>
            )}

            {recovery.isError && (
              <Alert severity="error" sx={{ borderRadius: 2 }}>
                {recovery.error.message}
              </Alert>
            )}
          </Stack>
        </DialogContent>
        <DialogActions sx={{ p: 2.5, pt: 1 }}>
          <Button onClick={() => setRecoveryOpen(false)} sx={{ fontWeight: 600 }}>
            Đóng
          </Button>
          <Button
            variant="contained"
            disabled={recovery.isPending || recovery.isSuccess || !recoveryIdentity || !recoveryCitizenId || !recoveryBirthDate}
            onClick={() => recovery.mutate()}
            sx={{ fontWeight: 700 }}
          >
            Gửi yêu cầu
          </Button>
        </DialogActions>
      </Dialog>
    </Box>
  )
}
