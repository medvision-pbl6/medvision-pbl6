import { useState } from 'react'
import { Button, Dialog, DialogActions, DialogContent, DialogTitle, MenuItem, Stack, TextField, Typography } from '@mui/material'
import { useQuery } from '@tanstack/react-query'
import { api } from '../../services/api/client'
import { PageTitle, QueryState } from '../../components/common/QueryState'
import { DataTable } from '../../components/common/DataTable'
import { StatusChip } from '../../components/common/StatusChip'
import type { Page } from '../../services/api/types'
import { useTranslation } from 'react-i18next'
import { useStatusI18n } from '../../utils/statusI18n'
import { useWorkflowI18n } from '../../utils/workflowI18n'

interface Job { id: string; study_code: string; status: string; error_code: string; created_at: string; requested_by: string }
interface JobDetail extends Job { runs: { id: string; attempt: number; adapter: string; status: string; created_at: string; completed_at: string | null }[] }
export function AIJobsPage() {
  const { t } = useTranslation('admin')
  const statusI18n = useStatusI18n()
  const { error: translateError } = useWorkflowI18n()
  const [q, setQ] = useState(''), [status, setStatus] = useState(''), [page, setPage] = useState(1), [selected, setSelected] = useState<string | null>(null)
  const params = new URLSearchParams({ q, page: String(page) })
  if (status) params.set('status', status)
  const jobs = useQuery({ queryKey: ['admin-jobs', params.toString()], queryFn: () => api<Page<Job>>('/admin/ai-jobs?' + params), refetchInterval: 5000 })
  const detail = useQuery({ queryKey: ['admin-job', selected], queryFn: () => api<JobDetail>('/admin/ai-jobs/' + selected), enabled: !!selected, refetchInterval: 5000 })
  return <><PageTitle title={t('aiJobs.title')} subtitle={t('aiJobs.subtitle')} />
    <Stack direction="row" useFlexGap sx={{ gap: 2, flexWrap: 'wrap', mb: 3, alignItems: 'center' }}>
      <TextField label={t('aiJobs.studyCode')} size="small" spellCheck={false} value={q} onChange={e => { setQ(e.target.value); setPage(1) }} />
      <TextField select label={t('aiJobs.jobStatus')} size="small" value={status} sx={{ minWidth: 180 }} onChange={e => { setStatus(e.target.value); setPage(1) }}>
        <MenuItem value="">{t('aiJobs.allStatuses')}</MenuItem>{['QUEUED','PROCESSING','COMPLETED','FAILED'].map(s => <MenuItem key={s} value={s}>{statusI18n(s)}</MenuItem>)}
      </TextField><Button variant="outlined" onClick={() => jobs.refetch()} disabled={jobs.isFetching}>{t('aiJobs.refresh')}</Button>
    </Stack>
    <DataTable rows={jobs.data?.items || []} total={jobs.data?.total || 0} page={page} onPage={setPage} pending={jobs.isPending} error={jobs.error} retry={jobs.refetch}
      columns={[
        { label: t('aiJobs.cols.study'), render: r => <Button onClick={() => setSelected(r.id)}>{r.study_code}</Button> },
        { label: t('aiJobs.cols.jobId'), render: r => <Typography component="span" sx={{ fontFamily: 'monospace', fontSize: '0.85rem' }}>{r.id}</Typography> }, { label: t('aiJobs.cols.status'), render: r => <StatusChip status={r.status} /> },
        { label: t('aiJobs.cols.error'), render: r => r.error_code ? translateError(r.error_code) : t('aiJobs.none') }, { label: t('aiJobs.cols.created'), render: r => new Date(r.created_at).toLocaleString() },
      ]} />
    <Dialog open={!!selected} onClose={() => setSelected(null)} fullWidth maxWidth="md"><DialogTitle sx={{ fontWeight: 700 }}>{t('aiJobs.detailsTitle')}</DialogTitle><DialogContent>
      <QueryState pending={detail.isPending} error={detail.error} retry={detail.refetch} />
      {detail.data && <Stack spacing={2}><Typography sx={{ fontWeight: 700 }}>{detail.data.study_code} · <span style={{ fontFamily: 'monospace', fontWeight: 500 }}>{detail.data.id}</span></Typography><StatusChip status={detail.data.status} />
        <Typography>{t('aiJobs.errorPrefix', { error: detail.data.error_code ? translateError(detail.data.error_code) : t('aiJobs.none') })}</Typography>
        {!detail.data.runs.length && <Typography color="text.secondary">{t('aiJobs.noAttempts')}</Typography>}
        {detail.data.runs.map(run => <Typography key={run.id}>{t('aiJobs.attempt', { attempt: run.attempt, adapter: run.adapter, status: statusI18n(run.status), start: new Date(run.created_at).toLocaleString() })}{run.completed_at ? t('aiJobs.attemptEnd', { end: new Date(run.completed_at).toLocaleString() }) : ''}</Typography>)}
      </Stack>}
    </DialogContent><DialogActions sx={{ px: 3, pb: 2.5 }}><Button variant="outlined" onClick={() => setSelected(null)}>{t('aiJobs.close')}</Button></DialogActions></Dialog>
  </>
}
