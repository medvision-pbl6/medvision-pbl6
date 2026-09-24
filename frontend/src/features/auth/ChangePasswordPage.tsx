import { useMutation, useQueryClient } from '@tanstack/react-query'
import { Alert, Box, Button, Card, CardContent, Stack, TextField, Typography } from '@mui/material'
import { useNavigate } from 'react-router-dom'
import { api } from '../../services/api/client'

export function ChangePasswordPage() {
  const cache = useQueryClient(); const navigate = useNavigate()
  const change = useMutation({ mutationFn: (form: FormData) => api('/auth/change-password', {
    method: 'POST', body: JSON.stringify(Object.fromEntries(form)),
  }), onSuccess: async () => { await cache.invalidateQueries({ queryKey: ['me'] }); navigate('/patient/today', { replace: true }) } })
  return <Box sx={{ maxWidth: 520, mx: 'auto' }}><Card><CardContent><Typography variant="h4" gutterBottom>Đổi mật khẩu</Typography><Typography color="text.secondary" sx={{ mb: 3 }}>Tài khoản mới phải đổi mật khẩu tạm trước khi sử dụng hồ sơ y tế.</Typography>
    <Box component="form" onSubmit={event => { event.preventDefault(); change.mutate(new FormData(event.currentTarget)) }}><Stack spacing={2}><TextField name="current_password" type="password" label="Mật khẩu tạm" required /><TextField name="new_password" type="password" label="Mật khẩu mới (ít nhất 12 ký tự)" required slotProps={{ htmlInput: { minLength: 12 } }} />{change.error instanceof Error && <Alert severity="error">{change.error.message}</Alert>}<Button variant="contained" type="submit" disabled={change.isPending}>Đổi mật khẩu</Button></Stack></Box>
  </CardContent></Card></Box>
}
