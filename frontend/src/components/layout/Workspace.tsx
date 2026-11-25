import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useEffect, useState } from 'react'
import {
  Alert,
  AppBar,
  Avatar,
  Box,
  Button,
  Chip,
  Divider,
  Drawer,
  IconButton,
  Skeleton,
  Stack,
  Toolbar,
  Typography,
} from '@mui/material'
import { Link, Navigate, Outlet, useLocation, useNavigate } from 'react-router-dom'
import { ApiError, currentUser, SESSION_ACCOUNT_CHANGED_EVENT, signOut } from '../../services/api/client'
import { useTranslation } from 'react-i18next'
import { LanguageSwitcher } from '../common/LanguageSwitcher'
import { SeoHead } from '../common/SeoHead'
import {
  IconActivity,
  IconBed,
  IconBrain,
  IconClose,
  IconFlask,
  IconHospital,
  IconMenu,
  IconPill,
  IconRadiology,
  IconReceipt,
  IconShield,
  IconSparkles,
  IconStethoscope,
  IconUser,
} from '../common/MedicalIcons'

const navigation: Record<string, [string, string][]> = {
  RECEPTIONIST: [
    ['hospital.reception', '/reception/dashboard'],
    ['hospital.patientLookup', '/reception/patients'],
    ['hospital.queue', '/reception/queue'],
  ],
  STAFF: [
    ['nav.dashboard', '/staff/dashboard'],
    ['hospital.patientLookup', '/reception/patients'],
    ['hospital.queue', '/reception/queue'],
  ],
  DOCTOR: [
    ['nav.dashboard', '/doctor/dashboard'],
    ['hospital.doctorQueue', '/doctor/queue'],
    ['nav.doctorWorklist', '/doctor/worklist'],
  ],
  LAB_STAFF: [['hospital.labQueue', '/lab/queue']],
  IMAGING_STAFF: [
    ['hospital.imagingQueue', '/imaging/queue'],
    ['nav.studies', '/staff/studies'],
  ],
  CASHIER: [['hospital.billing', '/cashier/queue']],
  PHARMACIST: [['hospital.pharmacy', '/pharmacy/queue']],
  INPATIENT_STAFF: [['hospital.admission', '/inpatient/admissions']],
  PATIENT: [
    ['hospital.today', '/patient/today'],
    ['hospital.visits', '/patient/visits'],
    ['nav.dashboard', '/patient/dashboard'],
    ['nav.patientStudies', '/patient/studies'],
    ['nav.releasedReports', '/patient/reports'],
  ],
  ADMIN: [
    ['nav.dashboard', '/admin/dashboard'],
    ['hospital.admin', '/admin/hospital'],
    ['nav.publicContent', '/admin/public-content'],
    ['nav.users', '/admin/users'],
    ['nav.roles', '/admin/roles'],
    ['nav.permissions', '/admin/permissions'],
    ['nav.aiJobs', '/admin/ai-jobs'],
    ['nav.audit', '/admin/audit'],
  ],
}

const pathRoles: Record<string, string[]> = {
  reception: ['RECEPTIONIST', 'STAFF'],
  doctor: ['DOCTOR'],
  lab: ['LAB_STAFF'],
  imaging: ['IMAGING_STAFF'],
  cashier: ['CASHIER'],
  pharmacy: ['PHARMACIST'],
  inpatient: ['INPATIENT_STAFF'],
  patient: ['PATIENT'],
  staff: ['STAFF', 'IMAGING_STAFF', 'DOCTOR', 'RECEPTIONIST'],
  admin: ['ADMIN'],
}

function getNavIcon(labelKey: string) {
  if (labelKey.includes('doctor')) return <IconStethoscope sx={{ fontSize: 19 }} />
  if (labelKey.includes('reception')) return <IconHospital sx={{ fontSize: 19 }} />
  if (labelKey.includes('patientLookup') || labelKey.includes('patients') || labelKey.includes('users'))
    return <IconUser sx={{ fontSize: 19 }} />
  if (labelKey.includes('lab')) return <IconFlask sx={{ fontSize: 19 }} />
  if (labelKey.includes('imaging') || labelKey.includes('studies')) return <IconRadiology sx={{ fontSize: 19 }} />
  if (labelKey.includes('billing')) return <IconReceipt sx={{ fontSize: 19 }} />
  if (labelKey.includes('pharmacy')) return <IconPill sx={{ fontSize: 19 }} />
  if (labelKey.includes('admission')) return <IconBed sx={{ fontSize: 19 }} />
  if (labelKey.includes('aiJobs')) return <IconBrain sx={{ fontSize: 19 }} />
  if (labelKey.includes('admin') || labelKey.includes('roles') || labelKey.includes('permissions') || labelKey.includes('audit'))
    return <IconShield sx={{ fontSize: 19 }} />
  if (labelKey.includes('publicContent')) return <IconSparkles sx={{ fontSize: 19 }} />
  return <IconActivity sx={{ fontSize: 19 }} />
}

export function Workspace() {
  const { t, i18n } = useTranslation()
  const isEn = i18n.language.startsWith('en')
  const cache = useQueryClient()
  const navigate = useNavigate()
  const location = useLocation()
  const [mobileOpen, setMobileOpen] = useState(false)

  const me = useQuery({ queryKey: ['me'], queryFn: currentUser, retry: false, staleTime: 60_000 })
  const logout = useMutation({
    mutationFn: async () => {
      await cache.cancelQueries()
      await signOut()
    },
    onSuccess: () => {
      cache.clear()
      navigate('/login', { replace: true })
    },
  })

  useEffect(() => {
    const handleAccountChange = () => {
      cache.clear()
      navigate('/login', { replace: true })
    }
    window.addEventListener(SESSION_ACCOUNT_CHANGED_EVENT, handleAccountChange)
    return () => window.removeEventListener(SESSION_ACCOUNT_CHANGED_EVENT, handleAccountChange)
  }, [cache, navigate])

  if (me.isPending) {
    return (
      <Box sx={{ minHeight: '100vh', bgcolor: 'background.default', display: 'flex', flexDirection: 'column' }} aria-busy="true" aria-label={t('auth.sessionLoading')}>
        <SeoHead title="MedVision — Bàn làm việc Bệnh viện Số" noindex />
        <Box sx={{ height: 68, bgcolor: 'background.paper', borderBottom: '1px solid', borderColor: 'divider', px: 3, display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
          <Skeleton variant="rounded" width={180} height={34} />
          <Skeleton variant="rounded" width={140} height={36} />
        </Box>
        <Box sx={{ display: 'flex', flex: 1 }}>
          <Box sx={{ display: { xs: 'none', md: 'block' }, width: 264, p: 2.5, bgcolor: 'background.paper', borderRight: '1px solid', borderColor: 'divider' }}>
            <Stack spacing={1.5}>
              <Skeleton variant="text" width="55%" height={22} />
              <Skeleton variant="rounded" height={44} />
              <Skeleton variant="rounded" height={44} />
              <Skeleton variant="rounded" height={44} />
            </Stack>
          </Box>
          <Box sx={{ flex: 1, p: { xs: 2, sm: 3, md: 4 }, maxWidth: 1600, mx: 'auto' }}>
            <Skeleton variant="text" width={280} height={44} sx={{ mb: 1 }} />
            <Skeleton variant="text" width={420} height={24} sx={{ mb: 3 }} />
            <Skeleton variant="rounded" height={220} sx={{ borderRadius: 3 }} />
          </Box>
        </Box>
      </Box>
    )
  }

  if (me.error instanceof ApiError && (me.error.status === 401 || me.error.code === 'SESSION_ACCOUNT_CHANGED')) {
    return <Navigate to="/login" replace />
  }

  if (me.isError) {
    return (
      <Box sx={{ p: 4, maxWidth: 600, mx: 'auto', mt: 4 }}>
        <SeoHead title="MedVision — Lỗi phiên làm việc" noindex />
        <Alert severity="error" action={<Button onClick={() => me.refetch()}>{t('retry')}</Button>}>
          {me.error.message}
        </Alert>
      </Box>
    )
  }

  if (me.data.must_change_password && location.pathname !== '/change-password') {
    return <Navigate to="/change-password" replace />
  }

  const section = location.pathname.split('/')[1]
  const baseAllowed = !pathRoles[section] || pathRoles[section].some((role) => me.data.roles.includes(role))
  const receptionWriteBlocked =
    location.pathname === '/reception/dashboard' && !me.data.permissions.includes('encounters.write')
  const isStaffPatientRoute = location.pathname.startsWith('/staff/patients')
  const staffClinicalBlocked =
    section === 'staff' &&
    location.pathname !== '/staff/dashboard' &&
    !(isStaffPatientRoute
      ? me.data.permissions.includes('studies.read') ||
        me.data.permissions.includes('patients.write') ||
        me.data.permissions.includes('consultations.write')
      : me.data.permissions.includes('studies.read'))
  const allowed = baseAllowed && !receptionWriteBlocked && !staffClinicalBlocked

  // Render sidebar menu groups
  const renderNavLinks = () => (
    <Stack spacing={2.5}>
      {me.data.roles.map((role) => {
        const items = navigation[role]
        if (!items || items.length === 0) return null
        return (
          <Box key={role}>
            <Typography
              variant="caption"
              sx={{
                px: 1.5,
                fontWeight: 700,
                letterSpacing: '0.06em',
                color: 'text.secondary',
                fontSize: '0.72rem',
                textTransform: 'uppercase',
                display: 'block',
                mb: 0.8,
              }}
            >
              {t('nav.workspace', { role: t('roles.' + role) })}
            </Typography>
            <Stack spacing={0.5}>
              {items.map(([labelKey, path]) => {
                const isActive = location.pathname === path
                return (
                  <Button
                    key={path}
                    component={Link}
                    to={path}
                    onClick={() => setMobileOpen(false)}
                    aria-current={isActive ? 'page' : undefined}
                    startIcon={
                      <Box
                        sx={{
                          display: 'flex',
                          alignItems: 'center',
                          color: isActive ? 'primary.main' : 'text.secondary',
                        }}
                      >
                        {getNavIcon(labelKey)}
                      </Box>
                    }
                    sx={{
                      justifyContent: 'flex-start',
                      textAlign: 'left',
                      px: 1.75,
                      py: 1,
                      minHeight: 44,
                      borderRadius: 2.5,
                      fontWeight: isActive ? 700 : 500,
                      fontSize: '0.9125rem',
                      color: isActive ? 'primary.dark' : 'text.primary',
                      bgcolor: isActive ? 'rgba(27, 110, 194, 0.10)' : 'transparent',
                      border: '1px solid',
                      borderColor: isActive ? 'rgba(27, 110, 194, 0.24)' : 'transparent',
                      '&:hover': {
                        bgcolor: isActive ? 'rgba(27, 110, 194, 0.14)' : 'rgba(15, 52, 84, 0.04)',
                      },
                      transition: 'background-color 160ms ease, border-color 160ms ease, color 160ms ease',
                    }}
                  >
                    {t(labelKey)}
                  </Button>
                )
              })}
            </Stack>
          </Box>
        )
      })}
    </Stack>
  )

  return (
    <Box sx={{ minHeight: '100vh', bgcolor: 'background.default', display: 'flex', flexDirection: 'column' }}>
      <SeoHead title="MedVision — Bàn làm việc Bệnh viện Số" noindex />
      <a href="#main-content" className="mv-skip-link">
        {isEn ? 'Skip to workspace content' : 'Chuyển đến nội dung làm việc'}
      </a>

      {/* Top Application Bar */}
      <AppBar
        position="sticky"
        elevation={0}
        sx={{
          bgcolor: 'rgba(255, 255, 255, 0.96)',
          backdropFilter: 'blur(16px)',
          color: 'text.primary',
          borderBottom: '1px solid',
          borderColor: 'divider',
          zIndex: (theme) => theme.zIndex.drawer + 1,
        }}
      >
        <Toolbar sx={{ minHeight: { xs: 62, md: 68 }, px: { xs: 2, md: 3 } }}>
          {/* Mobile Drawer Toggle */}
          <IconButton
            edge="start"
            aria-label={isEn ? 'Open navigation menu' : 'Mở menu điều hướng'}
            onClick={() => setMobileOpen(!mobileOpen)}
            sx={{ mr: 1, display: { md: 'none' }, color: 'text.secondary' }}
          >
            {mobileOpen ? <IconClose /> : <IconMenu />}
          </IconButton>

          {/* MedVision Brand Identity */}
          <Link to="/" style={{ textDecoration: 'none', display: 'flex', alignItems: 'center', gap: 10 }}>
            <Box
              sx={{
                width: 36,
                height: 36,
                borderRadius: 2,
                bgcolor: 'primary.main',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                color: 'white',
              }}
            >
              <IconHospital sx={{ fontSize: 19 }} />
            </Box>
            <Box sx={{ display: { xs: 'none', sm: 'block' } }}>
              <Typography variant="h6" component="span" sx={{ display: 'block', color: 'primary.dark', fontWeight: 800, letterSpacing: '0.04em', lineHeight: 1.05 }}>
                MEDVISION
              </Typography>
              <Typography variant="caption" sx={{ color: 'text.secondary', fontWeight: 600, fontSize: '0.68rem' }}>
                HOSPITAL AI PLATFORM
              </Typography>
            </Box>
          </Link>

          <Box sx={{ flexGrow: 1 }} />

          {/* Right Controls: User info, Language Switcher, Logout */}
          <Stack direction="row" spacing={1.25} sx={{ alignItems: 'center' }}>
            <Box sx={{ display: { xs: 'none', sm: 'flex' }, alignItems: 'center', gap: 1.2, mr: 0.5 }}>
              <Avatar
                sx={{
                  width: 36,
                  height: 36,
                  bgcolor: 'primary.main',
                  fontSize: '0.875rem',
                  fontWeight: 700,
                }}
              >
                {me.data.display_name?.charAt(0) || 'U'}
              </Avatar>
              <Box sx={{ textAlign: 'left', minWidth: 0 }}>
                <Typography sx={{ fontWeight: 700, fontSize: '0.9rem', lineHeight: 1.2, color: 'text.primary' }}>
                  {me.data.display_name}
                </Typography>
                <Stack direction="row" spacing={0.5} sx={{ mt: 0.25, flexWrap: 'wrap', gap: 0.5 }}>
                  {me.data.roles.map((r) => (
                    <Chip
                      key={r}
                      size="small"
                      label={t('roles.' + r)}
                      sx={{
                        height: 20,
                        fontSize: '0.68rem',
                        fontWeight: 700,
                        bgcolor: 'rgba(27, 110, 194, 0.08)',
                        color: 'primary.dark',
                      }}
                    />
                  ))}
                </Stack>
              </Box>
            </Box>

            <LanguageSwitcher />

            <Button
              color="primary"
              variant="outlined"
              size="small"
              disabled={logout.isPending}
              onClick={() => logout.mutate()}
              sx={{
                borderRadius: 2.5,
                fontWeight: 600,
                px: 1.75,
              }}
            >
              {logout.isPending ? t('auth.signingOut') : t('auth.signOut')}
            </Button>
          </Stack>
        </Toolbar>
      </AppBar>

      {/* Main Container: Sidebar + Outlet */}
      <Box sx={{ display: 'flex', flex: 1, minHeight: 0 }}>
        {/* Desktop Sidebar */}
        <Box
          component="nav"
          aria-label={t('nav.workspaceNavigation')}
          sx={{
            display: { xs: 'none', md: 'block' },
            width: 264,
            flexShrink: 0,
            bgcolor: '#F8FBFE',
            borderRight: '1px solid',
            borderColor: 'divider',
            p: 2.25,
            overflowY: 'auto',
            maxHeight: 'calc(100vh - 68px)',
            position: 'sticky',
            top: 68,
          }}
        >
          {renderNavLinks()}
        </Box>

        {/* Mobile Slide-Out Drawer */}
        <Drawer
          anchor="left"
          open={mobileOpen}
          onClose={() => setMobileOpen(false)}
          slotProps={{
            paper: {
              sx: {
                width: 288,
                bgcolor: 'background.paper',
                p: 2.5,
              },
            },
          }}
        >
          <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', mb: 2, pb: 1.5, borderBottom: '1px solid', borderColor: 'divider' }}>
            <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
              <Box
                sx={{
                  width: 34,
                  height: 34,
                  borderRadius: 2,
                  bgcolor: 'primary.main',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  color: 'white',
                }}
              >
                <IconHospital sx={{ fontSize: 18 }} />
              </Box>
              <Typography variant="h6" component="span" sx={{ fontWeight: 800, color: 'primary.dark' }}>
                MEDVISION
              </Typography>
            </Box>
            <IconButton
              size="small"
              aria-label={isEn ? 'Close navigation menu' : 'Đóng menu điều hướng'}
              onClick={() => setMobileOpen(false)}
            >
              <IconClose />
            </IconButton>
          </Box>

          <Box sx={{ mb: 2, p: 1.5, bgcolor: 'background.default', borderRadius: 2 }}>
            <Typography variant="subtitle2" sx={{ fontWeight: 700 }}>
              {me.data.display_name}
            </Typography>
            <Typography variant="caption" color="text.secondary">
              {me.data.roles.map((r) => t('roles.' + r)).join(' · ')}
            </Typography>
          </Box>

          <Divider sx={{ mb: 2 }} />

          {renderNavLinks()}
        </Drawer>

        {/* Main Content Viewport */}
        <Box
          component="main"
          id="main-content"
          sx={{
            flex: 1,
            minWidth: 0,
            maxWidth: 1600,
            p: { xs: 2, sm: 3, md: 4 },
            mx: 'auto',
            width: '100%',
          }}
        >
          {logout.error && (
            <Alert severity="error" sx={{ mb: 2.5 }}>
              {t('errors.signOutFailed', { message: logout.error.message })}
            </Alert>
          )}

          {allowed ? <Outlet context={me.data} /> : <Alert severity="error">{t('errors.noAccess')}</Alert>}
        </Box>
      </Box>
    </Box>
  )
}
