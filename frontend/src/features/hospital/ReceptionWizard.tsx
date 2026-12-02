import { useMemo, useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import {
  Alert,
  Box,
  Button,
  Card,
  CardContent,
  Checkbox,
  Chip,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
  FormControlLabel,
  MenuItem,
  Stack,
  Step,
  StepLabel,
  Stepper,
  TextField,
  Typography,
} from '@mui/material'
import { api } from '../../services/api/client'
import { Page, Patient } from '../../services/api/types'
import {
  useDebouncedValue,
  validateInsuranceDateRange,
  validateVnBirthDate,
  validateVnCitizenId,
  validateVnInsuranceNumber,
  validateVnPhone,
  vnTodayIso,
} from '../../utils/vnMedicalValidation'
import { Department, Encounter } from './types'
import { ReceptionEncountersPanel } from './ReceptionEncountersPanel'
import { useToast } from '../../components/common/ToastProvider'

const steps = [
  'Tìm bệnh nhân',
  'Tạo / chọn bệnh nhân',
  'BHYT và tiếp nhận',
  'Tạo ca khám',
  'Triệu chứng ban đầu',
  'Chọn khoa / phòng',
  'Xác nhận',
]

type Draft = {
  full_name: string
  date_of_birth: string
  sex: string
  phone: string
  address: string
  citizen_id: string
  insurance_number: string
  insurance_valid_from: string
  insurance_valid_to: string
  insurance_notes: string
  emergency_contact_name: string
  emergency_contact_phone: string
  portal_email: string
  reason_for_visit: string
  initial_symptoms: string
  symptom_duration: string
  initial_notes: string
  priority: string
  department_id: string
  room_id: string
}

const initial: Draft = {
  full_name: '',
  date_of_birth: '',
  sex: 'UNKNOWN',
  phone: '',
  address: '',
  citizen_id: '',
  insurance_number: '',
  insurance_valid_from: '',
  insurance_valid_to: '',
  insurance_notes: '',
  emergency_contact_name: '',
  emergency_contact_phone: '',
  portal_email: '',
  reason_for_visit: '',
  initial_symptoms: '',
  symptom_duration: '',
  initial_notes: '',
  priority: 'ROUTINE',
  department_id: '',
  room_id: '',
}

export function ReceptionWizard() {
  const cache = useQueryClient()
  const toast = useToast()
  const [step, setStep] = useState(0)
  const [queryText, setQueryText] = useState('')
  const [selected, setSelected] = useState<Patient | null>(null)
  const [newPatient, setNewPatient] = useState(false)
  const [confirmed, setConfirmed] = useState(false)
  const [draft, setDraft] = useState(initial)
  const [credentials, setCredentials] = useState<{ username: string; temporary_password: string } | null>(null)
  const [result, setResult] = useState<{ encounter: Encounter; ticket: { ticket_number: string } } | null>(null)
  const [recovery, setRecovery] = useState<{
    id: string
    patient_name: string
    patient_code: string
    citizen_id_masked: string
    date_of_birth: string
  } | null>(null)
  const [recoveryCitizenId, setRecoveryCitizenId] = useState('')
  const [recoveryBirthDate, setRecoveryBirthDate] = useState('')
  const [recoveryCredentials, setRecoveryCredentials] = useState<{
    username: string
    temporary_password: string
  } | null>(null)

  const debouncedQuery = useDebouncedValue(queryText.trim(), 300)
  const patients = useQuery({
    queryKey: ['reception-patients', debouncedQuery],
    queryFn: () =>
      api<Page<Patient>>('/patients/lookup', {
        method: 'POST',
        body: JSON.stringify({ q: debouncedQuery, page: 1, page_size: 20 }),
      }),
    enabled: debouncedQuery.length >= 2,
  })
  const selectedSummary = useQuery({
    queryKey: ['reception-patient-summary', selected?.id],
    queryFn: () =>
      api<{
        id: string
        insurance_number_masked?: string
        active_insurance?: {
          id: string
          provider: string
          policy_number_masked: string
          valid_from?: string | null
          valid_to?: string | null
          notes?: string
        } | null
      }>('/reception/patients/' + selected!.id + '/summary'),
    enabled: !!selected?.id,
  })
  const departments = useQuery({
    queryKey: ['hospital-departments'],
    queryFn: () => api<Department[]>('/hospital/departments'),
  })
  const consultationDepartments = useMemo(
    () => (departments.data || []).filter((dept) => dept.rooms.some((room) => room.room_type === 'CONSULTATION')),
    [departments.data]
  )
  const recoveryRequests = useQuery({
    queryKey: ['password-recovery-requests'],
    queryFn: () =>
      api<
        Array<{
          id: string
          patient_id: string
          patient_code: string
          patient_name: string
          date_of_birth: string
          citizen_id_masked: string
          requested_at: string
        }>
      >('/reception/password-recovery-requests'),
    refetchInterval: 30_000,
  })

  const rooms = useMemo(
    () =>
      (consultationDepartments.find((item) => item.id === draft.department_id)?.rooms || []).filter(
        (room) => room.room_type === 'CONSULTATION'
      ),
    [consultationDepartments, draft.department_id]
  )
  const set = (name: keyof Draft, value: string) => setDraft((current) => ({ ...current, [name]: value }))

  const complete = useMutation({
    mutationFn: async () => {
      const checkInRes = await api<{
        patient: Patient
        encounter: Encounter
        ticket: { ticket_number: string }
        credentials?: { username: string; temporary_password: string } | null
      }>('/reception/check-in', {
        method: 'POST',
        body: JSON.stringify({
          patient_id: selected ? selected.id : null,
          new_patient: selected
            ? null
            : {
                full_name: draft.full_name.trim(),
                date_of_birth: draft.date_of_birth,
                sex: draft.sex,
                phone: draft.phone,
                address: draft.address,
                citizen_id: draft.citizen_id,
                insurance_number: draft.insurance_number,
                insurance_valid_from: draft.insurance_valid_from || null,
                insurance_valid_to: draft.insurance_valid_to || null,
                insurance_notes: draft.insurance_notes,
                emergency_contact_name: draft.emergency_contact_name,
                emergency_contact_phone: draft.emergency_contact_phone,
                portal_email: draft.portal_email || null,
              },
          insurance_number: selected ? draft.insurance_number : '',
          insurance_valid_from: selected ? draft.insurance_valid_from || null : null,
          insurance_valid_to: selected ? draft.insurance_valid_to || null : null,
          insurance_notes: selected ? draft.insurance_notes : '',
          reason_for_visit: draft.reason_for_visit,
          initial_symptoms: draft.initial_symptoms,
          symptom_duration: draft.symptom_duration,
          initial_notes: draft.initial_notes,
          priority: draft.priority,
          department_id: draft.department_id,
          room_id: draft.room_id,
        }),
      })
      if (checkInRes.credentials) {
        setCredentials(checkInRes.credentials)
      }
      return { encounter: checkInRes.encounter, ticket: checkInRes.ticket }
    },
    onSuccess: (data) => {
      setResult(data)
      void cache.invalidateQueries({ queryKey: ['encounters'] })
      void cache.invalidateQueries({ queryKey: ['reception-encounters'] })
    },
  })
  const completeRecovery = useMutation({
    mutationFn: () =>
      api<{ username: string; temporary_password: string }>(
        '/reception/password-recovery-requests/' + recovery?.id + '/complete',
        {
          method: 'POST',
          body: JSON.stringify({ citizen_id: recoveryCitizenId, date_of_birth: recoveryBirthDate }),
        }
      ),
    onSuccess: (data) => {
      setRecoveryCredentials(data)
      setRecovery(null)
      setRecoveryCitizenId('')
      setRecoveryBirthDate('')
      void recoveryRequests.refetch()
    },
  })

  const dobError = !selected && draft.date_of_birth ? validateVnBirthDate(draft.date_of_birth) : ''
  const phoneError = !selected ? validateVnPhone(draft.phone) : ''
  const cccdError = !selected ? validateVnCitizenId(draft.citizen_id) : ''
  const emergPhoneError = !selected ? validateVnPhone(draft.emergency_contact_phone) : ''
  const bhytError = validateVnInsuranceNumber(draft.insurance_number)
  const bhytDateError = validateInsuranceDateRange(draft.insurance_valid_from, draft.insurance_valid_to)
  const step1Valid =
    !!selected ||
    (!!draft.full_name.trim() &&
      !!draft.date_of_birth &&
      !!draft.phone.trim() &&
      !!draft.citizen_id.trim() &&
      !dobError &&
      !phoneError &&
      !cccdError &&
      !emergPhoneError)
  const step2Valid = !bhytError && !bhytDateError

  const canContinue = [
    true,
    !!selected || newPatient,
    step1Valid && step2Valid,
    !!draft.reason_for_visit.trim(),
    !!draft.initial_symptoms.trim(),
    !!draft.department_id && !!draft.room_id,
    true,
  ][step] && (step !== 1 || step1Valid)

  if (result) {
    return (
      <Stack spacing={3}>
        <Alert severity="success" role="status" aria-live="polite">
          <Typography variant="h6" component="h1">
            Đã hoàn tất tiếp nhận
          </Typography>
          Ca khám <b>{result.encounter.code}</b> · Số thứ tự <b>{result.ticket.ticket_number}</b>
        </Alert>
        <Card
          variant="outlined"
          sx={{
            maxWidth: 520,
            borderStyle: 'dashed',
            borderColor: 'primary.main',
            bgcolor: 'background.paper',
          }}
        >
          <CardContent>
            <Stack spacing={1}>
              <Typography variant="overline" color="primary.main" sx={{ fontWeight: 800 }}>
                PHIẾU SỐ THỨ TỰ KHÁM BỆNH · MEDVISION
              </Typography>
              <Typography variant="h3" sx={{ fontWeight: 800, color: 'primary.dark', fontVariantNumeric: 'tabular-nums' }}>
                {result.ticket.ticket_number}
              </Typography>
              <Typography variant="body2">
                <b>Bệnh nhân:</b> {selected?.full_name || draft.full_name} · <b>Mã ca:</b> {result.encounter.code}
              </Typography>
              <Typography variant="body2">
                <b>Phòng khám:</b> {departments.data?.find((d) => d.id === draft.department_id)?.name_vi} ·{' '}
                {rooms.find((room) => room.id === draft.room_id)?.name}
              </Typography>
              <Typography variant="caption" color="text.secondary">
                Thời gian tiếp đón: {new Date().toLocaleString('vi-VN')}
              </Typography>
            </Stack>
          </CardContent>
        </Card>
        {credentials && (
          <Alert severity="warning">
            <b>Thông tin tài khoản Cổng Bệnh nhân vừa tạo</b>
            <br />
            Tên đăng nhập mặc định (Số CCCD): <b>{credentials.username}</b>
            <br />
            Mật khẩu mặc định (Số điện thoại): <b>{credentials.temporary_password}</b>
            <br />
            Bệnh nhân đăng nhập bằng Số CCCD và Số điện thoại, sau đó đổi sang mật khẩu cá nhân ở lần đăng nhập đầu tiên.
          </Alert>
        )}
        <Stack direction="row" spacing={1.5} useFlexGap sx={{ flexWrap: 'wrap' }}>
          <Button
            variant="outlined"
            onClick={() => {
              window.print()
              toast.info('Đã mở hộp thoại in phiếu số thứ tự.')
            }}
          >
            In phiếu số thứ tự
          </Button>
          <Button
            variant="contained"
            onClick={() => {
              setResult(null)
              setCredentials(null)
              setSelected(null)
              setNewPatient(false)
              setConfirmed(false)
              setDraft(initial)
              setStep(0)
            }}
          >
            Tiếp nhận bệnh nhân khác
          </Button>
        </Stack>

        <ReceptionEncountersPanel departments={consultationDepartments} />
      </Stack>
    )
  }

  return (
    <Stack spacing={3.5}>
      <Box>
        <Typography variant="h4" component="h1" sx={{ fontWeight: 800 }}>
          Tiếp đón và tạo ca khám
        </Typography>
        <Typography color="text.secondary" sx={{ mt: 0.75, maxWidth: 760 }}>
          Hoàn thành từng bước, đối chiếu thông tin với người bệnh và chỉ điều phối đến phòng khám sau khi xác nhận.
        </Typography>
      </Box>

      <Box
        role="img"
        aria-label="Khu tiếp đón bệnh viện"
        sx={{
          height: { xs: 140, md: 200 },
          borderRadius: 3.5,
          backgroundImage: 'linear-gradient(90deg, rgba(15, 52, 84, 0.42), transparent 65%), url(/hospital-reception-v1.png)',
          backgroundSize: 'cover',
          backgroundPosition: 'center',
          border: '1px solid',
          borderColor: 'divider',
        }}
      />

      <Box
        sx={{
          px: { xs: 1, md: 2 },
          py: 2.25,
          overflowX: 'auto',
          bgcolor: 'background.paper',
          border: '1px solid',
          borderColor: 'divider',
          borderRadius: 3,
        }}
      >
        <Stepper activeStep={step} alternativeLabel sx={{ minWidth: 720 }}>
          {steps.map((label) => (
            <Step key={label}>
              <StepLabel>{label}</StepLabel>
            </Step>
          ))}
        </Stepper>
      </Box>

      {step === 0 && (
        <Stack spacing={2}>
          {patients.data?.items.length ? (
            <Card variant="outlined">
              <CardContent>
                <Typography variant="subtitle1" sx={{ fontWeight: 700 }}>
                  Kết quả đối chiếu danh tính
                </Typography>
                <Typography variant="body2" color="text.secondary">
                  CCCD được che số; yêu cầu người bệnh xuất trình giấy tờ trước khi chọn hồ sơ.
                </Typography>
                {patients.data.items.map((patient) => (
                  <Typography key={patient.id} sx={{ mt: 1 }}>
                    {patient.code} · {patient.full_name} · {patient.date_of_birth} · CCCD{' '}
                    {patient.citizen_id_masked || 'Chưa cập nhật'}
                  </Typography>
                ))}
              </CardContent>
            </Card>
          ) : null}

          {recoveryCredentials && (
            <Alert severity="warning" onClose={() => setRecoveryCredentials(null)} role="status" aria-live="polite">
              <b>Chỉ hiển thị một lần</b>
              <br />
              Tên đăng nhập: <b>{recoveryCredentials.username}</b>
              <br />
              Mật khẩu tạm: <b>{recoveryCredentials.temporary_password}</b>
            </Alert>
          )}

          <Card variant="outlined">
            <CardContent>
              <Stack direction="row" spacing={1} sx={{ alignItems: 'center', mb: 1, flexWrap: 'wrap' }}>
                <Typography variant="h6">Yêu cầu cấp lại mật khẩu</Typography>
                <Chip size="small" color="warning" label={`${recoveryRequests.data?.length || 0} đang chờ`} />
              </Stack>
              <Typography variant="body2" color="text.secondary">
                Chỉ xử lý sau khi kiểm tra CCCD bản gốc và ngày sinh.
              </Typography>
              {recoveryRequests.data?.length === 0 && (
                <Typography color="text.secondary" sx={{ mt: 1 }}>
                  Không có yêu cầu đang chờ.
                </Typography>
              )}
              <Stack spacing={1.25} sx={{ mt: 1.5 }}>
                {recoveryRequests.data?.map((item) => (
                  <Stack
                    key={item.id}
                    direction={{ xs: 'column', md: 'row' }}
                    spacing={1.5}
                    sx={{ alignItems: { md: 'center' }, p: 1.5, bgcolor: 'background.default', borderRadius: 2 }}
                  >
                    <Typography sx={{ flex: 1 }}>
                      <b>{item.patient_name}</b> · {item.patient_code} · CCCD {item.citizen_id_masked} ·{' '}
                      {item.date_of_birth}
                      <br />
                      <Typography component="span" variant="caption" color="text.secondary">
                        Gửi lúc {new Date(item.requested_at).toLocaleString('vi-VN')}
                      </Typography>
                    </Typography>
                    <Button
                      variant="outlined"
                      onClick={() => {
                        setRecovery(item)
                        setRecoveryBirthDate(item.date_of_birth)
                        completeRecovery.reset()
                      }}
                    >
                      Đối chiếu và cấp lại
                    </Button>
                  </Stack>
                ))}
              </Stack>
              {recoveryRequests.error instanceof Error && (
                <Alert severity="error" sx={{ mt: 1 }}>
                  {recoveryRequests.error.message}
                </Alert>
              )}
            </CardContent>
          </Card>
        </Stack>
      )}

      <Card>
        <CardContent>
          <Stack spacing={2.5}>
            {step === 0 && (
              <>
                <Typography variant="h6">Bệnh nhân đã từng khám chưa?</Typography>
                <TextField
                  label="Mã bệnh nhân, họ tên, điện thoại, CCCD hoặc BHYT"
                  placeholder="Nhập hoặc dán mã BN, SĐT, CCCD, mã BHYT…"
                  value={queryText}
                  onChange={(e) => setQueryText(e.target.value)}
                  autoComplete="off"
                  spellCheck={false}
                />
                <Stack direction="row" spacing={1} useFlexGap sx={{ flexWrap: 'wrap' }}>
                  {patients.data?.items.map((patient) => (
                    <Button
                      key={patient.id}
                      variant={selected?.id === patient.id ? 'contained' : 'outlined'}
                      onClick={() => {
                        setSelected(patient)
                        setNewPatient(false)
                      }}
                    >
                      {patient.code} · {patient.full_name} · CCCD {patient.citizen_id_masked || 'Chưa cập nhật'}
                    </Button>
                  ))}
                </Stack>
                <Stack direction="row" spacing={1.5} useFlexGap sx={{ flexWrap: 'wrap', alignItems: 'center' }}>
                  <Button
                    variant={newPatient && !selected ? 'contained' : 'outlined'}
                    onClick={() => {
                      setSelected(null)
                      setNewPatient(true)
                    }}
                  >
                    Đây là bệnh nhân mới
                  </Button>
                  {selected && (
                    <Button
                      variant="contained"
                      color="success"
                      onClick={() => setStep(3)}
                    >
                      Tiếp nhận nhanh ca tái khám (bỏ qua bước nhập lại hồ sơ) →
                    </Button>
                  )}
                </Stack>
              </>
            )}

            {step === 1 && (
              <>
                {selected ? (
                  <Alert severity="success">
                    Đã chọn: <b>{selected.full_name}</b> · {selected.code}
                  </Alert>
                ) : (
                  <>
                    <Typography variant="h6">Thông tin bệnh nhân mới</Typography>
                    <Box
                      sx={{
                        display: 'grid',
                        gridTemplateColumns: { xs: '1fr', sm: 'repeat(2, 1fr)', md: 'repeat(3, 1fr)' },
                        gap: 2,
                      }}
                    >
                      <TextField
                        required
                        label="Họ và tên"
                        autoComplete="name"
                        value={draft.full_name}
                        onChange={(e) => set('full_name', e.target.value)}
                      />
                      <TextField
                        required
                        type="date"
                        label="Ngày sinh"
                        value={draft.date_of_birth}
                        onChange={(e) => set('date_of_birth', e.target.value)}
                        error={Boolean(dobError)}
                        helperText={dobError || undefined}
                        slotProps={{
                          inputLabel: { shrink: true },
                          htmlInput: { min: '1900-01-01', max: vnTodayIso() },
                        }}
                      />
                      <TextField
                        select
                        label="Giới tính"
                        value={draft.sex}
                        onChange={(e) => set('sex', e.target.value)}
                      >
                        <MenuItem value="UNKNOWN">Chưa xác định</MenuItem>
                        <MenuItem value="MALE">Nam</MenuItem>
                        <MenuItem value="FEMALE">Nữ</MenuItem>
                        <MenuItem value="OTHER">Khác</MenuItem>
                      </TextField>
                      <TextField
                        required
                        label="Điện thoại (Mật khẩu mặc định)"
                        type="tel"
                        autoComplete="tel"
                        placeholder="09xx xxx xxx…"
                        slotProps={{ htmlInput: { inputMode: 'tel' } }}
                        value={draft.phone}
                        onChange={(e) => set('phone', e.target.value)}
                        error={Boolean(phoneError)}
                        helperText={phoneError || 'Dùng làm mật khẩu mặc định ban đầu cho tài khoản bệnh nhân'}
                      />
                      <TextField
                        required
                        label="Số CCCD (Tên đăng nhập mặc định)"
                        placeholder="Nhập hoặc dán 12 chữ số…"
                        autoComplete="off"
                        spellCheck={false}
                        slotProps={{ htmlInput: { inputMode: 'numeric' } }}
                        value={draft.citizen_id}
                        onChange={(e) => set('citizen_id', e.target.value)}
                        error={Boolean(cccdError)}
                        helperText={cccdError || 'Dùng làm tên đăng nhập mặc định cho tài khoản bệnh nhân'}
                      />
                      <TextField
                        type="email"
                        label="Email (không bắt buộc)"
                        autoComplete="email"
                        spellCheck={false}
                        value={draft.portal_email}
                        onChange={(e) => set('portal_email', e.target.value)}
                      />
                      <TextField
                        label="Địa chỉ"
                        autoComplete="street-address"
                        value={draft.address}
                        onChange={(e) => set('address', e.target.value)}
                        sx={{ gridColumn: { xs: '1 / -1', md: 'span 3' } }}
                      />
                      <TextField
                        label="Người liên hệ khẩn cấp"
                        value={draft.emergency_contact_name}
                        onChange={(e) => set('emergency_contact_name', e.target.value)}
                      />
                      <TextField
                        label="SĐT khẩn cấp"
                        type="tel"
                        autoComplete="tel"
                        placeholder="09xx xxx xxx…"
                        slotProps={{ htmlInput: { inputMode: 'tel' } }}
                        value={draft.emergency_contact_phone}
                        onChange={(e) => set('emergency_contact_phone', e.target.value)}
                        error={Boolean(emergPhoneError)}
                        helperText={emergPhoneError || undefined}
                      />
                    </Box>
                  </>
                )}
              </>
            )}

            {step === 2 && (
              <>
                <Typography variant="h6">Bảo hiểm y tế</Typography>
                {selected && (selectedSummary.data?.active_insurance || selectedSummary.data?.insurance_number_masked || selected.insurance_number_masked) ? (
                  <Alert severity="success">
                    <b>Đã có thẻ BHYT từ lần khám trước:</b>{' '}
                    {selectedSummary.data?.active_insurance?.policy_number_masked ||
                      selectedSummary.data?.insurance_number_masked ||
                      selected.insurance_number_masked}
                    {selectedSummary.data?.active_insurance?.valid_from || selectedSummary.data?.active_insurance?.valid_to
                      ? ` · Hiệu lực: ${selectedSummary.data.active_insurance.valid_from || '—'} → ${selectedSummary.data.active_insurance.valid_to || '—'}`
                      : ''}
                    {selectedSummary.data?.active_insurance?.notes
                      ? ` · Ghi chú: ${selectedSummary.data.active_insurance.notes}`
                      : ''}
                    <br />
                    Hệ thống sẽ <b>tự động giữ và gắn lại thẻ BHYT này</b> cho ca tái khám. Chỉ nhập bên dưới nếu bệnh nhân đổi hoặc gia hạn thẻ BHYT mới.
                  </Alert>
                ) : (
                  <Alert severity="info">
                    Chưa kết nối hệ thống BHYT quốc gia. Nhân viên nhập hoặc dán mã thẻ BHYT và đối chiếu thủ công.
                  </Alert>
                )}
                <Box sx={{ display: 'grid', gridTemplateColumns: { xs: '1fr', md: 'repeat(3, 1fr)' }, gap: 2 }}>
                  <TextField
                    label={selected ? 'Mã BHYT mới (để trống nếu giữ thẻ cũ)' : 'Mã BHYT'}
                    placeholder="Nhập hoặc dán mã BHYT 15 ký tự…"
                    autoComplete="off"
                    spellCheck={false}
                    value={draft.insurance_number}
                    onChange={(e) => set('insurance_number', e.target.value)}
                    error={Boolean(bhytError)}
                    helperText={bhytError || undefined}
                  />
                  <TextField
                    type="date"
                    label="Có hiệu lực từ"
                    value={draft.insurance_valid_from}
                    onChange={(e) => set('insurance_valid_from', e.target.value)}
                    slotProps={{ inputLabel: { shrink: true } }}
                  />
                  <TextField
                    type="date"
                    label="Có hiệu lực đến"
                    value={draft.insurance_valid_to}
                    onChange={(e) => set('insurance_valid_to', e.target.value)}
                    error={Boolean(bhytDateError)}
                    helperText={bhytDateError || undefined}
                    slotProps={{ inputLabel: { shrink: true } }}
                  />
                </Box>
                <TextField
                  multiline
                  minRows={2}
                  label="Ghi chú đối chiếu"
                  value={draft.insurance_notes}
                  onChange={(e) => set('insurance_notes', e.target.value)}
                />
                <Button disabled variant="outlined" sx={{ alignSelf: 'flex-start' }}>
                  Tra cứu BHYT quốc gia
                </Button>
              </>
            )}

            {step === 3 && (
              <>
                <Typography variant="h6">Thông tin ca khám mới</Typography>
                <TextField
                  required
                  label="Lý do đến khám"
                  value={draft.reason_for_visit}
                  onChange={(e) => set('reason_for_visit', e.target.value)}
                  multiline
                  minRows={2}
                />
                <TextField
                  select
                  label="Mức ưu tiên"
                  value={draft.priority}
                  onChange={(e) => set('priority', e.target.value)}
                >
                  <MenuItem value="ROUTINE">Thông thường</MenuItem>
                  <MenuItem value="URGENT">Khẩn</MenuItem>
                  <MenuItem value="EMERGENCY">Cấp cứu</MenuItem>
                </TextField>
              </>
            )}

            {step === 4 && (
              <>
                <Typography variant="h6">Triệu chứng do bệnh nhân cung cấp</Typography>
                <TextField
                  required
                  label="Triệu chứng ban đầu"
                  value={draft.initial_symptoms}
                  onChange={(e) => set('initial_symptoms', e.target.value)}
                  multiline
                  minRows={3}
                />
                <TextField
                  label="Thời gian xuất hiện"
                  placeholder="Ví dụ: 2 ngày nay…"
                  value={draft.symptom_duration}
                  onChange={(e) => set('symptom_duration', e.target.value)}
                />
                <TextField
                  label="Ghi chú tiếp nhận"
                  value={draft.initial_notes}
                  onChange={(e) => set('initial_notes', e.target.value)}
                  multiline
                  minRows={2}
                />
              </>
            )}

            {step === 5 && (() => {
              const symptomText = `${draft.reason_for_visit} ${draft.initial_symptoms}`.toLowerCase()
              const suggestedCode = /ho|sốt|đờm|khó thở|phổi|hô hấp|ngực/.test(symptomText)
                ? 'RESPIRATORY'
                : /tim|huyết áp|nhịp tim|đau ngực|mạch/.test(symptomText)
                  ? 'CARDIOLOGY'
                  : 'GENERAL'
              const suggestedDept = consultationDepartments.find((d) => d.code === suggestedCode) || consultationDepartments[0]
              return (
              <>
                <Typography variant="h6">Điều phối đến khoa và phòng</Typography>
                {suggestedDept && (
                  <Alert
                    severity="info"
                    action={
                      <Button
                        size="small"
                        variant="outlined"
                        onClick={() => {
                          const nextRooms = suggestedDept.rooms.filter((room) => room.room_type === 'CONSULTATION')
                          set('department_id', suggestedDept.id)
                          set('room_id', nextRooms[0]?.id || '')
                        }}
                      >
                        Chọn khoa gợi ý
                      </Button>
                    }
                  >
                    Gợi ý điều phối theo triệu chứng: <b>{suggestedDept.name_vi}</b>
                  </Alert>
                )}
                <TextField
                  select
                  label="Khoa"
                  value={draft.department_id}
                  onFocus={() => {
                    if (!departments.data?.length) void departments.refetch()
                  }}
                  onChange={(e) => {
                    const deptId = e.target.value
                    const nextRooms = (
                      consultationDepartments.find((item) => item.id === deptId)?.rooms || []
                    ).filter((room) => room.room_type === 'CONSULTATION')
                    set('department_id', deptId)
                    set('room_id', nextRooms[0]?.id || '')
                  }}
                >
                  <MenuItem value="" disabled>
                    Chọn khoa khám…
                  </MenuItem>
                  {consultationDepartments.map((item) => (
                    <MenuItem key={item.id} value={item.id}>
                      {item.name_vi}
                    </MenuItem>
                  ))}
                </TextField>
                <TextField
                  select
                  label="Phòng"
                  value={draft.room_id}
                  onChange={(e) => set('room_id', e.target.value)}
                >
                  <MenuItem value="" disabled>
                    Chọn phòng khám…
                  </MenuItem>
                  {rooms.map((room) => (
                    <MenuItem key={room.id} value={room.id}>
                      {room.code} · {room.name}
                    </MenuItem>
                  ))}
                </TextField>
              </>
              )
            })()}

            {step === 6 && (
              <>
                <Typography variant="h6">Kiểm tra trước khi hoàn tất</Typography>
                <Typography>
                  <b>Bệnh nhân:</b> {selected?.full_name || draft.full_name}
                </Typography>
                <Typography>
                  <b>Lý do:</b> {draft.reason_for_visit}
                </Typography>
                <Typography>
                  <b>Triệu chứng:</b> {draft.initial_symptoms}
                </Typography>
                <Typography>
                  <b>Nơi đến:</b> {departments.data?.find((d) => d.id === draft.department_id)?.name_vi} ·{' '}
                  {rooms.find((room) => room.id === draft.room_id)?.name}
                </Typography>
                {!selected && (
                  <Alert severity="info">
                    Tài khoản Cổng Bệnh nhân sẽ tạo mặc định — <b>Tên đăng nhập (Số CCCD):</b> {draft.citizen_id.trim()} ·{' '}
                    <b>Mật khẩu mặc định (SĐT):</b> {draft.phone.replace(/[\s.-]/g, '')}
                  </Alert>
                )}
                <FormControlLabel
                  control={<Checkbox required checked={confirmed} onChange={(_, checked) => setConfirmed(checked)} />}
                  label="Tôi đã đối chiếu thông tin với bệnh nhân"
                />
                {complete.error instanceof Error && <Alert severity="error">{complete.error.message}</Alert>}
              </>
            )}

            <Stack
              direction="row"
              spacing={2}
              sx={{ justifyContent: 'space-between', pt: 2, borderTop: '1px solid', borderColor: 'divider', flexWrap: 'wrap', gap: 1.5 }}
            >
              <Button disabled={step === 0 || complete.isPending} onClick={() => setStep((value) => value - 1)}>
                Quay lại
              </Button>
              {step < steps.length - 1 ? (
                <Button variant="contained" disabled={!canContinue} onClick={() => setStep((value) => value + 1)}>
                  Tiếp tục
                </Button>
              ) : (
                <Button variant="contained" disabled={complete.isPending || !confirmed} onClick={() => complete.mutate()}>
                  {complete.isPending ? 'Đang xử lý…' : 'Xác nhận và hoàn tất đầu vào'}
                </Button>
              )}
            </Stack>
          </Stack>
        </CardContent>
      </Card>

      <ReceptionEncountersPanel departments={consultationDepartments} />

      <Dialog open={!!recovery} onClose={() => setRecovery(null)} fullWidth maxWidth="xs">
        <DialogTitle>Đối chiếu CCCD trước khi cấp lại</DialogTitle>
        <DialogContent>
          <Stack spacing={2} sx={{ pt: 1 }}>
            <Typography>
              <b>{recovery?.patient_name}</b> · {recovery?.patient_code} · CCCD {recovery?.citizen_id_masked}
            </Typography>
            <Typography color="text.secondary" variant="body2">
              Đối chiếu CCCD bản gốc và ngày sinh với người bệnh trước khi cấp mật khẩu tạm. Thao tác sẽ đăng xuất các phiên hiện tại.
            </Typography>
            <TextField
              label="Nhập lại số CCCD"
              placeholder="Nhập hoặc dán CCCD…"
              value={recoveryCitizenId}
              onChange={(event) => setRecoveryCitizenId(event.target.value)}
              autoComplete="off"
              spellCheck={false}
              slotProps={{ htmlInput: { inputMode: 'numeric' } }}
              required
            />
            <TextField
              type="date"
              label="Ngày sinh"
              value={recoveryBirthDate}
              onChange={(event) => setRecoveryBirthDate(event.target.value)}
              slotProps={{ inputLabel: { shrink: true } }}
              required
            />
            {completeRecovery.error instanceof Error && <Alert severity="error">{completeRecovery.error.message}</Alert>}
          </Stack>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setRecovery(null)}>Hủy</Button>
          <Button
            variant="contained"
            disabled={completeRecovery.isPending || !recoveryCitizenId || !recoveryBirthDate}
            onClick={() => completeRecovery.mutate()}
          >
            {completeRecovery.isPending ? 'Đang cấp…' : 'Cấp mật khẩu tạm'}
          </Button>
        </DialogActions>
      </Dialog>
    </Stack>
  )
}
