import { HermesEvidence } from './HermesEvidence'
import { Alert, Button, Chip, Paper, Stack, Typography } from '@mui/material'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { api } from '../../services/api/client'
import { QueryState } from '../../components/common/QueryState'

export interface Localization { id: string; instance_id: string; kind: string; geometry: { x: number; y: number; width: number; height: number; frame: number } }
export interface Finding { id: string; label: string; probability: number; description: string; localizations: Localization[] }
export interface AIResult { id: string; summary: string; is_mock: boolean; preprocessing_version: string; model: { name: string; version: string }; threshold: { version: string }; findings: Finding[] }
export interface AIData { jobs: { id: string; status: string; error_code: string }[]; results: AIResult[] }
export interface HermesData { runs: { id: string; status: string; error_code: string }[]; assessments: {
  id: string; assessment: string; draft_report: string; service_version: string; is_mock: boolean
  evidence: { id: string; category: "SUPPORTING" | "CONTRADICTING" | "UNSPECIFIED"; description: string; citations: { id: string; title: string; url: string }[] }[]
  missing_data: { id: string; field_name: string; reason: string; is_resolved: boolean }[]
}[] }

export function AnalysisPanel({ id, status, canQueue, canReview }: { id: string; status: string; canQueue: boolean; canReview: boolean }) {
  const cache = useQueryClient()
  const ai = useQuery({ queryKey: ['ai', id], queryFn: () => api<AIData>('/studies/' + id + '/ai'), refetchInterval: 5000 })
  const hermes = useQuery({ queryKey: ['hermes', id], queryFn: () => api<HermesData>('/studies/' + id + '/hermes'), refetchInterval: 5000 })
  const action = useMutation({ mutationFn: (path: string) => api('/studies/' + id + path, {
    method: 'POST', ...(path === '/ai-jobs' ? { body: JSON.stringify({ idempotency_key: crypto.randomUUID() }) } : {}),
  }), onSuccess: () => { for (const key of ['study','ai','hermes','timeline']) void cache.invalidateQueries({ queryKey: [key, id] }) } })
  return <Stack spacing={3} sx={{ mt: 3 }}>
    <Paper sx={{ p: 3 }}>
      <Typography variant="h6">AI results</Typography>
      <QueryState pending={ai.isPending} error={ai.error || action.error} retry={ai.refetch} />
      {ai.data?.jobs.map(job => <Typography key={job.id}>Job: {job.status} {job.error_code && '· ' + job.error_code}</Typography>)}
      {canQueue && status === 'INGESTED' && <Button disabled={action.isPending} onClick={() => action.mutate('/ai-jobs')}>Request AI analysis</Button>}
      {!ai.data?.results.length && <Typography color="text.secondary">No AI result available. Original images remain available in the viewer.</Typography>}
      {ai.data?.results.map(result => <Stack key={result.id} spacing={1} sx={{ mt: 2 }}>
        {result.is_mock && <Alert severity="warning">DEVELOPMENT MOCK · no medical inference performed</Alert>}
        <Typography>{result.summary}</Typography>
        <Typography variant="caption">Model {result.model.name} / {result.model.version} · Preprocessing {result.preprocessing_version} · Threshold {result.threshold.version}</Typography>
        {result.findings.map(f => <Paper key={f.id} variant="outlined" sx={{ p: 2 }}>
          <Chip label={'AI · ' + (f.probability * 100).toFixed(1) + '%'} size="small" color="info" />
          <Typography sx={{ mt: 1 }}>{f.label}</Typography><Typography color="text.secondary">{f.description}</Typography>
          <Typography variant="caption">{f.localizations.length ? f.localizations.length + " localization(s) available in the viewer AI overlay." : "No localization supplied."}</Typography>
        </Paper>)}
      </Stack>)}
    </Paper>
    <Paper sx={{ p: 3 }}>
      <Typography variant="h6">Hermes assessment</Typography>
      <QueryState pending={hermes.isPending} error={hermes.error} retry={hermes.refetch} />
      {hermes.data?.runs.map(run => <Typography key={run.id}>Run: {run.status} {run.error_code && '· ' + run.error_code}</Typography>)}
      {canQueue && ['AI_COMPLETED','NEED_MORE_DATA'].includes(status) && <Button disabled={action.isPending} onClick={() => action.mutate('/hermes-runs')}>{status === 'NEED_MORE_DATA' ? 'Resubmit completed clinical data' : 'Request Hermes assessment'}</Button>}
      {canReview && status === 'AI_COMPLETED' && <Button disabled={action.isPending} onClick={() => action.mutate('/review-without-hermes')}>Review without Hermes</Button>}
      {hermes.data?.assessments.length === 0 && <Typography color="text.secondary">No Hermes assessment available.</Typography>}
      {hermes.data?.assessments.map(row => <Stack key={row.id} spacing={1} sx={{ mt: 2 }}>
        {row.is_mock && <Alert severity="warning">DEVELOPMENT MOCK · no medical reasoning performed</Alert>}
        <Typography>{row.assessment}</Typography>
        <Typography variant="caption">Service version: {row.service_version}</Typography>
        <Typography sx={{ whiteSpace: 'pre-wrap' }}>Draft only: {row.draft_report}</Typography>
        <HermesEvidence assessment={row} />
        
      </Stack>)}
    </Paper>
  </Stack>
}
