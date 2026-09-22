import { useState } from 'react'
import { Alert, Box, Button, Paper, Stack, TextField, Typography } from '@mui/material'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { useNavigate } from 'react-router-dom'
import { signIn } from '../../services/api/client'
import { useTranslation } from 'react-i18next'
import { LanguageSwitcher } from '../../components/common/LanguageSwitcher'

export const roleHome = (roles: string[]) => roles.includes('DOCTOR') ? '/doctor/dashboard'
  : roles.includes('STAFF') ? '/staff/dashboard' : roles.includes('ADMIN') ? '/admin/dashboard' : '/patient/dashboard'

export function LoginPage() {
  const { t } = useTranslation('auth')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const queryClient = useQueryClient()
  const navigate = useNavigate()
  const login = useMutation({ mutationFn: () => signIn(email, password),
    onSuccess: user => { queryClient.clear(); queryClient.setQueryData(['me'], user); navigate(roleHome(user.roles), { replace: true }) } })
  return <Box sx={{ minHeight: '100vh', display: 'grid', placeItems: 'center', bgcolor: '#edf3f7', p: 3 }}>
    <Paper sx={{ p: 5, width: '100%', maxWidth: 420 }} elevation={0}>
      <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 2 }}>
        <Typography variant="overline" color="primary">MEDVISION</Typography>
        <LanguageSwitcher />
      </Box>
      <Typography variant="h4" sx={{ mb: 1, fontWeight: 700 }}>{t('welcomeBack')}</Typography>
      <Typography color="text.secondary" sx={{ mb: 4 }}>{t('signInSubtitle')}</Typography>
      <form onSubmit={event => { event.preventDefault(); login.mutate() }}>
        <Stack spacing={3}>
          <TextField label={t('email')} type="email" autoComplete="username" required value={email} onChange={e => setEmail(e.target.value)} />
          <TextField label={t('password')} type="password" autoComplete="current-password" required value={password} onChange={e => setPassword(e.target.value)} />
          {login.isError && <Alert severity="error">{login.error.message}</Alert>}
          <Button variant="contained" size="large" type="submit" disabled={login.isPending}>{login.isPending ? t('signingIn') : t('signIn')}</Button>
        </Stack>
      </form>
    </Paper>
  </Box>
}
