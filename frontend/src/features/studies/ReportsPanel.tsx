import { useState } from 'react'
import { Alert, Button, Dialog, DialogActions, DialogContent, DialogTitle, Paper, Stack, TextField, Typography } from '@mui/material'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { api } from '../../services/api/client'
import { QueryState } from '../../components/common/QueryState'

interface ReportVersion { id: string; number: number; revision: number; content: string; signed_at: string | null; signed_by: string | null; released_at: string | null; amendment_reason: string }
export function ReportsPanel({ id, status, canWrite }: { id: string; status: string; canWrite: boolean }) {
  const cache = useQueryClient()
  const reports = useQuery({ queryKey: ['reports', id], queryFn: () => api<{ versions: ReportVersion[] }>('/studies/' + id + '/reports'), refetchInterval: 10000 })
  const [draft, setDraft] = useState<string | null>(null)
  const [reason, setReason] = useState('')
  const [amending, setAmending] = useState(false)
  const [confirm, setConfirm] = useState<'sign' | 'release' | null>(null)
  const latest = reports.data?.versions[0]
  const content = draft ?? (amending ? '' : latest?.content ?? '')
  const refresh = () => { for (const key of ['reports','study','timeline']) void cache.invalidateQueries({ queryKey: [key, id] }) }
  const save = useMutation({ mutationFn: () => api('/studies/' + id + '/reports', {
    method: 'POST', body: JSON.stringify({ content, revision: latest?.signed_at ? null : latest?.revision, amendment_reason: reason }),
  }), onSuccess: () => { setDraft(null); setReason(''); setAmending(false); refresh() } })
  const action = useMutation({ mutationFn: (kind: 'sign' | 'release') => api('/reports/' + latest!.id + '/' + kind, {
    method: 'POST', body: JSON.stringify({ confirmed: true, revision: latest!.revision }),
  }), onSuccess: () => { setConfirm(null); refresh() } })
  const editable = canWrite && ['REVIEWED','SIGNED','RELEASED'].includes(status) && (!latest?.signed_at || amending)
  return <Paper sx={{ p: 3, mt: 3 }}>
    <Typography variant="h6">Reports</Typography>
    <QueryState pending={reports.isPending} error={reports.error || save.error || action.error} retry={reports.refetch} />
    {!reports.data?.versions.length && <Typography color="text.secondary">{canWrite ? 'Complete review to author the final report.' : 'No released report is available yet.'}</Typography>}
    {editable && <Stack spacing={2} sx={{ my: 2 }}>
      <TextField label="Doctor-authored report" multiline minRows={8} value={content} onChange={e => setDraft(e.target.value)} />
      {amending && <TextField label="Amendment reason (required)" multiline value={reason} onChange={e => setReason(e.target.value)} />}
      <Button disabled={save.isPending || !content.trim() || (amending && !reason.trim())} variant="outlined" onClick={() => save.mutate()}>Save report draft</Button>
    </Stack>}
    {canWrite && latest && <Stack direction="row" spacing={2} sx={{ my: 2 }}>
      {!latest.signed_at && <Button disabled={action.isPending || draft !== null} onClick={() => setConfirm('sign')}>Sign saved report</Button>}
      {latest.signed_at && !latest.released_at && <Button disabled={action.isPending} onClick={() => setConfirm('release')}>Release to patient</Button>}
      {latest.signed_at && !amending && <Button onClick={() => { setAmending(true); setDraft(null) }}>Create amendment</Button>}
    </Stack>}
    {reports.data?.versions.map(version => <Paper key={version.id} variant="outlined" sx={{ p: 2, my: 2 }}>
      <Typography sx={{ fontWeight: 700 }}>Version {version.number} · {version.released_at ? 'RELEASED' : version.signed_at ? 'SIGNED' : 'DRAFT'}</Typography>
      {version.amendment_reason && <Typography>Amendment: {version.amendment_reason}</Typography>}
      <Typography sx={{ whiteSpace: 'pre-wrap', my: 2 }}>{version.content}</Typography>
      {version.signed_at && <Typography variant="caption">Signed {new Date(version.signed_at).toLocaleString()} · Doctor {version.signed_by}</Typography>}
      {version.released_at && <Typography variant="caption" sx={{ display: "block" }}>Released {new Date(version.released_at).toLocaleString()}</Typography>}
    </Paper>)}
    <Dialog open={confirm !== null} onClose={() => !action.isPending && setConfirm(null)}>
      <DialogTitle>{confirm === 'sign' ? 'Sign this report?' : 'Release this report to the patient?'}</DialogTitle>
      <DialogContent><Alert severity="info">{confirm === 'sign' ? 'Confirm that you have independently reviewed the images and report. Signed content is immutable; changes require a new version.' : 'The patient will be able to read this signed version. This release is recorded in the audit log.'}</Alert>
        {action.error && <Alert severity="error">{action.error.message}</Alert>}</DialogContent>
      <DialogActions><Button disabled={action.isPending} onClick={() => setConfirm(null)}>Cancel</Button><Button disabled={action.isPending} onClick={() => confirm && action.mutate(confirm)}>Confirm {confirm}</Button></DialogActions>
    </Dialog>
  </Paper>
}
