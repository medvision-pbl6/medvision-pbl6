import { useState } from 'react'
import { Alert, Box, Button, Checkbox, Chip, Divider, MenuItem, Paper, Stack, Step, StepLabel, Stepper, TextField, Typography } from '@mui/material'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useTranslation } from 'react-i18next'
import { api } from '../../services/api/client'
import { ConfirmDialog } from '../../components/common/ConfirmDialog'
import { useToast } from '../../components/common/ToastProvider'

interface DemoAvailability {
  available: boolean
  display_marker: string
  model_version: string
  clinical_use_allowed: false
}

interface DemoResult {
  status: 'VERIFIED' | 'BLOCKED'
  code: string
  message: string
  display_marker: string
  model: string
  input_sha256: string
  responses_posts: number | null
  completed_events: number | null
  native_skill_view_calls: number
  wire_guard_receipts: number
  clinical_use_allowed: false
}

interface WorkupRequest {
  code: string
  label: string
  reason: string
  status: 'CANDIDATE' | 'APPROVED' | 'DECLINED' | 'RESULTED'
  result_category: string
}

interface Workup {
  id: string
  status: 'PROPOSED' | 'APPROVED' | 'RESULTS_READY' | 'REASSESSED'
  uncertainty: 'REVIEW_REQUIRED' | 'NO_WORKUP_TRIGGER'
  source_sha256: string
  round1_message: string
  round2_message: string
  clinical_use_allowed: false
  requests: WorkupRequest[]
}

const WORKUP_STEPS = [
  'Lượt 1: Sàng lọc X-quang',
  'Chỉ định cận lâm sàng',
  'Ghi nhận kết quả',
  'Lượt 2: Chẩn đoán củng cố',
]

function activeWorkupStep(state: Workup | null | undefined): number {
  if (!state) return 0
  if (state.status === 'PROPOSED') return 1
  if (state.status === 'APPROVED') return 2
  if (state.status === 'RESULTS_READY') return 3
  return 4
}

const RESULT_LABELS: Record<string, string> = {
  NORMAL: 'NORMAL (Bình thường)',
  ABNORMAL: 'ABNORMAL (Bất thường)',
  INCONCLUSIVE: 'INCONCLUSIVE (Chưa rõ)',
}

/** Unified two-turn Hermes evaluation card for doctor workspace. */
export function HermesE2Demo({
  studyId,
  studyStatus = '',
  onProceedToReview,
  proceedPending = false,
}: {
  studyId: string
  studyStatus?: string
  onProceedToReview?: () => void
  proceedPending?: boolean
}) {
  const { t } = useTranslation('study')
  const cache = useQueryClient()
  const toast = useToast()
  const [selected, setSelected] = useState<string[]>([])
  const [resultCodes, setResultCodes] = useState<Record<string, string>>({})
  const [resetConfirmOpen, setResetConfirmOpen] = useState(false)
  const [runIdempotencyKey, setRunIdempotencyKey] = useState(() => crypto.randomUUID())
  const [reassessIdempotencyKey, setReassessIdempotencyKey] = useState(() => crypto.randomUUID())
  const available = useQuery({
    queryKey: ['hermes-e2-demo', studyId],
    queryFn: () => api<DemoAvailability>('/studies/' + studyId + '/hermes-demo'),
    retry: false,
    staleTime: 60_000,
  })
  const run = useMutation({
    mutationFn: () => api<DemoResult>('/studies/' + studyId + '/hermes-demo', {
      method: 'POST',
      body: JSON.stringify({ idempotency_key: runIdempotencyKey }),
    }),
    onSuccess: (data) => {
      setRunIdempotencyKey(crypto.randomUUID())
      void cache.invalidateQueries({ queryKey: ['hermes-e2-workup', studyId] })
      if (data.status === 'VERIFIED') toast.success('Đã hoàn tất phân tích Hermes Lượt 1.')
    },
  })
  const workup = useQuery({
    queryKey: ['hermes-e2-workup', studyId], enabled: available.data?.available === true,
    queryFn: () => api<{ workup: Workup | null }>('/studies/' + studyId + '/hermes-demo/workup'),
    retry: false,
  })
  const approve = useMutation({
    mutationFn: () => api('/studies/' + studyId + '/hermes-demo/workup/approve', {
      method: 'POST', body: JSON.stringify({ codes: selected }),
    }),
    onSuccess: () => {
      void cache.invalidateQueries({ queryKey: ['hermes-e2-workup', studyId] })
      toast.success('Đã phê duyệt đề xuất cận lâm sàng.')
    },
  })
  const submitResult = useMutation({
    mutationFn: (code: string) => api('/studies/' + studyId + '/hermes-demo/workup/results', {
      method: 'POST', body: JSON.stringify({ code, result: resultCodes[code] }),
    }),
    onSuccess: () => {
      void cache.invalidateQueries({ queryKey: ['hermes-e2-workup', studyId] })
      toast.success('Đã ghi nhận kết quả cận lâm sàng cho Lượt 2.')
    },
  })
  const reassess = useMutation({
    mutationFn: () => api<DemoResult>('/studies/' + studyId + '/hermes-demo/workup/reassess', {
      method: 'POST', body: JSON.stringify({ idempotency_key: reassessIdempotencyKey }),
    }),
    onSuccess: (data) => {
      setReassessIdempotencyKey(crypto.randomUUID())
      void cache.invalidateQueries({ queryKey: ['hermes-e2-workup', studyId] })
      if (data.status === 'VERIFIED') toast.success('Đã hoàn tất chẩn đoán củng cố Hermes Lượt 2.')
    },
  })
  const reset = useMutation({
    mutationFn: () => api('/studies/' + studyId + '/hermes-demo/workup/reset', {
      method: 'POST',
    }),
    onSuccess: () => {
      setResetConfirmOpen(false)
      setSelected([])
      setResultCodes({})
      setRunIdempotencyKey(crypto.randomUUID())
      setReassessIdempotencyKey(crypto.randomUUID())
      run.reset()
      approve.reset()
      submitResult.reset()
      reassess.reset()
      void cache.invalidateQueries({ queryKey: ['hermes-e2-workup', studyId] })
      void cache.invalidateQueries({ queryKey: ['hermes-e2-demo', studyId] })
      toast.info('Đã đặt lại phiên phân tích Hermes.')
    },
  })
  const state = workup.data?.workup
  const stepIndex = activeWorkupStep(state)
  const resultedItems = state?.requests.filter(item => item.status === 'RESULTED') || []

  if (!available.data?.available) return null
  return <Paper sx={{ p: 3 }}>
    <Stack spacing={2.5}>
      <Stack direction={{ xs: 'column', sm: 'row' }} spacing={1.5} sx={{ justifyContent: 'space-between', alignItems: { sm: 'center' } }}>
        <Box>
          <Stack direction="row" spacing={1} sx={{ alignItems: 'center', flexWrap: 'wrap' }}>
            <Typography variant="h6">{t('analysis.hermesTitle')} · {t('analysis.e2DemoTitle')}</Typography>
            <Chip size="small" color="primary" variant="outlined" label={available.data.model_version || 'Hermes'} />
            {state ? (
              <Chip
                size="small"
                color={state.status === 'REASSESSED' ? 'success' : 'warning'}
                label={
                  state.status === 'REASSESSED'
                    ? 'Hoàn tất 2 lượt đánh giá'
                    : state.status === 'RESULTS_READY'
                      ? 'Sẵn sàng tái đánh giá Lượt 2'
                      : state.status === 'APPROVED'
                        ? 'Đang chờ nhập kết quả cận lâm sàng'
                        : 'Đã xong Lượt 1 · Chờ chỉ định cận lâm sàng'
                }
              />
            ) : (
              <Chip size="small" label={t('analysis.noHermes')} />
            )}
          </Stack>
          <Typography variant="body2" color="text.secondary" sx={{ mt: 0.5 }}>
            {t('analysis.e2DemoInput')}
          </Typography>
        </Box>
        <Stack direction="row" spacing={1.5} sx={{ alignItems: 'center', flexShrink: 0 }}>
          {!state && (
            <Button variant="contained" disabled={run.isPending} onClick={() => run.mutate()}>
              {run.isPending ? t('analysis.e2DemoRunning') : t('analysis.e2DemoRun')}
            </Button>
          )}
          {state && (
            <Button variant="outlined" color="inherit" size="small" disabled={reset.isPending} onClick={() => setResetConfirmOpen(true)}>
              {t('analysis.workupReset')}
            </Button>
          )}
        </Stack>
      </Stack>

      <Alert severity="warning">{available.data.display_marker} · {t('analysis.e2DemoBoundary')}</Alert>

      <Box sx={{ px: 1, py: 1.5, bgcolor: 'background.default', borderRadius: 2, border: '1px solid', borderColor: 'divider' }}>
        <Stepper activeStep={stepIndex} alternativeLabel>
          {WORKUP_STEPS.map((label, idx) => (
            <Step key={label} completed={stepIndex > idx}>
              <StepLabel>{label}</StepLabel>
            </Step>
          ))}
        </Stepper>
      </Box>

      {run.isError && <Alert severity="error">{t('analysis.e2DemoError', { error: run.error.message })}</Alert>}
      {run.data && run.data.status !== 'VERIFIED' && (
        <Alert severity={run.data.code === 'SIWC_USAGE_LIMIT_EXCEEDED' ? 'warning' : 'error'}>
          <Stack spacing={1}>
            <Typography sx={{ fontWeight: 600 }}>
              {run.data.code === 'SIWC_USAGE_LIMIT_EXCEEDED'
                ? 'Tài khoản ChatGPT Plus (SIWC) tạm thời đã hết hạn mức sử dụng từ OpenAI (subscription_sharing_usage_limit_exceeded). Vui lòng đợi OpenAI reset hạn mức hoặc bấm "Đánh giá không cần Hermes" bên dưới để tiếp tục duyệt 14 nhãn AI và ký báo cáo độc lập.'
                : t('analysis.e2DemoBlocked', { code: run.data.code })}
            </Typography>
            <Stack direction="row" spacing={1} sx={{ flexWrap: 'wrap' }}>
              <Chip size="small" label={run.data.model} />
              <Chip size="small" label={t('analysis.e2DemoPosts', { count: run.data.responses_posts ?? 0 })} />
              <Chip size="small" label={t('analysis.e2DemoNativeCalls', { count: run.data.native_skill_view_calls })} />
            </Stack>
          </Stack>
        </Alert>
      )}
      {workup.error && <Alert severity="error">{workup.error.message}</Alert>}

      {state && <Stack spacing={2.5}>
        <Box sx={{ p: 2.5, bgcolor: 'action.hover', borderRadius: 2, border: '1px solid', borderColor: 'divider' }}>
          <Stack direction="row" spacing={1} sx={{ mb: 1, alignItems: 'center', flexWrap: 'wrap' }}>
            <Typography variant="subtitle1" sx={{ fontWeight: 700, color: 'primary.main' }}>
              1. Báo cáo Lượt 1 — Sàng lọc tổn thương X-quang ban đầu
            </Typography>
            <Chip size="small" color={state.uncertainty === 'REVIEW_REQUIRED' ? 'warning' : 'default'} label={state.uncertainty} />
            <Chip size="small" variant="outlined" label="2 request Responses · 1 lần đọc skill native" />
          </Stack>
          <Typography sx={{ whiteSpace: 'pre-wrap', lineHeight: 1.65, fontSize: '0.95rem' }}>
            {state.round1_message}
          </Typography>
        </Box>

        {state.uncertainty === 'NO_WORKUP_TRIGGER' && <Typography>{t('analysis.workupNoTrigger')}</Typography>}

        {state.status === 'PROPOSED' && (
          <Stack spacing={1.5}>
            <Typography variant="subtitle1" sx={{ fontWeight: 700 }}>
              2. Đề xuất cận lâm sàng phối hợp (Bác sĩ tích chọn để phê duyệt):
            </Typography>
            <Alert severity="info">{t('analysis.workupDemoOnly')}</Alert>
            <Box sx={{ display: 'grid', gridTemplateColumns: { xs: '1fr', md: '1fr 1fr' }, gap: 1.5 }}>
              {state.requests.map(item => (
                <Box
                  key={item.code}
                  sx={{
                    p: 1.5,
                    borderRadius: 1.5,
                    border: '1.5px solid',
                    borderColor: selected.includes(item.code) ? 'primary.main' : 'divider',
                    bgcolor: selected.includes(item.code) ? 'action.selected' : 'background.paper',
                    display: 'flex',
                    alignItems: 'flex-start',
                    gap: 1.5,
                  }}
                >
                  <Checkbox
                    checked={selected.includes(item.code)}
                    slotProps={{ input: { 'aria-label': `${item.code} — ${item.label}` } }}
                    onChange={event => setSelected(current =>
                      event.target.checked ? [...current, item.code] : current.filter(code => code !== item.code))}
                    sx={{ minWidth: 44, minHeight: 44 }}
                  />
                  <Box>
                    <Typography variant="body2" sx={{ fontWeight: 700 }}>
                      {item.code} — {item.label}
                    </Typography>
                    <Typography variant="caption" color="text.secondary" sx={{ display: 'block', mt: 0.5 }}>
                      Mục đích lâm sàng: {item.reason}
                    </Typography>
                  </Box>
                </Box>
              ))}
            </Box>
            {state.requests.length > 0 && (
              <Button variant="contained"
                disabled={!selected.length || approve.isPending} sx={{ alignSelf: 'flex-start', mt: 1 }}
                onClick={() => approve.mutate()}>
                {t('analysis.workupApprove')} ({selected.length})
              </Button>
            )}
          </Stack>
        )}

        {state.status === 'APPROVED' && (
          <Stack spacing={2}>
            <Typography variant="subtitle1" sx={{ fontWeight: 700 }}>
              2. Nhập kết quả cận lâm sàng cho các chỉ định đã duyệt:
            </Typography>
            {resultedItems.length > 0 && (
              <Stack direction="row" spacing={1} sx={{ flexWrap: 'wrap', gap: 1 }}>
                {resultedItems.map(item => (
                  <Chip
                    key={item.code}
                    color={item.result_category === 'ABNORMAL' ? 'error' : item.result_category === 'NORMAL' ? 'success' : 'warning'}
                    label={`✓ ${item.code} (${item.label}): ${item.result_category}`}
                  />
                ))}
              </Stack>
            )}
            {state.requests.filter(item => item.status === 'APPROVED').map(item => (
              <Box key={item.code} sx={{ p: 2, border: '1px solid', borderColor: 'divider', borderRadius: 1.5 }}>
                <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2} sx={{ alignItems: 'center' }}>
                  <Box sx={{ minWidth: 200, flex: 1 }}>
                    <Typography variant="body2" sx={{ fontWeight: 700 }}>{item.code} · {item.label}</Typography>
                    <Typography variant="caption" color="text.secondary">{item.reason}</Typography>
                  </Box>
                  <TextField select size="small" label={t('analysis.workupSyntheticResult')} value={resultCodes[item.code] || ''}
                    onChange={event => setResultCodes(current => ({ ...current, [item.code]: event.target.value }))}
                    sx={{ minWidth: 230 }}>
                    {(['NORMAL', 'ABNORMAL', 'INCONCLUSIVE'] as const).map(code =>
                      <MenuItem value={code} key={code}>{RESULT_LABELS[code]}</MenuItem>)}
                  </TextField>
                  <Button variant="contained" disabled={!resultCodes[item.code] || submitResult.isPending}
                    onClick={() => submitResult.mutate(item.code)}>
                    {t('analysis.workupRecordResult')}
                  </Button>
                </Stack>
              </Box>
            ))}
          </Stack>
        )}

        {resultedItems.length > 0 && (state.status === 'RESULTS_READY' || state.status === 'REASSESSED') && (
          <Box sx={{ p: 2, bgcolor: 'background.default', borderRadius: 1.5, border: '1px solid', borderColor: 'divider' }}>
            <Typography variant="subtitle2" sx={{ fontWeight: 700, mb: 1 }}>
              2. Kết quả cận lâm sàng bác sĩ đã cung cấp cho Lượt 2:
            </Typography>
            <Stack direction="row" spacing={1} sx={{ flexWrap: 'wrap', gap: 1 }}>
              {resultedItems.map(item => (
                <Chip
                  key={item.code}
                  size="small"
                  color={item.result_category === 'ABNORMAL' ? 'error' : item.result_category === 'NORMAL' ? 'success' : 'warning'}
                  label={`${item.code} · ${item.label}: ${RESULT_LABELS[item.result_category] || item.result_category}`}
                />
              ))}
            </Stack>
          </Box>
        )}

        {state.status === 'RESULTS_READY' && (
          <Stack spacing={2} sx={{ p: 2.5, bgcolor: 'action.hover', borderRadius: 2, border: '1.5px solid', borderColor: 'info.main' }}>
            <Typography variant="subtitle1" color="info.main" sx={{ fontWeight: 700 }}>
              3. Sẵn sàng tổng hợp đa bằng chứng (X-quang + Cận lâm sàng)
            </Typography>
            <Button variant="contained" color="primary" disabled={reassess.isPending}
              sx={{ alignSelf: 'flex-start' }} onClick={() => reassess.mutate()}>
              {reassess.isPending ? t('analysis.e2DemoRunning') : t('analysis.workupReassess')}
            </Button>
          </Stack>
        )}

        {reassess.data && reassess.data.status !== 'VERIFIED' && (
          <Alert severity={reassess.data.code === 'SIWC_USAGE_LIMIT_EXCEEDED' ? 'warning' : 'error'}>
            {reassess.data.code === 'SIWC_USAGE_LIMIT_EXCEEDED'
              ? 'Tài khoản ChatGPT Plus (SIWC) tạm thời đã hết hạn mức sử dụng từ OpenAI (subscription_sharing_usage_limit_exceeded). Vui lòng đợi reset hạn mức rồi thử lại Lượt 2.'
              : t('analysis.e2DemoBlocked', { code: reassess.data.code })}
          </Alert>
        )}

        {state.status === 'REASSESSED' && (
          <Box sx={{ p: 2.5, bgcolor: '#e8f5e9', border: '1.5px solid #66bb6a', borderRadius: 2 }}>
            <Stack direction="row" spacing={1} sx={{ mb: 1, alignItems: 'center', flexWrap: 'wrap' }}>
              <Typography variant="subtitle1" sx={{ fontWeight: 700, color: '#2e7d32' }}>
                3. Báo cáo Lượt 2 — Chẩn đoán củng cố đa bằng chứng (X-quang + Cận lâm sàng)
              </Typography>
              <Chip size="small" color="success" label="VERIFIED · Lượt 2" />
            </Stack>
            <Typography sx={{ whiteSpace: 'pre-wrap', lineHeight: 1.7, fontSize: '0.95rem', color: '#1b5e20' }}>
              {state.round2_message}
            </Typography>
          </Box>
        )}

        {[approve.error, submitResult.error, reassess.error, reset.error].filter(Boolean).map((error, index) =>
          <Alert severity="error" key={index}>{(error as Error).message}</Alert>)}
      </Stack>}

      {onProceedToReview && (
        <>
          <Divider />
          <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2} sx={{ justifyContent: 'space-between', alignItems: { sm: 'center' } }}>
            <Typography variant="body2" color="text.secondary">
              {studyStatus === 'AI_COMPLETED'
                ? 'Sau khi tham khảo phân tích của Hermes (hoặc đánh giá độc lập), bấm chuyển sang bước Bác sĩ đánh giá (Review) để duyệt từng nhãn và ký báo cáo.'
                : 'Ca khám đã mở khóa phần Bác sĩ đánh giá (Review) và Báo cáo ở bên dưới.'}
            </Typography>
            {studyStatus === 'AI_COMPLETED' ? (
              <Button
                variant={state?.status === 'REASSESSED' ? 'contained' : 'outlined'}
                color={state?.status === 'REASSESSED' ? 'success' : 'primary'}
                disabled={proceedPending}
                onClick={onProceedToReview}
                sx={{ flexShrink: 0 }}
              >
                {state?.status === 'REASSESSED' ? 'Hoàn tất Hermes → Bắt đầu Bác sĩ đánh giá (Review)' : t('analysis.reviewWithout')}
              </Button>
            ) : (
              <Chip size="small" color="success" variant="outlined" label="✓ Đã mở khóa Bác sĩ đánh giá (Review)" />
            )}
          </Stack>
        </>
      )}
      <ConfirmDialog
        open={resetConfirmOpen}
        title={t('analysis.workupReset')}
        confirmLabel={t('analysis.workupReset')}
        confirmColor="warning"
        pending={reset.isPending}
        error={reset.error}
        onClose={() => setResetConfirmOpen(false)}
        onConfirm={() => reset.mutate()}
      >
        <Typography>{t('analysis.workupResetConfirm')}</Typography>
      </ConfirmDialog>
    </Stack>
  </Paper>
}
