import { Alert, Stack, Typography } from '@mui/material'
import type { HermesData } from './AnalysisPanel'
export function HermesEvidence({ assessment }: { assessment: HermesData['assessments'][number] }) {
  return <Stack spacing={2}>
    {(['SUPPORTING', 'CONTRADICTING', 'UNSPECIFIED'] as const).map(category => {
      const rows = assessment.evidence.filter(e => (e.category || 'UNSPECIFIED') === category)
      return <Stack key={category} spacing={1}>
        <Typography sx={{ fontWeight: 700 }}>{category === 'SUPPORTING' ? 'Supporting evidence' : category === 'CONTRADICTING' ? 'Contradicting evidence' : 'Unclassified evidence'}</Typography>
        {!rows.length && <Typography color="text.secondary">No evidence supplied in this category.</Typography>}
        {rows.map(e => <Stack key={e.id}><Typography>{e.description}</Typography>{e.citations.length ? e.citations.map(c => <a key={c.id} href={c.url} target="_blank" rel="noopener noreferrer">{c.title}</a>) : <Typography variant="caption" color="text.secondary">No citations supplied.</Typography>}</Stack>)}
      </Stack>
    })}
    <Typography sx={{ fontWeight: 700 }}>Missing evidence / data</Typography>
    {!assessment.missing_data.length && <Typography color="text.secondary">No additional data requested by this assessment.</Typography>}
    {assessment.missing_data.map(m => <Alert key={m.id} severity={m.is_resolved ? 'success' : 'info'}>{m.field_name}: {m.reason} {m.is_resolved ? '(resolved)' : ''}</Alert>)}
  </Stack>
}
