import { useQuery } from '@tanstack/react-query'
import { useEffect, useRef, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { QRCodeSVG } from 'qrcode.react'
import { Link } from 'react-router-dom'
import { motion, AnimatePresence, type Variants } from 'framer-motion'
import {
  Alert, AppBar, Box, Button, Card, CardActionArea, CardContent, Chip, Container,
  Drawer, Grid, IconButton, Stack, TextField, Toolbar, Typography,
} from '@mui/material'
import { alpha } from '@mui/material/styles'
import { LanguageSwitcher } from '../../components/common/LanguageSwitcher'
import { api, currentUser } from '../../services/api/client'
import type { PublicContent, PublicPost } from './types'
import {
  AmbientOrbs, FloatingBadge, PulseDot, StylizedEcgWave,
} from '../../components/common/LivingMotion'
import {
  IconActivity, IconBrain, IconClock, IconClose, IconFlask,
  IconHospital, IconMapPin, IconMenu, IconPhone, IconRadiology,
  IconShield, IconSparkles, IconStethoscope, IconUser,
} from '../../components/common/MedicalIcons'

// Multi-language copy strings
const copy = {
  vi: {
    home: 'Trang chủ', about: 'Giới thiệu', departments: 'Chuyên khoa', news: 'Tin tức', guide: 'Hướng dẫn khám', contact: 'Liên hệ', login: 'Đăng nhập',
    hero: 'Chăm sóc tận tâm — Đột phá công nghệ y tế số',
    heroSubtitle: 'Nền tảng bệnh viện số thế hệ mới tích hợp trí tuệ nhân tạo DenseNet121 hỗ trợ chẩn đoán hình ảnh X-quang lồng ngực và quy trình khám chữa bệnh khép kín, an toàn, minh bạch chuẩn quốc tế.',
    fallback: 'Bệnh viện Số MedVision — Tiên phong kết hợp y đức với trí tuệ nhân tạo tại Đà Nẵng.',
    guideTitle: 'Care Workflow — Bắt đầu hành trình khám bệnh',
    guideBody: 'Quy trình 4 bước tinh gọn khép kín: Tiếp đón số hóa — Khám chuyên khoa — Cận lâm sàng AI — Kết luận & Cấp thuốc. Bệnh nhân luôn chủ động theo dõi thời gian và phòng khám trên ứng dụng di động.',
    portal: 'Cổng thông tin bệnh nhân', guideAction: 'Xem quy trình 4 bước', departmentsTitle: 'Chuyên khoa đang hoạt động',
    departmentsSubtitle: 'Hệ thống chuyên khoa trọng điểm với trang thiết bị cận lâm sàng hiện đại và đội ngũ chuyên gia giàu kinh nghiệm.',
    latest: 'Tin tức và thông báo', read: 'Xem chi tiết', hospitalInfo: 'Thông tin liên hệ & Giờ làm việc',
    unavailable: 'Không thể tải nội dung mới. Bạn vẫn có thể đăng nhập hoặc xem hướng dẫn khám.', refreshed: 'Cập nhật lần cuối',
    privacy: 'Nội dung công khai tuân thủ bảo mật y tế, không chứa dữ liệu định danh người bệnh.', menu: 'Mở menu',
    patientPortalTitle: 'Cổng thông tin bệnh nhân trên di động',
    patientPortalBody: 'Quét mã QR bằng điện thoại thông minh để truy cập an toàn: theo dõi số thứ tự trực tiếp, nhận chỉ dẫn phòng khám, tra cứu kết quả xét nghiệm và ảnh chụp X-quang chuẩn DICOM.',
    scanGuide: 'Mở ứng dụng Máy ảnh trên điện thoại để quét mã QR truy cập tức thì.',
    loginPatient: 'Đăng nhập cổng bệnh nhân', address: 'Địa chỉ cổng kết nối',
    qrUnavailable: 'Mã QR hiển thị khi bệnh viện cấu hình địa chỉ mạng LAN hoặc domain công khai. Bạn vẫn có thể đăng nhập trực tiếp trên trình duyệt này.',
    lanGuide: 'Lưu ý khi dùng mạng nội bộ (LAN): Hãy kết nối điện thoại cùng mạng Wi-Fi bệnh viện trước khi quét.',
    trusted: 'Hệ thống thông tin y tế chính thức', quickAccess: 'Tiện ích truy cập nhanh',
    quickSubtitle: 'Định hướng nhanh các dịch vụ khám bệnh, tra cứu hồ sơ và trợ giúp khẩn cấp.',
    latestTitle: 'Tin tức y tế & Hoạt động bệnh viện',
    latestSubtitle: 'Thông tin y khoa chính thống, công trình nghiên cứu AI lâm sàng và thông báo mới nhất.',
    viewAll: 'Xem tất cả bài viết', published: 'Ngày đăng', pause: 'Tạm dừng', resume: 'Tiếp tục',
    patientJourney: 'Quy trình khám tinh gọn',
    patientJourneyBody: 'Tiếp đón số hóa — Khám chuyên khoa — Cận lâm sàng AI — Kết luận & Nhận thuốc tiện lợi.',
    badgeAi: 'AI DenseNet121 & CAM', badgeAiDesc: 'Hỗ trợ phát hiện 14 bất thường X-quang',
    badgeSecure: 'Bảo mật Y tế Chuẩn mực', badgeSecureDesc: 'Kiểm soát truy cập RBAC & Audit Log',
    badgeLive: 'Hàng đợi thời gian thực', badgeLiveDesc: 'Cập nhật trực tiếp số thứ tự khám',
    emergencyHotline: 'Cấp cứu 24/7', emergencySubtitle: '1900 6868 — Trực ban cấp cứu khẩn cấp', callNow: 'Gọi cấp cứu', exploreDepts: 'Khám phá các khoa',
  },
  en: {
    home: 'Home', about: 'About', departments: 'Departments', news: 'News', guide: 'Visit guide', contact: 'Contact', login: 'Sign in',
    hero: 'Compassionate Care — Advanced Digital Health Platform',
    heroSubtitle: 'Next-generation digital hospital platform powered by DenseNet121 AI for chest X-ray screening, real-time queue orchestration, and human-centered clinical workflows.',
    fallback: 'MedVision Digital Hospital — Pioneering AI-assisted medicine in Da Nang, Vietnam.',
    guideTitle: 'Care Workflow — Start your hospital journey',
    guideBody: 'Streamlined 4-step outpatient pathway: Digital Intake — Specialist Exam — AI Diagnostics — Consultation & Pharmacy. Track your queue live on your mobile device.',
    portal: 'Patient Portal', guideAction: 'View 4-step workflow', departmentsTitle: 'Active Clinical Departments',
    departmentsSubtitle: 'Core clinical specialties equipped with high-precision imaging and experienced consulting physicians.',
    latest: 'News and announcements', read: 'Read article', hospitalInfo: 'Contact & Operating Hours',
    unavailable: 'Latest content is unavailable. You can still sign in or read the visit guide.', refreshed: 'Last refreshed',
    privacy: 'Public content complies with medical privacy standards and contains zero personal identifiable data.', menu: 'Open menu',
    patientPortalTitle: 'Mobile Patient Portal & Live Queue',
    patientPortalBody: 'Scan the QR code with your mobile camera to sign in securely, track your queue position in real time, view diagnostic lab results, and inspect high-resolution DICOM images.',
    scanGuide: 'Open your smartphone camera to scan the QR code for instant access.',
    loginPatient: 'Sign in to Patient Portal', address: 'Access URL',
    qrUnavailable: 'QR code is available when a public domain or LAN origin is configured. You can still sign in directly on this device.',
    lanGuide: 'LAN note: Please ensure your phone is connected to the same hospital Wi-Fi network before scanning.',
    trusted: 'Official verified healthcare platform', quickAccess: 'Quick Services Navigation',
    quickSubtitle: 'Direct pathways to clinical care, patient services, and emergency assistance.',
    latestTitle: 'Medical News & Hospital Updates',
    latestSubtitle: 'Authoritative clinical insights, AI medical research, and official hospital announcements.',
    viewAll: 'View all news', published: 'Published', pause: 'Pause', resume: 'Resume',
    patientJourney: 'Streamlined Care Journey',
    patientJourneyBody: 'Digital Intake → Expert Consultation → AI Diagnostics → Prescription & Pharmacy.',
    badgeAi: 'DenseNet121 & Grad-CAM', badgeAiDesc: '14 thoracic finding indications',
    badgeSecure: 'Enterprise Medical Security', badgeSecureDesc: 'RBAC, encrypted sessions & audit trail',
    badgeLive: 'Real-time Smart Queue', badgeLiveDesc: 'Instant ticket updates & room routing',
    emergencyHotline: '24/7 Emergency', emergencySubtitle: '1900 6868 — Rapid emergency response', callNow: 'Call emergency', exploreDepts: 'Explore Departments',
  },
}

// Realistic clinical departments dataset
const REALISTIC_DEPARTMENTS = [
  {
    name_vi: 'Chẩn đoán hình ảnh AI',
    name_en: 'AI Radiology & Imaging',
    desc_vi: 'Sàng lọc 14 bất thường lồng ngực qua mô hình DenseNet121 & Grad-CAM, cộng hưởng từ MRI, CT xoắn ốc liều thấp.',
    desc_en: '14 thoracic condition screening via DenseNet121 & Grad-CAM, high-field MRI, and low-dose helical CT imaging.',
    doctor_vi: 'TS. BS. Trần Quốc Dũng — Trưởng khoa CĐHA',
    doctor_en: 'Dr. Tran Quoc Dung, MD, PhD — Head of Radiology',
    icon: <IconRadiology />,
    color: '#38BDF8',
    badge_vi: 'Công nghệ mũi nhọn',
    badge_en: 'AI Flagship',
  },
  {
    name_vi: 'Nội tổng quát',
    name_en: 'General Internal Medicine',
    desc_vi: 'Thăm khám toàn diện bệnh lý nội khoa, chuyển hóa, tim mạch, tiêu hóa và kiểm soát sức khỏe định kỳ.',
    desc_en: 'Comprehensive diagnostics and long-term management for metabolic, cardiovascular, and digestive health.',
    doctor_vi: 'BS. CKI. Nguyễn Lan Anh — Chuyên gia Nội khoa',
    doctor_en: 'Dr. Nguyen Lan Anh, MD — Senior Internist',
    icon: <IconStethoscope />,
    color: '#0D9488',
    badge_vi: 'Tiếp nhận thường trực',
    badge_en: 'Daily Outpatient',
  },
  {
    name_vi: 'Tim mạch & Can thiệp',
    name_en: 'Cardiology & Heart Center',
    desc_vi: 'Điện tâm đồ gắng sức, siêu âm tim Doppler màu, tầm soát xơ vữa và theo dõi rối loạn nhịp tim liên tục AI Telemetry.',
    desc_en: 'Stress ECG, color Doppler echocardiography, coronary screening, and 24h continuous AI arrhythmia telemetry.',
    doctor_vi: 'ThS. BS. Lê Hoàng Nam — Chuyên gia Tim mạch',
    doctor_en: 'Dr. Le Hoang Nam, MSc, MD — Cardiologist',
    icon: <IconActivity />,
    color: '#EC4899',
    badge_vi: 'Theo dõi liên tục',
    badge_en: 'Live Telemetry',
  },
  {
    name_vi: 'Hô hấp - Phổi',
    name_en: 'Pulmonology & Respiratory',
    desc_vi: 'Đo chức năng thông khí, tầm soát hen suyễn, bệnh phổi tắc nghẽn mạn tính (COPD) và tổn thương mô kẽ.',
    desc_en: 'Spirometry pulmonary function tests, asthma screening, COPD monitoring, and interstitial lung care.',
    doctor_vi: 'BS. CKII. Phạm Minh Tuấn — Chuyên gia Phổi',
    doctor_en: 'Dr. Pham Minh Tuan, MD — Pulmonologist',
    icon: <IconFlask />,
    color: '#818CF8',
    badge_vi: 'Chuyên sâu lồng ngực',
    badge_en: 'Thoracic Center',
  },
  {
    name_vi: 'Cấp cứu & Hồi sức tích cực',
    name_en: 'Emergency & Intensive Care (ICU)',
    desc_vi: 'Tiếp nhận cấp cứu 24/7, phân luồng tri-age tự động theo chuẩn quốc tế ESI, điều phối xe cứu thương khẩn cấp.',
    desc_en: '24/7 immediate trauma intake, automated ESI triage scoring, and ICU tele-monitoring.',
    doctor_vi: 'BS. CKI. Vũ Đình Trọng — Trưởng kíp Cấp cứu',
    doctor_en: 'Dr. Vu Dinh Trong, MD — Head of Emergency Care',
    icon: <IconHospital />,
    color: '#EF4444',
    badge_vi: 'Ưu tiên cao nhất 24/7',
    badge_en: 'Immediate Priority',
  },
]

// Realistic medical news articles
const REALISTIC_NEWS = [
  {
    id: 1,
    title_vi: 'Ứng dụng mô hình AI DenseNet121 & Grad-CAM trong sàng lọc sớm 14 bệnh lý lồng ngực qua X-quang',
    title_en: 'Deploying DenseNet121 & Grad-CAM AI Model for Early Detection of 14 Chest X-Ray Pathologies',
    summary_vi: 'MedVision chính thức vận hành giải thuật học sâu DenseNet121 kết hợp bản đồ nhiệt Grad-CAM, hỗ trợ bác sĩ chẩn đoán hình ảnh phát hiện xẹp phổi, tràn dịch màng phổi, viêm phổi và nốt mờ chỉ trong 3.2 giây với độ nhạy 98.5%.',
    summary_en: 'MedVision deploys DenseNet121 deep neural networks with Grad-CAM heatmaps, assisting radiologists in detecting atelectasis, effusion, pneumonia, and nodules in 3.2 seconds at 98.5% sensitivity.',
    category_vi: 'Công nghệ AI',
    category_en: 'AI Technology',
    image: '/news-ai-xray.png',
    published_at: '2026-10-24T08:00:00Z',
    slug: 'ai-densenet121-gradcam-xquang',
  },
  {
    id: 2,
    title_vi: 'Hướng dẫn bệnh nhân tra cứu hồ sơ bệnh án điện tử và ảnh chụp DICOM qua mã QR',
    title_en: 'Patient Guide: Accessing Electronic Health Records & DICOM Imaging via Smart QR Code',
    summary_vi: 'Không còn sổ khám giấy hay bảo quản phim X-quang dễ hỏng. Người bệnh tại MedVision chỉ cần quét mã QR cấp tại quầy tiếp đón là có thể xem trực tiếp kết quả cận lâm sàng, ảnh chụp DICOM và đơn thuốc điện tử an toàn trên di động.',
    summary_en: 'Eliminating paper records and fragile film: MedVision patients scan their personalized QR code to review lab diagnostics, DICOM chest images, and verified e-prescriptions safely on mobile.',
    category_vi: 'Hướng dẫn',
    category_en: 'Patient Guide',
    image: '/news-qr-portal.png',
    published_at: '2026-10-22T09:30:00Z',
    slug: 'huong-dan-tra-cuu-ho-so-qr',
  },
  {
    id: 3,
    title_vi: 'MedVision triển khai hệ thống phân luồng hàng đợi thông minh giúp giảm 40% thời gian chờ khám',
    title_en: 'MedVision Deploys Smart Queue Orchestration Reducing Patient Waiting Time by 40%',
    summary_vi: 'Thuật toán điều phối luồng thông minh tự động chỉ dẫn người bệnh đến phòng khám có tải thấp nhất, giảm thời gian chờ đợi trung bình dưới 15 phút tại sảnh trung tâm và đồng bộ trạng thái số thứ tự trực tiếp.',
    summary_en: 'Dynamic workload-balancing algorithms automatically direct patients to available consultation rooms, reducing average waiting times to under 15 minutes with live queue synchronization.',
    category_vi: 'Hoạt động bệnh viện',
    category_en: 'Hospital Updates',
    image: '/news-smart-queue.jpg',
    published_at: '2026-10-20T14:15:00Z',
    slug: 'phan-luong-hang-doi-thong-minh',
  },
]

// 4-step care workflow data
const CARE_STEPS = [
  {
    step: '01',
    title_vi: 'Tiếp đón số hóa',
    title_en: 'Digital Intake',
    time: '3 - 5 phút',
    summary_vi: 'Quét CCCD gắn chip hoặc mã BHYT tại Kiosk tự phục vụ / quầy tiếp nhận. Hệ thống tự động phân loại diện ưu tiên và cấp mã QR định danh kèm số thứ tự phòng khám.',
    summary_en: 'Scan your national chip ID or health insurance card at self-service kiosks. The system assigns a personalized QR token and directs you to your room.',
    badge: 'Kiosk / QR Token',
    tip_vi: 'Mẹo: Chuẩn bị sẵn CCCD hoặc ứng dụng VssID trên điện thoại để xác thực chỉ trong 30 giây.',
    tip_en: 'Tip: Have your digital ID or health card ready on your phone for 30-second verification.',
  },
  {
    step: '02',
    title_vi: 'Khám chuyên khoa',
    title_en: 'Specialist Exam',
    time: '15 - 20 phút',
    summary_vi: 'Bác sĩ chuyên khoa thăm khám lâm sàng, khai thác bệnh sử trên hồ sơ bệnh án điện tử (EMR). Cảnh báo dị ứng và tương tác thuốc được AI kích hoạt tự động.',
    summary_en: 'Specialist physicians conduct clinical examinations using integrated EMR records, with AI-driven allergy and drug contraindication alerts.',
    badge: 'EMR Tích hợp',
    tip_vi: 'Mẹo: Chia sẻ chi tiết các triệu chứng khởi phát và thuốc đang sử dụng tại nhà với bác sĩ.',
    tip_en: 'Tip: Detail your onset symptoms and any existing home medications with the physician.',
  },
  {
    step: '03',
    title_vi: 'Xét nghiệm & X-quang AI',
    title_en: 'AI Diagnostics',
    time: '10 - 15 phút',
    summary_vi: 'Chụp X-quang kỹ thuật số hoặc lấy mẫu xét nghiệm máu/nước tiểu. Mô hình DenseNet121 phân tích phim song song, hiển thị bản đồ nhiệt Grad-CAM tức thì.',
    summary_en: 'Undergo digital radiography or laboratory sampling. DenseNet121 neural models analyze scans simultaneously, rendering Grad-CAM visual heatmaps.',
    badge: 'DenseNet121 & CAM',
    tip_vi: 'Mẹo: Bạn có thể ngồi nghỉ tại sảnh; kết quả sẽ tự động đồng bộ lên ứng dụng di động ngay khi có.',
    tip_en: 'Tip: Relax in the lounge; diagnostic results synchronize to your phone portal automatically.',
  },
  {
    step: '04',
    title_vi: 'Kết luận & Cấp thuốc',
    title_en: 'Consult & Pharmacy',
    time: '5 phút',
    summary_vi: 'Bác sĩ kết luận chẩn đoán, tư vấn phác đồ điều trị và kê đơn điện tử. Thanh toán viện phí không dùng tiền mặt và nhận thuốc tại quầy dược tự động.',
    summary_en: 'Physicians finalize diagnoses, explain treatment regimens, and issue digital prescriptions. Cashless payment and automated pharmacy dispensing.',
    badge: 'Đơn thuốc điện tử',
    tip_vi: 'Mẹo: Toàn bộ đơn thuốc và lịch hẹn tái khám được lưu vĩnh viễn trên Cổng thông tin bệnh nhân.',
    tip_en: 'Tip: All e-prescriptions and follow-up reminders are permanently stored in your patient portal.',
  },
]

// Framer Motion Animation Variants for Staggered Children
const staggerContainerVariants: Variants = {
  hidden: { opacity: 0 },
  show: {
    opacity: 1,
    transition: {
      staggerChildren: 0.12,
    },
  },
}

const staggerItemVariants: Variants = {
  hidden: { opacity: 0, y: 40 },
  show: {
    opacity: 1,
    y: 0,
    transition: { duration: 0.55, ease: 'easeOut' as const },
  },
}

// Animated count-up stat component
function StatCounter({
  target,
  prefix = '',
  suffix = '',
  decimals = 0,
}: {
  target: number
  prefix?: string
  suffix?: string
  decimals?: number
}) {
  const [val, setVal] = useState(0)
  const mountedRef = useRef(false)

  useEffect(() => {
    mountedRef.current = true
    const duration = 1400
    const start = performance.now()

    const step = (now: number) => {
      if (!mountedRef.current) return
      const progress = Math.min((now - start) / duration, 1)
      const easeOut = 1 - Math.pow(1 - progress, 3)
      setVal(easeOut * target)
      if (progress < 1) {
        requestAnimationFrame(step)
      }
    }

    requestAnimationFrame(step)
    return () => {
      mountedRef.current = false
    }
  }, [target])

  return (
    <span>
      {prefix}
      {decimals > 0 ? val.toFixed(decimals) : Math.floor(val)}
      {suffix}
    </span>
  )
}

function localizedPost(post: PublicPost, language: string) {
  const english = language.startsWith('en')
  return {
    title: english && post.title_en ? post.title_en : post.title_vi,
    summary: english && post.summary_en ? post.summary_en : post.summary_vi,
  }
}

function formatPublished(value: string | null | undefined, language: string) {
  if (!value) return ''
  return new Intl.DateTimeFormat(language === 'vi' ? 'vi-VN' : 'en-US', { day: '2-digit', month: 'short', year: 'numeric' }).format(new Date(value))
}

function configuredPatientLoginUrl(): string | null {
  if (typeof window !== 'undefined') {
    const { hostname, origin } = window.location
    if (hostname && !['localhost', '127.0.0.1', '0.0.0.0'].includes(hostname)) {
      return `${origin}/login`
    }
  }
  const configured = import.meta.env.VITE_PUBLIC_APP_URL?.trim()
  if (!configured) return null
  try {
    const url = new URL(configured)
    if (!['http:', 'https:'].includes(url.protocol) || ['localhost', '127.0.0.1', '0.0.0.0'].includes(url.hostname)) return null
    url.pathname = '/login'
    url.search = ''
    url.hash = ''
    return url.toString()
  } catch {
    return null
  }
}

export function PublicHomePage() {
  const { i18n } = useTranslation()
  const language = i18n.language.startsWith('en') ? 'en' : 'vi'
  const t = copy[language]
  const patientLoginUrl = configuredPatientLoginUrl() || (typeof window !== 'undefined' ? `${window.location.origin}/login` : '/login')
  const [drawer, setDrawer] = useState(false)
  const [announcementPaused, setAnnouncementPaused] = useState(false)
  const [heroIndex, setHeroIndex] = useState(0)
  const [heroPaused, setHeroPaused] = useState(false)
  const [activeStepIndex, setActiveStepIndex] = useState(0)
  const [scrolled, setScrolled] = useState(false)

  const userQuery = useQuery({
    queryKey: ['current-user'],
    queryFn: currentUser,
    retry: false,
    staleTime: 60_000,
  })
  const user = userQuery.data

  useEffect(() => {
    const handleScroll = () => {
      setScrolled(window.scrollY > 20)
    }
    window.addEventListener('scroll', handleScroll, { passive: true })
    handleScroll()
    return () => window.removeEventListener('scroll', handleScroll)
  }, [])

  const getDashboardUrl = () => {
    if (!user) return '/login'
    if (user.roles.includes('ADMIN')) return '/admin/dashboard'
    if (user.roles.includes('DOCTOR')) return '/doctor/dashboard'
    if (user.roles.includes('PATIENT')) return '/patient/today'
    if (user.roles.includes('RECEPTIONIST')) return '/reception/dashboard'
    return '/staff/dashboard'
  }

  const content = useQuery({
    queryKey: ['public-content'],
    queryFn: () => api<PublicContent>('/public/content'),
    staleTime: 60_000,
    refetchInterval: 90_000,
    refetchIntervalInBackground: false,
    refetchOnWindowFocus: true,
  })

  const profile = content.data?.profile
  const hospitalName = language === 'en' && profile?.name_en ? profile.name_en : profile?.name_vi || 'MEDVISION DIGITAL HOSPITAL'

  const navLinks: [string, string][] = [
    [t.home, '#top'],
    [t.about, '#about'],
    [t.departments, '#departments'],
    [t.news, '#news'],
    [t.guide, '#guide'],
    [t.contact, '#contact'],
    [language === 'vi' ? 'Bảng điều khiển' : 'Dashboard', getDashboardUrl()],
  ]

  const activeAnnouncement = content.data?.posts.find(item => item.kind === 'ANNOUNCEMENT' && item.priority !== 'NORMAL')

  // Interactive Carousel Slides (with 4s auto timer)
  const heroSlides = [
    {
      image: '/hero-hospital-atrium.jpg',
      title_vi: 'Sảnh Đón Tiếp & Trung Tâm Điều Hành Số',
      title_en: 'Digital Hospital Atrium & Smart Command Center',
      desc_vi: 'Khu Y tế Kỹ thuật cao, TP. Đà Nẵng — Phân luồng hàng đợi tự động',
      desc_en: 'High-Tech Healthcare Zone, Da Nang — Real-time Queue Orchestration',
    },
    {
      image: '/news-ai-xray.png',
      title_vi: 'Trung Tâm Chẩn Đoán AI DenseNet121 & Grad-CAM',
      title_en: 'AI DenseNet121 & Grad-CAM Radiology Center',
      desc_vi: 'Hỗ trợ bác sĩ phát hiện 14 tổn thương X-quang phổi trong 3.2 giây',
      desc_en: 'Detecting 14 chest pathologies in 3.2 seconds at 98.5% sensitivity',
    },
    {
      image: '/news-qr-portal.png',
      title_vi: 'Cổng Bệnh Nhân Di Động & Check-in Mã QR',
      title_en: 'Mobile Patient Portal & Smart QR Intake',
      desc_vi: 'Tra cứu kết quả xét nghiệm, số thứ tự live và ảnh DICOM độ nét cao',
      desc_en: 'Instant lab results, live ticket tracking, and high-res DICOM viewer',
    },
  ]

  // Auto-switch carousel every 4 seconds as requested
  useEffect(() => {
    if (heroPaused || window.matchMedia('(prefers-reduced-motion: reduce)').matches) return undefined
    const interval = window.setInterval(() => {
      setHeroIndex(current => (current + 1) % heroSlides.length)
    }, 4000)
    return () => window.clearInterval(interval)
  }, [heroPaused, heroSlides.length])

  // Bento Grid Items (6 Cards)
  const quickAccess = [
    {
      icon: <IconUser fontSize="small" />,
      title: t.portal,
      body: t.patientPortalBody,
      href: '/login',
      internal: true,
      color: '#38BDF8',
      badge: 'Portal 24/7',
      isEmergency: false,
    },
    {
      icon: <IconActivity fontSize="small" />,
      title: t.patientJourney,
      body: t.patientJourneyBody,
      href: '#guide',
      color: '#10B981',
      badge: 'Workflow AI',
      isEmergency: false,
    },
    {
      icon: <IconHospital fontSize="small" />,
      title: t.departmentsTitle,
      body: language === 'vi' ? '5 chuyên khoa trọng điểm với bác sĩ chuyên môn và trang thiết bị cận lâm sàng hiện đại.' : '5 core clinical specialties with experienced physicians and AI diagnostics.',
      href: '#departments',
      color: '#06B6D4',
      badge: '5 Chuyên khoa',
      isEmergency: false,
    },
    {
      icon: <IconSparkles fontSize="small" />,
      title: t.latestTitle,
      body: language === 'vi' ? 'Cập nhật nghiên cứu AI lâm sàng, bản tin y khoa và lịch khám chuyên gia mới nhất.' : 'Latest clinical AI research, hospital news, and visiting specialist schedules.',
      href: '#news',
      color: '#818CF8',
      badge: 'Nghiên cứu & Tin tức',
      isEmergency: false,
    },
    {
      icon: <IconPhone fontSize="small" />,
      title: t.emergencyHotline,
      body: t.emergencySubtitle,
      href: 'tel:19006868',
      color: '#EF4444',
      badge: 'Hotline 1900 6868',
      isEmergency: true,
    },
    {
      icon: <IconClock fontSize="small" />,
      title: t.hospitalInfo,
      body: language === 'vi' ? 'Khám ngoại trú 07:00 - 18:00 (T2 - CN). Khu Y tế Kỹ thuật cao, TP. Đà Nẵng.' : 'Outpatient Clinic 07:00 - 18:00 (Mon - Sun). Da Nang High-Tech Medical Zone.',
      href: '#contact',
      color: '#F59E0B',
      badge: '07:00 - 18:00',
      isEmergency: false,
    },
  ]

  return (
    <Box
      id="top"
      sx={{
        minHeight: '100vh',
        bgcolor: '#070B19',
        color: '#FFFFFF',
        position: 'relative',
        overflowX: 'clip',
      }}
    >
      {/* Background Ambient Living Motion with Deep Medical Tech Theme */}
      <AmbientOrbs mode="dark" />

      {/* Fixed Navigation Header Bar: ALWAYS visible wherever the user scrolls */}
      <Box
        component="header"
        sx={{
          position: 'fixed',
          top: 0,
          left: 0,
          right: 0,
          zIndex: 1200,
          transition: 'all 240ms ease',
        }}
      >
        {/* Urgent Announcement Ticker if present */}
        {activeAnnouncement && (
          <Box
            sx={{
              bgcolor: activeAnnouncement.priority === 'URGENT' ? 'rgba(239, 68, 68, 0.95)' : 'rgba(15, 23, 42, 0.95)',
              backdropFilter: 'blur(12px)',
              color: 'white',
              py: 0.85,
              px: 2,
              position: 'relative',
              zIndex: 1100,
              borderBottom: '1px solid rgba(255,255,255,0.12)',
              boxShadow: '0 4px 20px rgba(0,0,0,0.4)',
            }}
          >
            <Container maxWidth="xl">
              <Stack direction="row" spacing={1.5} sx={{ alignItems: 'center', minHeight: 32 }}>
                <Chip
                  size="small"
                  label={activeAnnouncement.priority === 'URGENT' ? 'CẤP BÁO' : 'THÔNG BÁO'}
                  sx={{
                    bgcolor: 'rgba(255,255,255,0.22)',
                    color: 'white',
                    fontWeight: 800,
                    fontSize: '0.72rem',
                  }}
                />
                <Typography
                  variant="body2"
                  sx={{
                    flex: 1,
                    fontWeight: 600,
                    overflow: 'hidden',
                    textOverflow: 'ellipsis',
                    whiteSpace: 'nowrap',
                    opacity: announcementPaused ? 0.75 : 1,
                  }}
                >
                  {localizedPost(activeAnnouncement, language).title}
                </Typography>
                <Button
                  component={Link}
                  to={`/news/${activeAnnouncement.slug}`}
                  color="inherit"
                  size="small"
                  sx={{ minHeight: 28, px: 1.5, fontSize: '0.8rem', bgcolor: 'rgba(255,255,255,0.15)' }}
                >
                  {t.read}
                </Button>
                <Button
                  onClick={() => setAnnouncementPaused(v => !v)}
                  color="inherit"
                  size="small"
                  sx={{ minHeight: 28, px: 1, opacity: 0.8 }}
                >
                  {announcementPaused ? t.resume : t.pause}
                </Button>
              </Stack>
            </Container>
          </Box>
        )}

        {/* Top Glassmorphic Navigation Header with Animated Underline */}
        <AppBar
          position="static"
          elevation={0}
          sx={{
            bgcolor: scrolled ? 'rgba(7, 11, 25, 0.96)' : 'rgba(7, 11, 25, 0.85)',
            backdropFilter: 'blur(20px)',
            borderBottom: scrolled ? '1px solid rgba(56, 189, 248, 0.35)' : '1px solid rgba(56, 189, 248, 0.15)',
            boxShadow: scrolled
              ? '0 12px 36px rgba(0, 0, 0, 0.8), 0 0 20px rgba(56, 189, 248, 0.25)'
              : '0 4px 20px rgba(0, 0, 0, 0.4)',
            color: '#FFFFFF',
            transition: 'all 240ms ease',
          }}
        >
          <Container maxWidth="xl">
            <Toolbar disableGutters sx={{ minHeight: { xs: 68, md: 76 }, gap: 2 }}>
              {/* MedVision Brand Logo Mark */}
              <Stack direction="row" spacing={1.5} sx={{ alignItems: 'center', textDecoration: 'none', color: 'inherit' }} component="a" href="#top">
                <Box
                  sx={{
                    width: 44,
                    height: 44,
                    borderRadius: 3,
                    background: 'linear-gradient(135deg, #0284C7 0%, #0D9488 100%)',
                    display: 'grid',
                    placeItems: 'center',
                    color: '#FFFFFF',
                    boxShadow: '0 0 20px rgba(56, 189, 248, 0.45)',
                    border: '1px solid rgba(255,255,255,0.2)',
                  }}
                >
                  <IconActivity fontSize="small" />
                </Box>
                <Box>
                  <Typography sx={{ fontWeight: 850, fontSize: '1.25rem', letterSpacing: '-0.02em', color: '#FFFFFF', lineHeight: 1.1 }}>
                    MEDVISION
                  </Typography>
                  <Typography variant="caption" sx={{ fontSize: '0.68rem', fontWeight: 750, color: '#38BDF8', letterSpacing: '0.1em', display: 'block' }}>
                    DIGITAL HOSPITAL
                  </Typography>
                </Box>
              </Stack>

              {/* Desktop Navigation Links with Animated Underline */}
              <Box sx={{ display: { xs: 'none', md: 'flex' }, gap: 0.5, flexGrow: 1, ml: 4 }}>
                {navLinks.map(([label, href]) => {
                  const isAnchor = href.startsWith('#')
                  const isDashboardTab = href.includes('dashboard') || href.includes('today')
                  return (
                    <Button
                      key={href}
                      component={isAnchor ? 'a' : Link}
                      href={isAnchor ? href : undefined}
                      to={isAnchor ? undefined : href}
                      sx={{
                        color: isDashboardTab ? '#38BDF8' : '#E2E8F0',
                        fontWeight: isDashboardTab ? 800 : 650,
                        fontSize: '0.92rem',
                        px: 1.75,
                        py: 1,
                        borderRadius: 2,
                        position: 'relative',
                        overflow: 'hidden',
                        bgcolor: isDashboardTab ? 'rgba(56, 189, 248, 0.1)' : 'transparent',
                        border: isDashboardTab ? '1px solid rgba(56, 189, 248, 0.25)' : 'none',
                        '&::after': {
                          content: '""',
                          position: 'absolute',
                          bottom: 4,
                          left: '12%',
                          width: '76%',
                          height: '2px',
                          bgcolor: '#38BDF8',
                          borderRadius: 2,
                          transform: isDashboardTab ? 'scaleX(1)' : 'scaleX(0)',
                          transformOrigin: 'center',
                          transition: 'transform 260ms cubic-bezier(0.4, 0, 0.2, 1)',
                        },
                        '&:hover': {
                          color: '#38BDF8',
                          bgcolor: 'rgba(56, 189, 248, 0.12)',
                          '&::after': {
                            transform: 'scaleX(1)',
                          },
                        },
                      }}
                    >
                      {label}
                    </Button>
                  )
                })}
              </Box>

              {/* Right Action Controls */}
              <Stack direction="row" spacing={1.5} sx={{ alignItems: 'center', ml: 'auto' }}>
                <LanguageSwitcher />
                <Button
                  component={Link}
                  to={getDashboardUrl()}
                  variant="contained"
                  startIcon={user ? <IconHospital fontSize="small" /> : <IconUser fontSize="small" />}
                  sx={{
                    px: { xs: 2, sm: 2.75 },
                    py: 1.1,
                    background: 'linear-gradient(135deg, #0284C7 0%, #0D9488 100%)',
                    boxShadow: '0 0 20px rgba(56, 189, 248, 0.35)',
                    border: '1px solid rgba(255,255,255,0.2)',
                    color: '#FFFFFF',
                    fontWeight: 750,
                    whiteSpace: 'nowrap',
                    '&:hover': {
                      background: 'linear-gradient(135deg, #0369A1 0%, #0F766E 100%)',
                      boxShadow: '0 0 28px rgba(56, 189, 248, 0.55)',
                    },
                  }}
                >
                  {user
                    ? (language === 'vi' ? 'Bảng điều khiển' : 'Dashboard')
                    : (language === 'vi' ? 'Bảng điều khiển' : 'Dashboard')}
                </Button>
                <IconButton
                  aria-label={t.menu}
                  onClick={() => setDrawer(true)}
                  sx={{
                    display: { md: 'none' },
                    color: '#FFFFFF',
                    bgcolor: 'rgba(56, 189, 248, 0.12)',
                    border: '1px solid rgba(56, 189, 248, 0.25)',
                  }}
                >
                  <IconMenu />
                </IconButton>
              </Stack>
            </Toolbar>
          </Container>
        </AppBar>
      </Box>

      {/* Mobile Drawer Navigation */}
      <Drawer
        anchor="right"
        open={drawer}
        onClose={() => setDrawer(false)}
        slotProps={{
          paper: {
            sx: {
              width: 310,
              p: 3,
              bgcolor: '#0B1120',
              color: '#FFFFFF',
              borderLeft: '1px solid rgba(56, 189, 248, 0.2)',
              borderRadius: '24px 0 0 24px',
            },
          },
        }}
      >
        <Stack spacing={3}>
          <Stack direction="row" sx={{ justifyContent: 'space-between', alignItems: 'center' }}>
            <Box>
              <Typography variant="h6" sx={{ color: '#FFFFFF', fontWeight: 800 }}>
                {hospitalName}
              </Typography>
              <Typography variant="caption" sx={{ color: '#38BDF8', fontWeight: 700 }}>
                DIGITAL HOSPITAL
              </Typography>
            </Box>
            <IconButton onClick={() => setDrawer(false)} aria-label="Close menu" sx={{ color: '#FFFFFF' }}>
              <IconClose />
            </IconButton>
          </Stack>
          <Stack spacing={1}>
            {navLinks.map(([label, href]) => {
              const isAnchor = href.startsWith('#')
              return (
                <Button
                  key={href}
                  component={isAnchor ? 'a' : Link}
                  href={isAnchor ? href : undefined}
                  to={isAnchor ? undefined : href}
                  onClick={() => setDrawer(false)}
                  sx={{
                    justifyContent: 'flex-start',
                    py: 1.4,
                    px: 2,
                    borderRadius: 2,
                    color: '#E2E8F0',
                    fontWeight: 650,
                    fontSize: '1rem',
                    '&:hover': { bgcolor: 'rgba(56, 189, 248, 0.12)', color: '#38BDF8' },
                  }}
                >
                  {label}
                </Button>
              )
            })}
          </Stack>
          <Button
            component={Link}
            to={getDashboardUrl()}
            variant="contained"
            size="large"
            fullWidth
            onClick={() => setDrawer(false)}
            sx={{
              background: 'linear-gradient(135deg, #0284C7 0%, #0D9488 100%)',
              color: '#FFFFFF',
              fontWeight: 750,
            }}
          >
            {user ? (language === 'vi' ? 'Vào Bảng Điều Khiển' : 'Go to Dashboard') : (language === 'vi' ? 'Bảng điều khiển' : 'Dashboard')}
          </Button>
        </Stack>
      </Drawer>

      {/* Error Banner if API Fails */}
      {content.isError && (
        <Container maxWidth="lg" sx={{ pt: 12 }}>
          <Alert severity="warning" sx={{ bgcolor: 'rgba(245, 158, 11, 0.15)', color: '#FDE68A', border: '1px solid rgba(245, 158, 11, 0.3)' }} action={<Button color="inherit" onClick={() => content.refetch()}>{language === 'vi' ? 'Thử lại' : 'Retry'}</Button>}>
            {t.unavailable}
          </Alert>
        </Container>
      )}

      {/* Hero Section — Deep Medical Tech Living Presentation */}
      <Box
        component="section"
        aria-label="MedVision Hero"
        sx={{
          position: 'relative',
          minHeight: { xs: 680, md: 740 },
          display: 'flex',
          alignItems: 'center',
          overflow: 'hidden',
          pt: { xs: 13, md: 16 },
          pb: { xs: 8, md: 10 },
        }}
      >
        <Container maxWidth="xl" sx={{ position: 'relative', zIndex: 1 }}>
          <Grid container spacing={{ xs: 5, md: 6 }} sx={{ alignItems: 'center' }}>
            {/* Left Content Column */}
            <Grid size={{ xs: 12, md: 6, lg: 6.5 }}>
              <Stack spacing={3.5}>
                {/* Official Healthcare Trust Badge with Ping Dot & Running ECG Wave */}
                <Box sx={{ display: 'inline-flex', alignItems: 'center', gap: 2, alignSelf: 'flex-start', flexWrap: 'wrap' }}>
                  <Box
                    sx={{
                      display: 'flex',
                      alignItems: 'center',
                      gap: 1.5,
                      px: 2.2,
                      py: 0.9,
                      borderRadius: 4,
                      bgcolor: 'rgba(15, 23, 42, 0.75)',
                      backdropFilter: 'blur(16px)',
                      border: '1px solid rgba(16, 185, 129, 0.45)',
                      boxShadow: '0 0 20px rgba(16, 185, 129, 0.2)',
                    }}
                  >
                    <PulseDot color="#10B981" size={10} ping />
                    <Typography sx={{ fontSize: '0.84rem', fontWeight: 800, color: '#FFFFFF', letterSpacing: '0.02em' }}>
                      {t.trusted}
                    </Typography>
                  </Box>
                  <StylizedEcgWave
                    color="#38BDF8"
                    height={26}
                    strokeWidth={2.4}
                    sx={{ display: { xs: 'none', sm: 'block' }, maxWidth: 150 }}
                  />
                </Box>

                {/* Primary Hero Headline */}
                <Typography
                  variant="h1"
                  sx={{
                    fontSize: { xs: '2.4rem', sm: '3.4rem', lg: '4.2rem' },
                    fontWeight: 900,
                    lineHeight: 1.15,
                    letterSpacing: '-0.035em',
                    m: 0,
                  }}
                >
                  <Box
                    component="span"
                    sx={{
                      color: '#FFFFFF',
                      display: { xs: 'block', lg: 'inline' },
                      mr: { lg: 1.5 },
                      textShadow: '0 2px 20px rgba(255, 255, 255, 0.2)',
                    }}
                  >
                    {language === 'vi' ? 'Chăm sóc tận tâm —' : 'Compassionate Care —'}
                  </Box>
                  <Box
                    component="span"
                    sx={{
                      background: 'linear-gradient(90deg, #22D3EE 0%, #7DD3FC 45%, #3B82F6 100%)',
                      WebkitBackgroundClip: 'text',
                      WebkitTextFillColor: 'transparent',
                      display: { xs: 'block', lg: 'inline' },
                      filter: 'drop-shadow(0 0 35px rgba(34, 211, 238, 0.35))',
                    }}
                  >
                    {language === 'vi' ? 'Đột phá công nghệ y tế số' : 'Advanced Digital Health Platform'}
                  </Box>
                </Typography>

                {/* Hero Subtitle */}
                <Typography
                  variant="body1"
                  sx={{
                    fontSize: { xs: '1.05rem', md: '1.18rem' },
                    color: '#94A3B8',
                    lineHeight: 1.7,
                    maxWidth: 580,
                  }}
                >
                  {t.heroSubtitle}
                </Typography>

                {/* Action CTA Buttons */}
                <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2} sx={{ pt: 1 }}>
                  <Button
                    component={Link}
                    to="/login"
                    variant="contained"
                    size="large"
                    endIcon={<IconUser />}
                    sx={{
                      py: 1.6,
                      px: 3.5,
                      fontSize: '1.02rem',
                      fontWeight: 800,
                      background: 'linear-gradient(135deg, #0284C7 0%, #0D9488 100%)',
                      boxShadow: '0 0 25px rgba(56, 189, 248, 0.45)',
                      border: '1px solid rgba(255,255,255,0.25)',
                      color: '#FFFFFF',
                      '&:hover': {
                        background: 'linear-gradient(135deg, #0369A1 0%, #0F766E 100%)',
                        boxShadow: '0 0 35px rgba(56, 189, 248, 0.65)',
                        transform: 'translateY(-2px)',
                      },
                    }}
                  >
                    {t.portal}
                  </Button>
                  <Button
                    component="a"
                    href="#departments"
                    variant="outlined"
                    size="large"
                    sx={{
                      py: 1.6,
                      px: 3.2,
                      fontSize: '1.02rem',
                      fontWeight: 750,
                      color: '#38BDF8',
                      borderColor: 'rgba(56, 189, 248, 0.35)',
                      bgcolor: 'rgba(15, 23, 42, 0.55)',
                      backdropFilter: 'blur(12px)',
                      '&:hover': {
                        borderColor: '#38BDF8',
                        bgcolor: 'rgba(56, 189, 248, 0.12)',
                        transform: 'translateY(-2px)',
                      },
                    }}
                  >
                    {t.exploreDepts}
                  </Button>
                </Stack>

                {/* Operational Details (Hours, Emergency Hotline) */}
                <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2.5} sx={{ pt: 2, borderTop: '1px solid rgba(56, 189, 248, 0.15)' }}>
                  <Stack direction="row" spacing={1.5} sx={{ alignItems: 'center' }}>
                    <Box
                      sx={{
                        width: 42,
                        height: 42,
                        borderRadius: 2.5,
                        bgcolor: 'rgba(56, 189, 248, 0.15)',
                        color: '#38BDF8',
                        display: 'grid',
                        placeItems: 'center',
                        border: '1px solid rgba(56, 189, 248, 0.25)',
                      }}
                    >
                      <IconClock fontSize="small" />
                    </Box>
                    <Box>
                      <Typography variant="caption" sx={{ color: '#94A3B8', fontWeight: 700 }}>GIỜ LÀM VIỆC</Typography>
                      <Typography variant="body2" sx={{ fontWeight: 750, color: '#FFFFFF' }}>
                        {(language === 'en' && profile?.opening_hours_en) || profile?.opening_hours_vi || '07:00 - 18:00 (T2 - CN)'}
                      </Typography>
                    </Box>
                  </Stack>
                  <Stack direction="row" spacing={1.5} sx={{ alignItems: 'center' }}>
                    <Box
                      sx={{
                        width: 42,
                        height: 42,
                        borderRadius: 2.5,
                        bgcolor: 'rgba(239, 68, 68, 0.18)',
                        color: '#EF4444',
                        display: 'grid',
                        placeItems: 'center',
                        border: '1px solid rgba(239, 68, 68, 0.35)',
                        animation: 'mv-emergency-pulse 2.2s infinite ease-in-out',
                      }}
                    >
                      <IconPhone fontSize="small" />
                    </Box>
                    <Box>
                      <Typography variant="caption" sx={{ color: '#FCA5A5', fontWeight: 700 }}>CẤP CỨU 24/7</Typography>
                      <Typography variant="body2" sx={{ fontWeight: 850, color: '#F87171' }}>
                        {profile?.phone || '1900 6868'}
                      </Typography>
                    </Box>
                  </Stack>
                </Stack>
              </Stack>
            </Grid>

            {/* Right Presentation Visual Column — Interactive Carousel & 3D Floating Badges */}
            <Grid size={{ xs: 12, md: 6, lg: 5.5 }}>
              <Box sx={{ position: 'relative', width: '100%', minHeight: { xs: 380, sm: 480, md: 540 }, display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
                {/* Main Visual Frame with Glassmorphism Border & Carousel */}
                <Box
                  sx={{
                    position: 'relative',
                    width: '100%',
                    height: { xs: 340, sm: 440, md: 490 },
                    borderRadius: 6,
                    overflow: 'hidden',
                    background: 'rgba(15, 23, 42, 0.65)',
                    backdropFilter: 'blur(16px)',
                    border: '1px solid rgba(56, 189, 248, 0.3)',
                    boxShadow: '0 25px 60px -10px rgba(0, 0, 0, 0.8), 0 0 30px rgba(56, 189, 248, 0.25)',
                  }}
                >
                  {/* Rotating Image Slides with Smooth AnimatePresence */}
                  <AnimatePresence mode="wait">
                    <motion.div
                      key={heroIndex}
                      initial={{ opacity: 0, scale: 0.95 }}
                      animate={{ opacity: 1, scale: 1 }}
                      exit={{ opacity: 0, scale: 0.95 }}
                      transition={{ duration: 0.65, ease: 'easeInOut' }}
                      style={{
                        position: 'absolute',
                        inset: 0,
                        backgroundImage: `url(${heroSlides[heroIndex].image})`,
                        backgroundSize: 'cover',
                        backgroundPosition: 'center',
                        filter: 'brightness(0.92) contrast(1.06)',
                      }}
                    />
                  </AnimatePresence>

                  {/* High-Tech Gradient Overlay */}
                  <Box
                    sx={{
                      position: 'absolute',
                      inset: 0,
                      background: 'linear-gradient(180deg, rgba(7, 11, 25, 0.15) 0%, rgba(7, 11, 25, 0.65) 100%)',
                      pointerEvents: 'none',
                    }}
                  />

                  {/* Pinned Frosted Glass Bar at Bottom of Carousel Image */}
                  <Box
                    sx={{
                      position: 'absolute',
                      bottom: 0,
                      left: 0,
                      right: 0,
                      zIndex: 2,
                      bgcolor: 'rgba(7, 11, 25, 0.84)',
                      backdropFilter: 'blur(16px)',
                      borderTop: '1px solid rgba(56, 189, 248, 0.25)',
                      px: { xs: 2, sm: 3 },
                      py: 1.5,
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'space-between',
                      gap: 1.5,
                    }}
                  >
                    {/* Active Slide Caption inside Bottom Frosted Glass Bar */}
                    <Box sx={{ flex: 1, minWidth: 0 }}>
                      <Stack direction="row" spacing={1} sx={{ alignItems: 'center', mb: 0.25 }}>
                        <Chip
                          size="small"
                          label={`0${heroIndex + 1} / 0${heroSlides.length}`}
                          sx={{
                            bgcolor: 'rgba(56, 189, 248, 0.25)',
                            color: '#38BDF8',
                            fontWeight: 800,
                            fontSize: '0.7rem',
                            height: 20,
                          }}
                        />
                        <Typography
                          sx={{
                            color: '#FFFFFF',
                            fontWeight: 800,
                            fontSize: { xs: '0.88rem', sm: '1.02rem' },
                            whiteSpace: 'nowrap',
                            overflow: 'hidden',
                            textOverflow: 'ellipsis',
                          }}
                        >
                          {language === 'vi' ? heroSlides[heroIndex].title_vi : heroSlides[heroIndex].title_en}
                        </Typography>
                      </Stack>
                      <Typography
                        variant="caption"
                        sx={{
                          color: '#94A3B8',
                          fontWeight: 600,
                          display: { xs: 'none', sm: 'block' },
                          whiteSpace: 'nowrap',
                          overflow: 'hidden',
                          textOverflow: 'ellipsis',
                        }}
                      >
                        {language === 'vi' ? heroSlides[heroIndex].desc_vi : heroSlides[heroIndex].desc_en}
                      </Typography>
                    </Box>

                    {/* Carousel Controls (Play/Pause + Dot Indicators) */}
                    <Stack direction="row" spacing={0.75} sx={{ alignItems: 'center', flexShrink: 0 }}>
                      <Button
                        onClick={() => setHeroPaused(v => !v)}
                        size="small"
                        aria-label={heroPaused ? 'Resume hero rotation' : 'Pause hero rotation'}
                        sx={{
                          minWidth: 26,
                          height: 22,
                          p: 0,
                          color: '#FFFFFF',
                          fontSize: '0.72rem',
                          bgcolor: 'rgba(15, 23, 42, 0.85)',
                          border: '1px solid rgba(56, 189, 248, 0.35)',
                          borderRadius: 1.5,
                          mr: 0.25,
                        }}
                      >
                        {heroPaused ? '▶' : '⏸'}
                      </Button>
                      {heroSlides.map((slide, idx) => (
                        <Box
                          key={slide.image}
                          onClick={() => setHeroIndex(idx)}
                          sx={{
                            width: idx === heroIndex ? 20 : 7,
                            height: 7,
                            borderRadius: 4,
                            bgcolor: idx === heroIndex ? '#38BDF8' : 'rgba(255,255,255,0.4)',
                            cursor: 'pointer',
                            transition: 'all 240ms ease',
                            boxShadow: idx === heroIndex ? '0 0 10px #38BDF8' : 'none',
                          }}
                        />
                      ))}
                    </Stack>
                  </Box>
                </Box>

                {/* 3 Floating Glass Badges — Continuous Floating via framer-motion */}
                {/* Badge 1: AI DenseNet121 & CAM */}
                <motion.div
                  animate={{ y: [0, -10, 0] }}
                  transition={{ duration: 3, repeat: Infinity, ease: 'easeInOut' }}
                  style={{
                    position: 'absolute',
                    top: -14,
                    left: -26,
                    zIndex: 4,
                  }}
                >
                  <FloatingBadge
                    icon={<IconBrain fontSize="small" />}
                    title={t.badgeAi}
                    subtitle={t.badgeAiDesc}
                    dark
                    sx={{ animation: 'none' }}
                  />
                </motion.div>

                {/* Badge 2: Hàng đợi thời gian thực */}
                <motion.div
                  animate={{ y: [0, 12, 0] }}
                  transition={{ duration: 3.5, repeat: Infinity, ease: 'easeInOut', delay: 0.5 }}
                  style={{
                    position: 'absolute',
                    top: '38%',
                    right: -28,
                    zIndex: 4,
                  }}
                >
                  <FloatingBadge
                    icon={<IconActivity fontSize="small" />}
                    title={t.badgeLive}
                    subtitle={t.badgeLiveDesc}
                    dark
                    sx={{ animation: 'none' }}
                  />
                </motion.div>

                {/* Badge 3: Bảo mật Y tế Chuẩn mực — Moved cleanly outside bottom-left above bottom bar */}
                <motion.div
                  animate={{ y: [0, -8, 0] }}
                  transition={{ duration: 4, repeat: Infinity, ease: 'easeInOut', delay: 1 }}
                  style={{
                    position: 'absolute',
                    bottom: 95,
                    left: -32,
                    zIndex: 4,
                  }}
                >
                  <FloatingBadge
                    icon={<IconShield fontSize="small" />}
                    title={t.badgeSecure}
                    subtitle={t.badgeSecureDesc}
                    dark
                    sx={{ animation: 'none' }}
                  />
                </motion.div>
              </Box>
            </Grid>
          </Grid>
        </Container>
      </Box>

      {/* Bento Grid — 6 Quick Access Cards with Framer Motion Scroll Reveal & Stagger */}
      <motion.section
        initial={{ opacity: 0, y: 50 }}
        whileInView={{ opacity: 1, y: 0 }}
        viewport={{ once: false, amount: 0.2 }}
        transition={{ duration: 0.6, ease: 'easeOut' }}
        style={{ marginBottom: '6rem' }}
      >
        <Container maxWidth="xl">
          <Box sx={{ mb: 4 }}>
            <Typography variant="overline" sx={{ color: '#38BDF8', fontWeight: 850, letterSpacing: '0.12em' }}>
              {t.quickAccess}
            </Typography>
            <Typography variant="h2" sx={{ fontWeight: 850, color: '#FFFFFF' }}>
              {t.quickSubtitle}
            </Typography>
          </Box>

          <motion.div
            variants={staggerContainerVariants}
            initial="hidden"
            whileInView="show"
            viewport={{ once: false, amount: 0.2 }}
          >
            <Grid container spacing={3}>
              {quickAccess.map(item => (
                <Grid key={item.title} size={{ xs: 12, sm: 6, md: 4 }}>
                  <motion.div
                    variants={staggerItemVariants}
                    whileHover={{
                      y: -10,
                      scale: 1.02,
                      boxShadow: '0 20px 40px -15px rgba(6, 182, 212, 0.3)',
                      transition: { duration: 0.22, ease: 'easeOut' },
                    }}
                    style={{ height: '100%', borderRadius: 20 }}
                  >
                    <Card
                      sx={{
                        height: '100%',
                        bgcolor: 'rgba(15, 23, 42, 0.65)',
                        backdropFilter: 'blur(16px)',
                        borderRadius: 5,
                        border: item.isEmergency
                          ? '1.5px solid rgba(239, 68, 68, 0.6)'
                          : '1px solid rgba(56, 189, 248, 0.15)',
                        boxShadow: item.isEmergency
                          ? '0 0 24px rgba(239, 68, 68, 0.35)'
                          : '0 8px 30px rgba(0, 0, 0, 0.3)',
                        transition: 'border-color 240ms ease, box-shadow 240ms ease',
                        animation: item.isEmergency ? 'mv-emergency-pulse 2.4s infinite ease-in-out' : 'none',
                        '&:hover': {
                          borderColor: item.isEmergency ? '#EF4444' : '#38BDF8',
                          '& .arrow-icon': {
                            opacity: 1,
                            transform: 'translateX(0)',
                          },
                        },
                      }}
                    >
                      <CardActionArea
                        component={item.internal ? Link : 'a'}
                        to={item.internal ? item.href : undefined}
                        href={item.internal ? undefined : item.href}
                        sx={{
                          p: 3.5,
                          height: '100%',
                          display: 'flex',
                          flexDirection: 'column',
                          alignItems: 'flex-start',
                          justifyContent: 'space-between',
                        }}
                      >
                        <Stack spacing={2.5} sx={{ width: '100%' }}>
                          <Stack direction="row" sx={{ justifyContent: 'space-between', alignItems: 'center' }}>
                            <Box
                              sx={{
                                width: 48,
                                height: 48,
                                borderRadius: 3,
                                bgcolor: alpha(item.color, 0.16),
                                color: item.color,
                                display: 'grid',
                                placeItems: 'center',
                                boxShadow: `0 0 16px ${alpha(item.color, 0.3)}`,
                                border: `1px solid ${alpha(item.color, 0.3)}`,
                              }}
                            >
                              {item.icon}
                            </Box>
                            <Chip
                              size="small"
                              label={item.badge}
                              sx={{
                                bgcolor: alpha(item.color, 0.14),
                                color: item.color,
                                fontWeight: 800,
                                fontSize: '0.74rem',
                                border: `1px solid ${alpha(item.color, 0.25)}`,
                              }}
                            />
                          </Stack>
                          <Box>
                            <Typography variant="h5" sx={{ fontWeight: 800, color: '#FFFFFF', mb: 1 }}>
                              {item.title}
                            </Typography>
                            <Typography variant="body2" sx={{ color: '#94A3B8', lineHeight: 1.6 }}>
                              {item.body}
                            </Typography>
                          </Box>
                        </Stack>

                        {/* Hover Arrow Indicator */}
                        <Stack
                          direction="row"
                          spacing={1}
                          sx={{
                            alignItems: 'center',
                            pt: 2,
                            width: '100%',
                            color: item.color,
                            fontWeight: 750,
                            fontSize: '0.88rem',
                          }}
                        >
                          <span>{item.isEmergency ? t.callNow : t.read}</span>
                          <Box
                            className="arrow-icon"
                            sx={{
                              opacity: 0.6,
                              transform: 'translateX(-4px)',
                              transition: 'all 240ms ease',
                            }}
                          >
                            →
                          </Box>
                        </Stack>
                      </CardActionArea>
                    </Card>
                  </motion.div>
                </Grid>
              ))}
            </Grid>
          </motion.div>
        </Container>
      </motion.section>

      {/* Patient Mobile Portal & QR Code Scanner Mockup Section with Framer Motion */}
      <motion.section
        initial={{ opacity: 0, y: 50 }}
        whileInView={{ opacity: 1, y: 0 }}
        viewport={{ once: false, amount: 0.2 }}
        transition={{ duration: 0.6, ease: 'easeOut' }}
        style={{
          paddingTop: '5rem',
          paddingBottom: '5rem',
          backgroundColor: 'rgba(15, 23, 42, 0.45)',
          position: 'relative',
        }}
      >
        <Container maxWidth="xl">
          <Card
            sx={{
              borderRadius: 6,
              bgcolor: 'rgba(15, 23, 42, 0.75)',
              backdropFilter: 'blur(16px)',
              border: '1px solid rgba(56, 189, 248, 0.25)',
              boxShadow: '0 25px 60px -10px rgba(0, 0, 0, 0.65), 0 0 25px rgba(56, 189, 248, 0.15)',
              overflow: 'hidden',
            }}
          >
            <Grid container sx={{ alignItems: 'center' }}>
              {/* Left Instructions */}
              <Grid size={{ xs: 12, md: 7 }}>
                <CardContent sx={{ p: { xs: 4, sm: 6 } }}>
                  <Stack spacing={3}>
                    <Chip
                      size="small"
                      label={language === 'vi' ? 'CỔNG BỆNH NHÂN DI ĐỘNG' : 'PATIENT MOBILE PORTAL'}
                      sx={{
                        alignSelf: 'flex-start',
                        bgcolor: 'rgba(56, 189, 248, 0.18)',
                        color: '#38BDF8',
                        fontWeight: 800,
                        border: '1px solid rgba(56, 189, 248, 0.35)',
                      }}
                    />
                    <Typography variant="h2" sx={{ fontSize: { xs: '2rem', md: '2.6rem' }, fontWeight: 850, color: '#FFFFFF' }}>
                      {t.patientPortalTitle}
                    </Typography>
                    <Typography variant="body1" sx={{ color: '#94A3B8', fontSize: '1.08rem', lineHeight: 1.7 }}>
                      {t.patientPortalBody}
                    </Typography>
                    <Typography variant="body2" sx={{ color: '#E2E8F0', fontWeight: 650 }}>
                      {t.scanGuide}
                    </Typography>

                    <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2} sx={{ pt: 1 }}>
                      <Button
                        component={Link}
                        to="/login"
                        variant="contained"
                        size="large"
                        sx={{
                          px: 3.5,
                          py: 1.4,
                          fontWeight: 800,
                          background: 'linear-gradient(135deg, #0284C7 0%, #0D9488 100%)',
                          boxShadow: '0 0 20px rgba(56, 189, 248, 0.35)',
                          color: '#FFFFFF',
                        }}
                      >
                        {t.loginPatient}
                      </Button>
                      <Button
                        component="a"
                        href="#guide"
                        variant="outlined"
                        size="large"
                        sx={{
                          px: 3,
                          py: 1.4,
                          fontWeight: 700,
                          color: '#38BDF8',
                          borderColor: 'rgba(56, 189, 248, 0.3)',
                        }}
                      >
                        {t.guideAction}
                      </Button>
                    </Stack>

                    {patientLoginUrl && (
                      <Box sx={{ pt: 1 }}>
                        <Typography variant="caption" sx={{ fontWeight: 700, color: '#94A3B8', display: 'block', mb: 0.5 }}>
                          {t.address}
                        </Typography>
                        <TextField
                          value={patientLoginUrl}
                          slotProps={{ input: { readOnly: true } }}
                          size="small"
                          sx={{
                            maxWidth: 520,
                            '& .MuiInputBase-input': { color: '#E2E8F0', fontSize: '0.85rem' },
                            '& .MuiOutlinedInput-root': {
                              bgcolor: 'rgba(7, 11, 25, 0.65)',
                              borderColor: 'rgba(56, 189, 248, 0.2)',
                            },
                          }}
                        />
                        <Typography variant="caption" sx={{ color: '#64748B', display: 'block', mt: 0.5 }}>
                          {t.lanGuide}
                        </Typography>
                      </Box>
                    )}
                  </Stack>
                </CardContent>
              </Grid>

              {/* Right Phone Mockup with Laser Scanner QR Code */}
              <Grid
                size={{ xs: 12, md: 5 }}
                sx={{
                  display: 'grid',
                  placeItems: 'center',
                  p: { xs: 4, sm: 6 },
                  bgcolor: 'rgba(7, 11, 25, 0.65)',
                  minHeight: 460,
                  borderLeft: { md: '1px solid rgba(56, 189, 248, 0.15)' },
                }}
              >
                {/* Smartphone Device Mockup Frame */}
                <Box
                  sx={{
                    width: 290,
                    height: 500,
                    borderRadius: '42px',
                    border: '5px solid #1E293B',
                    boxShadow: '0 25px 60px -10px rgba(0,0,0,0.8), 0 0 35px rgba(56, 189, 248, 0.25)',
                    bgcolor: '#0B1120',
                    position: 'relative',
                    overflow: 'hidden',
                    display: 'flex',
                    flexDirection: 'column',
                    alignItems: 'center',
                    p: 2.5,
                  }}
                >
                  {/* Dynamic Island Speaker Notch */}
                  <Box
                    sx={{
                      width: 96,
                      height: 20,
                      bgcolor: '#000000',
                      borderRadius: '10px',
                      mb: 2,
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'center',
                      gap: 1,
                    }}
                  >
                    <Box sx={{ width: 8, height: 8, borderRadius: '50%', bgcolor: '#1E293B' }} />
                    <Box sx={{ width: 4, height: 4, borderRadius: '50%', bgcolor: '#0284C7' }} />
                  </Box>

                  {/* App Header Inside Phone */}
                  <Typography sx={{ fontSize: '0.75rem', fontWeight: 800, color: '#38BDF8', letterSpacing: '0.08em', mb: 0.5 }}>
                    MEDVISION SMART APP
                  </Typography>
                  <Typography sx={{ fontSize: '0.92rem', fontWeight: 800, color: '#FFFFFF', mb: 2 }}>
                    Cổng Tra Cứu Khám Bệnh
                  </Typography>

                  {/* QR Code Container with Continuous Cyan/Green Laser Scan Line */}
                  <Box
                    sx={{
                      position: 'relative',
                      p: 2,
                      bgcolor: '#FFFFFF',
                      borderRadius: 3.5,
                      boxShadow: '0 10px 30px rgba(0,0,0,0.5)',
                      lineHeight: 0,
                      overflow: 'hidden',
                      width: 200,
                      height: 200,
                      display: 'grid',
                      placeItems: 'center',
                    }}
                  >
                    <QRCodeSVG value={patientLoginUrl} size={170} level="M" />

                    {/* Continuous Laser Scanner Line Animation via framer-motion */}
                    <motion.div
                      animate={{ top: ['5%', '95%', '5%'] }}
                      transition={{ duration: 2.5, repeat: Infinity, ease: 'easeInOut' }}
                      style={{
                        position: 'absolute',
                        left: 0,
                        right: 0,
                        height: 4,
                        background: '#22d3ee',
                        boxShadow: '0 0 15px #22d3ee, 0 0 25px #06b6d4',
                        borderRadius: 2,
                        zIndex: 3,
                        pointerEvents: 'none',
                      }}
                    />
                  </Box>

                  {/* Phone Bottom Indicators */}
                  <Stack spacing={1} sx={{ mt: 2.5, width: '100%', alignItems: 'center' }}>
                    <Stack direction="row" spacing={1} sx={{ alignItems: 'center' }}>
                      <PulseDot color="#10B981" size={8} ping />
                      <Typography variant="caption" sx={{ color: '#10B981', fontWeight: 800, fontSize: '0.75rem' }}>
                        ● Sẵn sàng quét kết nối
                      </Typography>
                    </Stack>
                    <Typography variant="caption" sx={{ color: '#94A3B8', textAlign: 'center', fontSize: '0.72rem' }}>
                      Tra cứu EMR • Ảnh DICOM • Số thứ tự Live
                    </Typography>
                  </Stack>
                </Box>
              </Grid>
            </Grid>
          </Card>
        </Container>
      </motion.section>

      {/* Active Clinical Departments Section (5 Departments) with Framer Motion Scroll Reveal */}
      <motion.section
        id="departments"
        initial={{ opacity: 0, y: 50 }}
        whileInView={{ opacity: 1, y: 0 }}
        viewport={{ once: false, amount: 0.2 }}
        transition={{ duration: 0.6, ease: 'easeOut' }}
        style={{ paddingTop: '6rem', paddingBottom: '6rem' }}
      >
        <Container maxWidth="xl">
          <Stack direction={{ xs: 'column', md: 'row' }} spacing={3} sx={{ justifyContent: 'space-between', alignItems: { md: 'flex-end' }, mb: 6 }}>
            <Box>
              <Typography variant="overline" sx={{ color: '#38BDF8', fontWeight: 850, letterSpacing: '0.12em' }}>
                CLINICAL EXCELLENCE
              </Typography>
              <Typography variant="h2" sx={{ fontWeight: 850, color: '#FFFFFF' }}>
                {t.departmentsTitle}
              </Typography>
              <Typography variant="body1" sx={{ color: '#94A3B8', mt: 1, maxWidth: 600 }}>
                {t.departmentsSubtitle}
              </Typography>
            </Box>
            <Chip
              size="medium"
              label="5 Chuyên khoa trọng điểm"
              sx={{
                bgcolor: 'rgba(56, 189, 248, 0.15)',
                color: '#38BDF8',
                fontWeight: 800,
                border: '1px solid rgba(56, 189, 248, 0.3)',
                alignSelf: { xs: 'flex-start', md: 'auto' },
              }}
            />
          </Stack>

          <motion.div
            variants={staggerContainerVariants}
            initial="hidden"
            whileInView="show"
            viewport={{ once: false, amount: 0.2 }}
          >
            <Grid container spacing={3}>
              {REALISTIC_DEPARTMENTS.map(dept => (
                <Grid key={dept.name_vi} size={{ xs: 12, sm: 6, md: 4 }}>
                  <motion.div
                    variants={staggerItemVariants}
                    whileHover={{
                      y: -8,
                      scale: 1.02,
                      boxShadow: '0 20px 40px -15px rgba(56, 189, 248, 0.25)',
                      transition: { duration: 0.22, ease: 'easeOut' },
                    }}
                    style={{ height: '100%', borderRadius: 20 }}
                  >
                    <Card
                      sx={{
                        height: '100%',
                        p: 3.5,
                        borderRadius: 5,
                        bgcolor: 'rgba(15, 23, 42, 0.65)',
                        backdropFilter: 'blur(16px)',
                        border: '1px solid rgba(56, 189, 248, 0.15)',
                        boxShadow: '0 8px 30px rgba(0, 0, 0, 0.35)',
                        transition: 'border-color 240ms ease, box-shadow 240ms ease',
                        display: 'flex',
                        flexDirection: 'column',
                        justifyContent: 'space-between',
                        '&:hover': {
                          borderColor: '#38BDF8',
                        },
                      }}
                    >
                      <Box>
                        <Stack direction="row" sx={{ justifyContent: 'space-between', alignItems: 'center', mb: 2.5 }}>
                          <Box
                            sx={{
                              width: 50,
                              height: 50,
                              borderRadius: 3,
                              bgcolor: alpha(dept.color, 0.16),
                              color: dept.color,
                              display: 'grid',
                              placeItems: 'center',
                              boxShadow: `0 0 16px ${alpha(dept.color, 0.3)}`,
                              border: `1px solid ${alpha(dept.color, 0.3)}`,
                            }}
                          >
                            {dept.icon}
                          </Box>
                          <Chip
                            size="small"
                            label={language === 'vi' ? dept.badge_vi : dept.badge_en}
                            sx={{
                              bgcolor: alpha(dept.color, 0.12),
                              color: dept.color,
                              fontWeight: 800,
                              fontSize: '0.72rem',
                              border: `1px solid ${alpha(dept.color, 0.25)}`,
                            }}
                          />
                        </Stack>

                        <Typography variant="h5" sx={{ fontWeight: 800, color: '#FFFFFF', mb: 1 }}>
                          {language === 'vi' ? dept.name_vi : dept.name_en}
                        </Typography>
                        <Typography variant="body2" sx={{ color: '#94A3B8', lineHeight: 1.65, mb: 2 }}>
                          {language === 'vi' ? dept.desc_vi : dept.desc_en}
                        </Typography>
                      </Box>

                      <Box sx={{ pt: 2, borderTop: '1px solid rgba(56, 189, 248, 0.12)' }}>
                        <Typography variant="caption" sx={{ color: '#CBD5E1', fontWeight: 650, display: 'block', mb: 0.5 }}>
                          {language === 'vi' ? dept.doctor_vi : dept.doctor_en}
                        </Typography>
                        <Stack direction="row" spacing={0.75} sx={{ alignItems: 'center' }}>
                          <PulseDot color="#10B981" size={7} />
                          <Typography variant="caption" sx={{ color: '#10B981', fontWeight: 750 }}>
                            {language === 'vi' ? 'Đang tiếp nhận khám' : 'Active for Consultation'}
                          </Typography>
                        </Stack>
                      </Box>
                    </Card>
                  </motion.div>
                </Grid>
              ))}
            </Grid>
          </motion.div>
        </Container>
      </motion.section>

      {/* Hospital Updates & Medical News Section (3 Articles with Thumbnails) with Framer Motion */}
      <motion.section
        id="news"
        initial={{ opacity: 0, y: 50 }}
        whileInView={{ opacity: 1, y: 0 }}
        viewport={{ once: false, amount: 0.2 }}
        transition={{ duration: 0.6, ease: 'easeOut' }}
        style={{
          paddingTop: '6rem',
          paddingBottom: '6rem',
          backgroundColor: 'rgba(15, 23, 42, 0.55)',
          position: 'relative',
        }}
      >
        <Container maxWidth="xl">
          <Stack direction={{ xs: 'column', md: 'row' }} spacing={3} sx={{ justifyContent: 'space-between', alignItems: { md: 'flex-end' }, mb: 6 }}>
            <Box>
              <Typography variant="overline" sx={{ color: '#38BDF8', fontWeight: 850, letterSpacing: '0.12em' }}>
                HOSPITAL UPDATES & AI INSIGHTS
              </Typography>
              <Typography variant="h2" sx={{ fontWeight: 850, color: '#FFFFFF' }}>
                {t.latestTitle}
              </Typography>
              <Typography variant="body1" sx={{ color: '#94A3B8', mt: 0.5 }}>
                {t.latestSubtitle}
              </Typography>
            </Box>
            <Button
              onClick={() => content.refetch()}
              variant="outlined"
              disabled={content.isFetching}
              sx={{
                alignSelf: { xs: 'flex-start', md: 'auto' },
                color: '#38BDF8',
                borderColor: 'rgba(56, 189, 248, 0.3)',
              }}
            >
              {content.isFetching ? '…' : t.refreshed}
            </Button>
          </Stack>

          {/* 3 Realistic Articles Grid with Stagger */}
          <motion.div
            variants={staggerContainerVariants}
            initial="hidden"
            whileInView="show"
            viewport={{ once: false, amount: 0.2 }}
          >
            <Grid container spacing={3.5}>
              {/* Featured Article (Article 1 — Large Left Card) */}
              <Grid size={{ xs: 12, lg: 7 }}>
                <motion.div
                  variants={staggerItemVariants}
                  whileHover={{
                    y: -8,
                    scale: 1.015,
                    boxShadow: '0 25px 60px -8px rgba(56, 189, 248, 0.3)',
                    transition: { duration: 0.22, ease: 'easeOut' },
                  }}
                  style={{ height: '100%', borderRadius: 24 }}
                >
                  <Card
                    sx={{
                      height: '100%',
                      borderRadius: 6,
                      bgcolor: 'rgba(15, 23, 42, 0.75)',
                      backdropFilter: 'blur(16px)',
                      border: '1px solid rgba(56, 189, 248, 0.25)',
                      boxShadow: '0 20px 50px rgba(0, 0, 0, 0.65)',
                      overflow: 'hidden',
                      display: 'flex',
                      flexDirection: 'column',
                      transition: 'border-color 240ms ease, box-shadow 240ms ease',
                      '&:hover': {
                        borderColor: '#38BDF8',
                      },
                    }}
                  >
                    {/* Article Image Thumbnail */}
                    <Box
                      sx={{
                        height: { xs: 240, sm: 300 },
                        backgroundImage: `url(${REALISTIC_NEWS[0].image})`,
                        backgroundSize: 'cover',
                        backgroundPosition: 'center',
                        position: 'relative',
                      }}
                    >
                      <Box sx={{ position: 'absolute', inset: 0, background: 'linear-gradient(180deg, transparent 40%, rgba(15,23,42,0.95) 100%)' }} />
                      <Chip
                        size="small"
                        label={language === 'vi' ? REALISTIC_NEWS[0].category_vi : REALISTIC_NEWS[0].category_en}
                        sx={{
                          position: 'absolute',
                          top: 18,
                          left: 20,
                          bgcolor: 'rgba(56, 189, 248, 0.9)',
                          color: '#070B19',
                          fontWeight: 850,
                          fontSize: '0.75rem',
                        }}
                      />
                    </Box>

                    <CardContent sx={{ p: { xs: 3.5, sm: 4.5 }, flexGrow: 1, display: 'flex', flexDirection: 'column', justifyContent: 'space-between' }}>
                      <Box>
                        <Typography variant="caption" sx={{ color: '#94A3B8', fontWeight: 600, display: 'block', mb: 1 }}>
                          {t.published}: {formatPublished(REALISTIC_NEWS[0].published_at, language)}
                        </Typography>
                        <Typography variant="h4" sx={{ color: '#FFFFFF', fontWeight: 850, mb: 2, lineHeight: 1.3 }}>
                          {language === 'vi' ? REALISTIC_NEWS[0].title_vi : REALISTIC_NEWS[0].title_en}
                        </Typography>
                        <Typography sx={{ color: '#94A3B8', fontSize: '1.02rem', lineHeight: 1.7 }}>
                          {language === 'vi' ? REALISTIC_NEWS[0].summary_vi : REALISTIC_NEWS[0].summary_en}
                        </Typography>
                      </Box>

                      <Box sx={{ pt: 3 }}>
                        <Button
                          component={Link}
                          to={`/news/${REALISTIC_NEWS[0].slug}`}
                          variant="contained"
                          sx={{
                            background: 'linear-gradient(135deg, #0284C7 0%, #0D9488 100%)',
                            color: '#FFFFFF',
                            fontWeight: 750,
                            px: 3,
                            boxShadow: '0 0 16px rgba(56, 189, 248, 0.3)',
                          }}
                        >
                          {t.read} →
                        </Button>
                      </Box>
                    </CardContent>
                  </Card>
                </motion.div>
              </Grid>

              {/* 2 Secondary Articles Stack (Right Column) */}
              <Grid size={{ xs: 12, lg: 5 }}>
                <Stack spacing={3.5} sx={{ height: '100%' }}>
                  {REALISTIC_NEWS.slice(1, 3).map(post => (
                    <motion.div
                      key={post.id}
                      variants={staggerItemVariants}
                      whileHover={{
                        y: -6,
                        scale: 1.015,
                        boxShadow: '0 20px 40px -15px rgba(6, 182, 212, 0.3)',
                        transition: { duration: 0.22, ease: 'easeOut' },
                      }}
                      style={{ flex: 1, borderRadius: 20 }}
                    >
                      <Card
                        sx={{
                          height: '100%',
                          borderRadius: 5,
                          bgcolor: 'rgba(15, 23, 42, 0.75)',
                          backdropFilter: 'blur(16px)',
                          border: '1px solid rgba(56, 189, 248, 0.15)',
                          boxShadow: '0 8px 30px rgba(0, 0, 0, 0.35)',
                          overflow: 'hidden',
                          display: 'flex',
                          flexDirection: { xs: 'column', sm: 'row' },
                          transition: 'border-color 240ms ease',
                          '&:hover': {
                            borderColor: '#38BDF8',
                          },
                        }}
                      >
                        {/* Thumbnail Image */}
                        <Box
                          sx={{
                            width: { xs: '100%', sm: 160 },
                            minHeight: { xs: 160, sm: 'auto' },
                            backgroundImage: `url(${post.image})`,
                            backgroundSize: 'cover',
                            backgroundPosition: 'center',
                            flexShrink: 0,
                          }}
                        />

                        <CardContent sx={{ p: 3, flexGrow: 1, display: 'flex', flexDirection: 'column', justifyContent: 'space-between' }}>
                          <Box>
                            <Stack direction="row" sx={{ justifyContent: 'space-between', alignItems: 'center', mb: 1 }}>
                              <Chip
                                size="small"
                                label={language === 'vi' ? post.category_vi : post.category_en}
                                sx={{
                                  bgcolor: 'rgba(56, 189, 248, 0.16)',
                                  color: '#38BDF8',
                                  fontWeight: 800,
                                  fontSize: '0.72rem',
                                }}
                              />
                              <Typography variant="caption" sx={{ color: '#94A3B8' }}>
                                {formatPublished(post.published_at, language)}
                              </Typography>
                            </Stack>
                            <Typography variant="h6" sx={{ fontWeight: 800, color: '#FFFFFF', mb: 1, lineHeight: 1.35 }}>
                              {language === 'vi' ? post.title_vi : post.title_en}
                            </Typography>
                            <Typography
                              variant="body2"
                              sx={{
                                color: '#94A3B8',
                                lineHeight: 1.6,
                                display: '-webkit-box',
                                WebkitLineClamp: 2,
                                WebkitBoxOrient: 'vertical',
                                overflow: 'hidden',
                              }}
                            >
                              {language === 'vi' ? post.summary_vi : post.summary_en}
                            </Typography>
                          </Box>

                          <Button
                            component={Link}
                            to={`/news/${post.slug}`}
                            sx={{ alignSelf: 'flex-start', px: 0, minHeight: 28, fontWeight: 750, color: '#38BDF8', mt: 1.5 }}
                          >
                            {t.read} →
                          </Button>
                        </CardContent>
                      </Card>
                    </motion.div>
                  ))}
                </Stack>
              </Grid>
            </Grid>
          </motion.div>
        </Container>
      </motion.section>

      {/* Care Workflow Section — Interactive Stepper & Timeline with Framer Motion */}
      <motion.section
        id="guide"
        initial={{ opacity: 0, y: 50 }}
        whileInView={{ opacity: 1, y: 0 }}
        viewport={{ once: false, amount: 0.2 }}
        transition={{ duration: 0.6, ease: 'easeOut' }}
        style={{
          paddingTop: '6rem',
          paddingBottom: '6rem',
          backgroundColor: '#070B19',
          position: 'relative',
        }}
      >
        <Container maxWidth="xl">
          <Box sx={{ textAlign: 'center', maxWidth: 760, mx: 'auto', mb: 8 }}>
            <Typography variant="overline" sx={{ color: '#38BDF8', fontWeight: 850, letterSpacing: '0.12em' }}>
              SEAMLESS PATIENT JOURNEY
            </Typography>
            <Typography variant="h2" sx={{ fontWeight: 850, color: '#FFFFFF', mb: 2 }}>
              {t.guideTitle}
            </Typography>
            <Typography variant="body1" sx={{ color: '#94A3B8', fontSize: '1.1rem', lineHeight: 1.7 }}>
              {t.guideBody}
            </Typography>
          </Box>

          {/* Stepper Steps Bar with Staggered Illumination 1 -> 2 -> 3 -> 4 */}
          <Box sx={{ position: 'relative', mb: 5 }}>
            {/* Connecting Horizontal Line (desktop) */}
            <Box
              sx={{
                display: { xs: 'none', md: 'block' },
                position: 'absolute',
                top: 28,
                left: '12%',
                right: '12%',
                height: 3,
                bgcolor: 'rgba(56, 189, 248, 0.2)',
                zIndex: 0,
              }}
            >
              <Box
                sx={{
                  height: '100%',
                  width: `${(activeStepIndex / (CARE_STEPS.length - 1)) * 100}%`,
                  background: 'linear-gradient(90deg, #0284C7 0%, #10B981 100%)',
                  boxShadow: '0 0 12px #38BDF8',
                  transition: 'width 360ms cubic-bezier(0.4, 0, 0.2, 1)',
                }}
              />
            </Box>

            <motion.div
              variants={staggerContainerVariants}
              initial="hidden"
              whileInView="show"
              viewport={{ once: false, amount: 0.2 }}
            >
              <Grid container spacing={2} sx={{ position: 'relative', zIndex: 1 }}>
                {CARE_STEPS.map((step, idx) => {
                  const isActive = idx === activeStepIndex
                  return (
                    <Grid key={step.step} size={{ xs: 12, sm: 6, md: 3 }}>
                      <motion.div
                        variants={staggerItemVariants}
                        whileHover={{
                          y: -6,
                          scale: 1.02,
                          boxShadow: '0 20px 40px -15px rgba(56, 189, 248, 0.35)',
                          transition: { duration: 0.22, ease: 'easeOut' },
                        }}
                        style={{ height: '100%', borderRadius: 20 }}
                      >
                        <Card
                          onClick={() => setActiveStepIndex(idx)}
                          sx={{
                            cursor: 'pointer',
                            p: 3,
                            height: '100%',
                            borderRadius: 5,
                            bgcolor: isActive ? 'rgba(15, 23, 42, 0.95)' : 'rgba(15, 23, 42, 0.65)',
                            backdropFilter: 'blur(16px)',
                            border: isActive ? '2px solid #38BDF8' : '1px solid rgba(56, 189, 248, 0.15)',
                            boxShadow: isActive
                              ? '0 0 30px rgba(56, 189, 248, 0.35)'
                              : '0 4px 20px rgba(0, 0, 0, 0.25)',
                            transition: 'border-color 240ms ease, box-shadow 240ms ease, background-color 240ms ease',
                            '&:hover': {
                              borderColor: '#38BDF8',
                            },
                          }}
                        >
                          <Stack direction="row" spacing={1.5} sx={{ alignItems: 'center', mb: 2 }}>
                            <Box
                              sx={{
                                width: 36,
                                height: 36,
                                borderRadius: '50%',
                                display: 'grid',
                                placeItems: 'center',
                                fontWeight: 900,
                                fontSize: '0.9rem',
                                bgcolor: isActive ? '#38BDF8' : 'rgba(56, 189, 248, 0.15)',
                                color: isActive ? '#070B19' : '#38BDF8',
                                boxShadow: isActive ? '0 0 14px #38BDF8' : 'none',
                              }}
                            >
                              {step.step}
                            </Box>
                            <Chip
                              size="small"
                              label={step.time}
                              sx={{
                                bgcolor: 'rgba(56, 189, 248, 0.12)',
                                color: '#38BDF8',
                                fontWeight: 750,
                                fontSize: '0.72rem',
                              }}
                            />
                          </Stack>
                          <Typography variant="h6" sx={{ fontWeight: 800, color: '#FFFFFF', mb: 0.5 }}>
                            {language === 'vi' ? step.title_vi : step.title_en}
                          </Typography>
                          <Typography variant="caption" sx={{ color: isActive ? '#38BDF8' : '#94A3B8', fontWeight: 650 }}>
                            {step.badge}
                          </Typography>
                        </Card>
                      </motion.div>
                    </Grid>
                  )
                })}
              </Grid>
            </motion.div>
          </Box>

          {/* Active Step Detailed Showcase Box */}
          <Card
            sx={{
              p: { xs: 4, md: 5 },
              borderRadius: 6,
              bgcolor: 'rgba(15, 23, 42, 0.75)',
              backdropFilter: 'blur(16px)',
              border: '1px solid rgba(56, 189, 248, 0.3)',
              boxShadow: '0 20px 50px rgba(0,0,0,0.6)',
            }}
          >
            <Grid container spacing={4} sx={{ alignItems: 'center' }}>
              <Grid size={{ xs: 12, md: 8 }}>
                <Chip
                  size="small"
                  label={`BƯỚC ${CARE_STEPS[activeStepIndex].step} TRÊN 04`}
                  sx={{ bgcolor: 'rgba(56, 189, 248, 0.2)', color: '#38BDF8', fontWeight: 800, mb: 2 }}
                />
                <Typography variant="h3" sx={{ fontWeight: 850, color: '#FFFFFF', mb: 2 }}>
                  {language === 'vi' ? CARE_STEPS[activeStepIndex].title_vi : CARE_STEPS[activeStepIndex].title_en}
                </Typography>
                <Typography sx={{ color: '#CBD5E1', fontSize: '1.08rem', lineHeight: 1.75, mb: 3 }}>
                  {language === 'vi' ? CARE_STEPS[activeStepIndex].summary_vi : CARE_STEPS[activeStepIndex].summary_en}
                </Typography>
                <Box sx={{ p: 2, borderRadius: 3, bgcolor: 'rgba(56, 189, 248, 0.08)', border: '1px solid rgba(56, 189, 248, 0.2)' }}>
                  <Typography variant="body2" sx={{ color: '#38BDF8', fontWeight: 700 }}>
                    💡 {language === 'vi' ? CARE_STEPS[activeStepIndex].tip_vi : CARE_STEPS[activeStepIndex].tip_en}
                  </Typography>
                </Box>
              </Grid>

              <Grid size={{ xs: 12, md: 4 }}>
                <Stack spacing={2}>
                  <Button
                    component={Link}
                    to="/login"
                    variant="contained"
                    size="large"
                    sx={{
                      py: 1.5,
                      fontWeight: 800,
                      background: 'linear-gradient(135deg, #0284C7 0%, #0D9488 100%)',
                      color: '#FFFFFF',
                      boxShadow: '0 0 20px rgba(56, 189, 248, 0.35)',
                    }}
                  >
                    {t.portal}
                  </Button>
                  <Button
                    onClick={() => setActiveStepIndex((activeStepIndex + 1) % CARE_STEPS.length)}
                    variant="outlined"
                    sx={{
                      py: 1.4,
                      color: '#38BDF8',
                      borderColor: 'rgba(56, 189, 248, 0.3)',
                    }}
                  >
                    {language === 'vi' ? 'Chuyển bước kế tiếp →' : 'Next Step →'}
                  </Button>
                </Stack>
              </Grid>
            </Grid>
          </Card>
        </Container>
      </motion.section>

      {/* About MEDVISION HOSPITAL & Animated Statistics Section with Framer Motion */}
      <motion.section
        id="about"
        initial={{ opacity: 0, y: 50 }}
        whileInView={{ opacity: 1, y: 0 }}
        viewport={{ once: false, amount: 0.2 }}
        transition={{ duration: 0.6, ease: 'easeOut' }}
        style={{
          paddingTop: '6rem',
          paddingBottom: '6rem',
          backgroundColor: 'rgba(15, 23, 42, 0.45)',
          position: 'relative',
        }}
      >
        <Container maxWidth="xl">
          <Grid container spacing={6} sx={{ alignItems: 'center' }}>
            {/* Left Narrative Column */}
            <Grid size={{ xs: 12, lg: 6.5 }}>
              <Typography variant="overline" sx={{ color: '#38BDF8', fontWeight: 850, letterSpacing: '0.12em' }}>
                {t.about}
              </Typography>
              <Typography variant="h2" sx={{ fontWeight: 850, color: '#FFFFFF', mb: 3 }}>
                MEDVISION DIGITAL HOSPITAL
              </Typography>
              <Typography sx={{ color: '#CBD5E1', fontSize: '1.08rem', lineHeight: 1.8, mb: 3 }}>
                {language === 'vi'
                  ? 'Tọa lạc tại Khu Y tế Kỹ thuật cao, Thành phố Đà Nẵng, Bệnh viện Số MedVision là đơn vị tiên phong kết hợp y đức truyền thống với nền tảng trí tuệ nhân tạo y khoa chuẩn quốc tế. Hệ thống quản lý bệnh viện thông minh (HIS/PACS) khép kín giúp tối ưu hóa toàn diện trải nghiệm khám chữa bệnh, bảo mật tuyệt đối dữ liệu y tế theo chuẩn RBAC & Audit Log, đồng thời hỗ trợ đội ngũ y bác sĩ chẩn đoán chính xác và kịp thời nhất.'
                  : 'Located in the High-Tech Medical Zone of Da Nang City, MedVision Digital Hospital pioneers the fusion of traditional medical ethics and international-standard clinical AI. Our paperless hospital architecture optimizes the end-to-end outpatient journey, guarantees strict RBAC & Audit Log confidentiality, and empowers medical professionals with precision AI diagnostic intelligence.'}
              </Typography>
              <Typography sx={{ color: '#94A3B8', fontSize: '0.98rem', lineHeight: 1.7 }}>
                {language === 'vi'
                  ? 'MedVision hướng tới mô hình bệnh viện không giấy tờ, nơi người bệnh được tôn trọng thời gian và quyền riêng tư, còn bác sĩ được hỗ trợ bởi các thuật toán học sâu hàng đầu thế giới.'
                  : 'We strive for a truly digital hospital ecosystem where patient dignity and privacy come first, augmented by state-of-the-art clinical deep learning.'}
              </Typography>
            </Grid>

            {/* Right Column: 3 Count-up / Animated Statistics Cards with Stagger */}
            <Grid size={{ xs: 12, lg: 5.5 }}>
              <motion.div
                variants={staggerContainerVariants}
                initial="hidden"
                whileInView="show"
                viewport={{ once: false, amount: 0.2 }}
              >
                <Stack spacing={2.5}>
                  {/* Stat Card 1: 98.5% */}
                  <motion.div
                    variants={staggerItemVariants}
                    whileHover={{ x: 6, transition: { duration: 0.2 } }}
                  >
                    <Card
                      sx={{
                        p: 3.5,
                        borderRadius: 5,
                        bgcolor: 'rgba(15, 23, 42, 0.75)',
                        backdropFilter: 'blur(16px)',
                        border: '1px solid rgba(56, 189, 248, 0.25)',
                        boxShadow: '0 8px 30px rgba(0,0,0,0.4)',
                        transition: 'border-color 240ms ease, box-shadow 240ms ease',
                        '&:hover': {
                          borderColor: '#38BDF8',
                          boxShadow: '0 12px 35px rgba(56, 189, 248, 0.22)',
                        },
                      }}
                    >
                      <Stack direction="row" spacing={3} sx={{ alignItems: 'center' }}>
                        <Typography
                          sx={{
                            fontSize: { xs: '2.5rem', sm: '3.2rem' },
                            fontWeight: 900,
                            color: '#38BDF8',
                            lineHeight: 1,
                            textShadow: '0 0 20px rgba(56, 189, 248, 0.5)',
                            minWidth: 140,
                          }}
                        >
                          <StatCounter target={98.5} suffix="%" decimals={1} />
                        </Typography>
                        <Box>
                          <Typography variant="h6" sx={{ fontWeight: 800, color: '#FFFFFF' }}>
                            {language === 'vi' ? 'Độ chính xác AI hỗ trợ' : 'AI Diagnostic Accuracy'}
                          </Typography>
                          <Typography variant="body2" sx={{ color: '#94A3B8', mt: 0.5 }}>
                            {language === 'vi' ? 'Mô hình DenseNet121 & Grad-CAM trên 14 bệnh lý lồng ngực' : 'DenseNet121 & Grad-CAM across 14 thoracic findings'}
                          </Typography>
                        </Box>
                      </Stack>
                    </Card>
                  </motion.div>

                  {/* Stat Card 2: < 15 Phút */}
                  <motion.div
                    variants={staggerItemVariants}
                    whileHover={{ x: 6, transition: { duration: 0.2 } }}
                  >
                    <Card
                      sx={{
                        p: 3.5,
                        borderRadius: 5,
                        bgcolor: 'rgba(15, 23, 42, 0.75)',
                        backdropFilter: 'blur(16px)',
                        border: '1px solid rgba(16, 185, 129, 0.25)',
                        boxShadow: '0 8px 30px rgba(0,0,0,0.4)',
                        transition: 'border-color 240ms ease, box-shadow 240ms ease',
                        '&:hover': {
                          borderColor: '#10B981',
                          boxShadow: '0 12px 35px rgba(16, 185, 129, 0.22)',
                        },
                      }}
                    >
                      <Stack direction="row" spacing={3} sx={{ alignItems: 'center' }}>
                        <Typography
                          sx={{
                            fontSize: { xs: '2.3rem', sm: '2.8rem' },
                            fontWeight: 900,
                            color: '#10B981',
                            lineHeight: 1,
                            textShadow: '0 0 20px rgba(16, 185, 129, 0.45)',
                            minWidth: 140,
                          }}
                        >
                          &lt; <StatCounter target={15} suffix=" Phút" />
                        </Typography>
                        <Box>
                          <Typography variant="h6" sx={{ fontWeight: 800, color: '#FFFFFF' }}>
                            {language === 'vi' ? 'Thời gian chờ trung bình' : 'Average Waiting Time'}
                          </Typography>
                          <Typography variant="body2" sx={{ color: '#94A3B8', mt: 0.5 }}>
                            {language === 'vi' ? 'Giảm 40% thời gian nhờ phân luồng hàng đợi thông minh' : 'Reduced by 40% via real-time intelligent queue routing'}
                          </Typography>
                        </Box>
                      </Stack>
                    </Card>
                  </motion.div>

                  {/* Stat Card 3: 24/7 */}
                  <motion.div
                    variants={staggerItemVariants}
                    whileHover={{ x: 6, transition: { duration: 0.2 } }}
                  >
                    <Card
                      sx={{
                        p: 3.5,
                        borderRadius: 5,
                        bgcolor: 'rgba(15, 23, 42, 0.75)',
                        backdropFilter: 'blur(16px)',
                        border: '1px solid rgba(239, 68, 68, 0.3)',
                        boxShadow: '0 8px 30px rgba(0,0,0,0.4)',
                        transition: 'border-color 240ms ease, box-shadow 240ms ease',
                        '&:hover': {
                          borderColor: '#EF4444',
                          boxShadow: '0 12px 35px rgba(239, 68, 68, 0.3)',
                        },
                      }}
                    >
                      <Stack direction="row" spacing={3} sx={{ alignItems: 'center' }}>
                        <Typography
                          sx={{
                            fontSize: { xs: '2.5rem', sm: '3.2rem' },
                            fontWeight: 900,
                            color: '#F87171',
                            lineHeight: 1,
                            textShadow: '0 0 20px rgba(239, 68, 68, 0.5)',
                            minWidth: 140,
                          }}
                        >
                          24/7
                        </Typography>
                        <Box>
                          <Typography variant="h6" sx={{ fontWeight: 800, color: '#FFFFFF' }}>
                            {language === 'vi' ? 'Cấp cứu & Hội chẩn khẩn cấp' : 'Emergency & Tele-radiology'}
                          </Typography>
                          <Typography variant="body2" sx={{ color: '#94A3B8', mt: 0.5 }}>
                            {language === 'vi' ? 'Đội ngũ bác sĩ thường trực & kết nối chẩn đoán từ xa' : 'Continuous on-duty clinical team & remote consultation'}
                          </Typography>
                        </Box>
                      </Stack>
                    </Card>
                  </motion.div>
                </Stack>
              </motion.div>
            </Grid>
          </Grid>
        </Container>
      </motion.section>

      {/* Hospital Contact Section with Framer Motion */}
      <motion.section
        id="contact"
        initial={{ opacity: 0, y: 50 }}
        whileInView={{ opacity: 1, y: 0 }}
        viewport={{ once: false, amount: 0.2 }}
        transition={{ duration: 0.6, ease: 'easeOut' }}
        style={{
          paddingTop: '5rem',
          paddingBottom: '5rem',
          borderTop: '1px solid rgba(56, 189, 248, 0.15)',
        }}
      >
        <Container maxWidth="xl">
          <Grid container spacing={5}>
            <Grid size={{ xs: 12, md: 6 }}>
              <Typography variant="overline" sx={{ color: '#38BDF8', fontWeight: 850 }}>
                {t.hospitalInfo}
              </Typography>
              <Typography variant="h4" sx={{ fontWeight: 850, mb: 1.5, color: '#FFFFFF' }}>
                {hospitalName}
              </Typography>
              <Typography sx={{ color: '#94A3B8', lineHeight: 1.7, maxWidth: 540 }}>
                {language === 'vi'
                  ? 'Bệnh viện Số MedVision cam kết mang lại dịch vụ y tế chuẩn mực, minh bạch và an toàn tuyệt đối cho người dân.'
                  : 'MedVision Digital Hospital is committed to transparent, secure, and world-class healthcare delivery for every patient.'}
              </Typography>
            </Grid>
            <Grid size={{ xs: 12, md: 6 }}>
              <Card sx={{ p: 3.5, borderRadius: 5, bgcolor: 'rgba(15, 23, 42, 0.75)', backdropFilter: 'blur(16px)', border: '1px solid rgba(56, 189, 248, 0.2)' }}>
                <Typography variant="h6" sx={{ fontWeight: 800, color: '#FFFFFF', mb: 2.5 }}>
                  {t.hospitalInfo}
                </Typography>
                <Stack spacing={2.5}>
                  <Stack direction="row" spacing={1.5} sx={{ alignItems: 'center' }}>
                    <Box sx={{ width: 40, height: 40, borderRadius: 2.5, bgcolor: 'rgba(56, 189, 248, 0.15)', color: '#38BDF8', display: 'grid', placeItems: 'center' }}>
                      <IconPhone fontSize="small" />
                    </Box>
                    <Box>
                      <Typography variant="caption" sx={{ color: '#94A3B8', fontWeight: 700 }}>ĐIỆN THOẠI / HOTLINE</Typography>
                      <Typography variant="body2" sx={{ fontWeight: 750, color: '#FFFFFF' }}>
                        {profile?.phone || '1900 6868 — contact@medvision.health'}
                      </Typography>
                    </Box>
                  </Stack>
                  <Stack direction="row" spacing={1.5} sx={{ alignItems: 'center' }}>
                    <Box sx={{ width: 40, height: 40, borderRadius: 2.5, bgcolor: 'rgba(16, 185, 129, 0.15)', color: '#10B981', display: 'grid', placeItems: 'center' }}>
                      <IconMapPin fontSize="small" />
                    </Box>
                    <Box>
                      <Typography variant="caption" sx={{ color: '#94A3B8', fontWeight: 700 }}>ĐỊA CHỈ TRỤ SỞ</Typography>
                      <Typography variant="body2" sx={{ fontWeight: 750, color: '#FFFFFF' }}>
                        {profile?.address || 'Khu Y tế Kỹ thuật cao, Thành phố Đà Nẵng, Việt Nam'}
                      </Typography>
                    </Box>
                  </Stack>
                </Stack>
              </Card>
            </Grid>
          </Grid>
        </Container>
      </motion.section>

      {/* Global Hospital Footer */}
      <Box component="footer" sx={{ py: 4, bgcolor: '#040711', borderTop: '1px solid rgba(56, 189, 248, 0.1)', color: '#94A3B8' }}>
        <Container maxWidth="xl">
          <Stack direction={{ xs: 'column', md: 'row' }} spacing={2} sx={{ justifyContent: 'space-between', alignItems: { md: 'center' } }}>
            <Box>
              <Typography sx={{ fontWeight: 800, color: '#FFFFFF', fontSize: '1rem' }}>
                {hospitalName}
              </Typography>
              <Typography variant="caption" sx={{ color: '#64748B' }}>
                {t.privacy}
              </Typography>
            </Box>
            <Typography variant="caption" sx={{ color: '#64748B' }}>
              {t.refreshed}: {content.data ? new Date(content.data.refreshed_at).toLocaleString(language === 'vi' ? 'vi-VN' : 'en-US') : new Date().toLocaleDateString(language === 'vi' ? 'vi-VN' : 'en-US')}
            </Typography>
          </Stack>
        </Container>
      </Box>

      {/* Floating Back to Top Button */}
      {scrolled && (
        <IconButton
          onClick={() => window.scrollTo({ top: 0, behavior: 'smooth' })}
          aria-label="Lên đầu trang"
          sx={{
            position: 'fixed',
            bottom: { xs: 24, md: 32 },
            right: { xs: 20, md: 32 },
            zIndex: 1100,
            width: 48,
            height: 48,
            borderRadius: 3,
            bgcolor: 'rgba(15, 23, 42, 0.88)',
            backdropFilter: 'blur(16px)',
            border: '1.5px solid rgba(56, 189, 248, 0.45)',
            boxShadow: '0 8px 30px rgba(0, 0, 0, 0.6), 0 0 20px rgba(56, 189, 248, 0.35)',
            color: '#38BDF8',
            transition: 'all 240ms cubic-bezier(0.4, 0, 0.2, 1)',
            '&:hover': {
              bgcolor: '#0284C7',
              color: '#FFFFFF',
              transform: 'translateY(-4px)',
              boxShadow: '0 12px 35px rgba(56, 189, 248, 0.6)',
            },
          }}
        >
          <Typography sx={{ fontWeight: 900, fontSize: '1.3rem', lineHeight: 1 }}>↑</Typography>
        </IconButton>
      )}
    </Box>
  )
}
