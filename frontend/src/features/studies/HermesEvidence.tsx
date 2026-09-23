import { Alert, Stack, Typography } from '@mui/material'
import type { HermesData } from './AnalysisPanel'
import { useTranslation } from 'react-i18next'

export function HermesEvidence({ assessment }: { assessment: HermesData['assessments'][number] }) {
  const { t } = useTranslation('study')
  return <Stack spacing={2}>
    {(['SUPPORTING', 'CONTRADICTING', 'UNSPECIFIED'] as const).map(category => {
      const rows = assessment.evidence.filter(e => (e.category || 'UNSPECIFIED') === category)
      return <Stack key={category} spacing={1}>
        <Typography sx={{ fontWeight: 700 }}>{category === 'SUPPORTING' ? t('analysis.supporting') : category === 'CONTRADICTING' ? t('analysis.contradicting') : t('analysis.unclassified')}</Typography>
        {!rows.length && <Typography color="text.secondary">{t('analysis.noEvidenceCategory')}</Typography>}
        {rows.map(e => <Stack key={e.id}><Typography>{e.description}</Typography>{e.citations.length ? e.citations.map(c => <a key={c.id} href={c.url} target="_blank" rel="noopener noreferrer">{c.title}</a>) : <Typography variant="caption" color="text.secondary">{t('analysis.noCitations')}</Typography>}</Stack>)}
      </Stack>
    })}
    <Typography sx={{ fontWeight: 700 }}>{t('analysis.missingData')}</Typography>
    {!assessment.missing_data.length && <Typography color="text.secondary">{t('analysis.noMissingData')}</Typography>}
    {assessment.missing_data.map(m => <Alert key={m.id} severity={m.is_resolved ? 'success' : 'info'}>{m.field_name}: {m.reason} {m.is_resolved ? t('analysis.resolved') : ''}</Alert>)}
  </Stack>
}
