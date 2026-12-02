import { useEffect, useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import {
  Alert,
  Avatar,
  Box,
  Button,
  Card,
  CardContent,
  Chip,
  MenuItem,
  Paper,
  Skeleton,
  Stack,
  Tab,
  Tabs,
  TextField,
  Typography,
} from '@mui/material'
import { Link, useLocation, useOutletContext, useParams } from 'react-router-dom'
import { ApiError, api, type CurrentUser } from '../../services/api/client'
import { Department, DiagnosticAttachment, Encounter, Service } from './types'
import { DoctorDecisionSupportPanel } from './DoctorDecisionSupportPanel'
import { DoctorPatientContext } from './DoctorPatientContext'
import { DoctorEncounterStudyWorkspace } from './DoctorEncounterStudyWorkspace'
import { DiagnosticOrderBuilder } from './DiagnosticOrderBuilder'
import { PrescriptionEditor } from './PrescriptionEditor'
import { workflowLabel } from './labels'
import { QueryState } from '../../components/common/QueryState'
import { useToast } from '../../components/common/ToastProvider'
import { useTranslation } from 'react-i18next'
import {
  IconActivity,
  IconBed,
  IconBrain,
  IconCheck,
  IconFlask,
  IconPill,
  IconRadiology,
  IconStethoscope,
  IconUser,
} from '../../components/common/MedicalIcons'

export function DoctorEncounterPage() {
  const { id = '' } = useParams()
  const me = useOutletContext<CurrentUser>()
  const location = useLocation()
  const cache = useQueryClient()
  const toast = useToast()
  const { i18n } = useTranslation()

  // State: Tab selection
  const [currentTab, setCurrentTab] = useState(0)

  // State: Order selection & drafts
  const [selectedServices, setSelectedServices] = useState<string[]>([])
  const [orderDrafts, setOrderDrafts] = useState<
    Record<string, { priority: string; notes: string; destination_room_id?: string }>
  >({})

  // Controlled draft state for Clinical Information (preserves values across tab switches!)
  const [clinicalDraft, setClinicalDraft] = useState({
    initial_symptoms: '',
    symptom_duration: '',
    physical_examination: '',
    vital_signs: '',
    initial_notes: '',
    organ_system: 'OTHER',
  })
  const [vitalsHelper, setVitalsHelper] = useState({
    pulse: '',
    temp: '',
    bp: '',
    resp: '',
    spo2: '',
    heightCm: '',
    weightKg: '',
  })
  const [clinicalInitialized, setClinicalInitialized] = useState(false)

  // Controlled draft state for Diagnosis
  const [diagnosisDraft, setDiagnosisDraft] = useState({
    code: '',
    name: '',
    notes: '',
  })

  // Controlled draft state for Admission
  const [admissionDraft, setAdmissionDraft] = useState({
    department_id: '',
    reason: '',
  })

  // Queries
  const encounter = useQuery({
    queryKey: ['encounter', id],
    queryFn: () => api<Encounter>('/encounters/' + id),
    enabled: !!id,
  })
  const services = useQuery({
    queryKey: ['hospital-services'],
    queryFn: () => api<Service[]>('/hospital/services'),
  })
  const systems = useQuery({
    queryKey: ['clinical-systems'],
    queryFn: () => api<Array<{ code: string; name_vi: string }>>('/hospital/clinical-systems'),
  })
  const departments = useQuery({
    queryKey: ['hospital-departments'],
    queryFn: () => api<Department[]>('/hospital/departments'),
  })

  const downloadAttachment = useMutation({
    mutationFn: async (att: DiagnosticAttachment) => {
      const content = await api<ArrayBuffer>('/diagnostic-attachments/' + att.id + '/file', {}, true, 'binary')
      const url = URL.createObjectURL(new Blob([content], { type: att.mime_type }))
      const anchor = document.createElement('a')
      anchor.href = url
      anchor.download = att.title
      anchor.click()
      URL.revokeObjectURL(url)
    },
  })

  // Mutation
  const mutation = useMutation({
    mutationFn: ({ path, method = 'POST', body }: { path: string; method?: string; body: object; successMessage?: string }) =>
      api(path, { method, body: JSON.stringify(body) }),
    onSuccess: (_data, vars) => {
      void cache.invalidateQueries({ queryKey: ['encounter', id] })
      const msg =
        vars.successMessage ||
        (vars.path.includes('/clinical')
          ? 'Đã lưu thông tin khám lâm sàng.'
          : vars.path.includes('/orders')
            ? 'Đã gửi chỉ định cận lâm sàng.'
            : vars.path.includes('/diagnoses')
              ? 'Đã lưu chẩn đoán lâm sàng.'
              : vars.path.includes('/treatment')
                ? 'Đã lưu đơn thuốc & chuyển quầy thanh toán.'
                : vars.path.includes('/admission')
                  ? 'Đã gửi yêu cầu nhập viện nội trú.'
                  : vars.path.includes('/start')
                    ? 'Đã nhận ca và bắt đầu phiên khám.'
                    : 'Đã lưu cập nhật ca khám thành công.')
      toast.success(msg)
    },
  })

  // Initialize clinical & diagnosis drafts from loaded encounter once
  useEffect(() => {
    if (encounter.data && !clinicalInitialized) {
      setClinicalDraft({
        initial_symptoms: encounter.data.initial_symptoms || '',
        symptom_duration: encounter.data.symptom_duration || '',
        physical_examination: encounter.data.physical_examination || '',
        vital_signs: encounter.data.vital_signs || '',
        initial_notes: encounter.data.initial_notes || '',
        organ_system: encounter.data.organ_system || 'OTHER',
      })
      const existingDiag = encounter.data.diagnoses?.[0]
      if (existingDiag) {
        setDiagnosisDraft({
          code: existingDiag.code || '',
          name: existingDiag.name || '',
          notes: existingDiag.notes || '',
        })
      }
      setClinicalInitialized(true)
    }
  }, [encounter.data, clinicalInitialized])

  // Auto-focus Section 3 (4. Kết quả CLS) when navigated with #section-results
  useEffect(() => {
    if (encounter.data && location.hash === '#section-results') {
      setCurrentTab(3)
      const timer = window.setTimeout(() => {
        document.getElementById('section-results')?.scrollIntoView({ behavior: 'smooth', block: 'start' })
      }, 120)
      return () => window.clearTimeout(timer)
    }
  }, [encounter.data, location.hash])

  // Sync sticky tab indicator while doctor scrolls through sections
  useEffect(() => {
    if (!encounter.data || typeof IntersectionObserver === 'undefined') return
    const sectionIds = [
      'section-context',
      'section-clinical',
      'section-orders',
      'section-results',
      'section-diagnosis',
      'section-prescription',
      'section-admission',
    ]
    const observer = new IntersectionObserver(
      (entries) => {
        const visible = entries
          .filter((entry) => entry.isIntersecting)
          .sort((a, b) => b.intersectionRatio - a.intersectionRatio)[0]
        if (visible?.target?.id) {
          const idx = sectionIds.indexOf(visible.target.id)
          if (idx >= 0) setCurrentTab(idx)
        }
      },
      { rootMargin: '-140px 0px -55% 0px', threshold: [0.1, 0.35] },
    )
    for (const sid of sectionIds) {
      const el = document.getElementById(sid)
      if (el) observer.observe(el)
    }
    return () => observer.disconnect()
  }, [encounter.data])

  if (encounter.isPending) {
    return (
      <Stack spacing={2.5} aria-busy="true" aria-label="Đang tải hồ sơ khám lâm sàng">
        <Paper elevation={0} sx={{ p: 3, borderRadius: 3.5, border: '1px solid', borderColor: 'divider' }}>
          <Stack direction="row" spacing={2} sx={{ alignItems: 'center' }}>
            <Skeleton variant="circular" width={52} height={52} />
            <Box sx={{ flex: 1 }}>
              <Skeleton variant="text" width={240} height={34} />
              <Skeleton variant="text" width={320} height={22} />
            </Box>
          </Stack>
        </Paper>
        <Skeleton variant="rounded" height={54} sx={{ borderRadius: 3 }} />
        <Skeleton variant="rounded" height={280} sx={{ borderRadius: 3 }} />
      </Stack>
    )
  }

  if (encounter.isError) {
    return (
      <QueryState
        pending={false}
        error={encounter.error instanceof Error ? encounter.error : new Error('Không thể tải hồ sơ khám lâm sàng.')}
        retry={() => encounter.refetch()}
      />
    )
  }

  if (!encounter.data) {
    return <Alert severity="error">Không tìm thấy lượt khám tương ứng.</Alert>
  }

  const row = encounter.data
  const activeConsultation = ['IN_CONSULTATION', 'IN_RECONSULTATION'].includes(row.status)

  const errorMessage =
    mutation.error instanceof ApiError && mutation.error.code === 'CONSULTATION_NOT_ACTIVE'
      ? 'Ca khám chưa được bắt đầu. Vui lòng gọi và bắt đầu lượt khám trong Hàng đợi khám trước khi nhập thông tin.'
      : mutation.error instanceof ApiError && ['FORBIDDEN', 'SERVICE_ROLE_REQUIRED'].includes(mutation.error.code)
        ? 'Phiên hiện tại không có quyền bác sĩ cho thao tác này. Hãy đăng xuất, đóng các tab đang dùng role khác và đăng nhập lại bằng tài khoản bác sĩ.'
        : mutation.error instanceof Error
          ? mutation.error.message
          : ''

  const diagnosticItems = row.diagnostic_items || []
  const verifiedCount = diagnosticItems.filter((i) => i.result).length
  const studiesList = row.studies || []

  const heightM = Number(vitalsHelper.heightCm) > 0 ? Number(vitalsHelper.heightCm) / 100 : 0
  const weightN = Number(vitalsHelper.weightKg) > 0 ? Number(vitalsHelper.weightKg) : 0
  const computedBmi = heightM > 0 && weightN > 0 ? (weightN / (heightM * heightM)).toFixed(1) : null
  const bmiLabel = computedBmi
    ? Number(computedBmi) < 18.5
      ? 'Thiếu cân'
      : Number(computedBmi) < 25
        ? 'Bình thường'
        : Number(computedBmi) < 30
          ? 'Thừa cân'
          : 'Béo phì'
    : ''

  const updateVitalHelper = (field: keyof typeof vitalsHelper, value: string) => {
    const next = { ...vitalsHelper, [field]: value }
    setVitalsHelper(next)
    const parts: string[] = []
    if (next.pulse) parts.push(`Mạch: ${next.pulse} l/p`)
    if (next.temp) parts.push(`Nhiệt độ: ${next.temp} °C`)
    if (next.bp) parts.push(`HA: ${next.bp} mmHg`)
    if (next.resp) parts.push(`Nhịp thở: ${next.resp} l/p`)
    if (next.spo2) parts.push(`SpO2: ${next.spo2}%`)
    if (next.heightCm) parts.push(`Cao: ${next.heightCm} cm`)
    if (next.weightKg) parts.push(`Nặng: ${next.weightKg} kg`)
    const h = Number(next.heightCm) > 0 ? Number(next.heightCm) / 100 : 0
    const w = Number(next.weightKg) > 0 ? Number(next.weightKg) : 0
    if (h > 0 && w > 0) {
      parts.push(`BMI: ${(w / (h * h)).toFixed(1)} kg/m²`)
    }
    if (parts.length > 0) {
      setClinicalDraft((prev) => ({ ...prev, vital_signs: parts.join(', ') }))
    }
  }

  return (
    <Stack spacing={2.5}>
      {/* Top Clinical Header & Patient Ribbon */}
      <Paper
        elevation={0}
        sx={{
          p: { xs: 2, sm: 3 },
          borderRadius: 3.5,
          border: '1px solid',
          borderColor: 'divider',
          background: 'linear-gradient(135deg, rgba(255, 255, 255, 0.98) 0%, rgba(248, 251, 255, 0.95) 100%)',
          boxShadow: '0 8px 24px -4px rgba(18, 59, 93, 0.05)',
        }}
      >
        <Stack
          direction={{ xs: 'column', md: 'row' }}
          spacing={2.5}
          sx={{ alignItems: { md: 'center' }, justifyContent: 'space-between' }}
        >
          {/* Patient summary */}
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
            <Avatar
              sx={{
                width: 52,
                height: 52,
                bgcolor: 'primary.main',
                fontSize: '1.25rem',
                fontWeight: 800,
                boxShadow: '0 4px 14px rgba(36, 120, 207, 0.3)',
              }}
            >
              {row.patient?.full_name?.charAt(0) || 'P'}
            </Avatar>
            <Box>
              <Stack direction="row" spacing={1} sx={{ alignItems: 'center', flexWrap: 'wrap', gap: 0.5 }}>
                <Typography variant="h5" component="h1" sx={{ fontWeight: 800, color: 'primary.dark' }}>
                  {row.patient?.full_name || 'Bệnh nhân'}
                </Typography>
                <Chip
                  size="small"
                  label={row.code}
                  sx={{ fontWeight: 700, bgcolor: 'rgba(36, 120, 207, 0.08)', color: 'primary.main' }}
                />
              </Stack>
              <Typography variant="body2" color="text.secondary" sx={{ mt: 0.5 }}>
                Lý do khám: <b>{row.reason_for_visit}</b>
              </Typography>
            </Box>
          </Box>

          {/* Status & Queue Actions */}
          <Stack direction="row" spacing={1.5} sx={{ alignItems: 'center', flexWrap: 'wrap', gap: 1 }}>
            <Box sx={{ textAlign: { xs: 'left', md: 'right' } }}>
              <Typography variant="caption" color="text.secondary" sx={{ display: 'block', fontWeight: 600 }}>
                Trạng thái lượt khám
              </Typography>
              <Chip
                label={workflowLabel(row.status, i18n.language)}
                color={activeConsultation ? 'success' : row.status === 'DIAGNOSED' ? 'primary' : 'default'}
                sx={{ fontWeight: 700, mt: 0.2 }}
              />
            </Box>

            <Button
              component={Link}
              to="/doctor/queue"
              variant="outlined"
              size="small"
              sx={{ borderRadius: 2, fontWeight: 600 }}
            >
              Về hàng đợi khám
            </Button>
          </Stack>
        </Stack>

        {errorMessage && (
          <Alert severity="error" sx={{ mt: 2, borderRadius: 2 }}>
            {errorMessage}
          </Alert>
        )}

        {/* 5-Stage Clinical Progress Checklist */}
        <Stack
          direction="row"
          spacing={1}
          useFlexGap
          sx={{ mt: 2, pt: 1.75, borderTop: '1px dashed', borderColor: 'divider', flexWrap: 'wrap', alignItems: 'center' }}
        >
          <Typography variant="caption" color="text.secondary" sx={{ fontWeight: 700, mr: 0.5 }}>
            Tiến trình ca khám:
          </Typography>
          {[
            { label: '1. Lâm sàng', done: Boolean(row.initial_symptoms || row.physical_examination) },
            { label: `2. CLS (${verifiedCount}/${diagnosticItems.length})`, done: diagnosticItems.length > 0 && verifiedCount === diagnosticItems.length },
            { label: '3. Chẩn đoán', done: (row.diagnoses?.length || 0) > 0 },
            { label: '4. Đơn thuốc / Nội trú', done: Boolean(row.prescription || row.admission) },
            { label: '5. Hoàn tất', done: ['WAITING_PAYMENT', 'PAID', 'PHARMACY_WAITING', 'DISPENSED', 'ADMITTED', 'COMPLETED'].includes(row.status) },
          ].map((milestone) => (
            <Chip
              key={milestone.label}
              size="small"
              icon={milestone.done ? <IconCheck sx={{ fontSize: 14 }} /> : undefined}
              color={milestone.done ? 'success' : 'default'}
              variant={milestone.done ? 'filled' : 'outlined'}
              label={milestone.label}
              sx={{ fontWeight: 600 }}
            />
          ))}
        </Stack>

        {!activeConsultation && ['WAITING_CONSULTATION', 'WAITING_RECONSULTATION'].includes(row.status) && (() => {
          const openTicket = (row.tickets || []).find(
            (t) =>
              ['CONSULTATION', 'RECONSULTATION'].includes(t.queue_kind || 'CONSULTATION') &&
              ['WAITING', 'CALLED'].includes(t.status)
          )
          return (
            <Alert
              severity="warning"
              sx={{ mt: 2, borderRadius: 2 }}
              action={
                <Stack direction="row" spacing={1}>
                  {openTicket && (
                    <Button
                      variant="contained"
                      color="warning"
                      size="small"
                      disabled={mutation.isPending}
                      onClick={() =>
                        mutation.mutate({
                          path: '/queue/tickets/' + openTicket.id + '/start',
                          method: 'POST',
                          body: {},
                        })
                      }
                      sx={{ fontWeight: 700, whiteSpace: 'nowrap' }}
                    >
                      Nhận ca & Bắt đầu khám ngay
                    </Button>
                  )}
                  <Button component={Link} to="/doctor/queue" color="inherit" size="small" sx={{ fontWeight: 700, whiteSpace: 'nowrap' }}>
                    Về hàng đợi khám
                  </Button>
                </Stack>
              }
            >
              Ca này đang chờ {row.status === 'WAITING_RECONSULTATION' ? 'tái khám' : 'khám'} (chưa nhận ca nên nút <b>Lưu thông tin khám</b> tạm khóa). Bấm <b>Nhận ca & Bắt đầu khám ngay</b> để ký tên nhận ca và mở khóa lưu thông tin mà không mất dữ liệu đã nhập.
            </Alert>
          )
        })()}
      </Paper>

      {/* Sticky Clinical Sections Navigation Ribbon */}
      <Paper
        elevation={0}
        sx={{
          position: 'sticky',
          top: 72,
          zIndex: 10,
          borderRadius: 3,
          border: '1px solid',
          borderColor: 'divider',
          bgcolor: 'rgba(255, 255, 255, 0.95)',
          backdropFilter: 'blur(12px)',
          boxShadow: '0 4px 20px rgba(18, 59, 93, 0.08)',
          overflow: 'hidden',
        }}
      >
        <Tabs
          value={currentTab}
          onChange={(_e, val) => {
            setCurrentTab(val)
            const sectionIds = [
              'section-context',
              'section-clinical',
              'section-orders',
              'section-results',
              'section-diagnosis',
              'section-prescription',
              'section-admission',
            ]
            const el = document.getElementById(sectionIds[val])
            if (el) el.scrollIntoView({ behavior: 'smooth', block: 'start' })
          }}
          variant="scrollable"
          scrollButtons="auto"
          sx={{
            px: 2,
            pt: 0.5,
            borderBottom: '1px solid',
            borderColor: 'divider',
            '& .MuiTab-root': {
              minHeight: 46,
              fontWeight: 700,
              fontSize: '0.88rem',
              textTransform: 'none',
              borderRadius: '8px 8px 0 0',
              mr: 1,
            },
          }}
        >
          <Tab
            icon={<IconUser sx={{ fontSize: 18 }} />}
            iconPosition="start"
            label="1. Tổng quan & Tiền sử"
          />
          <Tab
            icon={<IconStethoscope sx={{ fontSize: 18 }} />}
            iconPosition="start"
            label={
              <Box sx={{ display: 'flex', alignItems: 'center', gap: 0.6 }}>
                <span>2. Khám lâm sàng</span>
                {clinicalDraft.initial_symptoms && <IconCheck sx={{ fontSize: 14, color: 'success.main' }} />}
              </Box>
            }
          />
          <Tab
            icon={<IconFlask sx={{ fontSize: 18 }} />}
            iconPosition="start"
            label={
              <Box sx={{ display: 'flex', alignItems: 'center', gap: 0.6 }}>
                <span>3. Chỉ định CLS</span>
                {selectedServices.length > 0 && (
                  <Chip
                    size="small"
                    label={selectedServices.length}
                    color="primary"
                    sx={{ height: 18, fontSize: '0.68rem', fontWeight: 800 }}
                  />
                )}
              </Box>
            }
          />
          <Tab
            icon={<IconRadiology sx={{ fontSize: 18 }} />}
            iconPosition="start"
            label={
              <Box sx={{ display: 'flex', alignItems: 'center', gap: 0.6 }}>
                <span>4. Kết quả CLS</span>
                {diagnosticItems.length > 0 && (
                  <Chip
                    size="small"
                    label={`${verifiedCount}/${diagnosticItems.length}`}
                    color={verifiedCount === diagnosticItems.length ? 'success' : 'default'}
                    sx={{ height: 18, fontSize: '0.68rem', fontWeight: 700 }}
                  />
                )}
              </Box>
            }
          />
          <Tab
            icon={<IconBrain sx={{ fontSize: 18 }} />}
            iconPosition="start"
            label={
              <Box sx={{ display: 'flex', alignItems: 'center', gap: 0.6 }}>
                <span>5. Chẩn đoán</span>
                {row.status === 'DIAGNOSED' && <IconCheck sx={{ fontSize: 14, color: 'success.main' }} />}
              </Box>
            }
          />
          <Tab
            icon={<IconPill sx={{ fontSize: 18 }} />}
            iconPosition="start"
            label="6. Kê đơn & Điều trị"
          />
          <Tab
            icon={<IconBed sx={{ fontSize: 18 }} />}
            iconPosition="start"
            label="7. Nhập viện & Hoàn tất"
          />
        </Tabs>
      </Paper>

      {/* Section 0: Overview & Context */}
      <Paper
        id="section-context"
        elevation={0}
        sx={{
          p: { xs: 2.5, sm: 3.5 },
          borderRadius: 3,
          border: '1px solid',
          borderColor: 'divider',
          bgcolor: 'background.paper',
          scrollMarginTop: '130px',
        }}
      >
        <Typography variant="h6" sx={{ fontWeight: 800, mb: 2, color: 'primary.dark' }}>
          Bối cảnh bệnh nhân & Lịch sử tiếp nhận
        </Typography>
        <DoctorPatientContext
          encounter={row}
          onReusePrevious={(prior) => {
            setClinicalDraft((current) => ({
              ...current,
              initial_symptoms: current.initial_symptoms || prior.initial_symptoms || '',
              initial_notes: [
                current.initial_notes,
                `[Tham khảo lần khám trước ${prior.code}]: ${
                  typeof prior.final_diagnosis === 'object' && prior.final_diagnosis
                    ? prior.final_diagnosis.name || ''
                    : ''
                }`,
              ]
                .filter(Boolean)
                .join('\n'),
            }))
            if (prior.final_diagnosis && typeof prior.final_diagnosis === 'object') {
              const fd = prior.final_diagnosis
              setDiagnosisDraft((current) => ({
                code: current.code || fd.code || '',
                name: current.name || fd.name || '',
                notes: current.notes || fd.notes || '',
              }))
            }
            setCurrentTab(1)
            document.getElementById('section-clinical')?.scrollIntoView({ behavior: 'smooth', block: 'start' })
          }}
        />
        <Box sx={{ mt: 3, display: 'flex', justifyContent: 'flex-end' }}>
          <Button
            variant="contained"
            onClick={() => {
              setCurrentTab(1)
              document.getElementById('section-clinical')?.scrollIntoView({ behavior: 'smooth', block: 'start' })
            }}
            endIcon={<IconActivity sx={{ fontSize: 18 }} />}
            sx={{ fontWeight: 700 }}
          >
            Tiếp tục: Khám lâm sàng
          </Button>
        </Box>
      </Paper>

      {/* Section 1: Clinical Info Form */}
      <Paper
        id="section-clinical"
        elevation={0}
        sx={{
          p: { xs: 2.5, sm: 3.5 },
          borderRadius: 3,
          border: '1px solid',
          borderColor: 'divider',
          bgcolor: 'background.paper',
          scrollMarginTop: '130px',
        }}
      >
        <Typography variant="h6" sx={{ fontWeight: 800, mb: 1, color: 'primary.dark' }}>
          Khám lâm sàng & Dấu hiệu sinh tồn
        </Typography>
        <Typography variant="body2" color="text.secondary" sx={{ mb: 2.5 }}>
          Nhập các triệu chứng, thời gian khởi phát, khám thực thể và hệ cơ quan chính. Dữ liệu được lưu trữ an toàn trong ca khám.
        </Typography>

        <Box
          component="form"
          onSubmit={(event) => {
            event.preventDefault()
            mutation.mutate({
              path: '/encounters/' + id + '/consultation',
              method: 'PUT',
              body: clinicalDraft,
            })
          }}
        >
          <Stack spacing={2.5}>
            <TextField
              label="Triệu chứng chính"
              multiline
              minRows={2}
              value={clinicalDraft.initial_symptoms}
              onChange={(e) => setClinicalDraft({ ...clinicalDraft, initial_symptoms: e.target.value })}
              placeholder="Mô tả triệu chứng bệnh nhân phản ánh..."
              fullWidth
            />

            <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2}>
              <TextField
                label="Thời gian xuất hiện"
                value={clinicalDraft.symptom_duration}
                onChange={(e) => setClinicalDraft({ ...clinicalDraft, symptom_duration: e.target.value })}
                placeholder="Ví dụ: 3 ngày trước, 2 tuần..."
                sx={{ flex: 1 }}
              />

              <TextField
                select
                label="Hệ cơ quan"
                value={clinicalDraft.organ_system}
                onChange={(e) => setClinicalDraft({ ...clinicalDraft, organ_system: e.target.value })}
                sx={{ flex: 1 }}
              >
                {(systems.data?.length
                  ? systems.data
                  : [{ code: 'OTHER', name_vi: 'Khác' }]
                ).map((system) => (
                  <MenuItem key={system.code} value={system.code}>
                    {system.name_vi}
                  </MenuItem>
                ))}
              </TextField>
            </Stack>

            <TextField
              label="Khám thực thể"
              multiline
              minRows={2}
              value={clinicalDraft.physical_examination}
              onChange={(e) => setClinicalDraft({ ...clinicalDraft, physical_examination: e.target.value })}
              placeholder="Khám tim phổi, ổ bụng, thần kinh, vận động..."
              fullWidth
            />

            <Paper
              elevation={0}
              sx={{
                p: 2,
                borderRadius: 2.5,
                bgcolor: 'rgba(36, 120, 207, 0.03)',
                border: '1px solid',
                borderColor: 'divider',
              }}
            >
              <Stack direction="row" spacing={1} sx={{ alignItems: 'center', justifyContent: 'space-between', mb: 1.5, flexWrap: 'wrap' }}>
                <Typography variant="subtitle2" sx={{ fontWeight: 700, color: 'primary.dark' }}>
                  Nhập nhanh sinh hiệu & Tự động tính BMI
                </Typography>
                {computedBmi && (
                  <Chip
                    size="small"
                    color={bmiLabel === 'Bình thường' ? 'success' : 'warning'}
                    label={`BMI: ${computedBmi} kg/m² (${bmiLabel})`}
                    sx={{ fontWeight: 800 }}
                  />
                )}
              </Stack>
              <Stack direction={{ xs: 'column', sm: 'row' }} spacing={1.5} sx={{ flexWrap: 'wrap', gap: 1 }}>
                <TextField
                  size="small"
                  label="Mạch (l/p)"
                  value={vitalsHelper.pulse}
                  onChange={(e) => updateVitalHelper('pulse', e.target.value)}
                  sx={{ width: { xs: '100%', sm: 120 } }}
                />
                <TextField
                  size="small"
                  label="Nhiệt độ (°C)"
                  value={vitalsHelper.temp}
                  onChange={(e) => updateVitalHelper('temp', e.target.value)}
                  sx={{ width: { xs: '100%', sm: 125 } }}
                />
                <TextField
                  size="small"
                  label="Huyết áp (mmHg)"
                  placeholder="120/80"
                  value={vitalsHelper.bp}
                  onChange={(e) => updateVitalHelper('bp', e.target.value)}
                  sx={{ width: { xs: '100%', sm: 145 } }}
                />
                <TextField
                  size="small"
                  label="Nhịp thở (l/p)"
                  value={vitalsHelper.resp}
                  onChange={(e) => updateVitalHelper('resp', e.target.value)}
                  sx={{ width: { xs: '100%', sm: 130 } }}
                />
                <TextField
                  size="small"
                  label="SpO2 (%)"
                  value={vitalsHelper.spo2}
                  onChange={(e) => updateVitalHelper('spo2', e.target.value)}
                  sx={{ width: { xs: '100%', sm: 110 } }}
                />
                <TextField
                  size="small"
                  type="number"
                  label="Chiều cao (cm)"
                  value={vitalsHelper.heightCm}
                  onChange={(e) => updateVitalHelper('heightCm', e.target.value)}
                  sx={{ width: { xs: '100%', sm: 135 } }}
                />
                <TextField
                  size="small"
                  type="number"
                  label="Cân nặng (kg)"
                  value={vitalsHelper.weightKg}
                  onChange={(e) => updateVitalHelper('weightKg', e.target.value)}
                  sx={{ width: { xs: '100%', sm: 135 } }}
                />
              </Stack>
            </Paper>

            <TextField
              label="Dấu hiệu sinh tồn"
              value={clinicalDraft.vital_signs}
              onChange={(e) => setClinicalDraft({ ...clinicalDraft, vital_signs: e.target.value })}
              placeholder="Mạch, Huyết áp, Nhiệt độ, SpO2 (Ví dụ: HA: 120/80 mmHg, Mạch: 76 l/p)..."
              fullWidth
            />

            <TextField
              label="Ghi chú lâm sàng bổ sung"
              multiline
              minRows={2}
              value={clinicalDraft.initial_notes}
              onChange={(e) => setClinicalDraft({ ...clinicalDraft, initial_notes: e.target.value })}
              placeholder="Lưu ý tiền sử dị ứng, diễn biến đặc biệt..."
              fullWidth
            />

            <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', pt: 1 }}>
              <Button
                variant="text"
                onClick={() => {
                  setCurrentTab(0)
                  document.getElementById('section-context')?.scrollIntoView({ behavior: 'smooth', block: 'start' })
                }}
              >
                ← Về bối cảnh người bệnh
              </Button>
              <Stack direction="row" spacing={1.5}>
                <Button
                  type="submit"
                  variant="contained"
                  disabled={!activeConsultation || mutation.isPending}
                  sx={{ fontWeight: 700 }}
                >
                  {mutation.isPending ? 'Đang lưu…' : 'Lưu thông tin khám'}
                </Button>
                <Button
                  variant="outlined"
                  onClick={() => {
                    setCurrentTab(2)
                    document.getElementById('section-orders')?.scrollIntoView({ behavior: 'smooth', block: 'start' })
                  }}
                  sx={{ fontWeight: 700 }}
                >
                  Sang chỉ định CLS →
                </Button>
              </Stack>
            </Box>
          </Stack>
        </Box>
      </Paper>

      {/* Section 2: Diagnostic Orders & Decision Support */}
      <Paper
        id="section-orders"
        elevation={0}
        sx={{
          p: { xs: 2.5, sm: 3.5 },
          borderRadius: 3,
          border: '1px solid',
          borderColor: 'divider',
          bgcolor: 'background.paper',
          scrollMarginTop: '130px',
        }}
      >
        <Typography variant="h6" sx={{ fontWeight: 800, mb: 1, color: 'primary.dark' }}>
          Chỉ định cận lâm sàng & Hỗ trợ quyết định
        </Typography>
        <Typography variant="body2" color="text.secondary" sx={{ mb: 2.5 }}>
          Chọn các dịch vụ xét nghiệm (LAB) và chẩn đoán hình ảnh (IMAGING). Xem gợi ý hỗ trợ từ hệ thống.
        </Typography>

        <Stack spacing={3}>
          <DiagnosticOrderBuilder
            services={services.data || []}
            departments={departments.data || []}
            selected={selectedServices}
            drafts={orderDrafts}
            disabled={!activeConsultation || mutation.isPending}
            onToggle={(serviceId, checked) =>
              setSelectedServices(
                checked ? [...selectedServices, serviceId] : selectedServices.filter((v) => v !== serviceId)
              )
            }
            onDraft={(serviceId, draft) => setOrderDrafts({ ...orderDrafts, [serviceId]: draft })}
            onSubmit={() =>
              mutation.mutate({
                path: '/encounters/' + id + '/orders',
                body: {
                  reason: 'Chỉ định do bác sĩ duyệt trong buổi khám',
                  items: selectedServices.map((service_id) => ({
                    service_id,
                    priority: orderDrafts[service_id]?.priority || 'ROUTINE',
                    notes: orderDrafts[service_id]?.notes || '',
                    destination_room_id:
                      orderDrafts[service_id]?.destination_room_id ||
                      services.data?.find((s) => s.id === service_id)?.default_room_id,
                  })),
                },
              })
            }
          />

          <DoctorDecisionSupportPanel
            encounterId={id}
            active={activeConsultation}
            onAddSuggestedTests={(codes) =>
              setSelectedServices(
                Array.from(
                  new Set([
                    ...selectedServices,
                    ...(services.data || []).filter((s) => codes.includes(s.code)).map((s) => s.id),
                  ])
                )
              )
            }
          />

          <Box sx={{ display: 'flex', justifyContent: 'space-between', pt: 1 }}>
            <Button
              variant="text"
              onClick={() => {
                setCurrentTab(1)
                document.getElementById('section-clinical')?.scrollIntoView({ behavior: 'smooth', block: 'start' })
              }}
            >
              ← Quay lại Khám lâm sàng
            </Button>
            <Button
              variant="outlined"
              onClick={() => {
                setCurrentTab(3)
                document.getElementById('section-results')?.scrollIntoView({ behavior: 'smooth', block: 'start' })
              }}
              sx={{ fontWeight: 700 }}
            >
              Xem kết quả CLS →
            </Button>
          </Box>
        </Stack>
      </Paper>

      {/* Section 3: Diagnostic Results & Unified AI/Hermes/Radiology Workspace */}
      <Paper
        id="section-results"
        elevation={0}
        sx={{
          p: { xs: 2.5, sm: 3.5 },
          borderRadius: 3,
          border: '1px solid',
          borderColor: 'divider',
          bgcolor: 'background.paper',
          scrollMarginTop: '130px',
        }}
      >
        <Typography variant="h6" sx={{ fontWeight: 800, mb: 1, color: 'primary.dark' }}>
          Kết quả cận lâm sàng · Bàn đọc phim X-quang, AI Vision E2 & Hermes
        </Typography>
        <Typography variant="body2" color="text.secondary" sx={{ mb: 2.5 }}>
          Hợp nhất toàn bộ kết quả xét nghiệm (LAB) và bàn đọc phim DICOM, phân tích AI Vision E2, tư vấn Hermes 2 lượt, duyệt 14 nhãn AI và ký phát hành báo cáo X-quang ngay trong cùng một hồ sơ ca khám.
        </Typography>

        <Stack spacing={2}>
          {diagnosticItems.length ? (
            diagnosticItems.map((item) => {
              const linkedStudy =
                studiesList.find((s) => s.diagnostic_order_item_id === item.id) ||
                studiesList.find((s) => s.description === item.service.name_vi) ||
                null
              return (
                <Card key={item.id} variant="outlined" sx={{ borderRadius: 2.5 }}>
                  <CardContent sx={{ p: 2, '&:last-child': { pb: 2 } }}>
                    <Stack spacing={1.5}>
                      <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2} sx={{ alignItems: { sm: 'center' } }}>
                        <Box sx={{ flex: 1 }}>
                          <Stack direction="row" spacing={1} sx={{ alignItems: 'center', flexWrap: 'wrap' }}>
                            <Typography variant="subtitle1" sx={{ fontWeight: 700 }}>
                              {item.service.name_vi}
                            </Typography>
                            <Chip
                              size="small"
                              label={item.service.category}
                              sx={{ height: 20, fontSize: '0.7rem', fontWeight: 700 }}
                            />
                          </Stack>
                          <Typography variant="caption" color="text.secondary" sx={{ display: 'block' }}>
                            Trạng thái: <b>{workflowLabel(item.status, i18n.language)}</b>
                            {item.received_by_name ? ` · Nhận ca: ${item.received_by_name}` : ''}
                            {item.verified_by_name ? ` · Ký trả KQ: ${item.verified_by_name}` : ''}
                          </Typography>
                        </Box>
                        {item.result ? (
                          <Alert
                            severity={
                              item.result.flag === 'CRITICAL'
                                ? 'error'
                                : item.result.flag === 'HIGH' || item.result.flag === 'LOW'
                                  ? 'warning'
                                  : 'success'
                            }
                            sx={{ py: 0.5, px: 2, borderRadius: 2 }}
                          >
                            <b>Kết quả:</b> {item.result.value} {item.result.unit}
                            {item.result.reference_range ? ` (Tham chiếu: ${item.result.reference_range})` : ''}
                            {item.result.flag ? ` · [${item.result.flag}]` : ''}
                            {item.result.notes ? ` — ${item.result.notes}` : ''}
                          </Alert>
                        ) : (
                          <Chip size="small" label="Đang chờ KTV thực hiện" color="info" variant="outlined" />
                        )}
                      </Stack>

                      {item.attachments && item.attachments.length > 0 && (
                        <Stack direction="row" spacing={1} useFlexGap sx={{ flexWrap: 'wrap' }}>
                          {item.attachments.map((att) => (
                            <Button
                              key={att.id}
                              size="small"
                              variant="outlined"
                              disabled={downloadAttachment.isPending}
                              onClick={() => downloadAttachment.mutate(att)}
                            >
                              Tệp đính kèm: {att.title} ({Math.max(1, Math.ceil(att.size_bytes / 1024))} KB)
                            </Button>
                          ))}
                        </Stack>
                      )}

                      {linkedStudy && (
                        <DoctorEncounterStudyWorkspace
                          key={linkedStudy.id}
                          studyId={linkedStudy.id}
                          encounterId={id}
                          doctorId={me.id}
                        />
                      )}
                    </Stack>
                  </CardContent>
                </Card>
              )
            })
          ) : (
            <Alert severity="info" sx={{ borderRadius: 2 }}>
              Chưa có chỉ định cận lâm sàng nào cho ca khám này. Bác sĩ có thể chỉ định tại mục "3. Chỉ định CLS".
            </Alert>
          )}

          {studiesList
            .filter(
              (s) =>
                !diagnosticItems.some(
                  (i) => i.id === s.diagnostic_order_item_id || i.service.name_vi === s.description
                )
            )
            .map((study) => (
              <DoctorEncounterStudyWorkspace
                key={study.id}
                studyId={study.id}
                encounterId={id}
                doctorId={me.id}
              />
            ))}
        </Stack>

        <Box sx={{ display: 'flex', justifyContent: 'space-between', pt: 3 }}>
          <Button
            variant="text"
            onClick={() => {
              setCurrentTab(2)
              document.getElementById('section-orders')?.scrollIntoView({ behavior: 'smooth', block: 'start' })
            }}
          >
            ← Quay lại Chỉ định CLS
          </Button>
          <Button
            variant="contained"
            onClick={() => {
              setCurrentTab(4)
              document.getElementById('section-diagnosis')?.scrollIntoView({ behavior: 'smooth', block: 'start' })
            }}
            sx={{ fontWeight: 700 }}
          >
            Tiếp tục: Chẩn đoán →
          </Button>
        </Box>
      </Paper>

      {/* Section 4: Final Diagnosis */}
      <Paper
        id="section-diagnosis"
        elevation={0}
        sx={{
          p: { xs: 2.5, sm: 3.5 },
          borderRadius: 3,
          border: '1px solid',
          borderColor: 'divider',
          bgcolor: 'background.paper',
          scrollMarginTop: '130px',
        }}
      >
        <Typography variant="h6" sx={{ fontWeight: 800, mb: 1, color: 'primary.dark' }}>
          Chẩn đoán xác định
        </Typography>
        <Typography variant="body2" color="text.secondary" sx={{ mb: 2.5 }}>
          Nhập mã ICD-10 và kết luận chẩn đoán cuối cùng của bác sĩ điều trị.
        </Typography>

        <Box
          component="form"
          onSubmit={(event) => {
            event.preventDefault()
            mutation.mutate({
              path: '/encounters/' + id + '/diagnosis',
              method: 'POST',
              body: diagnosisDraft,
            })
          }}
        >
          <Stack spacing={2.5}>
            <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2}>
              <TextField
                label="Mã ICD-10 (nếu có)"
                value={diagnosisDraft.code}
                onChange={(e) => setDiagnosisDraft({ ...diagnosisDraft, code: e.target.value })}
                placeholder="Ví dụ: J00, I10, E11..."
                sx={{ width: { sm: 220 } }}
              />
              <TextField
                label="Chẩn đoán xác định"
                value={diagnosisDraft.name}
                onChange={(e) => setDiagnosisDraft({ ...diagnosisDraft, name: e.target.value })}
                required
                fullWidth
                placeholder="Nhập tên bệnh chẩn đoán..."
              />
            </Stack>

            <TextField
              label="Ghi chú lâm sàng & Diễn biến chẩn đoán"
              multiline
              minRows={2}
              value={diagnosisDraft.notes}
              onChange={(e) => setDiagnosisDraft({ ...diagnosisDraft, notes: e.target.value })}
              placeholder="Ghi chú thêm về phân độ bệnh, biến chứng hoặc tiên lượng..."
              fullWidth
            />

            <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', pt: 1 }}>
              <Button
                variant="text"
                onClick={() => {
                  setCurrentTab(3)
                  document.getElementById('section-results')?.scrollIntoView({ behavior: 'smooth', block: 'start' })
                }}
              >
                ← Quay lại Kết quả CLS
              </Button>
              <Stack direction="row" spacing={1.5}>
                <Button
                  type="submit"
                  variant="contained"
                  disabled={!activeConsultation || mutation.isPending || !diagnosisDraft.name.trim()}
                  sx={{ fontWeight: 700 }}
                >
                  {mutation.isPending ? 'Đang lưu…' : 'Xác nhận Chẩn đoán'}
                </Button>
                <Button
                  variant="outlined"
                  onClick={() => {
                    setCurrentTab(5)
                    document.getElementById('section-prescription')?.scrollIntoView({ behavior: 'smooth', block: 'start' })
                  }}
                  sx={{ fontWeight: 700 }}
                >
                  Kê đơn thuốc →
                </Button>
              </Stack>
            </Box>
          </Stack>
        </Box>
      </Paper>

      {/* Section 5: Prescription & Treatment */}
      <Paper
        id="section-prescription"
        elevation={0}
        sx={{
          p: { xs: 2.5, sm: 3.5 },
          borderRadius: 3,
          border: '1px solid',
          borderColor: 'divider',
          bgcolor: 'background.paper',
          scrollMarginTop: '130px',
        }}
      >
        <Typography variant="h6" sx={{ fontWeight: 800, mb: 1, color: 'primary.dark' }}>
          Kê đơn thuốc & Phác đồ điều trị
        </Typography>
        <Typography variant="body2" color="text.secondary" sx={{ mb: 2.5 }}>
          Kê đơn thuốc cho bệnh nhân sau khi có chẩn đoán xác định. Dữ liệu sẽ được gửi đến quầy dược nội viện.
        </Typography>

        <PrescriptionEditor encounterId={id} enabled={row.status === 'DIAGNOSED'} />

        <Box sx={{ display: 'flex', justifyContent: 'space-between', pt: 3 }}>
          <Button
            variant="text"
            onClick={() => {
              setCurrentTab(4)
              document.getElementById('section-diagnosis')?.scrollIntoView({ behavior: 'smooth', block: 'start' })
            }}
          >
            ← Quay lại Chẩn đoán
          </Button>
          <Button
            variant="contained"
            onClick={() => {
              setCurrentTab(6)
              document.getElementById('section-admission')?.scrollIntoView({ behavior: 'smooth', block: 'start' })
            }}
            sx={{ fontWeight: 700 }}
          >
            Nhập viện hoặc Hoàn tất →
          </Button>
        </Box>
      </Paper>

      {/* Section 6: Admission / Finalization */}
      <Paper
        id="section-admission"
        elevation={0}
        sx={{
          p: { xs: 2.5, sm: 3.5 },
          borderRadius: 3,
          border: '1px solid',
          borderColor: 'divider',
          bgcolor: 'background.paper',
          scrollMarginTop: '130px',
        }}
      >
        <Typography variant="h6" sx={{ fontWeight: 800, mb: 1, color: 'primary.dark' }}>
          Chỉ định nhập viện nội trú / Hoàn tất ca khám
        </Typography>
        <Typography variant="body2" color="text.secondary" sx={{ mb: 2.5 }}>
          Nếu bệnh nhân cần theo dõi hoặc điều trị nội trú, chuyển ca khám sang khoa nội trú tương ứng.
        </Typography>

        <Box
          component="form"
          onSubmit={(event) => {
            event.preventDefault()
            mutation.mutate({
              path: '/encounters/' + id + '/admission',
              method: 'POST',
              body: admissionDraft,
            })
          }}
        >
          <Stack spacing={2.5} sx={{ maxWidth: 720 }}>
            <TextField
              select
              label="Khoa nội trú tiếp nhận"
              value={admissionDraft.department_id}
              onChange={(e) => setAdmissionDraft({ ...admissionDraft, department_id: e.target.value })}
              required
              fullWidth
            >
              <MenuItem value="" disabled>
                Chọn khoa nội trú tiếp nhận…
              </MenuItem>
              {(departments.data || [])
                .filter((d) => d.kind === 'INPATIENT' || d.code === 'INPATIENT' || d.rooms.some((r) => r.room_type === 'WARD' || r.room_type === 'INPATIENT'))
                .map((d) => (
                  <MenuItem key={d.id} value={d.id}>
                    {d.name_vi}
                  </MenuItem>
                ))}
            </TextField>

            <TextField
              label="Lý do nhập viện"
              multiline
              minRows={3}
              value={admissionDraft.reason}
              onChange={(e) => setAdmissionDraft({ ...admissionDraft, reason: e.target.value })}
              required
              fullWidth
              placeholder="Ghi rõ tình trạng, chỉ định theo dõi, phác đồ điều trị nội trú..."
            />

            <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', pt: 1 }}>
              <Button
                variant="text"
                onClick={() => {
                  setCurrentTab(5)
                  document.getElementById('section-prescription')?.scrollIntoView({ behavior: 'smooth', block: 'start' })
                }}
              >
                ← Quay lại Kê đơn
              </Button>
              <Button
                type="submit"
                variant="contained"
                color="primary"
                disabled={
                  !['IN_CONSULTATION', 'IN_RECONSULTATION', 'DIAGNOSED', 'TREATMENT_PLANNED'].includes(
                    row.status
                  ) ||
                  mutation.isPending ||
                  !admissionDraft.department_id ||
                  !admissionDraft.reason.trim()
                }
                sx={{ fontWeight: 700 }}
              >
                {mutation.isPending ? 'Đang chuyển…' : 'Xác nhận Chuyển Nội Trú'}
              </Button>
            </Box>
          </Stack>
        </Box>
      </Paper>
    </Stack>
  )
}