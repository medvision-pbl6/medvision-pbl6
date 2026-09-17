import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Alert, AppBar, Box, Button, CircularProgress, Stack, Toolbar, Typography } from '@mui/material'
import { Link, Navigate, Outlet, useLocation, useNavigate } from 'react-router-dom'
import { ApiError, currentUser, signOut } from '../../services/api/client'

const navigation: Record<string, [string, string][]> = {
  STAFF: [['Dashboard', '/staff/dashboard'], ['Patients', '/staff/patients'], ['Studies', '/staff/studies']],
  DOCTOR: [['Dashboard', '/doctor/dashboard'], ['Doctor worklist', '/doctor/worklist']],
  PATIENT: [['Dashboard', '/patient/dashboard'], ['My studies', '/patient/studies'], ['Released reports', '/patient/reports']],
  ADMIN: [['Dashboard', '/admin/dashboard'], ['Users', '/admin/users'], ['Roles', '/admin/roles'], ['Permissions', '/admin/permissions'], ['AI jobs', '/admin/ai-jobs'], ['Audit', '/admin/audit']],
}
export function Workspace() {
  const cache = useQueryClient(), navigate = useNavigate(), location = useLocation()
  const me = useQuery({ queryKey: ['me'], queryFn: currentUser, retry: false, staleTime: 60_000 })
  const logout = useMutation({ mutationFn: signOut, onSuccess: () => { cache.clear(); navigate('/login', { replace: true }) } })
  if (me.isPending) return <Box sx={{ p: 6 }}><CircularProgress aria-label="Loading session" /></Box>
  if (me.error instanceof ApiError && me.error.status === 401) return <Navigate to="/login" replace />
  if (me.isError) return <Alert severity="error" action={<Button onClick={() => me.refetch()}>Retry</Button>}>{me.error.message}</Alert>
  const requestedRole = location.pathname.split('/')[1]?.toUpperCase()
  const allowed = !navigation[requestedRole] || me.data.roles.includes(requestedRole)
  return <Box sx={{ minHeight: '100vh', bgcolor: 'background.default' }}>
    <AppBar position="sticky" elevation={0}><Toolbar>
      <Typography variant="h6" sx={{ flexGrow: 1, fontWeight: 800, letterSpacing: 2 }}>MEDVISION</Typography>
      <Typography sx={{ mr: 3, display: { xs: 'none', sm: 'block' } }}>{me.data.display_name}</Typography>
      <Button color="inherit" disabled={logout.isPending} onClick={() => logout.mutate()}>{logout.isPending ? 'Signing out…' : 'Sign out'}</Button>
    </Toolbar></AppBar>
    <Box sx={{ display: { md: 'flex' }, minHeight: 'calc(100vh - 64px)' }}>
      <Box component="nav" aria-label="Workspace navigation" sx={{ width: { md: 228 }, flexShrink: 0, bgcolor: 'white', borderRight: '1px solid #dde6ec', p: 2 }}>
        {me.data.roles.map(role => <Box key={role} sx={{ mb: 2 }}>
          <Typography variant="overline" color="text.secondary" sx={{ px: 1 }}>{role} workspace</Typography>
          <Stack direction={{ xs: 'row', md: 'column' }} sx={{ flexWrap: 'wrap', gap: .5 }}>
            {navigation[role]?.map(([label, path]) => <Button key={path} component={Link} to={path} aria-current={location.pathname === path ? 'page' : undefined}
              sx={{ justifyContent: 'flex-start', px: 2, py: 1.2, bgcolor: location.pathname === path ? '#e8f3f5' : undefined }}>{label}</Button>)}
          </Stack>
        </Box>)}
      </Box>
      <Box component="main" sx={{ flex: 1, minWidth: 0, maxWidth: 1500, p: { xs: 2, md: 4 } }}>
        {logout.error && <Alert severity="error" sx={{ mb: 2 }}>Sign out failed: {logout.error.message}. Please retry.</Alert>}
        {allowed ? <Outlet context={me.data} /> : <Alert severity="error">You do not have access to this workspace. Choose a page from your navigation.</Alert>}
      </Box>
    </Box>
  </Box>
}
