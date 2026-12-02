import { useState } from 'react'
import { Alert, Box, Button, Chip, Divider, MenuItem, Paper, Stack, TextField, Typography } from '@mui/material'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { api } from '../../services/api/client'
import { QueryState } from '../../components/common/QueryState'
import { useToast } from '../../components/common/ToastProvider'
import type { AIData, Finding } from './AnalysisPanel'
import { useTranslation } from 'react-i18next'
import { useWorkflowI18n } from '../../utils/workflowI18n'
import { findingLabel } from './findingLabel'

interface ReviewItem { id: string; original_finding_id: string | null; action: string; correction: string; reason: string; doctor_id: string; created_at: string }
export interface ReviewData { review: { id: string; doctor_id: string; status: string } | null; items: ReviewItem[]; annotations: { id: string; instance_id: string; note: string; geometry: { frame: number; x: number; y: number } }[] }
function FindingReview({ finding, id, latest, onSaved }: { finding: Finding; id: string; latest?: ReviewItem; onSaved: () => void }) {
  const { t, i18n } = useTranslation('study')
  const { action: actionLabel } = useWorkflowI18n()
  const [action, setAction] = useState(latest?.action || 'ACCEPT')
  const [correction, setCorrection] = useState(latest?.correction || '')
  const [reason, setReason] = useState(latest?.reason || '')
  const isPositive = finding.positive === true
  const save = useMutation({ mutationFn: () => api('/studies/' + id + '/review/items', {
    method: 'POST', body: JSON.stringify({ action, original_finding_id: finding.id, correction, reason }),
  }), onSuccess: onSaved })
  return <Paper variant="outlined" sx={{
    p: 2,
    borderColor: latest ? 'success.main' : isPositive ? 'warning.main' : 'divider',
    bgcolor: latest ? 'rgba(22, 163, 74, 0.03)' : isPositive ? 'rgba(245, 158, 11, 0.04)' : 'background.paper',
  }}>
    <Stack direction="row" spacing={1} sx={{ alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: 0.75 }}>
      <Typography sx={{ fontWeight: 700 }}>
        {t('review.aiFinding', { label: findingLabel(finding.label, i18n.language) })} · {(finding.probability * 100).toFixed(1)}%
      </Typography>
      <Stack direction="row" spacing={0.75} sx={{ alignItems: 'center' }}>
        {typeof finding.positive === 'boolean' && (
          <Chip
            size="small"
            color={isPositive ? 'warning' : 'default'}
            variant={isPositive ? 'filled' : 'outlined'}
            label={isPositive ? t('ai.thresholdPositive') : t('ai.thresholdNegative')}
          />
        )}
        {latest && <Chip size="small" color="success" label={`Bác sĩ: ${actionLabel(latest.action)}`} />}
      </Stack>
    </Stack>
    {typeof finding.threshold === 'number' && (
      <Typography variant="caption" color="text.secondary" sx={{ display: 'block', mt: 0.5 }}>
        {t('ai.thresholdLabel', { value: (finding.threshold * 100).toFixed(1) + '%' })}
      </Typography>
    )}
    {latest && (latest.correction || latest.reason) && (
      <Alert severity="success" sx={{ my: 1, py: 0.5 }}>
        {t('review.doctorAction', { action: actionLabel(latest.action), correction: latest.correction, reason: latest.reason })}
      </Alert>
    )}
    <Stack direction={{ xs: 'column', sm: 'row' }} spacing={1.5} sx={{ mt: 1.5, alignItems: { sm: 'flex-start' } }}>
      <TextField
        select
        size="small"
        label={t('review.actionLabel')}
        value={action}
        onChange={e => setAction(e.target.value)}
        sx={{ minWidth: 160, flex: 1 }}
      >
        {['ACCEPT','EDIT','REJECT'].map(v => <MenuItem key={v} value={v}>{actionLabel(v)}</MenuItem>)}
      </TextField>
      <Button
        size="small"
        variant={latest ? 'outlined' : 'contained'}
        disabled={save.isPending || (action !== 'ACCEPT' && !reason.trim()) || (action === 'EDIT' && !correction.trim())}
        onClick={() => save.mutate()}
        sx={{ minHeight: 44, whiteSpace: 'nowrap' }}
      >
        {t('review.recordAction')}
      </Button>
    </Stack>
    {(action === 'EDIT' || action !== 'ACCEPT' || save.error) && (
      <Stack spacing={1.5} sx={{ mt: 1.5 }}>
        {action === 'EDIT' && <TextField size="small" label={t('review.correction')} multiline value={correction} onChange={e => setCorrection(e.target.value)} />}
        {action !== 'ACCEPT' && <TextField size="small" label={t('review.reason')} multiline value={reason} onChange={e => setReason(e.target.value)} />}
        {save.error && <Alert severity="error">{save.error.message}</Alert>}
      </Stack>
    )}
  </Paper>
}
export function ReviewPanel({ id, status, doctorId }: { id: string; status: string; doctorId: string }) {
  const { t } = useTranslation('study')
  const { action: actionLabel } = useWorkflowI18n()
  const cache = useQueryClient()
  const toast = useToast()
  const [addition, setAddition] = useState('')
  const [reason, setReason] = useState('')
  const review = useQuery({ queryKey: ['review', id], queryFn: () => api<ReviewData>('/studies/' + id + '/review') })
  const ai = useQuery({ queryKey: ['ai', id], queryFn: () => api<AIData>('/studies/' + id + '/ai') })
  const refresh = () => { for (const key of ['review','study','reports','timeline']) void cache.invalidateQueries({ queryKey: [key, id] }) }
  const startReview = useMutation({ mutationFn: () => api('/studies/' + id + '/review/start', { method: 'POST' }), onSuccess: refresh })
  const add = useMutation({ mutationFn: () => api('/studies/' + id + '/review/items', {
    method: 'POST', body: JSON.stringify({ action: 'ADD', correction: addition, reason }),
  }), onSuccess: () => { setAddition(''); setReason(''); refresh() } })

  const latestResult = ai.data?.results.at(-1)
  const sortedFindings = [...(latestResult?.findings ?? [])].sort(
    (a, b) => Number(Boolean(b.positive)) - Number(Boolean(a.positive)) || b.probability - a.probability,
  )
  const reviewedFindingIds = new Set(
    (review.data?.items ?? []).map(item => item.original_finding_id).filter((fid): fid is string => Boolean(fid)),
  )
  const unreviewedFindings = sortedFindings.filter(f => !reviewedFindingIds.has(f.id))

  const bulkAccept = useMutation({
    mutationFn: async () => {
      for (const finding of unreviewedFindings) {
        await api('/studies/' + id + '/review/items', {
          method: 'POST',
          body: JSON.stringify({ action: 'ACCEPT', original_finding_id: finding.id, correction: '', reason: '' }),
        })
      }
    },
    onSuccess: () => {
      refresh()
      toast.success('Đã chấp nhận nhanh các nhãn AI còn lại.')
    },
  })

  const completeReview = useMutation({
    mutationFn: async () => {
      for (const finding of unreviewedFindings) {
        await api('/studies/' + id + '/review/items', {
          method: 'POST',
          body: JSON.stringify({ action: 'ACCEPT', original_finding_id: finding.id, correction: '', reason: '' }),
        })
      }
      if (addition.trim()) {
        await api('/studies/' + id + '/review/items', {
          method: 'POST',
          body: JSON.stringify({ action: 'ADD', correction: addition.trim(), reason: reason.trim() }),
        })
        setAddition('')
        setReason('')
      }
      return api('/studies/' + id + '/review/complete', { method: 'POST' })
    },
    onSuccess: () => {
      refresh()
      toast.success('Đã hoàn tất thẩm định bác sĩ (Review). Bạn có thể soạn & ký phát hành báo cáo.')
    },
  })

  const active = status === 'DOCTOR_REVIEWING' && review.data?.review?.doctor_id === doctorId
  return <Paper variant="outlined" sx={{ p: { xs: 2.5, md: 3 }, mt: 3, borderRadius: 3 }}>
    <Stack direction={{ xs: 'column', sm: 'row' }} spacing={1.5} sx={{ justifyContent: 'space-between', alignItems: { sm: 'center' } }}>
      <Box>
        <Typography variant="h6" sx={{ fontWeight: 700 }}>{t('review.title')}</Typography>
        <Typography color="text.secondary" sx={{ mt: 0.5 }}>{t('review.info')}</Typography>
      </Box>
      {sortedFindings.length > 0 && (
        <Stack direction="row" spacing={1} sx={{ alignItems: 'center', flexWrap: 'wrap' }}>
          <Chip
            color={unreviewedFindings.length === 0 ? 'success' : 'primary'}
            variant={unreviewedFindings.length === 0 ? 'filled' : 'outlined'}
            label={`Đã ghi nhận ${sortedFindings.length - unreviewedFindings.length}/${sortedFindings.length} nhãn AI`}
          />
          {active && unreviewedFindings.length > 0 && (
            <Button
              size="small"
              variant="outlined"
              disabled={bulkAccept.isPending || completeReview.isPending}
              onClick={() => bulkAccept.mutate()}
            >
              Chấp nhận nhanh {unreviewedFindings.length} nhãn còn lại
            </Button>
          )}
        </Stack>
      )}
    </Stack>
    <QueryState
      pending={review.isPending || ai.isPending}
      error={review.error || ai.error || startReview.error || add.error || bulkAccept.error || completeReview.error}
      retry={review.refetch}
    />
    {status === 'READY_FOR_REVIEW' && (
      <Button variant="contained" sx={{ my: 2 }} disabled={startReview.isPending} onClick={() => startReview.mutate()}>
        {t('review.claim')}
      </Button>
    )}
    {active && <Stack spacing={2.5} sx={{ mt: 2.5 }}>
      {unreviewedFindings.length > 0 && (
        <Alert severity="info">
          Các nhãn bạn cần chỉnh sửa (Sửa / Bác bỏ) hãy nhấn <strong>Ghi nhận quyết định</strong> trên từng thẻ. Khi nhấn <strong>Hoàn tất đánh giá</strong> ở cuối, hệ thống sẽ tự động ghi nhận <em>Chấp nhận</em> cho {unreviewedFindings.length} nhãn mặc định còn lại.
        </Alert>
      )}
      <Box sx={{ display: 'grid', gridTemplateColumns: { xs: '1fr', md: '1fr 1fr' }, gap: 1.5 }}>
        {sortedFindings.map(finding => (
          <FindingReview
            key={finding.id}
            id={id}
            finding={finding}
            onSaved={refresh}
            latest={review.data?.items.filter(i => i.original_finding_id === finding.id).at(-1)}
          />
        ))}
      </Box>
      <Divider />
      <Typography variant="subtitle1" sx={{ fontWeight: 700 }}>{t('review.additional')}</Typography>
      <Stack direction={{ xs: 'column', md: 'row' }} spacing={1.5}>
        <TextField sx={{ flex: 2 }} label={t('review.finding')} multiline minRows={2} value={addition} onChange={e => setAddition(e.target.value)} />
        <TextField sx={{ flex: 1 }} label={t('review.context')} value={reason} onChange={e => setReason(e.target.value)} />
        <Button variant="outlined" disabled={add.isPending || !addition.trim()} onClick={() => add.mutate()} sx={{ whiteSpace: 'nowrap' }}>
          {t('review.add')}
        </Button>
      </Stack>
      <Button
        variant="contained"
        size="large"
        color="success"
        disabled={completeReview.isPending || bulkAccept.isPending}
        onClick={() => completeReview.mutate()}
      >
        {completeReview.isPending ? 'Đang lưu quyết định & hoàn tất...' : t('review.complete')}
      </Button>
    </Stack>}
    {!active && (review.data?.items.length ?? 0) > 0 && (
      <Stack spacing={0.75} sx={{ mt: 2 }}>
        <Typography variant="subtitle2" sx={{ fontWeight: 700 }}>
          Đã hoàn tất đánh giá ({review.data?.items.length} quyết định được lưu)
        </Typography>
        {review.data?.items.filter(item => item.action !== 'ACCEPT' || item.correction || item.reason).map(item => (
          <Typography key={item.id} variant="body2" color="text.secondary">
            {t('review.history', { action: actionLabel(item.action), correction: item.correction || t('review.originalDecision'), reason: item.reason, date: new Date(item.created_at).toLocaleString() })}
          </Typography>
        ))}
      </Stack>
    )}
  </Paper>
}
