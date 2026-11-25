import { useState } from 'react'
import { Alert, Box, Button, Checkbox, Chip, Divider, MenuItem, Paper, Stack, TextField, Typography } from '@mui/material'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useTranslation } from 'react-i18next'
import { api } from '../../services/api/client'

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

/** Separate, ephemeral school demo. Never writes a clinical Hermes assessment. */
export function HermesE2Demo({ studyId }: { studyId: string }) {
  const { t } = useTranslation('study')
  const cache = useQueryClient()
  const [selected, setSelected] = useState<string[]>([])
  const [resultCodes, setResultCodes] = useState<Record<string, string>>({})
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
    onSuccess: () => {
      setRunIdempotencyKey(crypto.randomUUID())
      void cache.invalidateQueries({ queryKey: ['hermes-e2-workup', studyId] })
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
    onSuccess: () => void cache.invalidateQueries({ queryKey: ['hermes-e2-workup', studyId] }),
  })
  const submitResult = useMutation({
    mutationFn: (code: string) => api('/studies/' + studyId + '/hermes-demo/workup/results', {
      method: 'POST', body: JSON.stringify({ code, result: resultCodes[code] }),
    }),
    onSuccess: () => void cache.invalidateQueries({ queryKey: ['hermes-e2-workup', studyId] }),
  })
  const reassess = useMutation({
    mutationFn: () => api<DemoResult>('/studies/' + studyId + '/hermes-demo/workup/reassess', {
      method: 'POST', body: JSON.stringify({ idempotency_key: reassessIdempotencyKey }),
    }),
    onSuccess: () => {
      setReassessIdempotencyKey(crypto.randomUUID())
      void cache.invalidateQueries({ queryKey: ['hermes-e2-workup', studyId] })
    },
  })
  const reset = useMutation({
    mutationFn: () => api('/studies/' + studyId + '/hermes-demo/workup/reset', {
      method: 'POST',
    }),
    onSuccess: () => {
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
    },
  })
  const state = workup.data?.workup

  if (!available.data?.available) return null
  return <Paper sx={{ p: 3 }}>
    <Stack spacing={2.5}>
      <Typography variant="h6">{t('analysis.e2DemoTitle')}</Typography>
      <Alert severity="warning">{available.data.display_marker} · {t('analysis.e2DemoBoundary')}</Alert>
      <Typography variant="body2">{t('analysis.e2DemoInput')}</Typography>
      <Stack direction="row" spacing={2} sx={{ alignItems: 'center' }}>
        <Button variant="contained" disabled={run.isPending || Boolean(state)} onClick={() => {
          if (window.confirm(t('analysis.e2DemoConfirm'))) run.mutate()
        }}>{run.isPending ? t('analysis.e2DemoRunning') : t('analysis.e2DemoRun')}</Button>
        {state && (
          <Button variant="outlined" color="inherit" size="small" disabled={reset.isPending} onClick={() => {
            if (window.confirm(t('analysis.workupResetConfirm'))) reset.mutate()
          }}>{t('analysis.workupReset')}</Button>
        )}
      </Stack>
      {run.isError && <Alert severity="error">{t('analysis.e2DemoError', { error: run.error.message })}</Alert>}
      {run.data && (!state || run.data.status !== 'VERIFIED') && <Alert severity={run.data.status === 'VERIFIED' ? 'success' : 'error'}>
        <Stack spacing={1}>
          <Typography>{run.data.status === 'VERIFIED' ? t('analysis.e2DemoVerified') : t('analysis.e2DemoBlocked', { code: run.data.code })}</Typography>
          {run.data.status === 'VERIFIED' && <Typography sx={{ whiteSpace: 'pre-wrap', lineHeight: 1.6 }}>{run.data.message}</Typography>}
          <Stack direction="row" spacing={1} sx={{ flexWrap: 'wrap' }}>
            <Chip size="small" label={run.data.model} />
            <Chip size="small" label={t('analysis.e2DemoPosts', { count: run.data.responses_posts ?? 0 })} />
            <Chip size="small" label={t('analysis.e2DemoNativeCalls', { count: run.data.native_skill_view_calls })} />
          </Stack>
        </Stack>
      </Alert>}
      {workup.error && <Alert severity="error">{workup.error.message}</Alert>}
      {state && <Stack spacing={2.5}>
        <Divider />
        <Typography variant="subtitle1" sx={{ fontWeight: 600 }}>{t('analysis.workupTitle')}</Typography>
        <Alert severity="info">{t('analysis.workupDemoOnly')}</Alert>

        <Box sx={{ p: 2, bgcolor: 'action.hover', borderRadius: 1.5, border: '1px solid', borderColor: 'divider' }}>
          <Stack direction="row" spacing={1} sx={{ mb: 1, alignItems: 'center' }}>
            <Typography variant="subtitle2" sx={{ fontWeight: 700, color: 'primary.main' }}>
              Báo cáo Lượt 1: Phân tích tổn thương X-quang ban đầu
            </Typography>
            <Chip size="small" color={state.uncertainty === 'REVIEW_REQUIRED' ? 'warning' : 'default'} label={state.uncertainty} />
          </Stack>
          <Typography sx={{ whiteSpace: 'pre-wrap', lineHeight: 1.65, fontSize: '0.95rem' }}>
            {state.round1_message}
          </Typography>
        </Box>

        {state.uncertainty === 'NO_WORKUP_TRIGGER' && <Typography>{t('analysis.workupNoTrigger')}</Typography>}

        {state.status === 'PROPOSED' && (
          <Stack spacing={1.5}>
            <Typography variant="subtitle2" sx={{ fontWeight: 600 }}>
              Đề xuất cận lâm sàng phối hợp (Bác sĩ tích chọn để phê duyệt):
            </Typography>
            {state.requests.map(item => (
              <Box key={item.code} sx={{
                p: 1.5,
                borderRadius: 1.5,
                border: '1px solid',
                borderColor: selected.includes(item.code) ? 'primary.main' : 'divider',
                bgcolor: selected.includes(item.code) ? 'action.selected' : 'background.paper',
                display: 'flex',
                alignItems: 'flex-start',
                gap: 1.5,
              }}>
                <Checkbox
                  checked={selected.includes(item.code)}
                  slotProps={{ input: { 'aria-label': `${item.code} — ${item.label}` } }}
                  onChange={event => setSelected(current =>
                    event.target.checked ? [...current, item.code] : current.filter(code => code !== item.code))}
                  sx={{ minWidth: 44, minHeight: 44 }}
                />
                <Box>
                  <Typography variant="body2" sx={{ fontWeight: 600 }}>
                    {item.code} — {item.label}
                  </Typography>
                  <Typography variant="caption" color="text.secondary" sx={{ display: 'block', mt: 0.5 }}>
                    Mục đích lâm sàng: {item.reason}
                  </Typography>
                </Box>
              </Box>
            ))}
            {state.requests.length > 0 && (
              <Button variant="contained"
                disabled={!selected.length || approve.isPending} sx={{ alignSelf: 'flex-start', mt: 1 }}
                onClick={() => { if (window.confirm(t('analysis.workupApproveConfirm'))) approve.mutate() }}>
                {t('analysis.workupApprove')}
              </Button>
            )}
          </Stack>
        )}

        {state.status === 'APPROVED' && (
          <Stack spacing={2}>
            <Typography variant="subtitle2" sx={{ fontWeight: 600 }}>
              Nhập kết quả cận lâm sàng cho các chỉ định đã duyệt:
            </Typography>
            {state.requests.filter(item => item.status === 'APPROVED').map(item => (
              <Box key={item.code} sx={{ p: 2, border: '1px solid', borderColor: 'divider', borderRadius: 1.5 }}>
                <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2} sx={{ alignItems: 'center' }}>
                  <Box sx={{ minWidth: 200, flex: 1 }}>
                    <Typography variant="body2" sx={{ fontWeight: 600 }}>{item.code} · {item.label}</Typography>
                    <Typography variant="caption" color="text.secondary">{item.reason}</Typography>
                  </Box>
                  <TextField select size="small" label={t('analysis.workupSyntheticResult')} value={resultCodes[item.code] || ''}
                    onChange={event => setResultCodes(current => ({ ...current, [item.code]: event.target.value }))}
                    sx={{ minWidth: 180 }}>
                    {(['NORMAL', 'ABNORMAL', 'INCONCLUSIVE'] as const).map(code =>
                      <MenuItem value={code} key={code}>{code}</MenuItem>)}
                  </TextField>
                  <Button variant="outlined" disabled={!resultCodes[item.code] || submitResult.isPending}
                    onClick={() => { if (window.confirm(t('analysis.workupResultConfirm'))) submitResult.mutate(item.code) }}>
                    {t('analysis.workupRecordResult')}
                  </Button>
                </Stack>
              </Box>
            ))}
          </Stack>
        )}

        {state.status === 'RESULTS_READY' && (
          <Stack spacing={2} sx={{ p: 2, bgcolor: 'action.hover', borderRadius: 1.5, border: '1px solid', borderColor: 'info.main' }}>
            <Typography variant="subtitle2" color="info.main" sx={{ fontWeight: 600 }}>
              Các kết quả cận lâm sàng đã được ghi nhận đầy đủ. Sẵn sàng cho Hermes tổng hợp tái đánh giá.
            </Typography>
            <Button variant="contained" color="primary" disabled={reassess.isPending}
              sx={{ alignSelf: 'flex-start' }} onClick={() => {
                if (window.confirm(t('analysis.workupReassessConfirm'))) reassess.mutate()
              }}>{reassess.isPending ? t('analysis.e2DemoRunning') : t('analysis.workupReassess')}</Button>
          </Stack>
        )}

        {reassess.data && reassess.data.status !== 'VERIFIED' && (
          <Alert severity="error">{t('analysis.e2DemoBlocked', { code: reassess.data.code })}</Alert>
        )}

        {state.status === 'REASSESSED' && (
          <Box sx={{ p: 2.5, bgcolor: '#e8f5e9', border: '1px solid #81c784', borderRadius: 1.5 }}>
            <Typography variant="subtitle2" sx={{ mb: 1, fontWeight: 700, color: '#2e7d32' }}>
              Báo cáo Lượt 2: Chẩn đoán củng cố đa bằng chứng (X-quang + Cận lâm sàng)
            </Typography>
            <Typography sx={{ whiteSpace: 'pre-wrap', lineHeight: 1.7, fontSize: '0.95rem', color: '#1b5e20' }}>
              {state.round2_message}
            </Typography>
          </Box>
        )}

        {[approve.error, submitResult.error, reassess.error, reset.error].filter(Boolean).map((error, index) =>
          <Alert severity="error" key={index}>{(error as Error).message}</Alert>)}
      </Stack>}
    </Stack>
  </Paper>
}
