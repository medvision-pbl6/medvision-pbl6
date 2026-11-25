import { useEffect, useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Alert, Box, Button, Card, CardContent, Chip, Dialog, DialogActions, DialogContent, DialogTitle, Grid, MenuItem, Stack, TextField, Typography } from '@mui/material'
import { api } from '../../services/api/client'
import type { HospitalProfile, PublicPost } from './types'
import type { Page } from '../../services/api/types'

const emptyProfile = { name_vi: '', name_en: '', summary_vi: '', summary_en: '', address: '', phone: '', email: '', opening_hours_vi: '', opening_hours_en: '' }
const emptyPost = { slug: '', kind: 'NEWS', title_vi: '', title_en: '', summary_vi: '', summary_en: '', body_vi: '', body_en: '', priority: 'NORMAL', expires_at: '' }

export function PublicContentAdminPage() {
  const cache = useQueryClient()
  const [profile, setProfile] = useState(emptyProfile)
  const [post, setPost] = useState(emptyPost)
  const [editingId, setEditingId] = useState<string | null>(null)
  const [preview, setPreview] = useState(false)
  const profileQuery = useQuery({ queryKey: ['admin-public-profile'], queryFn: () => api<HospitalProfile | null>('/admin/public-content/profile') })
  const posts = useQuery({ queryKey: ['admin-public-posts'], queryFn: () => api<Page<PublicPost>>('/admin/public-content/posts?page_size=100') })
  useEffect(() => { if (profileQuery.data) setProfile({ ...emptyProfile, ...profileQuery.data }) }, [profileQuery.data])

  const saveProfile = useMutation({
    mutationFn: () => api<HospitalProfile>('/admin/public-content/profile', { method: 'PUT', body: JSON.stringify(profile) }),
    onSuccess: data => { setProfile({ ...emptyProfile, ...data }); cache.invalidateQueries({ queryKey: ['public-content'] }) },
  })
  const savePost = useMutation({
    mutationFn: () => {
      const payload = { ...post, expires_at: post.expires_at ? new Date(post.expires_at).toISOString() : null }
      return api<PublicPost>(editingId ? `/admin/public-content/posts/${editingId}` : '/admin/public-content/posts', { method: editingId ? 'PUT' : 'POST', body: JSON.stringify(payload) })
    },
    onSuccess: () => { setPost(emptyPost); setEditingId(null); cache.invalidateQueries({ queryKey: ['admin-public-posts'] }); cache.invalidateQueries({ queryKey: ['public-content'] }) },
  })
  const transition = useMutation({
    mutationFn: ({ id, action }: { id: string; action: string }) => api(`/admin/public-content/posts/${id}/${action}`, { method: 'POST' }),
    onSuccess: () => { cache.invalidateQueries({ queryKey: ['admin-public-posts'] }); cache.invalidateQueries({ queryKey: ['public-content'] }) },
  })
  const edit = (row: PublicPost) => {
    setEditingId(row.id)
    setPost({ slug: row.slug, kind: row.kind, title_vi: row.title_vi, title_en: row.title_en, summary_vi: row.summary_vi, summary_en: row.summary_en, body_vi: row.body_vi, body_en: row.body_en, priority: row.priority, expires_at: row.expires_at ? row.expires_at.slice(0, 16) : '' })
    window.scrollTo({ top: 0, behavior: 'smooth' })
  }
  const error = saveProfile.error || savePost.error || transition.error

  return <Stack spacing={4}>
    <Box><Typography variant="h4" component="h1" sx={{ fontWeight: 800 }}>Nội dung website công khai</Typography><Typography color="text.secondary">Cập nhật thông tin bệnh viện, soạn bản nháp và kiểm soát thời điểm nội dung xuất hiện trên trang chủ.</Typography></Box>
    {profileQuery.isError && <Alert severity="error">Không tải được thông tin hồ sơ bệnh viện công khai.</Alert>}
    {error instanceof Error && <Alert severity="error">{error.message}</Alert>}
    <Card><CardContent><Typography variant="h6" gutterBottom>Thông tin bệnh viện</Typography><Grid container spacing={2}>
      <Grid size={{ xs: 12, md: 6 }}><TextField fullWidth label="Tên bệnh viện (VI)" value={profile.name_vi} onChange={e => setProfile({ ...profile, name_vi: e.target.value })} required /></Grid>
      <Grid size={{ xs: 12, md: 6 }}><TextField fullWidth label="Hospital name (EN)" value={profile.name_en} onChange={e => setProfile({ ...profile, name_en: e.target.value })} /></Grid>
      <Grid size={{ xs: 12, md: 6 }}><TextField fullWidth multiline minRows={3} label="Giới thiệu (VI)" value={profile.summary_vi} onChange={e => setProfile({ ...profile, summary_vi: e.target.value })} /></Grid>
      <Grid size={{ xs: 12, md: 6 }}><TextField fullWidth multiline minRows={3} label="Introduction (EN)" value={profile.summary_en} onChange={e => setProfile({ ...profile, summary_en: e.target.value })} /></Grid>
      <Grid size={{ xs: 12, md: 6 }}><TextField fullWidth label="Địa chỉ" value={profile.address} onChange={e => setProfile({ ...profile, address: e.target.value })} /></Grid>
      <Grid size={{ xs: 12, sm: 6, md: 3 }}><TextField fullWidth type="tel" autoComplete="tel" slotProps={{ htmlInput: { inputMode: 'tel' } }} label="Điện thoại" value={profile.phone} onChange={e => setProfile({ ...profile, phone: e.target.value })} /></Grid>
      <Grid size={{ xs: 12, sm: 6, md: 3 }}><TextField fullWidth type="email" spellCheck={false} label="Email" value={profile.email} onChange={e => setProfile({ ...profile, email: e.target.value })} /></Grid>
      <Grid size={{ xs: 12, md: 6 }}><TextField fullWidth label="Giờ làm việc (VI)" value={profile.opening_hours_vi} onChange={e => setProfile({ ...profile, opening_hours_vi: e.target.value })} /></Grid>
      <Grid size={{ xs: 12, md: 6 }}><TextField fullWidth label="Opening hours (EN)" value={profile.opening_hours_en} onChange={e => setProfile({ ...profile, opening_hours_en: e.target.value })} /></Grid>
    </Grid><Button variant="contained" sx={{ mt: 2 }} disabled={saveProfile.isPending || !profile.name_vi.trim()} onClick={() => saveProfile.mutate()}>Lưu thông tin</Button></CardContent></Card>

    <Card><CardContent><Typography variant="h6" gutterBottom>{editingId ? 'Chỉnh sửa nội dung' : 'Tạo nội dung mới'}</Typography><Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>Chỉ hỗ trợ văn bản thuần. Nội dung mới luôn được lưu dưới dạng bản nháp.</Typography><Grid container spacing={2}>
      <Grid size={{ xs: 12, md: 4 }}><TextField fullWidth spellCheck={false} label="Đường dẫn (slug)" value={post.slug} onChange={e => setPost({ ...post, slug: e.target.value.toLowerCase() })} helperText="Chữ thường, số và dấu gạch ngang" required /></Grid>
      <Grid size={{ xs: 6, md: 2 }}><TextField select fullWidth label="Loại" value={post.kind} onChange={e => setPost({ ...post, kind: e.target.value })}><MenuItem value="NEWS">Tin tức</MenuItem><MenuItem value="ANNOUNCEMENT">Thông báo</MenuItem></TextField></Grid>
      <Grid size={{ xs: 6, md: 2 }}><TextField select fullWidth label="Mức độ" value={post.priority} onChange={e => setPost({ ...post, priority: e.target.value })}><MenuItem value="NORMAL">Bình thường</MenuItem><MenuItem value="IMPORTANT">Quan trọng</MenuItem><MenuItem value="URGENT">Khẩn</MenuItem></TextField></Grid>
      <Grid size={{ xs: 12, md: 4 }}><TextField fullWidth type="datetime-local" label="Hết hiệu lực" value={post.expires_at} onChange={e => setPost({ ...post, expires_at: e.target.value })} slotProps={{ inputLabel: { shrink: true } }} required={post.kind === 'ANNOUNCEMENT'} /></Grid>
      <Grid size={{ xs: 12, md: 6 }}><TextField fullWidth label="Tiêu đề (VI)" value={post.title_vi} onChange={e => setPost({ ...post, title_vi: e.target.value })} required /></Grid>
      <Grid size={{ xs: 12, md: 6 }}><TextField fullWidth label="Title (EN)" value={post.title_en} onChange={e => setPost({ ...post, title_en: e.target.value })} /></Grid>
      <Grid size={{ xs: 12, md: 6 }}><TextField fullWidth multiline minRows={2} label="Tóm tắt (VI)" value={post.summary_vi} onChange={e => setPost({ ...post, summary_vi: e.target.value })} /></Grid>
      <Grid size={{ xs: 12, md: 6 }}><TextField fullWidth multiline minRows={2} label="Summary (EN)" value={post.summary_en} onChange={e => setPost({ ...post, summary_en: e.target.value })} /></Grid>
      <Grid size={{ xs: 12, md: 6 }}><TextField fullWidth multiline minRows={6} label="Nội dung (VI)" value={post.body_vi} onChange={e => setPost({ ...post, body_vi: e.target.value })} required /></Grid>
      <Grid size={{ xs: 12, md: 6 }}><TextField fullWidth multiline minRows={6} label="Content (EN)" value={post.body_en} onChange={e => setPost({ ...post, body_en: e.target.value })} /></Grid>
    </Grid><Stack direction="row" spacing={1} sx={{ mt: 2 }}><Button variant="contained" disabled={savePost.isPending || !post.slug || !post.title_vi || !post.body_vi} onClick={() => savePost.mutate()}>{editingId ? 'Lưu thay đổi' : 'Lưu bản nháp'}</Button><Button variant="outlined" disabled={!post.title_vi || !post.body_vi} onClick={() => setPreview(true)}>Xem trước</Button>{editingId && <Button onClick={() => { setEditingId(null); setPost(emptyPost) }}>Hủy chỉnh sửa</Button>}</Stack></CardContent></Card>

    <Box><Typography variant="h5" sx={{ mb: 2 }}>Tin và thông báo</Typography>{posts.isError && <Alert severity="error">Không tải được danh sách nội dung.</Alert>}{!posts.isPending && !posts.isError && posts.data?.items.length === 0 && <Alert severity="info">Chưa có nội dung. Hãy tạo bản nháp đầu tiên.</Alert>}<Stack spacing={2}>{posts.data?.items.map(row => <Card key={row.id}><CardContent><Stack direction={{ xs: 'column', md: 'row' }} spacing={2} sx={{ alignItems: { md: 'center' } }}><Box sx={{ flexGrow: 1 }}><Stack direction="row" spacing={1} sx={{ mb: 1 }}><Chip size="small" label={row.kind === 'NEWS' ? 'Tin tức' : 'Thông báo'} /><Chip size="small" color={row.status === 'PUBLISHED' ? 'success' : row.status === 'ARCHIVED' ? 'default' : 'warning'} label={{ DRAFT: 'Bản nháp', PUBLISHED: 'Đã xuất bản', ARCHIVED: 'Đã lưu trữ' }[row.status]} /></Stack><Typography variant="h6">{row.title_vi}</Typography><Typography variant="body2" color="text.secondary">/{row.slug}</Typography></Box><Stack direction="row" spacing={1} sx={{ flexWrap: 'wrap' }}><Button disabled={transition.isPending} onClick={() => edit(row)}>Sửa</Button>{row.status !== 'PUBLISHED' && row.status !== 'ARCHIVED' && <Button variant="contained" color="success" disabled={transition.isPending} onClick={() => transition.mutate({ id: row.id, action: 'publish' })}>Xuất bản</Button>}{row.status === 'PUBLISHED' && <Button variant="outlined" disabled={transition.isPending} onClick={() => transition.mutate({ id: row.id, action: 'unpublish' })}>Gỡ xuất bản</Button>}{row.status !== 'ARCHIVED' && <Button color="error" disabled={transition.isPending} onClick={() => transition.mutate({ id: row.id, action: 'archive' })}>Lưu trữ</Button>}</Stack></Stack></CardContent></Card>)}</Stack></Box>
    <Alert severity="info">Trang công khai chỉ nhận nội dung đã xuất bản và chưa hết hiệu lực. Dữ liệu lâm sàng không thuộc module này.</Alert>
    <Dialog open={preview} onClose={() => setPreview(false)} fullWidth maxWidth="md"><DialogTitle>{post.title_vi || 'Xem trước nội dung'}</DialogTitle><DialogContent><Typography color="text.secondary" sx={{ mb: 2 }}>{post.summary_vi}</Typography><Typography sx={{ whiteSpace: 'pre-line', lineHeight: 1.8 }}>{post.body_vi}</Typography></DialogContent><DialogActions><Button onClick={() => setPreview(false)}>Đóng</Button></DialogActions></Dialog>
  </Stack>
}
