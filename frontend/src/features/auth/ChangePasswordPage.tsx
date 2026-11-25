import { useMutation, useQueryClient } from '@tanstack/react-query'
import { Alert, Box, Button, Card, CardContent, Stack, TextField, Typography } from '@mui/material'
import { useNavigate } from 'react-router-dom'
import { api } from '../../services/api/client'
import { defaultRouteForRoles } from '../../utils/vnMedicalValidation'
import { IconShield } from '../../components/common/MedicalIcons'
import { AmbientOrbs } from '../../components/common/LivingMotion'
import { SeoHead } from '../../components/common/SeoHead'

export function ChangePasswordPage() {
  const cache = useQueryClient()
  const navigate = useNavigate()
  const change = useMutation({
    mutationFn: async (form: FormData) => {
      await api('/auth/change-password', {
        method: 'POST',
        body: JSON.stringify(Object.fromEntries(form)),
      })
      return api<{ roles: string[] }>('/auth/me')
    },
    onSuccess: async (me) => {
      await cache.invalidateQueries({ queryKey: ['me'] })
      navigate(defaultRouteForRoles(me.roles), { replace: true })
    },
  })

  return (
    <Box sx={{ minHeight: '78vh', display: 'flex', alignItems: 'center', justifyContent: 'center', p: { xs: 2, sm: 4 }, position: 'relative' }}>
      <SeoHead title="Đổi mật khẩu bảo mật — MedVision" noindex />
      <AmbientOrbs />
      <Card
        sx={{
          maxWidth: 520,
          width: '100%',
          position: 'relative',
          zIndex: 2,
          p: { xs: 1, sm: 2 },
          borderRadius: 4,
          boxShadow: '0 16px 44px -12px rgba(15, 52, 84, 0.10)',
        }}
      >
        <CardContent>
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 1.5, mb: 2 }}>
            <Box
              sx={{
                width: 46,
                height: 46,
                borderRadius: 2.5,
                bgcolor: 'rgba(27, 110, 194, 0.10)',
                color: 'primary.main',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                flexShrink: 0,
              }}
            >
              <IconShield sx={{ fontSize: 24 }} />
            </Box>
            <Box>
              <Typography variant="h5" component="h1" sx={{ fontWeight: 800, color: 'primary.dark' }}>
                Đổi mật khẩu bảo mật
              </Typography>
              <Typography variant="caption" color="text.secondary">
                Xác thực bắt buộc đối với mật khẩu tạm
              </Typography>
            </Box>
          </Box>

          <Typography color="text.secondary" sx={{ mb: 3, fontSize: '0.975rem', lineHeight: 1.55 }}>
            Tài khoản mới cấp hoặc mật khẩu tạm phải được chuyển sang mật khẩu cá nhân an toàn trước khi xem hồ sơ bệnh án.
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
                autoComplete="current-password"
                label="Mật khẩu hiện tại / Mật khẩu tạm"
                placeholder="Nhập hoặc dán mật khẩu tạm…"
                required
                fullWidth
              />
              <TextField
                name="new_password"
                type="password"
                autoComplete="new-password"
                label="Mật khẩu mới (ít nhất 12 ký tự)"
                placeholder="Tối thiểu 12 ký tự…"
                helperText="Nên kết hợp chữ hoa, chữ thường, chữ số và ký tự đặc biệt."
                required
                fullWidth
                slotProps={{ htmlInput: { minLength: 12 } }}
              />

              {change.error instanceof Error && (
                <Alert severity="error" role="alert" aria-live="polite">
                  {change.error.message}
                </Alert>
              )}

              <Button
                variant="contained"
                size="large"
                type="submit"
                disabled={change.isPending}
                sx={{ fontWeight: 700 }}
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
