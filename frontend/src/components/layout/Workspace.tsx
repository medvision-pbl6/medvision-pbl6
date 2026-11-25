import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useEffect, useState } from 'react'
import {
  Alert,
  AppBar,
  Avatar,
  Box,
  Button,
  Chip,
  CircularProgress,
  Divider,
  Drawer,
  IconButton,
  Stack,
  Toolbar,
  Typography,
} from '@mui/material'
import { Link, Navigate, Outlet, useLocation, useNavigate } from 'react-router-dom'
import { ApiError, currentUser, SESSION_ACCOUNT_CHANGED_EVENT, signOut } from '../../services/api/client'
import { useTranslation } from 'react-i18next'
import { LanguageSwitcher } from '../common/LanguageSwitcher'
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
  const { t } = useTranslation()
  const cache = useQueryClient()
  const navigate = useNavigate()
  const location = useLocation()
  const [mobileOpen, setMobileOpen] = useState(false)

  const me = useQuery({ queryKey: ['me'], queryFn: currentUser, retry: false, staleTime: 60_000 })
  const logout = useMutation({
    mutationFn: signOut,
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
      <Box sx={{ minHeight: '100vh', display: 'flex', alignItems: 'center', justifyContent: 'center', p: 6 }}>
        <CircularProgress aria-label={t('auth.sessionLoading')} />
      </Box>
    )
  }

  if (me.error instanceof ApiError && (me.error.status === 401 || me.error.code === 'SESSION_ACCOUNT_CHANGED')) {
    return <Navigate to="/login" replace />
  }

  if (me.isError) {
    return (
      <Box sx={{ p: 4, maxWidth: 600, mx: 'auto', mt: 4 }}>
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
              variant="overline"
              sx={{
                px: 1.5,
                fontWeight: 800,
                letterSpacing: 0.8,
                color: 'text.secondary',
                fontSize: '0.68rem',
                textTransform: 'uppercase',
                display: 'block',
                mb: 0.8,
              }}
            >
              {t('nav.workspace', { role: t('roles.' + role) })}
            </Typography>
            <Stack spacing={0.6}>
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
                      px: 2,
                      py: 1.1,
                      borderRadius: 2.5,
                      fontWeight: isActive ? 700 : 500,
                      fontSize: '0.88rem',
                      color: isActive ? 'primary.dark' : 'text.primary',
                      bgcolor: isActive ? 'rgba(36, 120, 207, 0.1)' : 'transparent',
                      borderLeft: isActive ? '3px solid' : '3px solid transparent',
                      borderColor: isActive ? 'primary.main' : 'transparent',
                      '&:hover': {
                        bgcolor: isActive ? 'rgba(36, 120, 207, 0.15)' : 'rgba(0, 0, 0, 0.03)',
                      },
                      transition: 'all 0.18s ease-in-out',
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
      {/* Top Application Bar */}
      <AppBar
        position="sticky"
        elevation={0}
        sx={{
          bgcolor: 'rgba(255, 255, 255, 0.95)',
          backdropFilter: 'blur(16px)',
          color: 'text.primary',
          borderBottom: '1px solid',
          borderColor: 'divider',
          zIndex: (theme) => theme.zIndex.drawer + 1,
        }}
      >
        <Toolbar sx={{ minHeight: { xs: 60, md: 68 }, px: { xs: 2, md: 3 } }}>
          {/* Mobile Drawer Toggle */}
          <IconButton
            edge="start"
            aria-label="open navigation drawer"
            onClick={() => setMobileOpen(!mobileOpen)}
            sx={{ mr: 1.5, display: { md: 'none' }, color: 'text.secondary' }}
          >
            {mobileOpen ? <IconClose /> : <IconMenu />}
          </IconButton>

          {/* MedVision Brand Identity */}
          <Link to="/" style={{ textDecoration: 'none', display: 'flex', alignItems: 'center', gap: 10 }}>
            <Box
              sx={{
                width: 34,
                height: 34,
                borderRadius: 2,
                background: 'linear-gradient(135deg, #2478CF 0%, #15B8C8 100%)',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                color: 'white',
                boxShadow: '0 4px 12px rgba(36, 120, 207, 0.25)',
              }}
            >
              <IconHospital sx={{ fontSize: 18 }} />
            </Box>
            <Box sx={{ display: { xs: 'none', sm: 'block' } }}>
              <Typography variant="h6" sx={{ color: 'primary.dark', fontWeight: 900, letterSpacing: 1.2, lineHeight: 1 }}>
                MEDVISION
              </Typography>
              <Typography variant="caption" sx={{ color: 'text.secondary', fontWeight: 600, fontSize: '0.65rem' }}>
                HOSPITAL AI PLATFORM
              </Typography>
            </Box>
          </Link>

          <Box sx={{ flexGrow: 1 }} />

          {/* Right Controls: User info, Language Switcher, Logout */}
          <Stack direction="row" spacing={1.5} sx={{ alignItems: 'center' }}>
            <Box sx={{ display: { xs: 'none', sm: 'flex' }, alignItems: 'center', gap: 1.2, mr: 1 }}>
              <Avatar
                sx={{
                  width: 34,
                  height: 34,
                  bgcolor: 'primary.main',
                  fontSize: '0.85rem',
                  fontWeight: 700,
                  boxShadow: '0 2px 8px rgba(36, 120, 207, 0.25)',
                }}
              >
                {me.data.display_name?.charAt(0) || 'U'}
              </Avatar>
              <Box sx={{ textAlign: 'left' }}>
                <Typography sx={{ fontWeight: 700, fontSize: '0.88rem', lineHeight: 1.2, color: 'text.primary' }}>
                  {me.data.display_name}
                </Typography>
                <Stack direction="row" spacing={0.5} sx={{ mt: 0.2 }}>
                  {me.data.roles.map((r) => (
                    <Chip
                      key={r}
                      size="small"
                      label={t('roles.' + r)}
                      sx={{
                        height: 18,
                        fontSize: '0.65rem',
                        fontWeight: 700,
                        bgcolor: 'rgba(36, 120, 207, 0.08)',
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
                borderRadius: 2,
                fontWeight: 600,
                fontSize: '0.82rem',
                px: 1.6,
                borderColor: 'rgba(36, 120, 207, 0.3)',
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
            width: 256,
            flexShrink: 0,
            bgcolor: 'background.paper',
            borderRight: '1px solid',
            borderColor: 'divider',
            p: 2.2,
            boxShadow: '4px 0 24px rgba(18, 59, 93, 0.02)',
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
                width: 280,
                bgcolor: 'background.paper',
                p: 2.5,
              },
            },
          }}
        >
          <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', mb: 2.5, pb: 1.5, borderBottom: '1px solid', borderColor: 'divider' }}>
            <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
              <Box
                sx={{
                  width: 32,
                  height: 32,
                  borderRadius: 2,
                  background: 'linear-gradient(135deg, #2478CF 0%, #15B8C8 100%)',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  color: 'white',
                }}
              >
                <IconHospital sx={{ fontSize: 18 }} />
              </Box>
              <Typography variant="h6" sx={{ fontWeight: 900, color: 'primary.dark' }}>
                MEDVISION
              </Typography>
            </Box>
            <IconButton size="small" onClick={() => setMobileOpen(false)}>
              <IconClose />
            </IconButton>
          </Box>

          <Box sx={{ mb: 2.5, p: 1.5, bgcolor: 'background.default', borderRadius: 2 }}>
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
            <Alert severity="error" sx={{ mb: 2.5, borderRadius: 2 }}>
              {t('errors.signOutFailed', { message: logout.error.message })}
            </Alert>
          )}

          {allowed ? <Outlet context={me.data} /> : <Alert severity="error">{t('errors.noAccess')}</Alert>}
        </Box>
      </Box>
    </Box>
  )
}
