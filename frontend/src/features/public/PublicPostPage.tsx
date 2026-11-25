import { useMemo } from 'react'
import { useQuery } from '@tanstack/react-query'
import { Alert, Box, Button, Chip, Container, Paper, Skeleton, Stack, Typography } from '@mui/material'
import { Link, useParams } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import { api } from '../../services/api/client'
import type { PublicPost } from './types'
import { AmbientOrbs } from '../../components/common/LivingMotion'
import { IconArrowRight, IconHospital } from '../../components/common/MedicalIcons'
import { LanguageSwitcher } from '../../components/common/LanguageSwitcher'
import { SeoHead } from '../../components/common/SeoHead'

const SHOWCASE_POSTS: Record<string, PublicPost> = {
  'ai-densenet121-gradcam-xquang': {
    id: 'showcase-1',
    slug: 'ai-densenet121-gradcam-xquang',
    kind: 'NEWS',
    status: 'PUBLISHED',
    priority: 'IMPORTANT',
    published_at: '2026-10-24T08:00:00Z',
    updated_at: '2026-10-24T08:00:00Z',
    title_vi: 'Ứng dụng mô hình AI DenseNet121 & Grad-CAM trong sàng lọc sớm 14 chỉ dấu bệnh lý lồng ngực qua X-quang',
    title_en: 'Deploying DenseNet121 & Grad-CAM AI Model for Early Detection of 14 Chest X-Ray Finding Indications',
    summary_vi: 'MedVision tích hợp giải thuật học sâu DenseNet121 kết hợp bản đồ nhiệt Grad-CAM, hỗ trợ bác sĩ chẩn đoán hình ảnh rà soát xẹp phổi, tràn dịch màng phổi, viêm phổi và nốt mờ nhanh chóng và trực quan.',
    summary_en: 'MedVision integrates DenseNet121 deep neural networks with Grad-CAM heatmaps, assisting radiologists in screening atelectasis, effusion, pneumonia, and nodules with intuitive visual overlays.',
    body_vi: 'Hệ thống Chẩn đoán Hình ảnh AI tại Bệnh viện Số MedVision ứng dụng kiến trúc mạng nơ-ron tích chập sâu DenseNet121 kết hợp bản đồ chú ý thị giác Grad-CAM trực tiếp trên trình xem DICOM.\n\nToàn bộ kết quả gợi ý từ AI luôn được tách biệt minh bạch với kết luận chuyên môn của Bác sĩ Chẩn đoán hình ảnh. Bác sĩ có thể đối chiếu từng chỉ dấu bất thường, kiểm tra ngưỡng xác suất, ghi chú lâm sàng trực tiếp trên lát cắt ảnh và ký số phát hành báo cáo cho bệnh nhân.',
    body_en: 'MedVision Digital Hospital deploys DenseNet121 convolutional networks paired with Grad-CAM visual saliency maps directly inside our clinical DICOM viewer.\n\nEvery AI indication remains strictly separated from official physician diagnostic reviews. Radiologists inspect probability thresholds, annotate findings directly on frames, and digitally sign finalized reports for patients.',
  },
  'huong-dan-tra-cuu-ho-so-qr': {
    id: 'showcase-2',
    slug: 'huong-dan-tra-cuu-ho-so-qr',
    kind: 'ANNOUNCEMENT',
    status: 'PUBLISHED',
    priority: 'NORMAL',
    published_at: '2026-10-22T09:30:00Z',
    updated_at: '2026-10-22T09:30:00Z',
    title_vi: 'Hướng dẫn bệnh nhân tra cứu hồ sơ bệnh án điện tử và ảnh chụp DICOM qua mã QR',
    title_en: 'Patient Guide: Accessing Electronic Health Records & DICOM Imaging via Smart QR Code',
    summary_vi: 'Người bệnh tại MedVision chỉ cần quét mã QR cấp tại quầy tiếp đón là có thể xem trực tiếp kết quả cận lâm sàng, ảnh chụp DICOM và đơn thuốc điện tử an toàn trên di động.',
    summary_en: 'MedVision patients scan their personalized QR code to review lab diagnostics, DICOM chest images, and verified e-prescriptions safely on mobile.',
    body_vi: '1. Tại quầy Tiếp đón, nhân viên y tế khởi tạo hồ sơ bệnh nhân và cấp phiếu thông tin đăng nhập kèm mã bệnh nhân.\n\n2. Mở camera điện thoại quét mã QR tại sảnh hoặc truy cập Cổng dịch vụ bệnh nhân để đăng nhập và đổi mật khẩu bảo mật lần đầu.\n\n3. Theo dõi số thứ tự phòng khám theo thời gian thực, nhận thông báo khi đến lượt và xem toàn bộ kết quả xét nghiệm, chẩn đoán hình ảnh đã được bác sĩ ký duyệt.',
    body_en: '1. At Reception, staff register your visit and provide one-time portal credentials alongside your patient code.\n\n2. Scan the hospital portal QR code with your smartphone camera to sign in and set your private password.\n\n3. Track live room queue tickets, receive turn alerts, and access signed radiology reports and prescriptions anytime.',
  },
  'phan-luong-hang-doi-thong-minh': {
    id: 'showcase-3',
    slug: 'phan-luong-hang-doi-thong-minh',
    kind: 'NEWS',
    status: 'PUBLISHED',
    priority: 'NORMAL',
    published_at: '2026-10-20T14:15:00Z',
    updated_at: '2026-10-20T14:15:00Z',
    title_vi: 'MedVision triển khai hệ thống phân luồng hàng đợi thông minh giúp giảm 40% thời gian chờ khám',
    title_en: 'MedVision Deploys Smart Queue Orchestration Reducing Patient Waiting Time by 40%',
    summary_vi: 'Thuật toán điều phối luồng thông minh tự động chỉ dẫn người bệnh đến phòng khám có tải thấp nhất và đồng bộ trạng thái số thứ tự trực tiếp.',
    summary_en: 'Dynamic workload-balancing algorithms direct patients to available consultation rooms with live queue synchronization.',
    body_vi: 'Hệ thống điều phối hàng đợi thông minh tại MedVision kết nối đồng bộ giữa Quầy tiếp đón, Phòng khám chuyên khoa, Xét nghiệm, Chẩn đoán hình ảnh, Thu ngân và Nhà thuốc.\n\nMàn hình hiển thị tại sảnh chờ và trang Hôm nay trên điện thoại của người bệnh được cập nhật tự động mỗi vài giây, ưu tiên rõ ràng các ca cấp cứu và người cao tuổi.',
    body_en: 'MedVision smart queue orchestration connects Reception, Specialist Clinics, Lab, Radiology, Cashier, and Pharmacy in one real-time loop.\n\nWaiting-hall displays and mobile patient portals synchronize automatically every few seconds while prioritizing urgent cases and elderly patients.',
  },
}

export function PublicPostPage() {
  const { slug = '' } = useParams()
  const { i18n } = useTranslation()
  const english = i18n.language.startsWith('en')

  const post = useQuery({
    queryKey: ['public-post', slug],
    queryFn: () => api<PublicPost>(`/public/posts/${slug}`),
    retry: false,
  })

  const resolvedPost = post.data ?? (post.isError ? SHOWCASE_POSTS[slug] : undefined)

  const title = resolvedPost
    ? english && resolvedPost.title_en
      ? resolvedPost.title_en
      : resolvedPost.title_vi
    : english
      ? 'Medical News — MedVision Hospital'
      : 'Tin tức y tế — Bệnh viện Số MedVision'

  const summary = resolvedPost
    ? english && resolvedPost.summary_en
      ? resolvedPost.summary_en
      : resolvedPost.summary_vi
    : ''

  const body = resolvedPost
    ? english && resolvedPost.body_en
      ? resolvedPost.body_en
      : resolvedPost.body_vi
    : ''

  const articleSchema = useMemo(() => {
    if (!resolvedPost) return undefined
    const origin = typeof window !== 'undefined' ? window.location.origin : 'http://localhost:5173'
    return {
      '@context': 'https://schema.org',
      '@type': 'NewsArticle',
      headline: title,
      description: summary || title,
      datePublished: resolvedPost.published_at || undefined,
      inLanguage: english ? 'en' : 'vi',
      mainEntityOfPage: `${origin}/news/${slug}`,
      publisher: {
        '@type': 'Hospital',
        name: 'Bệnh viện Số MedVision',
        url: origin,
      },
    }
  }, [resolvedPost, title, summary, english, slug])

  if (post.isPending) {
    return (
      <Container maxWidth="md" sx={{ py: 8 }}>
        <SeoHead title={title} canonicalPath={`/news/${slug}`} />
        <Skeleton height={56} width="65%" sx={{ mb: 2 }} />
        <Skeleton variant="rounded" height={260} sx={{ borderRadius: 3 }} />
        <Skeleton height={32} sx={{ mt: 3 }} />
        <Skeleton height={32} width="90%" />
        <Skeleton height={32} width="75%" />
      </Container>
    )
  }

  if (!resolvedPost) {
    return (
      <Container maxWidth="md" sx={{ py: 10 }}>
        <SeoHead title={title} noindex />
        <Typography variant="h4" component="h1" sx={{ fontWeight: 800, color: 'primary.dark', mb: 2 }}>
          {title}
        </Typography>
        <Alert severity="error" sx={{ mb: 3 }}>
          {english ? 'This article is unavailable or has expired.' : 'Bài viết không tồn tại hoặc chưa được phát hành.'}
        </Alert>
        <Button component={Link} to="/" variant="contained">
          {english ? 'Back to home' : 'Về trang chủ'}
        </Button>
      </Container>
    )
  }

  return (
    <Box sx={{ minHeight: '100vh', bgcolor: 'background.default', position: 'relative', overflow: 'hidden' }}>
      <SeoHead
        title={`${title} — MedVision`}
        description={summary || title}
        canonicalPath={`/news/${slug}`}
        jsonLd={articleSchema}
      />
      <a href="#main-content" className="mv-skip-link">
        {english ? 'Skip to article content' : 'Chuyển đến nội dung bài viết'}
      </a>
      <AmbientOrbs />

      {/* Top sticky nav */}
      <Box
        component="header"
        sx={{
          bgcolor: 'rgba(255, 255, 255, 0.94)',
          backdropFilter: 'blur(16px)',
          borderBottom: '1px solid',
          borderColor: 'divider',
          py: 1.25,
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
                width: 38,
                height: 38,
                borderRadius: 2.5,
                bgcolor: 'primary.main',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                color: 'white',
              }}
            >
              <IconHospital sx={{ fontSize: 20 }} />
            </Box>
            <Typography variant="h6" component="span" sx={{ fontWeight: 800, color: 'primary.dark', letterSpacing: '0.04em' }}>
              MEDVISION
            </Typography>
          </Link>

          <Stack direction="row" spacing={1.5} sx={{ alignItems: 'center' }}>
            <LanguageSwitcher />
            <Button component={Link} to="/" variant="outlined" size="small">
              {english ? 'Home' : 'Trang chủ'}
            </Button>
          </Stack>
        </Container>
      </Box>

      {/* Article Content */}
      <Container
        component="main"
        id="main-content"
        maxWidth="md"
        sx={{ py: { xs: 4, md: 7 }, position: 'relative', zIndex: 1 }}
      >
        <Paper
          component="article"
          elevation={0}
          sx={{
            p: { xs: 3, sm: 5, md: 6 },
            borderRadius: 4,
            border: '1px solid',
            borderColor: 'divider',
            bgcolor: 'background.paper',
            boxShadow: '0 12px 36px -8px rgba(15, 52, 84, 0.08)',
          }}
        >
          <Stack spacing={3}>
            <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: 1 }}>
              <Chip
                label={resolvedPost.kind === 'NEWS' ? (english ? 'Hospital News' : 'Bản tin Bệnh viện') : (english ? 'Notice' : 'Thông báo')}
                color="primary"
                size="small"
              />
              {resolvedPost.published_at && (
                <Typography component="time" dateTime={resolvedPost.published_at} variant="caption" color="text.secondary" sx={{ fontWeight: 600 }}>
                  {new Intl.DateTimeFormat(english ? 'en-US' : 'vi-VN', { dateStyle: 'medium', timeStyle: 'short' }).format(new Date(resolvedPost.published_at))}
                </Typography>
              )}
            </Box>

            <Typography
              variant="h2"
              component="h1"
              sx={{
                fontWeight: 800,
                color: 'primary.dark',
                fontSize: { xs: '1.75rem', sm: '2.25rem' },
                lineHeight: 1.26,
              }}
            >
              {title}
            </Typography>

            {summary && (
              <Typography
                sx={{
                  fontSize: '1.0625rem',
                  fontWeight: 600,
                  color: 'text.secondary',
                  lineHeight: 1.65,
                  maxWidth: '68ch',
                }}
              >
                {summary}
              </Typography>
            )}

            <Box sx={{ width: 56, height: 3, borderRadius: 2, bgcolor: 'primary.main' }} />

            <Typography
              sx={{
                whiteSpace: 'pre-line',
                fontSize: '1.05rem',
                lineHeight: 1.8,
                color: 'text.primary',
                maxWidth: '70ch',
              }}
            >
              {body}
            </Typography>

            <Box sx={{ pt: 3.5, borderTop: '1px solid', borderColor: 'divider', display: 'flex', justifyContent: 'space-between', flexWrap: 'wrap', gap: 1.5 }}>
              <Button component={Link} to="/" color="primary">
                ← {english ? 'Back to homepage' : 'Quay về trang chủ'}
              </Button>

              <Button
                component={Link}
                to="/login"
                variant="contained"
                endIcon={<IconArrowRight sx={{ fontSize: 16 }} />}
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
