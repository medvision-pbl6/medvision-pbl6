import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useEffect } from 'react'
import { Alert, AppBar, Box, Button, CircularProgress, Stack, Toolbar, Typography } from '@mui/material'
import { Link, Navigate, Outlet, useLocation, useNavigate } from 'react-router-dom'
import { ApiError, currentUser, SESSION_ACCOUNT_CHANGED_EVENT, signOut } from '../../services/api/client'
import { useTranslation } from 'react-i18next'
import { LanguageSwitcher } from '../common/LanguageSwitcher'

const navigation: Record<string, [string, string][]> = {
  RECEPTIONIST: [['hospital.reception', '/reception/dashboard'], ['hospital.patientLookup', '/reception/patients'], ['hospital.queue', '/reception/queue']],
  STAFF: [['nav.dashboard', '/staff/dashboard'], ['hospital.reception', '/reception/dashboard'], ['hospital.patientLookup', '/reception/patients'], ['hospital.queue', '/reception/queue'], ['nav.patients', '/staff/patients'], ['nav.studies', '/staff/studies']],
  DOCTOR: [['nav.dashboard', '/doctor/dashboard'], ['hospital.doctorQueue', '/doctor/queue'], ['nav.doctorWorklist', '/doctor/worklist']],
  LAB_STAFF: [['hospital.labQueue', '/lab/queue']],
  IMAGING_STAFF: [['hospital.imagingQueue', '/imaging/queue'], ['nav.studies', '/staff/studies']],
  CASHIER: [['hospital.billing', '/cashier/queue']],
  PHARMACIST: [['hospital.pharmacy', '/pharmacy/queue']],
  INPATIENT_STAFF: [['hospital.admission', '/inpatient/admissions']],
  PATIENT: [['hospital.today', '/patient/today'], ['hospital.visits', '/patient/visits'], ['nav.dashboard', '/patient/dashboard'], ['nav.patientStudies', '/patient/studies'], ['nav.releasedReports', '/patient/reports']],
  ADMIN: [['nav.dashboard', '/admin/dashboard'], ['hospital.admin', '/admin/hospital'], ['nav.publicContent', '/admin/public-content'], ['hospital.reception', '/reception/dashboard'], ['hospital.patientLookup', '/reception/patients'], ['hospital.queue', '/reception/queue'], ['nav.users', '/admin/users'], ['nav.roles', '/admin/roles'], ['nav.permissions', '/admin/permissions'], ['nav.aiJobs', '/admin/ai-jobs'], ['nav.audit', '/admin/audit']],
}

const pathRoles: Record<string, string[]> = {
  reception: ['RECEPTIONIST', 'STAFF', 'ADMIN'],
  doctor: ['DOCTOR', 'ADMIN'],
  lab: ['LAB_STAFF', 'ADMIN'],
  imaging: ['IMAGING_STAFF', 'ADMIN'],
  cashier: ['CASHIER', 'ADMIN'],
  pharmacy: ['PHARMACIST', 'ADMIN'],
  inpatient: ['INPATIENT_STAFF', 'ADMIN'],
  patient: ['PATIENT', 'ADMIN'],
  staff: ['STAFF', 'IMAGING_STAFF', 'ADMIN'],
  admin: ['ADMIN'],
}

export function Workspace() {
  const { t } = useTranslation()
  const cache = useQueryClient(), navigate = useNavigate(), location = useLocation()
  const me = useQuery({ queryKey: ['me'], queryFn: currentUser, retry: false, staleTime: 60_000 })
  const logout = useMutation({ mutationFn: signOut, onSuccess: () => { cache.clear(); navigate('/login', { replace: true }) } })
  useEffect(() => {
    const handleAccountChange = () => { cache.clear(); navigate('/login', { replace: true }) }
    window.addEventListener(SESSION_ACCOUNT_CHANGED_EVENT, handleAccountChange)
    return () => window.removeEventListener(SESSION_ACCOUNT_CHANGED_EVENT, handleAccountChange)
  }, [cache, navigate])
  if (me.isPending) return <Box sx={{ p: 6 }}><CircularProgress aria-label={t('auth.sessionLoading')} /></Box>
  if (me.error instanceof ApiError && (me.error.status === 401 || me.error.code === 'SESSION_ACCOUNT_CHANGED')) return <Navigate to="/login" replace />
  if (me.isError) return <Alert severity="error" action={<Button onClick={() => me.refetch()}>{t('retry')}</Button>}>{me.error.message}</Alert>
  if (me.data.must_change_password && location.pathname !== '/change-password') return <Navigate to="/change-password" replace />
  const section = location.pathname.split('/')[1]
  const allowed = !pathRoles[section] || pathRoles[section].some(role => me.data.roles.includes(role))
  return <Box sx={{ minHeight: '100vh', bgcolor: 'background.default' }}>
    <AppBar position="sticky" elevation={0}><Toolbar>
      <Typography variant="h6" sx={{ flexGrow: 1, fontWeight: 800, letterSpacing: 2 }}>MEDVISION</Typography>
      <Typography sx={{ mr: 3, display: { xs: 'none', sm: 'block' } }}>{me.data.display_name}</Typography>
      <LanguageSwitcher />
      <Button color="inherit" disabled={logout.isPending} onClick={() => logout.mutate()}>{logout.isPending ? t('auth.signingOut') : t('auth.signOut')}</Button>
    </Toolbar></AppBar>
    <Box sx={{ display: { md: 'flex' }, minHeight: 'calc(100vh - 64px)' }}>
      <Box component="nav" aria-label={t('nav.workspaceNavigation')} sx={{ width: { md: 228 }, flexShrink: 0, bgcolor: 'white', borderRight: '1px solid #dde6ec', p: 2 }}>
        {me.data.roles.map(role => <Box key={role} sx={{ mb: 2 }}>
          <Typography variant="overline" color="text.secondary" sx={{ px: 1 }}>{t('nav.workspace', { role: t('roles.' + role) })}</Typography>
          <Stack direction={{ xs: 'row', md: 'column' }} sx={{ flexWrap: 'wrap', gap: .5 }}>
            {navigation[role]?.map(([labelKey, path]) => <Button key={path} component={Link} to={path} aria-current={location.pathname === path ? 'page' : undefined}
              sx={{ justifyContent: 'flex-start', px: 2, py: 1.2, bgcolor: location.pathname === path ? '#e8f3f5' : undefined }}>{t(labelKey)}</Button>)}
          </Stack>
        </Box>)}
      </Box>
      <Box component="main" sx={{ flex: 1, minWidth: 0, maxWidth: 1500, p: { xs: 2, md: 4 } }}>
        {logout.error && <Alert severity="error" sx={{ mb: 2 }}>{t('errors.signOutFailed', { message: logout.error.message })}</Alert>}
        {allowed ? <Outlet context={me.data} /> : <Alert severity="error">{t('errors.noAccess')}</Alert>}
      </Box>
    </Box>
  </Box>
}
