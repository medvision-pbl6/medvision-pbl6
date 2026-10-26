import { useQuery } from '@tanstack/react-query'
import { Alert, Box, Button, Chip, Container, Paper, Skeleton, Stack, Typography } from '@mui/material'
import { Link, useParams } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import { api } from '../../services/api/client'
import type { PublicPost } from './types'
import { AmbientOrbs } from '../../components/common/LivingMotion'
import { IconArrowRight, IconHospital } from '../../components/common/MedicalIcons'
import { LanguageSwitcher } from '../../components/common/LanguageSwitcher'

export function PublicPostPage() {
  const { slug = '' } = useParams()
  const { i18n } = useTranslation()
  const english = i18n.language.startsWith('en')

  const post = useQuery({
    queryKey: ['public-post', slug],
    queryFn: () => api<PublicPost>(`/public/posts/${slug}`),
    retry: false,
  })

  if (post.isPending) {
    return (
      <Container maxWidth="md" sx={{ py: 8 }}>
        <Skeleton height={60} width="60%" sx={{ mb: 2 }} />
        <Skeleton height={280} sx={{ borderRadius: 3 }} />
        <Skeleton height={40} sx={{ mt: 3 }} />
        <Skeleton height={40} />
      </Container>
    )
  }

  if (post.isError) {
    return (
      <Container maxWidth="md" sx={{ py: 10 }}>
        <Alert severity="error" sx={{ borderRadius: 3, mb: 3 }}>
          {english ? 'This article is unavailable or has expired.' : 'Bài viết không tồn tại hoặc chưa được phát hành.'}
        </Alert>
        <Button component={Link} to="/" variant="contained" sx={{ fontWeight: 700 }}>
          {english ? 'Back to home' : 'Về trang chủ'}
        </Button>
      </Container>
    )
  }

  const title = english && post.data.title_en ? post.data.title_en : post.data.title_vi
  const body = english && post.data.body_en ? post.data.body_en : post.data.body_vi

  return (
    <Box sx={{ minHeight: '100vh', bgcolor: 'background.default', position: 'relative', overflow: 'hidden' }}>
      <AmbientOrbs />

      {/* Top sticky nav */}
      <Box
        sx={{
          bgcolor: 'rgba(255, 255, 255, 0.9)',
          backdropFilter: 'blur(16px)',
          borderBottom: '1px solid',
          borderColor: 'divider',
          py: 1.5,
          px: { xs: 2, md: 4 },
          position: 'sticky',
          top: 0,
          zIndex: 10,
        }}
      >
        <Container maxWidth="lg" sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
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
              }}
            >
              <IconHospital sx={{ fontSize: 18 }} />
            </Box>
            <Typography variant="h6" sx={{ fontWeight: 900, color: 'primary.dark', letterSpacing: 1 }}>
              MEDVISION
            </Typography>
          </Link>

          <Stack direction="row" spacing={2} sx={{ alignItems: 'center' }}>
            <LanguageSwitcher />
            <Button component={Link} to="/" variant="outlined" size="small" sx={{ fontWeight: 700, borderRadius: 2 }}>
              {english ? 'Home' : 'Trang chủ'}
            </Button>
          </Stack>
        </Container>
      </Box>

      {/* Article Content */}
      <Container maxWidth="md" sx={{ py: { xs: 4, md: 7 }, position: 'relative', zIndex: 1 }}>
        <Paper
          elevation={0}
          sx={{
            p: { xs: 3, sm: 5, md: 6 },
            borderRadius: 4,
            border: '1px solid',
            borderColor: 'divider',
            bgcolor: 'rgba(255, 255, 255, 0.96)',
            boxShadow: '0 20px 48px -12px rgba(18, 59, 93, 0.08)',
          }}
        >
          <Stack spacing={3}>
            <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: 1 }}>
              <Chip
                label={post.data.kind === 'NEWS' ? (english ? 'Hospital News' : 'Bản tin Bệnh viện') : (english ? 'Notice' : 'Thông báo')}
                color="primary"
                size="small"
                sx={{ fontWeight: 800, borderRadius: 1.5 }}
              />
              {post.data.published_at && (
                <Typography variant="caption" color="text.secondary" sx={{ fontWeight: 600 }}>
                  {new Date(post.data.published_at).toLocaleString(english ? 'en-US' : 'vi-VN')}
                </Typography>
              )}
            </Box>

            <Typography
              variant="h2"
              sx={{
                fontWeight: 800,
                color: 'primary.dark',
                fontSize: { xs: '1.75rem', sm: '2.4rem' },
                lineHeight: 1.25,
              }}
            >
              {title}
            </Typography>

            <Box sx={{ width: 60, height: 4, borderRadius: 2, bgcolor: 'primary.main' }} />

            <Typography
              sx={{
                whiteSpace: 'pre-line',
                fontSize: { xs: '1rem', sm: '1.08rem' },
                lineHeight: 1.85,
                color: 'text.primary',
              }}
            >
              {body}
            </Typography>

            <Box sx={{ pt: 4, borderTop: '1px solid', borderColor: 'divider', display: 'flex', justifyContent: 'space-between' }}>
              <Button
                component={Link}
                to="/"
                color="primary"
                sx={{ fontWeight: 700 }}
              >
                ← {english ? 'Back to homepage' : 'Quay về trang chủ'}
              </Button>

              <Button
                component={Link}
                to="/login"
                variant="contained"
                endIcon={<IconArrowRight sx={{ fontSize: 16 }} />}
                sx={{ fontWeight: 700 }}
              >
                {english ? 'Patient Portal' : 'Cổng dịch vụ y tế'}
              </Button>
            </Box>
          </Stack>
        </Paper>
      </Container>
    </Box>
  )
}

