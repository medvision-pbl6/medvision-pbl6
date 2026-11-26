import { findingLabel } from './findingLabel'
import { HermesEvidence } from './HermesEvidence'
import { HermesE2Demo } from './HermesE2Demo'
import { HermesClinicalWorkup } from './HermesClinicalWorkup'
import { useState } from 'react'
import { Alert, Box, Button, Chip, Paper, Stack, Typography } from '@mui/material'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { api } from '../../services/api/client'
import { QueryState } from '../../components/common/QueryState'
import { useTranslation } from 'react-i18next'
import { useStatusI18n } from '../../utils/statusI18n'
import { useWorkflowI18n } from '../../utils/workflowI18n'

export interface Localization { id: string; instance_id: string; kind: string; artifact_url?: string; geometry: { x: number; y: number; width: number; height: number; frame: number; map_width?: number; map_height?: number } }
export interface Finding { id: string; label: string; probability: number; threshold: number | null; positive: boolean | null; instance_id?: string; description: string; localizations: Localization[] }
export interface AIResult { provenance?: { provider: string; checkpoint_sha256?: string; ai_repository_commit?: string; service_version?: string }; warnings?: string[]; id: string; summary: string; is_mock: boolean; preprocessing_version: string; model: { name: string; version: string }; threshold: { version: string }; findings: Finding[] }
export interface AIData { jobs: { id: string; status: string; error_code: string }[]; results: AIResult[] }
export interface HermesData { runs: { id: string; status: string; error_code: string }[]; assessments: {
  id: string; assessment: string; draft_report: string; service_version: string; is_mock: boolean
  evidence: { id: string; category: "SUPPORTING" | "CONTRADICTING" | "UNSPECIFIED"; description: string; citations: { id: string; title: string; url: string }[] }[]
  missing_data: { id: string; field_name: string; reason: string; is_resolved: boolean }[]
}[] }

export function AnalysisPanel({ id, status, canQueue, canReview, isDoctor = false }: { id: string; status: string; canQueue: boolean; canReview: boolean; isDoctor?: boolean }) {
  const { t, i18n } = useTranslation('study')
  const statusI18n = useStatusI18n()
  const { error: translateError } = useWorkflowI18n()
  const cache = useQueryClient()
  const [aiIdempotencyKey, setAiIdempotencyKey] = useState(() => crypto.randomUUID())
  const ai = useQuery({ queryKey: ['ai', id], queryFn: () => api<AIData>('/studies/' + id + '/ai'), refetchInterval: 5000 })
  const hermes = useQuery({ queryKey: ['hermes', id], queryFn: () => api<HermesData>('/studies/' + id + '/hermes'), refetchInterval: 5000 })
  const hasRealAi = ai.data?.results[0]?.is_mock === false
  const hasMockAi = ai.data?.results[0]?.is_mock === true
  const action = useMutation({ mutationFn: (path: string) => api('/studies/' + id + path, {
    method: 'POST', ...(path === '/ai-jobs' ? { body: JSON.stringify({ idempotency_key: aiIdempotencyKey }) } : {}),
  }), onSuccess: (_data, path) => { if (path === '/ai-jobs') setAiIdempotencyKey(crypto.randomUUID()); for (const key of ['study','ai','hermes','timeline']) void cache.invalidateQueries({ queryKey: [key, id] }) } })
  return <Stack spacing={3} sx={{ mt: 3 }}>
    <Paper sx={{ p: 3 }}>
      <Typography variant="h6">{t('analysis.aiTitle')}</Typography>
      <QueryState pending={ai.isPending} error={ai.error || action.error} retry={ai.refetch} />
      {ai.data?.jobs.map(job => job.error_code ? <Alert key={job.id} severity={'error'}>{t('analysis.jobError', { status: statusI18n(job.status), error: translateError(job.error_code) })}</Alert> : <Typography key={job.id}>{t('analysis.job', { status: statusI18n(job.status) })}</Typography>)}
      {canQueue && status === 'INGESTED' && <Button variant="contained" sx={{ mt: 1 }} disabled={action.isPending} onClick={() => action.mutate('/ai-jobs')}>{t('analysis.requestAi')}</Button>}
      {!ai.data?.results.length && <Typography color="text.secondary">{t('analysis.noAi')}</Typography>}
      {ai.data?.results.map(result => {
        const sortedFindings = [...result.findings].sort((a, b) => Number(Boolean(b.positive)) - Number(Boolean(a.positive)) || (b.probability - a.probability))
        const posCount = sortedFindings.filter(f => f.positive).length
        return <Stack key={result.id} spacing={1.5} sx={{ mt: 2 }}>
          {result.is_mock && <Alert severity="warning">{t('analysis.noInference')}</Alert>}
          <Stack direction="row" spacing={1} sx={{ alignItems: 'center', flexWrap: 'wrap' }}>
            <Chip size="small" color={result.is_mock ? 'default' : 'primary'} label={result.is_mock ? t('analysis.developmentMock') : t('analysis.realAi')} />
            <Chip size="small" color={posCount > 0 ? 'warning' : 'success'} label={`${posCount}/${sortedFindings.length} nhãn đạt ngưỡng`} />
            {result.provenance?.service_version && <Typography variant="caption" color="text.secondary">{result.provenance.service_version}</Typography>}
          </Stack>
          <Typography>{result.summary}</Typography>
          {!result.is_mock && <Typography variant="body2" color="text.secondary">{t('analysis.scoreDisclaimer')}</Typography>}
          {result.provenance?.checkpoint_sha256 && <Typography variant="caption" color="text.secondary" sx={{ overflowWrap: 'anywhere' }}>SHA-256: {result.provenance.checkpoint_sha256}</Typography>}
          {result.warnings?.map(warning => <Alert key={warning} severity="warning">{translateError(warning)}</Alert>)}
          <Typography variant="caption" color="text.secondary">{t('analysis.modelInfo', { model: result.model.name, version: result.model.version, preprocessing: result.preprocessing_version, threshold: result.threshold.version })}</Typography>
          <Box sx={{ display: 'grid', gridTemplateColumns: { xs: '1fr', md: '1fr 1fr' }, gap: 1.5, pt: 0.5 }}>
            {sortedFindings.map(f => <Paper key={f.id} variant="outlined" sx={{
              p: 2,
              borderColor: f.positive ? 'warning.main' : 'divider',
              bgcolor: f.positive ? 'rgba(245, 158, 11, 0.04)' : 'background.paper',
            }}>
              <Stack direction="row" spacing={1} sx={{ alignItems: 'center', justifyContent: 'space-between' }}>
                <Typography sx={{ fontWeight: 700 }}>{findingLabel(f.label, i18n.language)}</Typography>
                <Chip label={'AI · ' + (f.probability * 100).toFixed(1) + '%'} size="small" color={f.positive ? 'warning' : 'info'} />
              </Stack>
              <Typography variant="body2" color="text.secondary" sx={{ mt: 0.5 }}>{result.is_mock ? f.description : t('analysis.findingDescription')}</Typography>
              {f.threshold != null && <Typography variant="caption" sx={{ display: 'block', mt: 0.5, fontWeight: f.positive ? 600 : 400 }}>
                {t('analysis.threshold')}: {f.threshold.toFixed(4)} · {f.positive ? t('analysis.aboveThreshold') : t('analysis.belowThreshold')}
              </Typography>}
              <Typography variant="caption" color="text.secondary">{f.localizations.length ? t('analysis.localizations', { count: f.localizations.length }) : t('analysis.noLocalizations')}</Typography>
            </Paper>)}
          </Box>
        </Stack>
      })}
    </Paper>
    <Paper sx={{ p: 3 }}>
      <Typography variant="h6">{t('analysis.hermesTitle')}</Typography>
      <QueryState pending={hermes.isPending} error={hermes.error} retry={hermes.refetch} />
      {hermes.data?.runs.map(run => run.error_code ? <Alert key={run.id} severity={'error'}>{t('analysis.jobError', { status: statusI18n(run.status), error: translateError(run.error_code) })}</Alert> : <Typography key={run.id}>{t('analysis.run', { status: statusI18n(run.status) })}</Typography>)}
      {canQueue && hasRealAi && ['AI_COMPLETED','NEED_MORE_DATA'].includes(status) && <Alert severity="info" sx={{ my: 1 }}>{t('analysis.hermesClinicalBlocked')}</Alert>}
      {canQueue && hasMockAi && ['AI_COMPLETED','NEED_MORE_DATA'].includes(status) && <Button disabled={action.isPending} onClick={() => action.mutate('/hermes-runs')}>{status === 'NEED_MORE_DATA' ? t('analysis.resubmit') : t('analysis.requestHermes')}</Button>}
      {canReview && status === 'AI_COMPLETED' && <Button sx={{ mt: 1 }} disabled={action.isPending} onClick={() => action.mutate('/review-without-hermes')}>{t('analysis.reviewWithout')}</Button>}
      {hermes.data?.assessments.length === 0 && <Typography color="text.secondary">{t('analysis.noHermes')}</Typography>}
      {hermes.data?.assessments.map(row => <Stack key={row.id} spacing={1} sx={{ mt: 2 }}>
        {row.is_mock && <Alert severity="warning">{t('analysis.noReasoning')}</Alert>}
        <Typography>{row.assessment}</Typography>
        <Typography variant="caption">{t('analysis.serviceVersion', { version: row.service_version })}</Typography>
        <Typography sx={{ whiteSpace: 'pre-wrap' }}>{t('analysis.draftOnly', { draft: row.draft_report })}</Typography>
        <HermesEvidence assessment={row} />
      </Stack>)}
    </Paper>
    {isDoctor && canReview && hasRealAi && (
      <HermesE2Demo
        studyId={id}
        studyStatus={status}
        onProceedToReview={() => action.mutate('/review-without-hermes')}
        proceedPending={action.isPending}
      />
    )}
    {isDoctor && canReview && hasRealAi && <HermesClinicalWorkup studyId={id} />}
  </Stack>
}
