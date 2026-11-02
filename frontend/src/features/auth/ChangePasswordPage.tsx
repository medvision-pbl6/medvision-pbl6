import { useMutation, useQueryClient } from '@tanstack/react-query'
import { Alert, Box, Button, Card, CardContent, Stack, TextField, Typography } from '@mui/material'
import { useNavigate } from 'react-router-dom'
import { api } from '../../services/api/client'
import { IconShield } from '../../components/common/MedicalIcons'
import { AmbientOrbs } from '../../components/common/LivingMotion'

export function ChangePasswordPage() {
  const cache = useQueryClient()
  const navigate = useNavigate()
  const change = useMutation({
    mutationFn: (form: FormData) =>
      api('/auth/change-password', {
        method: 'POST',
        body: JSON.stringify(Object.fromEntries(form)),
      }),
    onSuccess: async () => {
      await cache.invalidateQueries({ queryKey: ['me'] })
      navigate('/patient/today', { replace: true })
    },
  })

  return (
    <Box sx={{ minHeight: '80vh', display: 'flex', alignItems: 'center', justifyContent: 'center', p: { xs: 2, sm: 4 }, position: 'relative' }}>
      <AmbientOrbs />
      <Card
        sx={{
          maxWidth: 520,
          width: '100%',
          position: 'relative',
          zIndex: 2,
          p: { xs: 2, sm: 3 },
          borderRadius: 4,
          boxShadow: '0 20px 48px -12px rgba(18, 59, 93, 0.12)',
          border: '1px solid',
          borderColor: 'divider',
        }}
      >
        <CardContent>
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 1.5, mb: 2 }}>
            <Box
              sx={{
                width: 44,
                height: 44,
                borderRadius: 3,
                bgcolor: '#E7F5FF',
                color: 'primary.main',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
              }}
            >
              <IconShield sx={{ fontSize: 26 }} />
            </Box>
            <Box>
              <Typography variant="h5" sx={{ fontWeight: 800, color: 'primary.dark' }}>
                Đổi mật khẩu bảo mật
              </Typography>
              <Typography variant="caption" color="text.secondary">
                Yêu cầu cập nhật định kỳ cho tài khoản y tế
              </Typography>
            </Box>
          </Box>

          <Typography color="text.secondary" sx={{ mb: 3, fontSize: '0.95rem', lineHeight: 1.5 }}>
            Tài khoản mới hoặc mật khẩu tạm phải được thay đổi sang mật khẩu cá nhân an toàn trước khi truy cập hồ sơ bệnh án.
          </Typography>

          <Box
            component="form"
            onSubmit={(event) => {
              event.preventDefault()
              change.mutate(new FormData(event.currentTarget))
            }}
          >
            <Stack spacing={2.5}>
              <TextField
                name="current_password"
                type="password"
                label="Mật khẩu hiện tại / Mật khẩu tạm"
                required
                fullWidth
              />
              <TextField
                name="new_password"
                type="password"
                label="Mật khẩu mới (ít nhất 12 ký tự)"
                helperText="Nên kết hợp chữ hoa, chữ thường, số và ký tự đặc biệt"
                required
                fullWidth
                slotProps={{ htmlInput: { minLength: 12 } }}
              />

              {change.error instanceof Error && (
                <Alert severity="error" sx={{ borderRadius: 2 }}>
                  {change.error.message}
                </Alert>
              )}

              <Button
                variant="contained"
                size="large"
                type="submit"
                disabled={change.isPending}
                sx={{ py: 1.4, fontWeight: 700 }}
              >
                {change.isPending ? 'Đang cập nhật…' : 'Xác nhận đổi mật khẩu'}
              </Button>
            </Stack>
          </Box>
        </CardContent>
      </Card>
    </Box>
  )
}

