import { useQuery } from '@tanstack/react-query'
import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { QRCodeSVG } from 'qrcode.react'
import { Link } from 'react-router-dom'
import {
  Alert, AppBar, Box, Button, Card, CardActionArea, CardContent, Chip, Container,
  Drawer, Grid, Skeleton, Stack, TextField, Toolbar, Typography,
} from '@mui/material'
import { LanguageSwitcher } from '../../components/common/LanguageSwitcher'
import { api } from '../../services/api/client'
import type { PublicContent, PublicPost } from './types'

const copy = {
  vi: {
    home: 'Trang chủ', about: 'Giới thiệu', departments: 'Chuyên khoa', news: 'Tin tức', guide: 'Hướng dẫn khám', contact: 'Liên hệ', login: 'Đăng nhập',
    hero: 'Chăm sóc tận tâm — Đồng hành cùng sức khỏe', fallback: 'Thông tin bệnh viện đang được cập nhật bởi quản trị viên.',
    guideTitle: 'Bắt đầu hành trình khám bệnh', guideBody: 'Đến quầy tiếp nhận để xác minh hồ sơ hoặc đăng ký người bệnh mới. Sau khi tạo ca khám, hệ thống sẽ hướng dẫn phòng và số thứ tự.',
    portal: 'Mở cổng bệnh nhân', guideAction: 'Xem hướng dẫn', departmentsTitle: 'Chuyên khoa đang hoạt động', departmentsEmpty: 'Danh sách chuyên khoa công khai đang được cập nhật.',
    latest: 'Tin tức và thông báo', latestEmpty: 'Chưa có nội dung công khai được phát hành.', read: 'Xem chi tiết', hospitalInfo: 'Thông tin bệnh viện',
    unavailable: 'Không thể tải nội dung mới. Bạn vẫn có thể đăng nhập hoặc xem hướng dẫn khám.', refreshed: 'Cập nhật', privacy: 'Nội dung công khai không chứa dữ liệu người bệnh.', menu: 'Mở menu',
    patientPortalTitle: 'Cổng thông tin bệnh nhân', patientPortalBody: 'Quét mã QR bằng điện thoại để đăng nhập, theo dõi lượt khám và xem thông tin bệnh viện cho phép cung cấp.', scanGuide: 'Dùng camera điện thoại để quét mã. Trên điện thoại đang mở trang này, hãy dùng nút đăng nhập bên dưới.', loginPatient: 'Đăng nhập bệnh nhân', address: 'Địa chỉ truy cập', qrUnavailable: 'Mã QR chỉ khả dụng khi bệnh viện cấu hình địa chỉ LAN hoặc HTTPS công khai. Bạn vẫn có thể đăng nhập trên thiết bị này.', lanGuide: 'Khi dùng bản demo LAN, hãy kết nối điện thoại cùng Wi-Fi trước khi quét.',
  },
  en: {
    home: 'Home', about: 'About', departments: 'Departments', news: 'News', guide: 'Visit guide', contact: 'Contact', login: 'Sign in',
    hero: 'Compassionate care — Supporting your health', fallback: 'Hospital information is being updated by an administrator.',
    guideTitle: 'Start your hospital visit', guideBody: 'Visit reception to verify an existing record or register a new patient. After an encounter is created, the system provides the room and queue number.',
    portal: 'Open patient portal', guideAction: 'View guide', departmentsTitle: 'Available departments', departmentsEmpty: 'The public department directory is being updated.',
    latest: 'News and announcements', latestEmpty: 'No public content has been published.', read: 'Read more', hospitalInfo: 'Hospital information',
    unavailable: 'Latest content is unavailable. You can still sign in or read the visit guide.', refreshed: 'Updated', privacy: 'Public content contains no patient data.', menu: 'Open menu',
    patientPortalTitle: 'Patient portal', patientPortalBody: 'Scan the QR code with your phone to sign in, follow your visit, and view information the hospital has chosen to provide.', scanGuide: 'Use your phone camera to scan the code. On the phone already viewing this page, use the sign-in button below.', loginPatient: 'Patient sign in', address: 'Access address', qrUnavailable: 'A QR code is available only when the hospital configures a LAN or public HTTPS address. You can still sign in on this device.', lanGuide: 'For a LAN demo, connect the phone to the same Wi-Fi network before scanning.',
  },
}

function localized(post: PublicPost, language: string) {
  const english = language.startsWith('en')
  return { title: english && post.title_en ? post.title_en : post.title_vi, summary: english && post.summary_en ? post.summary_en : post.summary_vi }
}

function configuredPatientLoginUrl(): string | null {
  const configured = import.meta.env.VITE_PUBLIC_APP_URL?.trim()
  if (!configured) return null
  try {
    const url = new URL(configured)
    if (!['http:', 'https:'].includes(url.protocol) || ['localhost', '127.0.0.1', '0.0.0.0'].includes(url.hostname)) return null
    url.pathname = '/login'; url.search = ''; url.hash = ''
    return url.toString()
  } catch {
    return null
  }
}

export function PublicHomePage() {
  const { i18n } = useTranslation()
  const language = i18n.language.startsWith('en') ? 'en' : 'vi'
  const t = copy[language]
  const patientLoginUrl = configuredPatientLoginUrl()
  const [drawer, setDrawer] = useState(false)
  const content = useQuery({ queryKey: ['public-content'], queryFn: () => api<PublicContent>('/public/content'), staleTime: 60_000, refetchOnWindowFocus: true })
  const profile = content.data?.profile
  const hospitalName = language === 'en' && profile?.name_en ? profile.name_en : profile?.name_vi || 'MEDVISION'
  const summary = language === 'en' && profile?.summary_en ? profile.summary_en : profile?.summary_vi || t.fallback
  const nav = [[t.home, '#top'], [t.about, '#about'], [t.departments, '#departments'], [t.news, '#news'], [t.guide, '#guide'], [t.contact, '#contact']]
  const activeAnnouncement = content.data?.posts.find(item => item.kind === 'ANNOUNCEMENT' && item.priority !== 'NORMAL')
  const navigation = <Stack direction={{ xs: 'column', md: 'row' }} spacing={{ xs: 1, md: 0.5 }}>
    {nav.map(([label, href]) => <Button key={href} component="a" href={href} color="inherit" onClick={() => setDrawer(false)}>{label}</Button>)}
  </Stack>

  return <Box id="top" sx={{ minHeight: '100vh', bgcolor: 'background.default' }}>
    <AppBar position="sticky" color="inherit" elevation={0} sx={{ borderBottom: '1px solid', borderColor: 'divider' }}>
      <Container maxWidth="xl"><Toolbar disableGutters sx={{ minHeight: 72 }}>
        <Typography sx={{ color: 'primary.dark', fontWeight: 900, letterSpacing: 1.5, flexGrow: { xs: 1, md: 0 }, mr: 4 }}>{hospitalName}</Typography>
        <Box sx={{ display: { xs: 'none', md: 'block' }, flexGrow: 1 }}>{navigation}</Box>
        <LanguageSwitcher />
        <Button component={Link} to="/login" variant="contained" sx={{ ml: 1 }}>{t.login}</Button>
        <Button aria-label={t.menu} onClick={() => setDrawer(true)} sx={{ display: { md: 'none' }, ml: 1, minWidth: 44, fontSize: 22 }}>☰</Button>
      </Toolbar></Container>
    </AppBar>
    <Drawer anchor="right" open={drawer} onClose={() => setDrawer(false)}><Box sx={{ width: 280, p: 3 }}>{navigation}</Box></Drawer>

    {activeAnnouncement && <Container maxWidth="lg" sx={{ pt: 2 }}><Alert severity={activeAnnouncement.priority === 'URGENT' ? 'error' : 'warning'} action={<Button component={Link} to={`/news/${activeAnnouncement.slug}`}>{t.read}</Button>}>{localized(activeAnnouncement, language).title}</Alert></Container>}

    {content.isError && <Container maxWidth="lg" sx={{ pt: 2 }}><Alert severity="warning" action={<Button onClick={() => content.refetch()}>{language === 'vi' ? 'Thử lại' : 'Retry'}</Button>}>{t.unavailable}</Alert></Container>}
    <Box component="section" sx={{ py: { xs: 6, md: 9 } }}>
      <Container maxWidth="lg"><Grid container spacing={5} sx={{ alignItems: 'center' }}>
        <Grid size={{ xs: 12, md: 6 }}><Stack spacing={3}>
          <Chip label={language === 'vi' ? 'CỔNG THÔNG TIN BỆNH VIỆN' : 'HOSPITAL INFORMATION PORTAL'} color="primary" variant="outlined" sx={{ alignSelf: 'flex-start', fontWeight: 800 }} />
          <Typography variant="h1" sx={{ fontSize: { xs: '2.25rem', md: '3.5rem' }, lineHeight: 1.12, fontWeight: 850, color: 'text.primary' }}>{t.hero}</Typography>
          {content.isPending ? <><Skeleton height={32} /><Skeleton width="70%" height={32} /></> : <Typography variant="h6" color="text.secondary" sx={{ maxWidth: 650 }}>{summary}</Typography>}
          <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2}><Button component="a" href="#guide" size="large" variant="contained">{t.guideAction}</Button><Button component={Link} to="/login" size="large" variant="outlined">{t.portal}</Button></Stack>
        </Stack></Grid>
        <Grid size={{ xs: 12, md: 6 }}><Box component="img" src="/hospital-hero.png" alt={language === 'vi' ? 'Minh họa môi trường chăm sóc y tế' : 'Healthcare environment illustration'} sx={{ width: '100%', height: { xs: 300, md: 430 }, objectFit: 'cover', borderRadius: 4, boxShadow: '0 20px 55px rgba(23,105,170,.18)' }} /></Grid>
      </Grid></Container>
    </Box>

    <Container maxWidth="lg"><Grid container spacing={2}>
      {[[t.guideTitle, t.guideBody, '#guide'], [t.departmentsTitle, t.departmentsEmpty, '#departments'], [t.latest, t.latestEmpty, '#news']].map(([title, body, href]) => <Grid key={href} size={{ xs: 12, md: 4 }}><Card sx={{ height: '100%' }}><CardActionArea component="a" href={href} sx={{ height: '100%', p: 1 }}><CardContent><Typography variant="h6" gutterBottom>{title}</Typography><Typography color="text.secondary">{body}</Typography></CardContent></CardActionArea></Card></Grid>)}
    </Grid></Container>

    <Box component="section" aria-labelledby="patient-portal-title" sx={{ py: 8 }}><Container maxWidth="lg"><Card sx={{ overflow: 'hidden', bgcolor: '#eef7f8' }}><Grid container sx={{ alignItems: 'stretch' }}>
      <Grid size={{ xs: 12, md: 7 }}><CardContent sx={{ p: { xs: 3, md: 5 } }}><Stack spacing={2}><Typography variant="overline" color="primary.main" sx={{ fontWeight: 800 }}>📱 {language === 'vi' ? 'KẾT NỐI DI ĐỘNG' : 'MOBILE ACCESS'}</Typography><Typography id="patient-portal-title" variant="h3">{t.patientPortalTitle}</Typography><Typography color="text.secondary" sx={{ fontSize: '1.1rem', maxWidth: 680 }}>{t.patientPortalBody}</Typography><Typography variant="body2" color="text.secondary">{t.scanGuide}</Typography><Button component={Link} to="/login" variant="contained" size="large" sx={{ alignSelf: 'flex-start' }}>{t.loginPatient}</Button>{patientLoginUrl ? <><Typography variant="caption" color="text.secondary">{t.address}</Typography><TextField value={patientLoginUrl} slotProps={{ input: { readOnly: true } }} sx={{ maxWidth: 560 }} /></> : <Alert severity="info">{t.qrUnavailable}</Alert>}<Typography variant="caption" color="text.secondary">{t.lanGuide}</Typography></Stack></CardContent></Grid>
      <Grid size={{ xs: 12, md: 5 }} sx={{ display: 'grid', placeItems: 'center', p: { xs: 3, md: 5 }, bgcolor: 'white' }}>{patientLoginUrl ? <Stack spacing={2} sx={{ alignItems: 'center' }}><Box sx={{ p: 2, bgcolor: 'white', border: '1px solid', borderColor: 'divider', borderRadius: 2, lineHeight: 0 }}><QRCodeSVG value={patientLoginUrl} size={208} level="M" includeMargin /></Box><Typography variant="body2" align="center" color="text.secondary">{t.loginPatient}</Typography></Stack> : <Typography align="center" color="text.secondary">{t.qrUnavailable}</Typography>}</Grid>
    </Grid></Card></Container></Box>

    <Box id="about" component="section" sx={{ py: 8 }}><Container maxWidth="lg"><Grid container spacing={4}>
      <Grid size={{ xs: 12, md: 7 }}><Typography variant="overline" color="primary.main">{t.about}</Typography><Typography variant="h3" sx={{ mb: 2 }}>{hospitalName}</Typography><Typography color="text.secondary" sx={{ whiteSpace: 'pre-line' }}>{summary}</Typography></Grid>
      <Grid id="contact" size={{ xs: 12, md: 5 }}><Card><CardContent><Typography variant="h6" gutterBottom>{t.hospitalInfo}</Typography>{profile ? <Stack spacing={1.5}><Typography><strong>{t.contact}:</strong> {profile.phone || profile.email || '—'}</Typography><Typography>{profile.address || '—'}</Typography><Typography>{(language === 'en' && profile.opening_hours_en) || profile.opening_hours_vi || '—'}</Typography></Stack> : <Typography color="text.secondary">{t.fallback}</Typography>}</CardContent></Card></Grid>
    </Grid></Container></Box>

    <Box id="departments" component="section" sx={{ py: 8, bgcolor: 'white' }}><Container maxWidth="lg"><Typography variant="h3" sx={{ mb: 3 }}>{t.departmentsTitle}</Typography><Grid container spacing={2}>{content.data?.departments.length ? content.data.departments.map((department, index) => <Grid key={index} size={{ xs: 12, sm: 6, md: 4 }}><Card variant="outlined" sx={{ boxShadow: 'none' }}><CardContent><Typography variant="h6">{language === 'en' && department.name_en ? department.name_en : department.name_vi}</Typography></CardContent></Card></Grid>) : <Grid size={12}><Alert severity="info">{t.departmentsEmpty}</Alert></Grid>}</Grid></Container></Box>

    <Box id="news" component="section" sx={{ py: 8 }}><Container maxWidth="lg"><Typography variant="h3" sx={{ mb: 3 }}>{t.latest}</Typography><Grid container spacing={3}>{content.data?.posts.length ? content.data.posts.map(post => { const text = localized(post, language); return <Grid key={post.id} size={{ xs: 12, md: 4 }}><Card sx={{ height: '100%' }}><CardContent><Stack spacing={2} sx={{ height: '100%' }}><Stack direction="row" spacing={1}><Chip size="small" color={post.kind === 'ANNOUNCEMENT' ? 'warning' : 'primary'} label={post.kind === 'ANNOUNCEMENT' ? (language === 'vi' ? 'Thông báo' : 'Announcement') : (language === 'vi' ? 'Tin tức' : 'News')} />{post.priority !== 'NORMAL' && <Chip size="small" color="error" label={post.priority} />}</Stack><Typography variant="h6">{text.title}</Typography><Typography color="text.secondary" sx={{ flexGrow: 1 }}>{text.summary}</Typography><Button component={Link} to={`/news/${post.slug}`} sx={{ alignSelf: 'flex-start' }}>{t.read}</Button></Stack></CardContent></Card></Grid> }) : <Grid size={12}><Alert severity="info">{t.latestEmpty}</Alert></Grid>}</Grid></Container></Box>

    <Box id="guide" component="section" sx={{ py: 7, bgcolor: 'primary.dark', color: 'white' }}><Container maxWidth="lg"><Typography variant="h3" sx={{ mb: 2 }}>{t.guideTitle}</Typography><Typography sx={{ maxWidth: 850, fontSize: '1.1rem', opacity: .92 }}>{t.guideBody}</Typography><Button component={Link} to="/login" variant="contained" color="secondary" sx={{ mt: 3 }}>{t.portal}</Button></Container></Box>
    <Box component="footer" sx={{ py: 4, bgcolor: '#10243b', color: 'white' }}><Container maxWidth="lg"><Stack direction={{ xs: 'column', md: 'row' }} spacing={2} sx={{ justifyContent: 'space-between' }}><Box><Typography sx={{ fontWeight: 800 }}>{hospitalName}</Typography><Typography variant="body2" sx={{ opacity: .8 }}>{t.privacy}</Typography></Box><Typography variant="body2" sx={{ opacity: .8 }}>{t.refreshed}: {content.data ? new Date(content.data.refreshed_at).toLocaleString(language === 'vi' ? 'vi-VN' : 'en-US') : '—'}</Typography></Stack></Container></Box>
  </Box>
}
