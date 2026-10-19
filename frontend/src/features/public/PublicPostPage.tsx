import { useQuery } from '@tanstack/react-query'
import { Alert, Box, Button, Container, Skeleton, Stack, Typography } from '@mui/material'
import { Link, useParams } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import { api } from '../../services/api/client'
import type { PublicPost } from './types'

export function PublicPostPage() {
  const { slug = '' } = useParams(); const { i18n } = useTranslation()
  const english = i18n.language.startsWith('en')
  const post = useQuery({ queryKey: ['public-post', slug], queryFn: () => api<PublicPost>(`/public/posts/${slug}`), retry: false })
  if (post.isPending) return <Container maxWidth="md" sx={{ py: 8 }}><Skeleton height={70} /><Skeleton height={240} /></Container>
  if (post.isError) return <Container maxWidth="md" sx={{ py: 8 }}><Alert severity="error">{english ? 'This article is unavailable.' : 'Bài viết không tồn tại hoặc chưa được phát hành.'}</Alert><Button component={Link} to="/" sx={{ mt: 2 }}>{english ? 'Back home' : 'Về trang chủ'}</Button></Container>
  const title = english && post.data.title_en ? post.data.title_en : post.data.title_vi
  const body = english && post.data.body_en ? post.data.body_en : post.data.body_vi
  return <Box sx={{ minHeight: '100vh', bgcolor: 'background.default', py: 7 }}><Container maxWidth="md"><Stack spacing={3}><Button component={Link} to="/" sx={{ alignSelf: 'flex-start' }}>← {english ? 'Back home' : 'Về trang chủ'}</Button><Typography variant="overline" color="primary">{post.data.kind === 'NEWS' ? (english ? 'News' : 'Tin tức') : (english ? 'Announcement' : 'Thông báo')}</Typography><Typography variant="h2">{title}</Typography>{post.data.published_at && <Typography color="text.secondary">{new Date(post.data.published_at).toLocaleString(english ? 'en-US' : 'vi-VN')}</Typography>}<Typography sx={{ whiteSpace: 'pre-line', fontSize: '1.075rem', lineHeight: 1.8 }}>{body}</Typography></Stack></Container></Box>
}
