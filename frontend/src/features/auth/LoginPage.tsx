import { useState } from 'react'
import { Alert, Box, Button, Paper, Stack, TextField, Typography } from '@mui/material'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { useNavigate } from 'react-router-dom'
import { signIn } from '../../services/api/client'

export const roleHome = (roles: string[]) => roles.includes('DOCTOR') ? '/doctor/dashboard'
  : roles.includes('STAFF') ? '/staff/dashboard' : roles.includes('ADMIN') ? '/admin/dashboard' : '/patient/dashboard'

export function LoginPage() {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const queryClient = useQueryClient()
  const navigate = useNavigate()
  const login = useMutation({ mutationFn: () => signIn(email, password),
    onSuccess: user => { queryClient.clear(); queryClient.setQueryData(['me'], user); navigate(roleHome(user.roles), { replace: true }) } })
  return <Box sx={{ minHeight: '100vh', display: 'grid', placeItems: 'center', bgcolor: '#edf3f7', p: 3 }}>
    <Paper sx={{ p: 5, width: '100%', maxWidth: 420 }} elevation={0}>
      <Typography variant="overline" color="primary">MEDVISION</Typography>
      <Typography variant="h4" sx={{ mb: 1, fontWeight: 700 }}>Welcome back</Typography>
      <Typography color="text.secondary" sx={{ mb: 4 }}>Sign in to your clinical workspace.</Typography>
      <form onSubmit={event => { event.preventDefault(); login.mutate() }}>
        <Stack spacing={3}>
          <TextField label="Email" type="email" autoComplete="username" required value={email} onChange={e => setEmail(e.target.value)} />
          <TextField label="Password" type="password" autoComplete="current-password" required value={password} onChange={e => setPassword(e.target.value)} />
          {login.isError && <Alert severity="error">{login.error.message}</Alert>}
          <Button variant="contained" size="large" type="submit" disabled={login.isPending}>{login.isPending ? 'Signing in…' : 'Sign in'}</Button>
        </Stack>
      </form>
    </Paper>
  </Box>
}
