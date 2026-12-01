import { Link } from 'react-router-dom'
import { useState } from 'react'
import { Alert, Button, Paper, Stack, TextField, Typography } from '@mui/material'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { api } from '../../services/api/client'
import { QueryState } from '../../components/common/QueryState'
import { ConfirmDialog } from '../../components/common/ConfirmDialog'
import { StatusChip } from '../../components/common/StatusChip'
import { useTranslation } from 'react-i18next'

export interface ReportVersion { id: string; number: number; revision: number; content: string; signed_at: string | null; signed_by: string | null; signed_by_name?: string | null; released_at: string | null; amendment_reason: string }
export function ReportsPanel({ id, status, canWrite, onChanged }: { id: string; status: string; canWrite: boolean; onChanged?: () => void }) {
  const { t } = useTranslation('study')
  const cache = useQueryClient()
  const reports = useQuery({ queryKey: ['reports', id, canWrite], queryFn: () => api<{ versions: ReportVersion[] }>('/studies/' + id + '/reports' + (canWrite ? '' : '?own=true')), refetchInterval: 10000 })
  const [draft, setDraft] = useState<{ content: string; revision: number | null } | null>(null)
  const [reason, setReason] = useState(''), [amending, setAmending] = useState(false)
  const [confirm, setConfirm] = useState<{ kind: 'sign' | 'release'; version: ReportVersion } | null>(null)
  const latest = reports.data?.versions[0]
  const content = draft?.content ?? (amending ? '' : latest?.content ?? '')
  const refresh = () => { for (const key of ['reports','study','timeline']) void cache.invalidateQueries({ queryKey: [key, id] }); onChanged?.() }
  const save = useMutation({ mutationFn: () => api<ReportVersion>('/studies/' + id + '/reports', {
    method: 'POST', body: JSON.stringify({ content, revision: draft ? draft.revision : latest?.signed_at ? null : latest?.revision, amendment_reason: reason }),
  }), onSuccess: version => {
    cache.setQueryData<{ versions: ReportVersion[] }>(['reports', id, canWrite], previous => ({ versions: [version, ...(previous?.versions.filter(v => v.id !== version.id) || [])] }))
    setDraft(null); setReason(''); setAmending(false); refresh()
  } })
  const action = useMutation({ mutationFn: (target: NonNullable<typeof confirm>) => api('/reports/' + target.version.id + '/' + target.kind, {
    method: 'POST', body: JSON.stringify({ confirmed: true, revision: target.version.revision }),
  }), onSuccess: () => { setConfirm(null); refresh() } })
  const editable = canWrite && ['REVIEWED','SIGNED','RELEASED'].includes(status) && (!latest?.signed_at || amending)
  return <Paper variant="outlined" sx={{ p: { xs: 2.5, md: 3 }, mt: 3, borderRadius: 3 }}>
    <Typography variant="h6" sx={{ fontWeight: 700 }}>{t('reports.title')}</Typography>
    <QueryState pending={reports.isPending} error={reports.error || save.error} retry={reports.refetch} />
    {save.isSuccess && !draft && <Alert severity="success" sx={{ my: 2 }}>{t('reports.draftSaved')}</Alert>}
    {!reports.data?.versions.length && <Typography color="text.secondary" sx={{ mt: 1 }}>{canWrite ? t('reports.noReportDoctor') : t('reports.noReportPatient')}</Typography>}
    {editable && <Stack spacing={2} sx={{ my: 2 }}>
      <TextField label={t('reports.doctorReport')} multiline minRows={8} value={content} disabled={save.isPending} slotProps={{ htmlInput: { maxLength: 50000 } }}
        onChange={e => setDraft({ content: e.target.value, revision: draft ? draft.revision : latest?.signed_at ? null : latest?.revision ?? null })} />
      {draft && <Typography role="status" color="text.secondary">{t('reports.unsavedChanges')}</Typography>}
      {amending && <TextField label={t('reports.amendmentReason')} required multiline value={reason} onChange={e => setReason(e.target.value)} />}
      <Stack direction="row" useFlexGap sx={{ flexWrap: 'wrap', gap: 1.5 }}>
        <Button disabled={save.isPending || !content.trim() || (amending && !reason.trim())} variant="outlined" onClick={() => save.mutate()}>{t('reports.saveDraft')}</Button>
        {amending && <Button disabled={save.isPending} onClick={() => { setAmending(false); setDraft(null); setReason('') }}>{t('reports.cancelAmendment')}</Button>}
      </Stack>
    </Stack>}
    {canWrite && latest && <Stack direction="row" useFlexGap sx={{ my: 2, flexWrap: 'wrap', gap: 1.5 }}>
      {!latest.signed_at && <Button variant="contained" disabled={action.isPending || save.isPending || draft !== null} onClick={() => { action.reset(); setConfirm({ kind: 'sign', version: latest }) }}>{t('reports.signSaved')}</Button>}
      {latest.signed_at && !latest.released_at && <Button variant="contained" color="success" disabled={action.isPending} onClick={() => { action.reset(); setConfirm({ kind: 'release', version: latest }) }}>{t('reports.release')}</Button>}
      {latest.signed_at && !amending && <Button variant="outlined" onClick={() => { setAmending(true); setDraft(null); save.reset() }}>{t('reports.createAmendment')}</Button>}
    </Stack>}
    {reports.data?.versions.map(version => <Paper key={version.id} variant="outlined" sx={{ p: 2.5, my: 2, borderRadius: 2.5, bgcolor: 'rgba(242, 247, 251, 0.45)' }}>
      <Stack direction="row" useFlexGap sx={{ flexWrap: 'wrap', gap: 1.5, alignItems: 'center' }}><Typography sx={{ fontWeight: 700 }}>{t('reports.version', { number: version.number, revision: version.revision })}</Typography><StatusChip status={version.released_at ? 'RELEASED' : version.signed_at ? 'SIGNED' : 'DRAFT'} /></Stack>
      {version.signed_at && <Typography variant="caption" color="text.secondary" sx={{ display: 'block', mt: 0.5 }}>{t('reports.signedReadOnly')}</Typography>}
      {version.amendment_reason && <Typography sx={{ mt: 1 }}>{t('reports.amendment', { reason: version.amendment_reason })}</Typography>}
      <Typography sx={{ whiteSpace: 'pre-wrap', my: 2, maxWidth: '72ch', lineHeight: 1.75 }}>{version.content}</Typography>
      {version.signed_at && <Typography variant="caption" color="text.secondary" sx={{ display: 'block' }}>{t('reports.signedBy', { date: new Date(version.signed_at).toLocaleString(), doctor: version.signed_by_name || version.signed_by || '' })}</Typography>}
      {!canWrite && version.released_at && <Button variant="outlined" size="small" sx={{ mt: 1.5 }} component={Link} to={"/patient/reports/" + version.id}>{t('reports.openDetail')}</Button>}
      {version.released_at && <Typography variant="caption" color="text.secondary" sx={{ display: 'block', mt: 0.5 }}>{t('reports.releasedOn', { date: new Date(version.released_at).toLocaleString() })}</Typography>}
    </Paper>)}
    <ConfirmDialog open={confirm !== null} title={confirm?.kind === 'sign' ? t('reports.confirmSignTitle') : t('reports.confirmReleaseTitle')} confirmLabel={confirm?.kind === 'sign' ? t('reports.confirmSignBtn') : t('reports.confirmReleaseBtn')}
      pending={action.isPending} error={action.error} onClose={() => setConfirm(null)} onConfirm={() => confirm && action.mutate(confirm)}>
      <Alert severity="info">{confirm?.kind === 'sign' ? t('reports.signInfo') : t('reports.releaseInfo')}</Alert>
      <Typography sx={{ mt: 2 }}>{confirm ? t('reports.version', { number: confirm.version.number, revision: confirm.version.revision }) : ''}</Typography>
      <Typography sx={{ whiteSpace: 'pre-wrap', mt: 1 }}>{confirm?.version.content}</Typography>
    </ConfirmDialog>
  </Paper>
}
