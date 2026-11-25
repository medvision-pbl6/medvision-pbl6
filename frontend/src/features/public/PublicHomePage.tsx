import { useQuery } from '@tanstack/react-query'
import { useEffect, useMemo, useRef, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { QRCodeSVG } from 'qrcode.react'
import { Link } from 'react-router-dom'
import { motion, AnimatePresence, useReducedMotion, type Variants } from 'framer-motion'
import {
  Alert, AppBar, Box, Button, Card, CardActionArea, Chip, Container,
  Drawer, Grid, IconButton, Stack, Toolbar, Typography,
} from '@mui/material'
import { alpha } from '@mui/material/styles'
import { LanguageSwitcher } from '../../components/common/LanguageSwitcher'
import { SeoHead } from '../../components/common/SeoHead'
import { api, currentUser } from '../../services/api/client'
import { defaultRouteForRoles } from '../../utils/vnMedicalValidation'
import type { PublicContent, PublicPost } from './types'
import {
  AmbientOrbs, FloatingBadge, PulseDot,
} from '../../components/common/LivingMotion'
import {
  IconActivity, IconBrain, IconChevronLeft, IconChevronRight, IconClock, IconClose, IconFlask,
  IconHospital, IconMail, IconMapPin, IconMenu, IconPause, IconPhone, IconPlay, IconRadiology,
  IconShield, IconSparkles, IconStethoscope, IconUser,
} from '../../components/common/MedicalIcons'
import {
  DoctorCharacter, NurseCharacter, AiScannerIllustration, ReceptionistGuidingCharacter,
} from '../../components/common/MedicalCharacters'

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
    patientPortalBody: 'Quét mã QR bằng điện thoại thông minh để truy cập an toàn: theo dõi số thứ tự trực tiếp, nhận chỉ dẫn phòng khám, tra cứu kết quả xét nghiệm và báo cáo chẩn đoán hình ảnh đã phát hành.',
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
    patientPortalBody: 'Scan the QR code with your mobile camera to sign in securely, track your queue position in real time, view diagnostic lab results, and read released radiology reports.',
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
    color: '#0369A1',
    badge_vi: 'Công nghệ mũi nhọn',
    badge_en: 'AI Flagship',
    image: '/news-ai-xray.png',
  },
  {
    name_vi: 'Nội tổng quát',
    name_en: 'General Internal Medicine',
    desc_vi: 'Thăm khám toàn diện bệnh lý nội khoa, chuyển hóa, tim mạch, tiêu hóa và kiểm soát sức khỏe định kỳ.',
    desc_en: 'Comprehensive diagnostics and long-term management for metabolic, cardiovascular, and digestive health.',
    doctor_vi: 'BS. CKI. Nguyễn Lan Anh — Chuyên gia Nội khoa',
    doctor_en: 'Dr. Nguyen Lan Anh, MD — Senior Internist',
    icon: <IconStethoscope />,
    color: '#0F766E',
    badge_vi: 'Tiếp nhận thường trực',
    badge_en: 'Daily Outpatient',
    image: '/hospital-hero.png',
  },
  {
    name_vi: 'Tim mạch & Can thiệp',
    name_en: 'Cardiology & Heart Center',
    desc_vi: 'Điện tâm đồ gắng sức, siêu âm tim Doppler màu, tầm soát xơ vữa và theo dõi rối loạn nhịp tim liên tục AI Telemetry.',
    desc_en: 'Stress ECG, color Doppler echocardiography, coronary screening, and 24h continuous AI arrhythmia telemetry.',
    doctor_vi: 'ThS. BS. Lê Hoàng Nam — Chuyên gia Tim mạch',
    doctor_en: 'Dr. Le Hoang Nam, MSc, MD — Cardiologist',
    icon: <IconActivity />,
    color: '#BE123C',
    badge_vi: 'Theo dõi liên tục',
    badge_en: 'Live Telemetry',
    image: '/hero-hospital-atrium.jpg',
  },
  {
    name_vi: 'Hô hấp - Phổi',
    name_en: 'Pulmonology & Respiratory',
    desc_vi: 'Đo chức năng thông khí, tầm soát hen suyễn, bệnh phổi tắc nghẽn mạn tính (COPD) và tổn thương mô kẽ.',
    desc_en: 'Spirometry pulmonary function tests, asthma screening, COPD monitoring, and interstitial lung care.',
    doctor_vi: 'BS. CKII. Phạm Minh Tuấn — Chuyên gia Phổi',
    doctor_en: 'Dr. Pham Minh Tuan, MD — Pulmonologist',
    icon: <IconFlask />,
    color: '#4338CA',
    badge_vi: 'Chuyên sâu lồng ngực',
    badge_en: 'Thoracic Center',
    image: '/hospital-reception-v1.png',
  },
  {
    name_vi: 'Cấp cứu & Hồi sức tích cực',
    name_en: 'Emergency & Intensive Care (ICU)',
    desc_vi: 'Tiếp nhận cấp cứu 24/7, phân luồng tri-age tự động theo chuẩn quốc tế ESI, điều phối xe cứu thương khẩn cấp.',
    desc_en: '24/7 immediate trauma intake, automated ESI triage scoring, and ICU tele-monitoring.',
    doctor_vi: 'BS. CKI. Vũ Đình Trọng — Trưởng kíp Cấp cứu',
    doctor_en: 'Dr. Vu Dinh Trong, MD — Head of Emergency Care',
    icon: <IconHospital />,
    color: '#B91C1C',
    badge_vi: 'Ưu tiên cao nhất 24/7',
    badge_en: 'Immediate Priority',
    image: '/hospital-exterior-v1.png',
  },
]

// Realistic medical news articles (also used as built-in fallback articles on PublicPostPage)
export const REALISTIC_NEWS = [
  {
    id: 1,
    title_vi: 'Ứng dụng mô hình AI DenseNet121 & Grad-CAM trong sàng lọc sớm 14 chỉ dấu bệnh lý lồng ngực qua X-quang',
    title_en: 'Deploying DenseNet121 & Grad-CAM AI Model for Early Detection of 14 Chest X-Ray Finding Indications',
    summary_vi: 'MedVision tích hợp giải thuật học sâu DenseNet121 kết hợp bản đồ nhiệt Grad-CAM, hỗ trợ bác sĩ chẩn đoán hình ảnh rà soát xẹp phổi, tràn dịch màng phổi, viêm phổi và nốt mờ nhanh chóng và trực quan.',
    summary_en: 'MedVision integrates DenseNet121 deep neural networks with Grad-CAM heatmaps, assisting radiologists in screening atelectasis, effusion, pneumonia, and nodules with intuitive visual overlays.',
    body_vi: 'Hệ thống MedVision ứng dụng kiến trúc học sâu DenseNet121 được huấn luyện trên dữ liệu X-quang lồng ngực chuẩn hóa nhằm hỗ trợ sàng lọc 14 chỉ dấu bất thường phổ biến như xẹp phổi, tràn dịch màng phổi, tim to, đông đặc phổi và nốt mờ.\n\nSong song với xác suất gợi ý, bản đồ nhiệt Grad-CAM làm nổi bật vùng giải phẫu đáng chú ý ngay trên trình xem DICOM. Kết quả AI luôn được lưu bất biến và hoàn toàn độc lập với bước Thẩm định chuyên môn (Doctor Review) trước khi bác sĩ ký số phát hành báo cáo.',
    body_en: 'MedVision deploys a DenseNet121 deep learning architecture trained on standardized chest radiographs to assist clinicians in screening 14 thoracic findings including atelectasis, pleural effusion, cardiomegaly, consolidation, and pulmonary nodules.\n\nAlongside probability indicators, Grad-CAM visual saliency maps highlight regions of interest directly in the DICOM viewer. AI outputs remain strictly immutable and separated from independent Doctor Review prior to report sign-off.',
    category_vi: 'Công nghệ AI',
    category_en: 'AI Technology',
    image: '/news-ai-xray.png',
    published_at: '2026-10-24T08:00:00Z',
    slug: 'ai-densenet121-gradcam-xquang',
  },
  {
    id: 2,
    title_vi: 'Hướng dẫn bệnh nhân tra cứu hồ sơ bệnh án điện tử và báo cáo chẩn đoán hình ảnh qua mã QR',
    title_en: 'Patient Guide: Accessing Electronic Health Records & Released Radiology Reports via Smart QR Code',
    summary_vi: 'Không còn sổ khám giấy hay bảo quản hồ sơ rườm rà. Người bệnh tại MedVision chỉ cần quét mã QR cấp tại quầy tiếp đón là có thể xem trực tiếp kết quả xét nghiệm, báo cáo chẩn đoán hình ảnh đã phát hành và đơn thuốc điện tử an toàn trên di động.',
    summary_en: 'Eliminating paper records: MedVision patients scan their personalized QR code to review lab diagnostics, released radiology reports, and verified e-prescriptions safely on mobile.',
    body_vi: 'Khi đăng ký tại quầy tiếp đón, người bệnh được cấp tài khoản cổng thông tin cá nhân kèm mật khẩu tạm dùng một lần.\n\nSau khi đổi mật khẩu bảo mật ở lần đăng nhập đầu tiên, người bệnh có thể theo dõi số thứ tự phòng khám theo thời gian thực tại mục Hôm nay, tra cứu đơn thuốc, kết quả xét nghiệm và toàn bộ các báo cáo chẩn đoán hình ảnh đã được bác sĩ ký phát hành.',
    body_en: 'Upon registration at reception, patients receive a personal portal account with a one-time temporary password.\n\nAfter setting a personal password on first sign-in, patients can track live queue tickets in Today, review prescriptions and laboratory results, and access doctor-signed released radiology reports.',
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
    body_vi: 'Hệ thống điều phối hàng đợi thông minh của MedVision tự động phân mức ưu tiên Cấp cứu (Emergency), Khẩn (Urgent) và Thông thường (Routine) tại từng phòng khám, phòng xét nghiệm, phòng chụp X-quang, quầy thu ngân và nhà thuốc.\n\nNgay khi hoàn tất các chỉ định cận lâm sàng, hệ thống tự động sinh phiếu tái khám để đưa người bệnh quay lại đúng phòng khám ban đầu hoặc phòng đã điều chuyển.',
    body_en: 'MedVision smart queue orchestration automatically prioritizes Emergency, Urgent, and Routine tickets across consultation rooms, laboratories, imaging suites, cashier counters, and pharmacy dispensing.\n\nOnce all diagnostic items are verified, a reconsultation ticket automatically routes the patient back to their active consultation room.',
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
    character: 'nurse',
    image: '/hospital-reception-v1.png',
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
    character: 'doctor',
    image: '/hospital-hero.png',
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
    character: 'scanner',
    image: '/news-ai-xray.png',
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
    character: 'doctor',
    image: '/news-smart-queue.jpg',
  },
]

// Framer Motion Animation Variants for Staggered Children
const staggerContainerVariants: Variants = {
  hidden: { opacity: 0 },
  show: {
    opacity: 1,
    transition: {
      staggerChildren: 0.1,
    },
  },
}

const staggerItemVariants: Variants = {
  hidden: { opacity: 0, y: 30 },
  show: {
    opacity: 1,
    y: 0,
    transition: { duration: 0.5, ease: 'easeOut' as const },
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
  const patientLoginUrl = configuredPatientLoginUrl()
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

  const getDashboardUrl = () => (user ? defaultRouteForRoles(user.roles) : '/login')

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
  const prefersReducedMotion = useReducedMotion()

  const displayedDepartments = useMemo(() => {
    const normalize = (value: string) => value.trim().toLowerCase()
    const existingVi = new Set(REALISTIC_DEPARTMENTS.map((dept) => normalize(dept.name_vi)))
    const existingEn = new Set(REALISTIC_DEPARTMENTS.map((dept) => normalize(dept.name_en)))
    const liveExtras = (content.data?.departments || [])
      .filter(
        (dept) =>
          dept.name_vi &&
          !existingVi.has(normalize(dept.name_vi)) &&
          (!dept.name_en || !existingEn.has(normalize(dept.name_en)))
      )
      .map((dept, index) => ({
        name_vi: dept.name_vi,
        name_en: dept.name_en || dept.name_vi,
        desc_vi: `Chuyên khoa lâm sàng đang hoạt động tại ${hospitalName}, tiếp nhận thăm khám và phối hợp cận lâm sàng khép kín.`,
        desc_en: `Active clinical specialty at ${hospitalName}, providing outpatient consultation and integrated diagnostics.`,
        doctor_vi: 'Đội ngũ Bác sĩ Chuyên khoa MedVision',
        doctor_en: 'MedVision Specialist Physicians',
        icon: <IconStethoscope />,
        color: '#0369A1',
        badge_vi: 'Đang hoạt động',
        badge_en: 'Active Clinic',
        image: REALISTIC_DEPARTMENTS[index % REALISTIC_DEPARTMENTS.length].image,
      }))
    return [...REALISTIC_DEPARTMENTS, ...liveExtras]
  }, [content.data?.departments, hospitalName])

  const hospitalJsonLd = useMemo(() => {
    const origin = typeof window !== 'undefined' ? window.location.origin : 'http://localhost:5173'
    const addressText = profile?.address || 'Khu Y tế Kỹ thuật cao, Đường số 5, Q. Liên Chiểu, TP. Đà Nẵng'
    const phoneText = profile?.phone || '1900 6868'
    const emailText = profile?.email || 'contact@medvision.health.vn'
    return {
      '@context': 'https://schema.org',
      '@graph': [
        {
          '@type': 'Hospital',
          '@id': `${origin}/#hospital`,
          name: hospitalName,
          url: origin,
          telephone: phoneText,
          email: emailText,
          description: t.heroSubtitle,
          address: {
            '@type': 'PostalAddress',
            streetAddress: addressText,
            addressLocality: 'Đà Nẵng',
            addressCountry: 'VN',
          },
          openingHours: 'Mo-Su 07:00-18:00',
          department: displayedDepartments.map((_, idx) => ({
            '@id': `${origin}/#clinic-${idx + 1}`,
          })),
        },
        ...displayedDepartments.map((dept, idx) => ({
          '@type': 'MedicalClinic',
          '@id': `${origin}/#clinic-${idx + 1}`,
          name: language === 'en' ? dept.name_en : dept.name_vi,
          description: language === 'en' ? dept.desc_en : dept.desc_vi,
          parentOrganization: { '@id': `${origin}/#hospital` },
        })),
        ...displayedDepartments.map((dept, idx) => ({
          '@type': 'Physician',
          '@id': `${origin}/#physician-${idx + 1}`,
          name: (language === 'en' ? dept.doctor_en : dept.doctor_vi).split('—')[0].trim(),
          medicalSpecialty: language === 'en' ? dept.name_en : dept.name_vi,
          worksFor: { '@id': `${origin}/#hospital` },
        })),
      ],
    }
  }, [displayedDepartments, hospitalName, language, profile?.address, profile?.email, profile?.phone, t.heroSubtitle])

  const displayedNews = useMemo(() => {
    const livePosts = (content.data?.posts || [])
      .filter((item) => item.kind === 'NEWS')
      .map((item, index) => ({
        id: `live-${item.id}`,
        title_vi: item.title_vi,
        title_en: item.title_en || item.title_vi,
        summary_vi: item.summary_vi || item.body_vi.slice(0, 180),
        summary_en: item.summary_en || item.summary_vi || item.body_vi.slice(0, 180),
        category_vi: 'Bản tin Bệnh viện',
        category_en: 'Hospital News',
        image: REALISTIC_NEWS[index % REALISTIC_NEWS.length].image,
        published_at: item.published_at || new Date().toISOString(),
        slug: item.slug,
      }))
    const liveSlugs = new Set(livePosts.map((p) => p.slug))
    return [...livePosts, ...REALISTIC_NEWS.filter((item) => !liveSlugs.has(item.slug))].slice(0, 6)
  }, [content.data?.posts])

  const navLinks: [string, string][] = [
    [t.home, '#top'],
    [t.about, '#about'],
    [t.departments, '#departments'],
    [t.news, '#news'],
    [t.guide, '#guide'],
    [t.contact, '#contact'],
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
      desc_vi: 'Hỗ trợ bác sĩ phát hiện 14 chỉ dấu tổn thương X-quang phổi và trực quan hóa Grad-CAM',
      desc_en: 'Assisting radiologists with 14 thoracic findings and Grad-CAM attention maps',
    },
    {
      image: '/news-qr-portal.png',
      title_vi: 'Cổng Bệnh Nhân Di Động & Check-in Mã QR',
      title_en: 'Mobile Patient Portal & Smart QR Intake',
      desc_vi: 'Tra cứu kết quả xét nghiệm, số thứ tự trực tiếp và báo cáo chẩn đoán hình ảnh đã phát hành',
      desc_en: 'Instant lab results, live ticket tracking, and released radiology reports',
    },
  ]

  // Auto-switch carousel every 4.5 seconds
  useEffect(() => {
    if (heroPaused || window.matchMedia('(prefers-reduced-motion: reduce)').matches) return undefined
    const interval = window.setInterval(() => {
      setHeroIndex(current => (current + 1) % heroSlides.length)
    }, 4500)
    return () => window.clearInterval(interval)
  }, [heroPaused, heroSlides.length])

  // Quick Access 6 Cards with Real Hospital Image Banners
  const quickAccess = [
    {
      icon: <IconUser fontSize="small" />,
      title: t.portal,
      body: t.patientPortalBody,
      href: '/login',
      internal: true,
      color: '#0369A1',
      badge: 'Portal 24/7',
      isEmergency: false,
      image: '/news-qr-portal.png',
    },
    {
      icon: <IconActivity fontSize="small" />,
      title: t.patientJourney,
      body: t.patientJourneyBody,
      href: '#guide',
      color: '#047857',
      badge: 'Workflow AI',
      isEmergency: false,
      image: '/hospital-reception-v1.png',
    },
    {
      icon: <IconHospital fontSize="small" />,
      title: t.departmentsTitle,
      body:
        language === 'vi'
          ? `${displayedDepartments.length} chuyên khoa trọng điểm với bác sĩ chuyên môn và trang thiết bị cận lâm sàng hiện đại.`
          : `${displayedDepartments.length} core clinical specialties with experienced physicians and AI diagnostics.`,
      href: '#departments',
      color: '#0E7490',
      badge: `${displayedDepartments.length} Chuyên khoa`,
      isEmergency: false,
      image: '/hero-hospital-atrium.jpg',
    },
    {
      icon: <IconSparkles fontSize="small" />,
      title: t.latestTitle,
      body: language === 'vi' ? 'Cập nhật nghiên cứu AI lâm sàng, bản tin y khoa và lịch khám chuyên gia mới nhất.' : 'Latest clinical AI research, hospital news, and visiting specialist schedules.',
      href: '#news',
      color: '#4338CA',
      badge: 'Nghiên cứu & Tin tức',
      isEmergency: false,
      image: '/news-ai-xray.png',
    },
    {
      icon: <IconPhone fontSize="small" />,
      title: t.emergencyHotline,
      body: t.emergencySubtitle,
      href: 'tel:19006868',
      color: '#B91C1C',
      badge: 'Hotline 1900 6868',
      isEmergency: true,
      image: '/hospital-exterior-v1.png',
    },
    {
      icon: <IconClock fontSize="small" />,
      title: t.hospitalInfo,
      body: language === 'vi' ? 'Khám ngoại trú 07:00 - 18:00 (T2 - CN). Khu Y tế Kỹ thuật cao, TP. Đà Nẵng.' : 'Outpatient Clinic 07:00 - 18:00 (Mon - Sun). Da Nang High-Tech Medical Zone.',
      href: '#contact',
      color: '#B45309',
      badge: '07:00 - 18:00',
      isEmergency: false,
      image: '/news-smart-queue.jpg',
    },
  ]

  return (
    <Box
      id="top"
      sx={{
        minHeight: '100vh',
        bgcolor: '#F2F7FB',
        background: 'linear-gradient(180deg, #EEF5FB 0%, #F5F9FC 40%, #EDF4FA 100%)',
        color: '#0F2537',
        position: 'relative',
        overflowX: 'clip',
      }}
    >
      <SeoHead
        title={
          language === 'en'
            ? `${hospitalName} — AI Radiology & Digital Healthcare Portal`
            : `${hospitalName} — Bệnh viện Số & Chẩn đoán Hình ảnh AI`
        }
        description={t.heroSubtitle}
        canonicalPath="/"
        jsonLd={hospitalJsonLd}
      />
      <a href="#main-content" className="mv-skip-link">
        {language === 'vi' ? 'Chuyển đến nội dung chính' : 'Skip to main content'}
      </a>

      {/* Background Ambient Living Motion with Soft Medical Light Theme */}
      <AmbientOrbs mode="light" />

      {/* Fixed Sticky Navigation Header Bar */}
      <Box
        component="header"
        sx={{
          position: 'sticky',
          top: 0,
          left: 0,
          right: 0,
          zIndex: 1200,
        }}
      >
        {/* Urgent Announcement Ticker if present */}
        {activeAnnouncement && (
          <Box
            role="region"
            aria-label={language === 'vi' ? 'Thông báo bệnh viện' : 'Hospital announcement'}
            sx={{
              bgcolor: activeAnnouncement.priority === 'URGENT' ? '#FEE2E2' : '#E0F2FE',
              color: activeAnnouncement.priority === 'URGENT' ? '#991B1B' : '#075985',
              py: 0.75,
              px: 2,
              position: 'relative',
              zIndex: 1100,
              borderBottom: '1px solid',
              borderColor: activeAnnouncement.priority === 'URGENT' ? 'rgba(220, 38, 38, 0.25)' : 'rgba(2, 132, 199, 0.2)',
            }}
          >
            <Container maxWidth="xl">
              <Stack direction="row" spacing={1.5} sx={{ alignItems: 'center', minHeight: 44 }}>
                <Chip
                  size="small"
                  label={activeAnnouncement.priority === 'URGENT' ? 'CẤP BÁO' : 'THÔNG BÁO'}
                  sx={{
                    bgcolor: activeAnnouncement.priority === 'URGENT' ? '#DC2626' : '#0369A1',
                    color: 'white',
                    fontWeight: 700,
                    fontSize: '0.75rem',
                  }}
                />
                <Typography
                  variant="body2"
                  sx={{
                    flex: 1,
                    minWidth: 0,
                    fontWeight: 600,
                    color: 'inherit',
                    overflow: 'hidden',
                    textOverflow: 'ellipsis',
                    whiteSpace: 'nowrap',
                    opacity: announcementPaused ? 0.8 : 1,
                  }}
                >
                  {localizedPost(activeAnnouncement, language).title}
                </Typography>
                <Button
                  component={Link}
                  to={`/news/${activeAnnouncement.slug}`}
                  size="small"
                  sx={{ minHeight: 44, px: 1.5, bgcolor: 'rgba(255,255,255,0.9)', color: 'inherit' }}
                >
                  {t.read}
                </Button>
                <Button
                  onClick={() => setAnnouncementPaused(v => !v)}
                  size="small"
                  sx={{ minHeight: 44, px: 1.25, color: 'inherit' }}
                >
                  {announcementPaused ? t.resume : t.pause}
                </Button>
              </Stack>
            </Container>
          </Box>
        )}

        {/* Top Glassmorphic Navigation Header */}
        <AppBar
          position="static"
          elevation={0}
          sx={{
            bgcolor: scrolled ? 'rgba(255, 255, 255, 0.96)' : 'rgba(255, 255, 255, 0.90)',
            backdropFilter: 'blur(16px)',
            borderBottom: '1px solid',
            borderColor: scrolled ? 'rgba(27, 110, 194, 0.20)' : 'rgba(27, 110, 194, 0.12)',
            boxShadow: scrolled
              ? '0 8px 24px -4px rgba(15, 52, 84, 0.08)'
              : 'none',
            color: '#0F2537',
            transition: 'background-color 200ms ease, border-color 200ms ease, box-shadow 200ms ease',
          }}
        >
          <Container maxWidth="xl" sx={{ px: { xs: 1.5, sm: 3 } }}>
            <Toolbar disableGutters sx={{ minHeight: { xs: 64, md: 74 }, gap: { xs: 1, md: 2 }, justifyContent: 'space-between' }}>
              {/* MedVision Brand Logo Mark */}
              <Stack direction="row" spacing={{ xs: 1, sm: 1.5 }} sx={{ alignItems: 'center', textDecoration: 'none', color: 'inherit', minWidth: 0 }} component="a" href="#top">
                <Box
                  sx={{
                    width: { xs: 34, sm: 42 },
                    height: { xs: 34, sm: 42 },
                    borderRadius: 2.5,
                    bgcolor: '#1B6EC2',
                    display: 'grid',
                    placeItems: 'center',
                    color: '#FFFFFF',
                    flexShrink: 0,
                    boxShadow: '0 4px 12px rgba(27, 110, 194, 0.25)',
                  }}
                >
                  <IconHospital sx={{ fontSize: { xs: 19, sm: 22 } }} />
                </Box>
                <Box sx={{ minWidth: 0 }}>
                  <Typography sx={{ fontWeight: 900, fontSize: { xs: '0.95rem', sm: '1.25rem' }, letterSpacing: '-0.02em', color: '#0F3454', lineHeight: 1.1 }}>
                    MEDVISION
                  </Typography>
                  <Typography variant="caption" sx={{ fontSize: '0.68rem', fontWeight: 750, color: '#1B6EC2', letterSpacing: '0.06em', display: { xs: 'none', sm: 'block' } }}>
                    {hospitalName.toUpperCase()}
                  </Typography>
                </Box>
              </Stack>

              {/* Desktop Navigation Links */}
              <Box sx={{ display: { xs: 'none', md: 'flex' }, gap: 0.5, flexGrow: 1, ml: 4 }}>
                {navLinks.map(([label, href]) => {
                  const isAnchor = href.startsWith('#')
                  const isWorkspaceTab = href.includes('dashboard') || href.includes('today')
                  return (
                    <Button
                      key={href}
                      component={isAnchor ? 'a' : Link}
                      href={isAnchor ? href : undefined}
                      to={isAnchor ? undefined : href}
                      sx={{
                        color: isWorkspaceTab ? 'primary.main' : 'text.primary',
                        fontWeight: isWorkspaceTab ? 800 : 650,
                        fontSize: '0.92rem',
                        px: 1.8,
                        py: 0.9,
                        borderRadius: 2.5,
                        bgcolor: isWorkspaceTab ? 'rgba(36, 120, 207, 0.08)' : 'transparent',
                        '&:hover': {
                          bgcolor: 'rgba(36, 120, 207, 0.08)',
                          color: 'primary.dark',
                        },
                      }}
                    >
                      {label}
                    </Button>
                  )
                })}
              </Box>

              {/* Right Controls: Emergency Hotline, Language, Auth Button */}
              <Stack direction="row" spacing={{ xs: 0.75, sm: 1.5 }} sx={{ alignItems: 'center', flexShrink: 0 }}>
                {/* Emergency Call Pill */}
                <Button
                  component="a"
                  href="tel:19006868"
                  variant="outlined"
                  size="small"
                  startIcon={<IconPhone sx={{ fontSize: 16, color: '#B91C1C' }} />}
                  sx={{
                    display: { xs: 'none', lg: 'inline-flex' },
                    minHeight: 44,
                    borderColor: 'rgba(185, 28, 28, 0.35)',
                    color: '#B91C1C',
                    bgcolor: 'rgba(185, 28, 28, 0.04)',
                    fontWeight: 700,
                    fontSize: '0.82rem',
                    borderRadius: 2.5,
                    px: 1.8,
                    '&:hover': {
                      borderColor: '#B91C1C',
                      bgcolor: 'rgba(185, 28, 28, 0.08)',
                    },
                  }}
                >
                  1900 6868
                </Button>

                <LanguageSwitcher />

                {/* Primary Action Button */}
                <Button
                  component={Link}
                  to={user ? getDashboardUrl() : '/login'}
                  variant="contained"
                  color="primary"
                  size="medium"
                  startIcon={user ? <IconUser sx={{ fontSize: 18 }} /> : <IconActivity sx={{ fontSize: 18 }} />}
                  sx={{
                    minHeight: 44,
                    px: { xs: 1.25, sm: 2.4 },
                    fontSize: { xs: '0.85rem', sm: '0.9375rem' },
                    borderRadius: 2.5,
                    fontWeight: 700,
                    whiteSpace: 'nowrap',
                    '& .MuiButton-startIcon': {
                      display: { xs: 'none', sm: 'inline-flex' },
                    },
                  }}
                >
                  {user ? (language === 'vi' ? 'Bàn làm việc' : 'Workspace') : t.login}
                </Button>

                {/* Mobile Hamburger Menu Toggle */}
                <IconButton
                  aria-label={t.menu}
                  onClick={() => setDrawer(true)}
                  sx={{ display: { md: 'none' }, color: '#0F3454' }}
                >
                  <IconMenu />
                </IconButton>
              </Stack>
            </Toolbar>
          </Container>
        </AppBar>
      </Box>

      {/* Mobile Slide-out Drawer */}
      <Drawer
        anchor="right"
        open={drawer}
        onClose={() => setDrawer(false)}
        slotProps={{
          paper: {
            sx: {
              width: 300,
              bgcolor: '#FFFFFF',
              color: '#0F2537',
              p: 3,
            },
          },
        }}
      >
        <Stack direction="row" sx={{ justifyContent: 'space-between', alignItems: 'center', mb: 3 }}>
          <Stack direction="row" spacing={1} sx={{ alignItems: 'center' }}>
            <Box
              sx={{
                width: 36,
                height: 36,
                borderRadius: 2,
                bgcolor: 'primary.main',
                display: 'grid',
                placeItems: 'center',
                color: 'white',
              }}
            >
              <IconHospital sx={{ fontSize: 18 }} />
            </Box>
            <Typography variant="h6" component="span" sx={{ fontWeight: 800, color: '#0F3454' }}>
              MEDVISION
            </Typography>
          </Stack>
          <IconButton aria-label={language === 'vi' ? 'Đóng menu điều hướng' : 'Close navigation menu'} onClick={() => setDrawer(false)}>
            <IconClose />
          </IconButton>
        </Stack>

        <Stack spacing={1}>
          {navLinks.map(([label, href]) => (
            <Button
              key={href}
              component={href.startsWith('#') ? 'a' : Link}
              href={href.startsWith('#') ? href : undefined}
              to={href.startsWith('#') ? undefined : href}
              onClick={() => setDrawer(false)}
              sx={{
                justifyContent: 'flex-start',
                py: 1.2,
                px: 2,
                borderRadius: 2,
                color: '#0F3454',
                fontWeight: 600,
                '&:hover': { bgcolor: 'rgba(27, 110, 194, 0.08)' },
              }}
            >
              {label}
            </Button>
          ))}
          <Button
            component="a"
            href="tel:19006868"
            startIcon={<IconPhone sx={{ color: '#DC2626' }} />}
            sx={{
              justifyContent: 'flex-start',
              py: 1.2,
              px: 2,
              borderRadius: 2,
              color: '#DC2626',
              fontWeight: 700,
            }}
          >
            Cấp cứu 24/7: 1900 6868
          </Button>
        </Stack>
      </Drawer>

      {/* Main Content Sections */}
      <Container
        component="main"
        id="main-content"
        maxWidth="xl"
        sx={{ pt: { xs: 3.5, md: 5 }, pb: 8, position: 'relative', zIndex: 1 }}
      >
        {/* Error notice if public API fails */}
        {content.isError && (
          <Alert severity="warning" sx={{ mb: 4, borderRadius: 3 }}>
            {t.unavailable}
          </Alert>
        )}

        {/* SECTION 1: HERO SECTION — One Medical / Cleveland Clinic Inspired */}
        <Box
          component={motion.section}
          initial={{ opacity: 0, y: 30 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.7, ease: 'easeOut' }}
          sx={{
            mb: { xs: 8, md: 12 },
            p: { xs: 2.5, sm: 4, md: 5 },
            borderRadius: { xs: 4, md: 6 },
            bgcolor: 'rgba(255, 255, 255, 0.92)',
            background: 'linear-gradient(135deg, rgba(255, 255, 255, 0.95) 0%, rgba(228, 243, 253, 0.96) 100%)',
            backdropFilter: 'blur(16px)',
            border: '1.5px solid rgba(36, 120, 207, 0.22)',
            boxShadow: '0 20px 50px -10px rgba(18, 59, 93, 0.10)',
            position: 'relative',
          }}
        >
          <Grid container spacing={{ xs: 4, lg: 6 }} sx={{ alignItems: 'center' }}>
            {/* Left Hero Content */}
            <Grid size={{ xs: 12, lg: 6 }}>
              {/* Trust Badge */}
              <Box
                component={motion.div}
                initial={{ opacity: 0, scale: 0.9 }}
                animate={{ opacity: 1, scale: 1 }}
                transition={{ duration: 0.5, delay: 0.1 }}
                sx={{
                  display: 'inline-flex',
                  alignItems: 'center',
                  gap: 1.2,
                  px: 2,
                  py: 0.8,
                  borderRadius: 10,
                  bgcolor: '#E7F5FF',
                  border: '1px solid rgba(36, 120, 207, 0.25)',
                  color: '#123B5D',
                  mb: 3,
                }}
              >
                <PulseDot color="#047857" size={8} ping />
                <Typography sx={{ fontSize: '0.82rem', fontWeight: 750, letterSpacing: '0.02em' }}>
                  {language === 'vi' ? 'TIÊN PHONG BỆNH VIỆN SỐ AI TẠI VIỆT NAM' : 'PIONEERING AI DIGITAL HOSPITAL IN VIETNAM'}
                </Typography>
              </Box>

              {/* Main Headline */}
              <Typography
                variant="h1"
                sx={{
                  fontSize: { xs: '2.15rem', sm: '2.85rem', md: '3.4rem' },
                  fontWeight: 800,
                  lineHeight: 1.16,
                  letterSpacing: '-0.03em',
                  color: '#0F3454',
                  mb: 2.5,
                }}
              >
                {language === 'vi' ? (
                  <>
                    Chăm sóc tận tâm —{' '}
                    <Box component="span" sx={{ color: '#1B6EC2', display: 'inline' }}>
                      Đột phá công nghệ y tế số
                    </Box>
                  </>
                ) : (
                  <>
                    Compassionate Care —{' '}
                    <Box component="span" sx={{ color: '#1B6EC2', display: 'inline' }}>
                      AI Health Platform
                    </Box>
                  </>
                )}
              </Typography>

              {/* Subtitle */}
              <Typography
                variant="body1"
                sx={{
                  fontSize: { xs: '1rem', md: '1.125rem' },
                  lineHeight: 1.65,
                  color: '#4B637B',
                  mb: 4,
                  maxWidth: 620,
                }}
              >
                {t.heroSubtitle}
              </Typography>

              {/* Call-to-actions */}
              <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2} sx={{ mb: 4.5 }}>
                <Button
                  component={Link}
                  to={patientLoginUrl || '/login'}
                  variant="contained"
                  size="large"
                  startIcon={<IconUser sx={{ fontSize: 20 }} />}
                  sx={{
                    minHeight: 52,
                    px: 3.5,
                    borderRadius: 3,
                    fontSize: '1rem',
                    fontWeight: 750,
                    background: 'linear-gradient(135deg, #123B5D 0%, #2478CF 100%)',
                    boxShadow: '0 8px 24px rgba(36, 120, 207, 0.35)',
                    '&:hover': {
                      boxShadow: '0 12px 30px rgba(36, 120, 207, 0.45)',
                      transform: 'translateY(-2px)',
                    },
                  }}
                >
                  {t.loginPatient}
                </Button>
                <Button
                  component="a"
                  href="#guide"
                  variant="outlined"
                  size="large"
                  startIcon={<IconActivity sx={{ fontSize: 20 }} />}
                  sx={{
                    minHeight: 52,
                    px: 3,
                    borderRadius: 3,
                    fontSize: '0.98rem',
                    fontWeight: 700,
                    borderColor: 'rgba(36, 120, 207, 0.3)',
                    color: '#123B5D',
                    bgcolor: 'rgba(255, 255, 255, 0.8)',
                    '&:hover': {
                      borderColor: '#2478CF',
                      bgcolor: '#FFFFFF',
                    },
                  }}
                >
                  {t.guideAction}
                </Button>
              </Stack>

              {/* Key Trust Counters — Functional Research & System Metrics */}
              <Grid container spacing={{ xs: 1.25, sm: 2.5 }}>
                <Grid size={{ xs: 4 }}>
                  <Box sx={{ p: { xs: 1.25, sm: 1.75 }, height: '100%', borderRadius: 2.5, bgcolor: '#FFFFFF', border: '1px solid rgba(27, 110, 194, 0.14)', boxShadow: '0 4px 16px rgba(15, 52, 84, 0.04)' }}>
                    <Typography variant="h4" component="p" sx={{ fontWeight: 800, color: '#1B6EC2', lineHeight: 1.15, fontSize: { xs: '1.2rem', sm: '1.65rem' }, fontVariantNumeric: 'tabular-nums' }}>
                      <StatCounter target={14} suffix="" />
                    </Typography>
                    <Typography variant="caption" sx={{ color: '#415A72', fontWeight: 600, fontSize: { xs: '0.72rem', sm: '0.78rem' }, lineHeight: 1.35, display: 'block', mt: 0.5 }}>
                      {language === 'vi' ? 'Chỉ dấu lồng ngực' : 'Thoracic Findings'}
                    </Typography>
                  </Box>
                </Grid>
                <Grid size={{ xs: 4 }}>
                  <Box sx={{ p: { xs: 1.25, sm: 1.75 }, height: '100%', borderRadius: 2.5, bgcolor: '#FFFFFF', border: '1px solid rgba(27, 110, 194, 0.14)', boxShadow: '0 4px 16px rgba(15, 52, 84, 0.04)' }}>
                    <Typography variant="h4" component="p" sx={{ fontWeight: 800, color: '#047857', lineHeight: 1.15, fontSize: { xs: '1.15rem', sm: '1.65rem' }, fontVariantNumeric: 'tabular-nums', whiteSpace: 'nowrap' }}>
                      <StatCounter target={4} suffix={language === 'vi' ? ' bước' : ' steps'} />
                    </Typography>
                    <Typography variant="caption" sx={{ color: '#415A72', fontWeight: 600, fontSize: { xs: '0.72rem', sm: '0.78rem' }, lineHeight: 1.35, display: 'block', mt: 0.5 }}>
                      {language === 'vi' ? 'Luồng khám khép kín' : 'Integrated Workflow'}
                    </Typography>
                  </Box>
                </Grid>
                <Grid size={{ xs: 4 }}>
                  <Box sx={{ p: { xs: 1.25, sm: 1.75 }, height: '100%', borderRadius: 2.5, bgcolor: '#FFFFFF', border: '1px solid rgba(27, 110, 194, 0.14)', boxShadow: '0 4px 16px rgba(15, 52, 84, 0.04)' }}>
                    <Typography variant="h4" component="p" sx={{ fontWeight: 800, color: '#0E7490', lineHeight: 1.15, fontSize: { xs: '1.05rem', sm: '1.55rem' } }}>
                      Grad-CAM
                    </Typography>
                    <Typography variant="caption" sx={{ color: '#415A72', fontWeight: 600, fontSize: { xs: '0.72rem', sm: '0.78rem' }, lineHeight: 1.35, display: 'block', mt: 0.5 }}>
                      {language === 'vi' ? 'Bản đồ chú ý thị giác' : 'Visual Saliency Map'}
                    </Typography>
                  </Box>
                </Grid>
              </Grid>
            </Grid>

            {/* Right Hero Carousel & Floating Badges */}
            <Grid size={{ xs: 12, lg: 6 }}>
              <Box
                role="region"
                aria-roledescription="carousel"
                aria-label={language === 'vi' ? 'Hình ảnh nổi bật bệnh viện MedVision' : 'MedVision Hospital highlights'}
                sx={{
                  position: 'relative',
                  borderRadius: 4,
                  overflow: 'visible',
                  p: { xs: 0, sm: 1.5 },
                }}
                onMouseEnter={() => setHeroPaused(true)}
                onMouseLeave={() => setHeroPaused(false)}
                onFocusCapture={() => setHeroPaused(true)}
                onBlurCapture={(e) => {
                  if (!e.currentTarget.contains(e.relatedTarget as Node | null)) {
                    setHeroPaused(false)
                  }
                }}
              >
                {/* Hero Image Container */}
                <Box
                  sx={{
                    position: 'relative',
                    borderRadius: 4,
                    overflow: 'hidden',
                    aspectRatio: '16/10',
                    boxShadow: '0 20px 48px -10px rgba(15, 52, 84, 0.20)',
                    border: '1px solid rgba(27, 110, 194, 0.16)',
                    bgcolor: '#E2E8F0',
                  }}
                >
                  <AnimatePresence mode="wait">
                    <motion.img
                      key={heroIndex}
                      src={heroSlides[heroIndex].image}
                      alt={language === 'vi' ? heroSlides[heroIndex].title_vi : heroSlides[heroIndex].title_en}
                      width={960}
                      height={600}
                      fetchPriority={heroIndex === 0 ? 'high' : 'auto'}
                      decoding="async"
                      initial={prefersReducedMotion ? false : { opacity: 0 }}
                      animate={{ opacity: 1 }}
                      exit={prefersReducedMotion ? undefined : { opacity: 0 }}
                      transition={{ duration: 0.45, ease: 'easeOut' }}
                      style={{
                        width: '100%',
                        height: '100%',
                        objectFit: 'cover',
                        display: 'block',
                      }}
                    />
                  </AnimatePresence>

                  {/* Accessible Frosted Glass Bottom Caption & Controls Bar */}
                  <Box
                    sx={{
                      position: 'absolute',
                      bottom: 0,
                      left: 0,
                      right: 0,
                      px: 2,
                      py: 1.5,
                      bgcolor: 'rgba(15, 37, 55, 0.90)',
                      backdropFilter: 'blur(12px)',
                      color: '#FFFFFF',
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'space-between',
                      gap: 1.5,
                      borderTop: '1px solid rgba(255, 255, 255, 0.14)',
                    }}
                  >
                    <Box sx={{ minWidth: 0, flex: 1 }} aria-live="polite" aria-atomic="true">
                      <Typography variant="subtitle2" sx={{ fontWeight: 700, color: '#FFFFFF', lineHeight: 1.25 }}>
                        {`${heroIndex + 1}/${heroSlides.length} · `}
                        {language === 'vi' ? heroSlides[heroIndex].title_vi : heroSlides[heroIndex].title_en}
                      </Typography>
                      <Typography variant="caption" sx={{ color: '#E0F2FE', fontSize: '0.78rem', display: { xs: 'none', sm: 'block' } }}>
                        {language === 'vi' ? heroSlides[heroIndex].desc_vi : heroSlides[heroIndex].desc_en}
                      </Typography>
                    </Box>

                    {/* Accessible 44x44px Carousel Controls */}
                    <Stack direction="row" spacing={1} sx={{ alignItems: 'center', flexShrink: 0 }}>
                      <IconButton
                        size="small"
                        aria-label={language === 'vi' ? 'Ảnh trước' : 'Previous slide'}
                        onClick={() => setHeroIndex((heroIndex - 1 + heroSlides.length) % heroSlides.length)}
                        sx={{ minWidth: 44, minHeight: 44, color: '#FFFFFF', bgcolor: 'rgba(255, 255, 255, 0.12)', '&:hover': { bgcolor: 'rgba(255, 255, 255, 0.24)' } }}
                      >
                        <IconChevronLeft sx={{ fontSize: 20 }} />
                      </IconButton>
                      <IconButton
                        size="small"
                        aria-label={
                          heroPaused
                            ? language === 'vi'
                              ? 'Tiếp tục chuyển ảnh tự động'
                              : 'Resume slide rotation'
                            : language === 'vi'
                              ? 'Tạm dừng chuyển ảnh tự động'
                              : 'Pause slide rotation'
                        }
                        onClick={() => setHeroPaused((p) => !p)}
                        sx={{ minWidth: 44, minHeight: 44, color: '#FFFFFF', bgcolor: 'rgba(255, 255, 255, 0.12)', '&:hover': { bgcolor: 'rgba(255, 255, 255, 0.24)' } }}
                      >
                        {heroPaused ? <IconPlay sx={{ fontSize: 18 }} /> : <IconPause sx={{ fontSize: 18 }} />}
                      </IconButton>
                      <IconButton
                        size="small"
                        aria-label={language === 'vi' ? 'Ảnh tiếp theo' : 'Next slide'}
                        onClick={() => setHeroIndex((heroIndex + 1) % heroSlides.length)}
                        sx={{ minWidth: 44, minHeight: 44, color: '#FFFFFF', bgcolor: 'rgba(255, 255, 255, 0.12)', '&:hover': { bgcolor: 'rgba(255, 255, 255, 0.24)' } }}
                      >
                        <IconChevronRight sx={{ fontSize: 20 }} />
                      </IconButton>
                    </Stack>
                  </Box>
                </Box>

                {/* Floating Badges (Desktop XL+) */}
                <Box sx={{ display: { xs: 'none', xl: 'block' }, position: 'absolute', top: 14, left: -12, zIndex: 10 }}>
                  <FloatingBadge
                    icon={<IconBrain sx={{ fontSize: 20 }} />}
                    title={t.badgeAi}
                    subtitle={t.badgeAiDesc}
                    dark={false}
                  />
                </Box>

                <Box sx={{ display: { xs: 'none', xl: 'block' }, position: 'absolute', bottom: 88, right: -12, zIndex: 10 }}>
                  <FloatingBadge
                    icon={<IconShield sx={{ fontSize: 20 }} />}
                    title={t.badgeSecure}
                    subtitle={t.badgeSecureDesc}
                    delay="0.8s"
                    dark={false}
                  />
                </Box>
              </Box>
            </Grid>
          </Grid>
        </Box>

        {/* SECTION 2: QUICK ACCESS GRID (6 BENTO CARDS) — Cleveland Clinic Style */}
        <Box
          id="about"
          component={motion.section}
          initial="hidden"
          whileInView="show"
          viewport={{ once: true, amount: 0.15 }}
          variants={staggerContainerVariants}
          sx={{
            mb: { xs: 8, md: 12 },
            p: { xs: 2.5, sm: 4, md: 5 },
            borderRadius: { xs: 4, md: 6 },
            bgcolor: 'rgba(214, 235, 248, 0.45)',
            border: '1.5px solid rgba(36, 120, 207, 0.18)',
            boxShadow: '0 12px 36px rgba(18, 59, 93, 0.05)',
            position: 'relative',
          }}
        >
          {/* Animated Medical Staff Greeting Pill on Scroll */}
          <Box
            component={motion.div}
            initial={{ opacity: 0, scale: 0.9, y: 20 }}
            whileInView={{ opacity: 1, scale: 1, y: 0 }}
            viewport={{ once: true }}
            transition={{ duration: 0.5, ease: 'easeOut' }}
            sx={{
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              mb: 2.5,
            }}
          >
            <Box
              sx={{
                display: 'inline-flex',
                alignItems: 'center',
                gap: 1.5,
                px: 2.2,
                py: 0.9,
                borderRadius: 20,
                bgcolor: '#FFFFFF',
                border: '1px solid rgba(36, 120, 207, 0.2)',
                boxShadow: '0 6px 20px rgba(18, 59, 93, 0.06)',
              }}
            >
              <DoctorCharacter size={40} animate />
              <Typography sx={{ fontSize: '0.84rem', fontWeight: 750, color: '#123B5D' }}>
                {language === 'vi' ? 'Đội ngũ chuyên gia y tế & AI luôn thường trực 24/7' : 'Specialist Physicians & AI Telemetry On Duty 24/7'}
              </Typography>
              <PulseDot color="#047857" size={8} ping />
            </Box>
          </Box>

          <Box sx={{ textAlign: 'center', mb: 5 }}>
            <Typography variant="h3" component="h2" sx={{ fontWeight: 800, color: '#0F3454' }}>
              {language === 'vi' ? 'Tiện ích định hướng khám & Dịch vụ y tế' : 'Direct Clinical Pathways & Navigation'}
            </Typography>
            <Typography variant="body1" sx={{ color: '#415A72', mt: 1, maxWidth: 640, mx: 'auto' }}>
              {t.quickSubtitle}
            </Typography>
          </Box>

          <Grid container spacing={3}>
            {quickAccess.map((item, idx) => (
              <Grid key={idx} size={{ xs: 12, sm: 6, md: 4 }}>
                <motion.div
                  variants={staggerItemVariants}
                  whileHover={prefersReducedMotion ? undefined : { y: -4 }}
                  transition={{ duration: 0.2 }}
                  style={{ height: '100%' }}
                >
                  <Card
                    sx={{
                      height: '100%',
                      borderRadius: 3.5,
                      bgcolor: '#FFFFFF',
                      border: '1px solid rgba(27, 110, 194, 0.16)',
                      boxShadow: '0 6px 20px rgba(15, 52, 84, 0.06)',
                      transition: 'box-shadow 200ms ease, border-color 200ms ease, transform 200ms ease',
                      overflow: 'hidden',
                      display: 'flex',
                      flexDirection: 'column',
                      '&:hover': {
                        boxShadow: `0 14px 32px -4px ${alpha(item.color, 0.20)}`,
                        borderColor: alpha(item.color, 0.45),
                      },
                    }}
                  >
                    <CardActionArea
                      component={item.internal ? Link : 'a'}
                      to={item.internal ? item.href : undefined}
                      href={!item.internal ? item.href : undefined}
                      sx={{
                        height: '100%',
                        display: 'flex',
                        flexDirection: 'column',
                        alignItems: 'stretch',
                        justifyContent: 'flex-start',
                      }}
                    >
                      {/* Top Visual Hospital Photo Banner */}
                      <Box
                        sx={{
                          position: 'relative',
                          height: 144,
                          width: '100%',
                          overflow: 'hidden',
                          bgcolor: '#0F2537',
                        }}
                      >
                        <Box
                          component="img"
                          src={item.image}
                          alt={item.title}
                          width={640}
                          height={288}
                          loading="lazy"
                          decoding="async"
                          sx={{
                            width: '100%',
                            height: '100%',
                            objectFit: 'cover',
                            transition: 'transform 320ms ease',
                          }}
                        />
                        {/* Gradient overlay for contrast & rich hospital feel */}
                        <Box
                          sx={{
                            position: 'absolute',
                            inset: 0,
                            background: 'linear-gradient(180deg, rgba(18, 59, 93, 0.15) 0%, rgba(18, 59, 93, 0.6) 100%)',
                          }}
                        />
                        {/* Floating Icon Box */}
                        <Box
                          sx={{
                            position: 'absolute',
                            top: 12,
                            left: 14,
                            width: 38,
                            height: 38,
                            borderRadius: 2,
                            display: 'grid',
                            placeItems: 'center',
                            bgcolor: 'rgba(255, 255, 255, 0.95)',
                            color: item.color,
                            boxShadow: '0 4px 12px rgba(0, 0, 0, 0.15)',
                          }}
                        >
                          {item.icon}
                        </Box>
                        {/* Floating Badge */}
                        <Chip
                          label={item.badge}
                          size="small"
                          sx={{
                            position: 'absolute',
                            top: 14,
                            right: 14,
                            bgcolor: 'rgba(255, 255, 255, 0.94)',
                            color: item.color,
                            fontWeight: 800,
                            fontSize: '0.72rem',
                            boxShadow: '0 2px 8px rgba(0, 0, 0, 0.15)',
                          }}
                        />
                      </Box>

                      {/* Content Section with High Legibility */}
                      <Box sx={{ p: 2.5, flex: 1, display: 'flex', flexDirection: 'column', justifyContent: 'space-between' }}>
                        <Box>
                          <Typography variant="h6" sx={{ fontWeight: 800, color: '#123B5D', mb: 1, lineHeight: 1.3 }}>
                            {item.title}
                          </Typography>

                          <Typography variant="body2" sx={{ color: '#385570', lineHeight: 1.6, fontSize: '0.88rem' }}>
                            {item.body}
                          </Typography>
                        </Box>

                        <Box sx={{ mt: 2.5, pt: 1.5, borderTop: '1px solid rgba(36, 120, 207, 0.1)', display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
                          <Typography sx={{ fontWeight: 750, fontSize: '0.85rem', color: item.color }}>
                            {language === 'vi' ? 'Truy cập ngay →' : 'Access service →'}
                          </Typography>
                          {item.isEmergency && (
                            <PulseDot color="#DC2626" size={8} ping />
                          )}
                        </Box>
                      </Box>
                    </CardActionArea>
                  </Card>
                </motion.div>
              </Grid>
            ))}
          </Grid>
        </Box>

        {/* SECTION 3: 4-STEP CARE JOURNEY WITH ANIMATED DOCTOR & NURSE CHARACTERS */}
        <Box
          id="guide"
          component={motion.section}
          initial={{ opacity: 0, y: 40 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true, amount: 0.15 }}
          transition={{ duration: 0.7 }}
          sx={{
            mb: { xs: 8, md: 12 },
            p: { xs: 2.5, sm: 4, md: 5 },
            borderRadius: { xs: 4, md: 6 },
            bgcolor: 'rgba(214, 235, 248, 0.45)',
            border: '1.5px solid rgba(36, 120, 207, 0.18)',
            boxShadow: '0 12px 36px rgba(18, 59, 93, 0.05)',
            position: 'relative',
          }}
        >
          <Box sx={{ textAlign: 'center', mb: 6, scrollMarginTop: '96px' }}>
            <Typography variant="h3" component="h2" sx={{ fontWeight: 800, color: '#0F3454' }}>
              {t.guideTitle}
            </Typography>
            <Typography variant="body1" sx={{ color: '#415A72', mt: 1, maxWidth: 660, mx: 'auto' }}>
              {t.guideBody}
            </Typography>
          </Box>

          <Grid container spacing={4} sx={{ alignItems: 'center' }}>
            {/* Left: Interactive 4-step Cards */}
            <Grid size={{ xs: 12, md: 7 }}>
              <Stack spacing={2.5}>
                {CARE_STEPS.map((step, idx) => {
                  const isActive = idx === activeStepIndex
                  return (
                    <Box
                      key={step.step}
                      role="button"
                      tabIndex={0}
                      aria-pressed={isActive}
                      onClick={() => setActiveStepIndex(idx)}
                      onKeyDown={(e) => {
                        if (e.key === 'Enter' || e.key === ' ') {
                          e.preventDefault()
                          setActiveStepIndex(idx)
                        }
                      }}
                      sx={{
                        p: 3,
                        borderRadius: 3.5,
                        cursor: 'pointer',
                        bgcolor: isActive ? '#FFFFFF' : 'rgba(255, 255, 255, 0.72)',
                        border: '2px solid',
                        borderColor: isActive ? '#1B6EC2' : 'rgba(27, 110, 194, 0.14)',
                        boxShadow: isActive
                          ? '0 10px 28px -4px rgba(27, 110, 194, 0.16)'
                          : '0 2px 8px rgba(15, 52, 84, 0.03)',
                        transition: 'background-color 200ms ease, border-color 200ms ease, box-shadow 200ms ease',
                      }}
                    >
                      <Stack direction="row" spacing={2.5} sx={{ alignItems: 'flex-start' }}>
                        <Box
                          sx={{
                            width: 44,
                            height: 44,
                            borderRadius: 2.5,
                            bgcolor: isActive ? '#1B6EC2' : '#E6F1FA',
                            color: isActive ? '#FFFFFF' : '#0F3454',
                            display: 'grid',
                            placeItems: 'center',
                            fontWeight: 800,
                            fontSize: '1.05rem',
                            fontVariantNumeric: 'tabular-nums',
                            flexShrink: 0,
                          }}
                        >
                          {step.step}
                        </Box>
                        <Box sx={{ flex: 1, minWidth: 0 }}>
                          <Stack direction="row" spacing={1.5} sx={{ alignItems: 'center', mb: 0.5, flexWrap: 'wrap', gap: 1 }}>
                            <Typography variant="h6" component="h3" sx={{ fontWeight: 700, color: '#0F3454' }}>
                              {language === 'vi' ? step.title_vi : step.title_en}
                            </Typography>
                            <Chip label={step.time} size="small" sx={{ bgcolor: '#E6F1FA', color: '#0F3454', fontWeight: 700, fontSize: '0.75rem' }} />
                            <Chip label={step.badge} size="small" variant="outlined" sx={{ borderColor: 'rgba(27, 110, 194, 0.3)', color: '#1B6EC2', fontWeight: 700, fontSize: '0.75rem' }} />
                          </Stack>
                          <Typography variant="body2" sx={{ color: '#415A72', lineHeight: 1.6, mb: 1 }}>
                            {language === 'vi' ? step.summary_vi : step.summary_en}
                          </Typography>
                          {isActive && (
                            <Box sx={{ p: 1.5, borderRadius: 2, bgcolor: '#F0FDF4', border: '1px solid rgba(4, 120, 87, 0.24)', display: 'flex', alignItems: 'flex-start', gap: 1 }}>
                              <IconSparkles sx={{ fontSize: 18, color: '#047857', mt: 0.2, flexShrink: 0 }} />
                              <Typography variant="caption" sx={{ color: '#065F46', fontWeight: 600 }}>
                                {language === 'vi' ? step.tip_vi : step.tip_en}
                              </Typography>
                            </Box>
                          )}
                        </Box>
                      </Stack>
                    </Box>
                  )
                })}
              </Stack>
            </Grid>

            {/* Right: Hospital Photo & Character Illustration that reacts to Active Step */}
            <Grid size={{ xs: 12, md: 5 }}>
              <Box
                sx={{
                  bgcolor: '#FFFFFF',
                  borderRadius: 4,
                  p: 3,
                  border: '1.5px solid rgba(36, 120, 207, 0.16)',
                  boxShadow: '0 16px 40px -10px rgba(18, 59, 93, 0.08)',
                  textAlign: 'center',
                  display: 'flex',
                  flexDirection: 'column',
                  alignItems: 'center',
                  justifyContent: 'center',
                  minHeight: 480,
                }}
              >
                {/* Active Step Hospital Scene Photo */}
                <Box
                  sx={{
                    width: '100%',
                    height: 180,
                    borderRadius: 3,
                    overflow: 'hidden',
                    mb: 2.5,
                    position: 'relative',
                    boxShadow: '0 8px 24px rgba(18, 59, 93, 0.12)',
                    border: '1px solid rgba(36, 120, 207, 0.15)',
                    bgcolor: '#0F2537',
                  }}
                >
                  <AnimatePresence mode="wait">
                    <motion.img
                      key={CARE_STEPS[activeStepIndex].step}
                      src={CARE_STEPS[activeStepIndex].image}
                      alt={CARE_STEPS[activeStepIndex].title_vi}
                      initial={{ opacity: 0, scale: 1.05 }}
                      animate={{ opacity: 1, scale: 1 }}
                      exit={{ opacity: 0 }}
                      transition={{ duration: 0.35 }}
                      style={{ width: '100%', height: '100%', objectFit: 'cover' }}
                    />
                  </AnimatePresence>
                  <Box
                    sx={{
                      position: 'absolute',
                      bottom: 0,
                      left: 0,
                      right: 0,
                      p: 1.2,
                      background: 'linear-gradient(180deg, transparent 0%, rgba(18, 59, 93, 0.8) 100%)',
                      color: 'white',
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'space-between',
                    }}
                  >
                    <Typography variant="caption" sx={{ color: '#FFFFFF', fontWeight: 800, fontSize: '0.8rem' }}>
                      {`Bước ${CARE_STEPS[activeStepIndex].step}: ${language === 'vi' ? CARE_STEPS[activeStepIndex].title_vi : CARE_STEPS[activeStepIndex].title_en}`}
                    </Typography>
                    <Chip
                      label={CARE_STEPS[activeStepIndex].time}
                      size="small"
                      sx={{ bgcolor: 'rgba(255, 255, 255, 0.95)', color: '#123B5D', fontWeight: 750, height: 22, fontSize: '0.7rem' }}
                    />
                  </Box>
                </Box>

                <AnimatePresence mode="wait">
                  {CARE_STEPS[activeStepIndex].character === 'nurse' && (
                    <motion.div
                      key="nurse"
                      initial={{ opacity: 0, scale: 0.9 }}
                      animate={{ opacity: 1, scale: 1 }}
                      exit={{ opacity: 0, scale: 0.9 }}
                      transition={{ duration: 0.4 }}
                    >
                      <NurseCharacter size={240} animate />
                      <Typography variant="h6" sx={{ fontWeight: 800, color: '#123B5D', mt: 2 }}>
                        {language === 'vi' ? 'Điều dưỡng Hướng dẫn & Tiếp nhận' : 'Intake & Care Nurse'}
                      </Typography>
                      <Typography variant="body2" sx={{ color: '#4B637B', mt: 0.5, maxWidth: 300, mx: 'auto' }}>
                        {language === 'vi' ? 'Đón tiếp ân cần, hướng dẫn đo sinh hiệu và phát số thứ tự phòng khám.' : 'Warm welcome, vitals assessment, and automated room queue routing.'}
                      </Typography>
                    </motion.div>
                  )}

                  {CARE_STEPS[activeStepIndex].character === 'doctor' && (
                    <motion.div
                      key="doctor"
                      initial={{ opacity: 0, scale: 0.9 }}
                      animate={{ opacity: 1, scale: 1 }}
                      exit={{ opacity: 0, scale: 0.9 }}
                      transition={{ duration: 0.4 }}
                    >
                      <DoctorCharacter size={240} animate />
                      <Typography variant="h6" sx={{ fontWeight: 800, color: '#123B5D', mt: 2 }}>
                        {language === 'vi' ? 'Bác sĩ Chuyên khoa Thăm khám' : 'Consulting Specialist'}
                      </Typography>
                      <Typography variant="body2" sx={{ color: '#4B637B', mt: 0.5, maxWidth: 300, mx: 'auto' }}>
                        {language === 'vi' ? 'Thăm khám tận tâm, chỉ định cận lâm sàng và phác đồ điều trị an toàn.' : 'Dedicated specialist exam, evidence-based diagnosis, and personalized regimen.'}
                      </Typography>
                    </motion.div>
                  )}

                  {CARE_STEPS[activeStepIndex].character === 'scanner' && (
                    <motion.div
                      key="scanner"
                      initial={{ opacity: 0, scale: 0.9 }}
                      animate={{ opacity: 1, scale: 1 }}
                      exit={{ opacity: 0, scale: 0.9 }}
                      transition={{ duration: 0.4 }}
                    >
                      <AiScannerIllustration size={300} animate />
                      <Typography variant="h6" sx={{ fontWeight: 800, color: '#123B5D', mt: 2 }}>
                        {language === 'vi' ? 'AI DenseNet121 & Grad-CAM' : 'AI DenseNet121 & Heatmap'}
                      </Typography>
                      <Typography variant="body2" sx={{ color: '#4B637B', mt: 0.5, maxWidth: 320, mx: 'auto' }}>
                        {language === 'vi' ? 'Phân tích tự động 14 bệnh lý phổi song song với bác sĩ chẩn đoán hình ảnh.' : 'Parallel AI inference detecting 14 chest pathologies in 3.2 seconds.'}
                      </Typography>
                    </motion.div>
                  )}
                </AnimatePresence>
              </Box>
            </Grid>
          </Grid>
        </Box>

        {/* SECTION 4: CLINICAL DEPARTMENTS SHOWCASE — Vinmec / Cleveland Clinic */}
        <Box
          id="departments"
          component={motion.section}
          initial="hidden"
          whileInView="show"
          viewport={{ once: true, amount: 0.15 }}
          variants={staggerContainerVariants}
          sx={{
            mb: { xs: 8, md: 12 },
            p: { xs: 2.5, sm: 4, md: 5 },
            borderRadius: { xs: 4, md: 6 },
            bgcolor: 'rgba(214, 235, 248, 0.45)',
            border: '1.5px solid rgba(36, 120, 207, 0.18)',
            boxShadow: '0 12px 36px rgba(18, 59, 93, 0.05)',
            position: 'relative',
          }}
        >
          <Box sx={{ textAlign: 'center', mb: 5 }}>
            <Box
              component={motion.div}
              initial={{ opacity: 0, scale: 0.9 }}
              whileInView={{ opacity: 1, scale: 1 }}
              viewport={{ once: true }}
              transition={{ duration: 0.5 }}
              sx={{ display: 'inline-flex', alignItems: 'center', gap: 1.5, px: 2.2, py: 0.8, borderRadius: 20, bgcolor: '#FFFFFF', border: '1px solid rgba(21, 184, 200, 0.25)', boxShadow: '0 4px 16px rgba(18, 59, 93, 0.04)', mb: 2 }}
            >
              <NurseCharacter size={36} animate />
              <Typography variant="caption" sx={{ color: '#123B5D', fontWeight: 750, fontSize: '0.82rem' }}>
                {language === 'vi' ? 'Hơn 50 Bác sĩ Chuyên khoa & Cận lâm sàng kỹ thuật cao' : 'Over 50 Specialists & High-Precision Diagnostics'}
              </Typography>
            </Box>
            <Typography variant="h3" component="h2" sx={{ fontWeight: 800, color: '#0F3454', mt: 0.5 }}>
              {t.departmentsTitle}
            </Typography>
            <Typography variant="body1" sx={{ color: '#415A72', mt: 1, maxWidth: 640, mx: 'auto' }}>
              {t.departmentsSubtitle}
            </Typography>
          </Box>

          <Grid container spacing={3}>
            {displayedDepartments.map((dept, idx) => (
              <Grid key={idx} size={{ xs: 12, sm: 6, md: 4 }}>
                <motion.div
                  variants={staggerItemVariants}
                  whileHover={prefersReducedMotion ? undefined : { y: -4 }}
                  transition={{ duration: 0.2 }}
                  style={{ height: '100%' }}
                >
                  <Card
                    sx={{
                      height: '100%',
                      borderRadius: 3.5,
                      bgcolor: '#FFFFFF',
                      border: '1px solid rgba(27, 110, 194, 0.16)',
                      boxShadow: '0 6px 20px rgba(15, 52, 84, 0.06)',
                      display: 'flex',
                      flexDirection: 'column',
                      overflow: 'hidden',
                      transition: 'box-shadow 200ms ease, border-color 200ms ease, transform 200ms ease',
                      '&:hover': {
                        boxShadow: `0 14px 32px -4px ${alpha(dept.color, 0.20)}`,
                        borderColor: alpha(dept.color, 0.45),
                      },
                    }}
                  >
                    {/* Department Hospital Facility Photo */}
                    <Box sx={{ position: 'relative', height: 140, width: '100%', overflow: 'hidden', bgcolor: '#0F2537' }}>
                      <Box
                        component="img"
                        src={dept.image}
                        alt={language === 'vi' ? dept.name_vi : dept.name_en}
                        width={640}
                        height={280}
                        loading="lazy"
                        decoding="async"
                        sx={{
                          width: '100%',
                          height: '100%',
                          objectFit: 'cover',
                          transition: 'transform 320ms ease',
                        }}
                      />
                      <Box
                        sx={{
                          position: 'absolute',
                          inset: 0,
                          background: 'linear-gradient(180deg, rgba(18, 59, 93, 0.15) 0%, rgba(18, 59, 93, 0.7) 100%)',
                        }}
                      />
                      <Box
                        sx={{
                          position: 'absolute',
                          top: 12,
                          left: 14,
                          width: 36,
                          height: 36,
                          borderRadius: 2,
                          bgcolor: 'rgba(255, 255, 255, 0.95)',
                          color: dept.color,
                          display: 'grid',
                          placeItems: 'center',
                          boxShadow: '0 4px 12px rgba(0,0,0,0.15)',
                        }}
                      >
                        {dept.icon}
                      </Box>
                      <Chip
                        label={language === 'vi' ? dept.badge_vi : dept.badge_en}
                        size="small"
                        sx={{
                          position: 'absolute',
                          top: 12,
                          right: 12,
                          bgcolor: 'rgba(255, 255, 255, 0.94)',
                          color: dept.color,
                          fontWeight: 800,
                          fontSize: '0.7rem',
                          boxShadow: '0 2px 8px rgba(0,0,0,0.15)',
                        }}
                      />
                      <Typography
                        sx={{
                          position: 'absolute',
                          bottom: 10,
                          left: 14,
                          right: 14,
                          color: '#FFFFFF',
                          fontWeight: 850,
                          fontSize: '1.05rem',
                          textShadow: '0 2px 6px rgba(0,0,0,0.6)',
                        }}
                      >
                        {language === 'vi' ? dept.name_vi : dept.name_en}
                      </Typography>
                    </Box>

                    {/* Department Body Information */}
                    <Box sx={{ p: 2.5, flex: 1, display: 'flex', flexDirection: 'column', justifyContent: 'space-between' }}>
                      <Typography variant="body2" sx={{ color: '#385570', lineHeight: 1.6, mb: 2, fontSize: '0.88rem' }}>
                        {language === 'vi' ? dept.desc_vi : dept.desc_en}
                      </Typography>

                      <Box sx={{ pt: 1.5, borderTop: '1px solid rgba(27, 110, 194, 0.12)', display: 'flex', alignItems: 'center', gap: 0.8 }}>
                        <IconStethoscope sx={{ fontSize: 16, color: '#1B6EC2', flexShrink: 0 }} />
                        <Typography variant="caption" sx={{ color: '#1B6EC2', fontWeight: 700, fontSize: '0.8rem' }}>
                          {language === 'vi' ? dept.doctor_vi : dept.doctor_en}
                        </Typography>
                      </Box>
                    </Box>
                  </Card>
                </motion.div>
              </Grid>
            ))}
          </Grid>
        </Box>

        {/* SECTION 5: PATIENT PORTAL & SMART QR CODE (100% REGRESSION-FREE) */}
        <Box
          component={motion.section}
          initial={{ opacity: 0, y: 40 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true, amount: 0.15 }}
          transition={{ duration: 0.7 }}
          sx={{ mb: { xs: 8, md: 12 } }}
        >
          <Card
            sx={{
              borderRadius: 4.5,
              border: '1px solid rgba(36, 120, 207, 0.18)',
              boxShadow: '0 20px 50px -10px rgba(18, 59, 93, 0.12)',
              bgcolor: '#FFFFFF',
              overflow: 'hidden',
            }}
          >
            <Grid container spacing={0} sx={{ alignItems: 'center' }}>
              {/* Left QR Info & Instructions */}
              <Grid size={{ xs: 12, md: 7 }} sx={{ p: { xs: 4, md: 6 } }}>
                <Box
                  sx={{
                    display: 'inline-flex',
                    alignItems: 'center',
                    gap: 1,
                    px: 1.8,
                    py: 0.6,
                    borderRadius: 10,
                    bgcolor: '#E0F2FE',
                    color: '#0369A1',
                    fontWeight: 750,
                    fontSize: '0.8rem',
                    mb: 2.5,
                  }}
                >
                  <PulseDot color="#0369A1" size={8} />
                  CỔNG THÔNG TIN BỆNH NHÂN DI ĐỘNG
                </Box>

                <Typography variant="h3" sx={{ fontWeight: 850, color: '#123B5D', mb: 2 }}>
                  {t.patientPortalTitle}
                </Typography>

                <Typography variant="body1" sx={{ color: '#4B637B', lineHeight: 1.65, mb: 3 }}>
                  {t.patientPortalBody}
                </Typography>

                {/* Scan Steps */}
                <Stack spacing={1.5} sx={{ mb: 4 }}>
                  <Stack direction="row" spacing={1.5} sx={{ alignItems: 'center' }}>
                    <Box sx={{ width: 24, height: 24, borderRadius: '50%', bgcolor: '#E7F5FF', color: '#1B6EC2', display: 'grid', placeItems: 'center', fontWeight: 800, fontSize: '0.8rem' }}>1</Box>
                    <Typography variant="body2" sx={{ color: '#123B5D', fontWeight: 650 }}>{t.scanGuide}</Typography>
                  </Stack>
                  <Stack direction="row" spacing={1.5} sx={{ alignItems: 'center' }}>
                    <Box sx={{ width: 24, height: 24, borderRadius: '50%', bgcolor: '#E7F5FF', color: '#1B6EC2', display: 'grid', placeItems: 'center', fontWeight: 800, fontSize: '0.8rem' }}>2</Box>
                    <Typography variant="body2" sx={{ color: '#123B5D', fontWeight: 650 }}>{t.lanGuide}</Typography>
                  </Stack>
                </Stack>

                {/* Direct Action */}
                <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2}>
                  <Button
                    component={Link}
                    to={patientLoginUrl || '/login'}
                    variant="contained"
                    size="large"
                    sx={{
                      borderRadius: 3,
                      fontWeight: 750,
                      px: 3.5,
                      background: 'linear-gradient(135deg, #123B5D 0%, #2478CF 100%)',
                    }}
                  >
                    {language === 'vi' ? 'Đăng nhập ngay trên trình duyệt' : 'Sign In On This Browser'}
                  </Button>
                </Stack>
              </Grid>

              {/* Right QR Display Container with Guiding Receptionist & Quiet Zone QR */}
              <Grid
                size={{ xs: 12, md: 5 }}
                sx={{
                  bgcolor: '#F3FAFF',
                  p: { xs: 3, md: 4 },
                  display: 'flex',
                  flexDirection: 'column',
                  alignItems: 'center',
                  justifyContent: 'center',
                  borderLeft: { md: '1px solid rgba(36, 120, 207, 0.12)' },
                  position: 'relative',
                }}
              >
                <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2.5} sx={{ alignItems: 'center', justifyContent: 'center' }}>
                  {/* Receptionist Guiding Character */}
                  <Box
                    component={motion.div}
                    initial={{ opacity: 0, scale: 0.85, x: -20 }}
                    whileInView={{ opacity: 1, scale: 1, x: 0 }}
                    viewport={{ once: true }}
                    transition={{ duration: 0.6, ease: 'easeOut' }}
                    sx={{ display: { xs: 'none', lg: 'block' }, textAlign: 'center' }}
                  >
                    <ReceptionistGuidingCharacter size={165} animate />
                    <Typography variant="caption" sx={{ display: 'block', fontWeight: 700, color: '#1B6EC2', mt: 0.5 }}>
                      {language === 'vi' ? 'Tiếp đón hướng dẫn' : 'Guided Intake'}
                    </Typography>
                  </Box>

                  {patientLoginUrl ? (
                    /* QR Frame Card */
                    <Box
                      sx={{
                        bgcolor: '#FFFFFF',
                        p: 2.5,
                        borderRadius: 4,
                        boxShadow: '0 12px 36px rgba(18, 59, 93, 0.14)',
                        border: '1px solid rgba(36, 120, 207, 0.15)',
                        position: 'relative',
                        overflow: 'hidden',
                      }}
                    >
                      {/* Quiet Zone Padding around QR Code */}
                      <Box
                        sx={{
                          position: 'relative',
                          width: 190,
                          height: 190,
                          display: 'grid',
                          placeItems: 'center',
                          bgcolor: '#FFFFFF',
                          p: 1.5,
                        }}
                      >
                        <QRCodeSVG
                          value={patientLoginUrl}
                          size={168}
                          level="M"
                          bgColor="#FFFFFF"
                          fgColor="#0E2439"
                        />

                        {/* Animated Laser Scanning Line */}
                        <motion.div
                          animate={{ top: ['6%', '92%', '6%'] }}
                          transition={{ duration: 2.8, repeat: Infinity, ease: 'easeInOut' }}
                          style={{
                            position: 'absolute',
                            left: 10,
                            right: 10,
                            height: 3,
                            background: 'linear-gradient(90deg, transparent 0%, #0369A1 50%, transparent 100%)',
                            boxShadow: '0 0 12px #0369A1, 0 0 20px #38BDF8',
                            borderRadius: 2,
                            zIndex: 5,
                            pointerEvents: 'none',
                          }}
                        />
                      </Box>

                      <Typography
                        variant="caption"
                        sx={{
                          display: 'block',
                          textAlign: 'center',
                          mt: 1.5,
                          color: '#4B637B',
                          fontWeight: 650,
                          wordBreak: 'break-all',
                          fontSize: '0.72rem',
                        }}
                      >
                        {patientLoginUrl}
                      </Typography>
                    </Box>
                  ) : (
                    /* Local-Only Mode Informational Card (per docs/LAN-QR-PATIENT-LOGIN.md) */
                    <Box
                      sx={{
                        bgcolor: '#FFFFFF',
                        p: 2.5,
                        borderRadius: 4,
                        boxShadow: '0 8px 24px rgba(18, 59, 93, 0.08)',
                        border: '1px dashed rgba(36, 120, 207, 0.3)',
                        maxWidth: 240,
                        textAlign: 'center',
                      }}
                    >
                      <Box
                        sx={{
                          width: 44,
                          height: 44,
                          borderRadius: '50%',
                          bgcolor: '#E0F2FE',
                          color: '#0369A1',
                          display: 'grid',
                          placeItems: 'center',
                          mx: 'auto',
                          mb: 1.5,
                        }}
                      >
                        <IconShield sx={{ fontSize: 24 }} />
                      </Box>
                      <Typography variant="subtitle2" sx={{ fontWeight: 800, color: '#123B5D', mb: 0.8, fontSize: '0.85rem' }}>
                        {language === 'vi' ? 'Chế độ Cục bộ (Local-Only)' : 'Local-Only Mode'}
                      </Typography>
                      <Typography variant="caption" sx={{ color: '#4B637B', display: 'block', mb: 2, lineHeight: 1.45, fontSize: '0.72rem' }}>
                        {t.qrUnavailable}
                      </Typography>
                      <Button
                        component={Link}
                        to="/login"
                        variant="outlined"
                        size="small"
                        sx={{
                          minHeight: 44,
                          borderRadius: 2,
                          fontWeight: 700,
                          textTransform: 'none',
                          borderColor: '#1B6EC2',
                          color: '#1B6EC2',
                          fontSize: '0.78rem',
                        }}
                      >
                        {language === 'vi' ? 'Mở Cổng Đăng Nhập' : 'Open Login Portal'}
                      </Button>
                    </Box>
                  )}
                </Stack>
              </Grid>
            </Grid>
          </Card>
        </Box>

        {/* SECTION 6: HOSPITAL NEWS & CLINICAL INSIGHTS — FV / Tâm Anh Inspired */}
        <Box
          id="news"
          component={motion.section}
          initial="hidden"
          whileInView="show"
          viewport={{ once: true, amount: 0.15 }}
          variants={staggerContainerVariants}
          sx={{
            mb: { xs: 8, md: 12 },
            p: { xs: 2.5, sm: 4, md: 5 },
            borderRadius: { xs: 4, md: 6 },
            bgcolor: 'rgba(214, 235, 248, 0.45)',
            border: '1.5px solid rgba(36, 120, 207, 0.18)',
            boxShadow: '0 12px 36px rgba(18, 59, 93, 0.05)',
            position: 'relative',
          }}
        >
          <Box sx={{ textAlign: 'center', mb: 5 }}>
            <Typography variant="h3" component="h2" sx={{ fontWeight: 800, color: '#0F3454' }}>
              {t.latestTitle}
            </Typography>
            <Typography variant="body1" sx={{ color: '#415A72', mt: 1, maxWidth: 640, mx: 'auto' }}>
              {t.latestSubtitle}
            </Typography>
          </Box>

          <Grid container spacing={3}>
            {displayedNews.map(post => (
              <Grid key={post.id} size={{ xs: 12, md: 4 }}>
                <motion.div
                  variants={staggerItemVariants}
                  whileHover={prefersReducedMotion ? undefined : { y: -4 }}
                  transition={{ duration: 0.2 }}
                  style={{ height: '100%' }}
                >
                  <Card
                    sx={{
                      height: '100%',
                      borderRadius: 3.5,
                      border: '1px solid rgba(27, 110, 194, 0.14)',
                      boxShadow: '0 6px 20px rgba(15, 52, 84, 0.05)',
                      display: 'flex',
                      flexDirection: 'column',
                      overflow: 'hidden',
                    }}
                  >
                    <Box sx={{ aspectRatio: '16/9', overflow: 'hidden', bgcolor: '#E2EAF1' }}>
                      <img
                        src={post.image}
                        alt={language === 'vi' ? post.title_vi : post.title_en}
                        width={640}
                        height={360}
                        loading="lazy"
                        decoding="async"
                        style={{ width: '100%', height: '100%', objectFit: 'cover', display: 'block' }}
                      />
                    </Box>
                    <Box sx={{ p: 3, flex: 1, display: 'flex', flexDirection: 'column', justifyContent: 'space-between' }}>
                      <Box>
                        <Stack direction="row" sx={{ justifyContent: 'space-between', alignItems: 'center', mb: 1.5 }}>
                          <Chip
                            label={language === 'vi' ? post.category_vi : post.category_en}
                            size="small"
                            sx={{ bgcolor: '#E6F1FA', color: '#1B6EC2', fontWeight: 700, fontSize: '0.75rem' }}
                          />
                          <Typography variant="caption" sx={{ color: '#415A72', fontWeight: 600 }}>
                            {formatPublished(post.published_at, language)}
                          </Typography>
                        </Stack>

                        <Typography variant="h6" component="h3" sx={{ fontWeight: 700, color: '#0F3454', mb: 1.2, lineHeight: 1.35 }}>
                          {language === 'vi' ? post.title_vi : post.title_en}
                        </Typography>

                        <Typography variant="body2" sx={{ color: '#415A72', lineHeight: 1.6, mb: 2 }}>
                          {language === 'vi' ? post.summary_vi : post.summary_en}
                        </Typography>
                      </Box>

                      <Button
                        component={Link}
                        to={`/news/${post.slug}`}
                        size="small"
                        sx={{ alignSelf: 'flex-start', minHeight: 44, px: 1, mx: -1, fontWeight: 700, color: '#1B6EC2' }}
                      >
                        {t.read} →
                      </Button>
                    </Box>
                  </Card>
                </motion.div>
              </Grid>
            ))}
          </Grid>
        </Box>
      </Container>

      {/* SECTION 7: HOSPITAL FOOTER — International Healthcare Standards */}
      <Box
        id="contact"
        component="footer"
        sx={{
          bgcolor: '#123B5D',
          color: '#FFFFFF',
          pt: 8,
          pb: 5,
          borderTop: '1px solid rgba(255, 255, 255, 0.1)',
        }}
      >
        <Container maxWidth="xl">
          <Grid container spacing={5} sx={{ mb: 6 }}>
            {/* Col 1: Identity & Licensing */}
            <Grid size={{ xs: 12, md: 4 }}>
              <Stack direction="row" spacing={1.5} sx={{ alignItems: 'center', mb: 2 }}>
                <Box
                  sx={{
                    width: 40,
                    height: 40,
                    borderRadius: 2.5,
                    background: 'linear-gradient(135deg, #2478CF 0%, #15B8C8 100%)',
                    display: 'grid',
                    placeItems: 'center',
                    color: 'white',
                  }}
                >
                  <IconHospital sx={{ fontSize: 20 }} />
                </Box>
                <Typography variant="h6" sx={{ fontWeight: 900, color: 'white', letterSpacing: '0.04em' }}>
                  MEDVISION
                </Typography>
              </Stack>
              <Typography variant="body2" sx={{ color: '#CBDCEB', lineHeight: 1.65, mb: 2.5 }}>
                {t.fallback}
              </Typography>
              <Typography variant="caption" sx={{ color: '#CBDCEB', display: 'block', lineHeight: 1.6 }}>
                {language === 'vi'
                  ? 'Hệ thống phần mềm hỗ trợ chẩn đoán hình ảnh và quản trị luồng khám bệnh viện số. Dữ liệu thử nghiệm và mô hình AI phục vụ mục đích nghiên cứu học thuật, không thay thế chẩn đoán y khoa chính thức.'
                  : 'Digital hospital workflow and AI radiology decision-support system. Synthetic evaluation data and AI models are intended for research purposes and do not replace official clinical diagnoses.'}
              </Typography>
            </Grid>

            {/* Col 2: Clinical Departments */}
            <Grid size={{ xs: 12, sm: 6, md: 4 }}>
              <Typography variant="subtitle1" sx={{ fontWeight: 800, color: '#FFFFFF', mb: 2 }}>
                {t.departmentsTitle}
              </Typography>
              <Stack spacing={1}>
                {displayedDepartments.map((dept, i) => (
                  <Typography key={i} variant="body2" sx={{ color: '#CBDCEB' }}>
                    • {language === 'vi' ? dept.name_vi : dept.name_en}
                  </Typography>
                ))}
              </Stack>
            </Grid>

            {/* Col 3: Contact & Emergency */}
            <Grid size={{ xs: 12, sm: 6, md: 4 }}>
              <Typography variant="subtitle1" sx={{ fontWeight: 800, color: '#FFFFFF', mb: 2 }}>
                {t.hospitalInfo}
              </Typography>
              <Stack spacing={1.5}>
                <Stack direction="row" spacing={1.2} sx={{ alignItems: 'flex-start' }}>
                  <IconMapPin sx={{ fontSize: 18, color: '#7DD3FC', mt: 0.3, flexShrink: 0 }} />
                  <Typography variant="body2" sx={{ color: '#E2E8F0' }}>
                    {profile?.address || 'Khu Y tế Kỹ thuật cao, Đường số 5, Q. Liên Chiểu, TP. Đà Nẵng'}
                  </Typography>
                </Stack>
                <Stack direction="row" spacing={1.2} sx={{ alignItems: 'center' }}>
                  <IconPhone sx={{ fontSize: 18, color: '#FCA5A5', flexShrink: 0 }} />
                  <Typography variant="body2" sx={{ color: '#E2E8F0' }}>
                    {language === 'vi' ? 'Cấp cứu khẩn cấp 24/7: ' : '24/7 Emergency: '}
                    <strong>{profile?.phone || '1900 6868'}</strong>
                  </Typography>
                </Stack>
                <Stack direction="row" spacing={1.2} sx={{ alignItems: 'flex-start' }}>
                  <IconClock sx={{ fontSize: 18, color: '#6EE7B7', mt: 0.3, flexShrink: 0 }} />
                  <Typography variant="body2" sx={{ color: '#E2E8F0' }}>
                    {(language === 'en' && profile?.opening_hours_en) ||
                      profile?.opening_hours_vi ||
                      (language === 'vi'
                        ? 'Khám ngoại trú: 07:00 — 18:00 (Thứ 2 đến Chủ nhật)'
                        : 'Outpatient hours: 07:00 — 18:00 (Monday to Sunday)')}
                  </Typography>
                </Stack>
                <Stack direction="row" spacing={1.2} sx={{ alignItems: 'center' }}>
                  <IconMail sx={{ fontSize: 18, color: '#7DD3FC', flexShrink: 0 }} />
                  <Typography variant="body2" sx={{ color: '#E2E8F0' }}>
                    Email: {profile?.email || 'contact@medvision.health.vn'}
                  </Typography>
                </Stack>
              </Stack>
            </Grid>
          </Grid>

          <Box sx={{ pt: 4, borderTop: '1px solid rgba(255, 255, 255, 0.1)', textAlign: 'center' }}>
            <Typography variant="caption" sx={{ color: '#CBDCEB' }}>
              © {new Date().getFullYear()} MedVision AI Hospital Platform. All rights reserved. {t.privacy}
            </Typography>
          </Box>
        </Container>
      </Box>
    </Box>
  )
}
