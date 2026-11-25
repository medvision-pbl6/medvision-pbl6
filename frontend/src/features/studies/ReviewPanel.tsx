import { useState } from 'react'
import { Alert, Button, MenuItem, Paper, Stack, TextField, Typography } from '@mui/material'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { api } from '../../services/api/client'
import { QueryState } from '../../components/common/QueryState'
import type { AIData, Finding } from './AnalysisPanel'
import { useTranslation } from 'react-i18next'
import { useWorkflowI18n } from '../../utils/workflowI18n'
import { findingLabel } from './findingLabel'

interface ReviewItem { id: string; original_finding_id: string | null; action: string; correction: string; reason: string; doctor_id: string; created_at: string }
export interface ReviewData { review: { id: string; doctor_id: string; status: string } | null; items: ReviewItem[]; annotations: { id: string; instance_id: string; note: string; geometry: { frame: number; x: number; y: number } }[] }
function FindingReview({ finding, id, latest, onSaved }: { finding: Finding; id: string; latest?: ReviewItem; onSaved: () => void }) {
  const { t, i18n } = useTranslation('study')
  const { action: actionLabel } = useWorkflowI18n()
  const [action, setAction] = useState('ACCEPT')
  const [correction, setCorrection] = useState('')
  const [reason, setReason] = useState('')
  const save = useMutation({ mutationFn: () => api('/studies/' + id + '/review/items', {
    method: 'POST', body: JSON.stringify({ action, original_finding_id: finding.id, correction, reason }),
  }), onSuccess: onSaved })
  return <Paper variant="outlined" sx={{ p: 2 }}>
    <Typography sx={{ fontWeight: 700 }}>{t('review.aiFinding', { label: findingLabel(finding.label, i18n.language) })} · {(finding.probability * 100).toFixed(1)}%</Typography>
    <Typography color="text.secondary">{finding.description}</Typography>
    {latest && <Alert severity="success" sx={{ my: 1 }}>{t('review.doctorAction', { action: actionLabel(latest.action), correction: latest.correction, reason: latest.reason })}</Alert>}
    <Stack spacing={2} sx={{ mt: 2 }}>
      <TextField select label={t('review.actionLabel')} value={action} onChange={e => setAction(e.target.value)}>{['ACCEPT','EDIT','REJECT'].map(v => <MenuItem key={v} value={v}>{actionLabel(v)}</MenuItem>)}</TextField>
      {action === 'EDIT' && <TextField label={t('review.correction')} multiline value={correction} onChange={e => setCorrection(e.target.value)} />}
      {action !== 'ACCEPT' && <TextField label={t('review.reason')} multiline value={reason} onChange={e => setReason(e.target.value)} />}
      {save.error && <Alert severity="error">{save.error.message}</Alert>}
      <Button disabled={save.isPending || (action !== 'ACCEPT' && !reason.trim()) || (action === 'EDIT' && !correction.trim())} onClick={() => save.mutate()}>{t('review.recordAction')}</Button>
    </Stack>
  </Paper>
}
export function ReviewPanel({ id, status, doctorId }: { id: string; status: string; doctorId: string }) {
  const { t } = useTranslation('study')
  const { action: actionLabel } = useWorkflowI18n()
  const cache = useQueryClient()
  const [addition, setAddition] = useState('')
  const [reason, setReason] = useState('')
  const review = useQuery({ queryKey: ['review', id], queryFn: () => api<ReviewData>('/studies/' + id + '/review') })
  const ai = useQuery({ queryKey: ['ai', id], queryFn: () => api<AIData>('/studies/' + id + '/ai') })
  const refresh = () => { for (const key of ['review','study','timeline']) void cache.invalidateQueries({ queryKey: [key, id] }) }
  const action = useMutation({ mutationFn: (suffix: string) => api('/studies/' + id + '/review/' + suffix, { method: 'POST' }), onSuccess: refresh })
  const add = useMutation({ mutationFn: () => api('/studies/' + id + '/review/items', {
    method: 'POST', body: JSON.stringify({ action: 'ADD', correction: addition, reason }),
  }), onSuccess: () => { setAddition(''); setReason(''); refresh() } })
  const active = status === 'DOCTOR_REVIEWING' && review.data?.review?.doctor_id === doctorId
  return <Paper variant="outlined" sx={{ p: { xs: 2.5, md: 3 }, mt: 3, borderRadius: 3 }}>
    <Typography variant="h6" sx={{ fontWeight: 700 }}>{t('review.title')}</Typography>
    <Typography color="text.secondary" sx={{ mt: 0.5 }}>{t('review.info')}</Typography>
    <QueryState pending={review.isPending || ai.isPending} error={review.error || ai.error || action.error || add.error} retry={review.refetch} />
    {status === 'READY_FOR_REVIEW' && <Button variant="contained" sx={{ my: 2 }} disabled={action.isPending} onClick={() => action.mutate('start')}>{t('review.claim')}</Button>}
    {active && <Stack spacing={2} sx={{ mt: 2 }}>
      {ai.data?.results.flatMap(result => result.findings).map(finding => <FindingReview key={finding.id} id={id} finding={finding} onSaved={refresh}
        latest={review.data?.items.filter(i => i.original_finding_id === finding.id).at(-1)} />)}
      <Typography variant="h6" sx={{ fontWeight: 700, pt: 1 }}>{t('review.additional')}</Typography>
      <TextField label={t('review.finding')} multiline minRows={2} value={addition} onChange={e => setAddition(e.target.value)} />
      <TextField label={t('review.context')} value={reason} onChange={e => setReason(e.target.value)} />
      <Stack direction="row" useFlexGap sx={{ flexWrap: 'wrap', gap: 1.5 }}>
        <Button variant="outlined" disabled={add.isPending || !addition.trim()} onClick={() => add.mutate()}>{t('review.add')}</Button>
        <Button variant="contained" disabled={action.isPending} onClick={() => action.mutate('complete')}>{t('review.complete')}</Button>
      </Stack>
    </Stack>}
    {review.data?.items.map(item => <Typography key={item.id} color="text.secondary" sx={{ mt: 1.25 }}>{t('review.history', { action: actionLabel(item.action), correction: item.correction || t('review.originalDecision'), reason: item.reason, date: new Date(item.created_at).toLocaleString() })}</Typography>)}
  </Paper>
}
