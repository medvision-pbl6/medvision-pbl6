import { useQuery, useQueryClient } from '@tanstack/react-query'
import { Alert, AppBar, Box, Button, CircularProgress, Stack, Toolbar, Typography } from '@mui/material'
import { Link, Navigate, Outlet, useNavigate } from 'react-router-dom'
import { ApiError, currentUser, signOut } from '../../services/api/client'

export function Workspace() {
  const queryClient = useQueryClient()
  const navigate = useNavigate()
  const me = useQuery({ queryKey: ['me'], queryFn: currentUser, retry: false, staleTime: 60_000 })
  if (me.isPending) return <Box sx={{ p: 6 }}><CircularProgress aria-label="Loading session" /></Box>
  if (me.error instanceof ApiError && me.error.status === 401) return <Navigate to="/login" replace />
  if (me.isError) return <Alert severity="error" action={<Button onClick={() => me.refetch()}>Retry</Button>}>{me.error.message}</Alert>
  const roles = me.data.roles
  return <Box sx={{ minHeight: '100vh', bgcolor: '#f4f7fa' }}>
    <AppBar position="static" elevation={0} sx={{ bgcolor: '#123c50' }}><Toolbar>
      <Typography variant="h6" sx={{ flexGrow: 1, fontWeight: 700 }}>MEDVISION</Typography>
      <Typography sx={{ mr: 3 }}>{me.data.display_name} · {roles.join(', ')}</Typography>
      <Button color="inherit" onClick={async () => { await signOut(); queryClient.clear(); navigate('/login') }}>Sign out</Button>
    </Toolbar></AppBar>
    <Stack direction="row" spacing={2} sx={{ bgcolor: 'white', px: 4, py: 2, borderBottom: '1px solid #dce4eb' }}>
      {roles.includes('STAFF') && <><Button component={Link} to="/staff/patients">Patients</Button><Button component={Link} to="/staff/studies">Studies</Button></>}
      {roles.includes('DOCTOR') && <Button component={Link} to="/doctor/worklist">Doctor worklist</Button>}
      {roles.includes('PATIENT') && <><Button component={Link} to="/patient/dashboard">Dashboard</Button><Button component={Link} to="/patient/studies">My studies</Button></>}
      {roles.includes('ADMIN') && <><Button component={Link} to="/admin/dashboard">Dashboard</Button><Button component={Link} to="/admin/users">Users</Button><Button component={Link} to="/admin/roles">Roles</Button><Button component={Link} to="/admin/audit">Audit</Button></>}
    </Stack>
    <Box component="main" sx={{ maxWidth: 1440, mx: 'auto', p: { xs: 2, md: 4 } }}><Outlet context={me.data} /></Box>
  </Box>
}
