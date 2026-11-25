import { DocumentsPanel } from './DocumentsPanel'
import { useState } from 'react'
import { Alert, Box, Button, Paper, Stack, TextField, Typography } from '@mui/material'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { api } from '../../services/api/client'
import type { Clinical, Laboratory } from '../../services/api/types'
import { QueryState } from '../../components/common/QueryState'
import { useTranslation } from 'react-i18next'

export function ClinicalPanel({ id, editable, section = "all", onSaved }: { id: string; editable: boolean; section?: "all" | "clinical" | "labs"; onSaved?: () => void }) {
  const { t } = useTranslation('study')
  const cache = useQueryClient()
  const clinical = useQuery({ queryKey: ['clinical', id], queryFn: () => api<Clinical>('/studies/' + id + '/clinical') })
  const labs = useQuery({ queryKey: ['labs', id], queryFn: () => api<Laboratory[]>('/studies/' + id + '/laboratory') })
  const [draft, setDraft] = useState<Clinical | null>(null)
  const [lab, setLab] = useState({ test_name: '', value: '', unit: '', reference_range: '', notes: '' })
  const form = draft || clinical.data || { chief_complaint: '', history: '', notes: '', symptoms: [] }
  const save = useMutation({ mutationFn: () => api('/studies/' + id + '/clinical', { method: 'PUT', body: JSON.stringify(form) }),
    onSuccess: () => { setDraft(null); cache.invalidateQueries({ queryKey: ['clinical', id] }); onSaved?.() } })
  const addLab = useMutation({ mutationFn: () => api('/studies/' + id + '/laboratory', { method: 'POST', body: JSON.stringify(lab) }),
    onSuccess: () => { setLab({ test_name: '', value: '', unit: '', reference_range: '', notes: '' }); cache.invalidateQueries({ queryKey: ['labs', id] }) } })
  return <Stack spacing={3}>
    {section !== "labs" && <Paper variant="outlined" sx={{ p: { xs: 2.5, md: 3 }, borderRadius: 3 }}><Typography variant="h6" sx={{ mb: 2, fontWeight: 700 }}>{t('clinical.title')}</Typography>
      <QueryState pending={clinical.isPending} error={clinical.error} retry={clinical.refetch} />
      {clinical.data && <Stack spacing={2}>
        <TextField label={t('clinical.chiefComplaint')} multiline minRows={2} value={form.chief_complaint} disabled={!editable} onChange={e => setDraft({ ...form, chief_complaint: e.target.value })} />
        <TextField label={t('clinical.history')} multiline minRows={2} value={form.history} disabled={!editable} onChange={e => setDraft({ ...form, history: e.target.value })} />
        <TextField label={t('clinical.notes')} multiline minRows={2} value={form.notes} disabled={!editable} onChange={e => setDraft({ ...form, notes: e.target.value })} />
        <TextField label={t('clinical.symptoms')} multiline value={form.symptoms.map(s => s.name).join('\n')} disabled={!editable} onChange={e => setDraft({ ...form, symptoms: e.target.value.split('\n').filter(Boolean).map(name => form.symptoms.find(s => s.name === name) || ({ name, duration: '', severity: '' })) })} />
        {form.symptoms.map((symptom, index) => <Stack key={index} direction={{ xs: "column", sm: "row" }} spacing={2}><TextField fullWidth label={t('clinical.duration', { name: symptom.name })} value={symptom.duration} disabled={!editable} onChange={e => setDraft({ ...form, symptoms: form.symptoms.map((s, i) => i === index ? { ...s, duration: e.target.value } : s) })} /><TextField fullWidth label={t('clinical.severity', { name: symptom.name })} value={symptom.severity} disabled={!editable} onChange={e => setDraft({ ...form, symptoms: form.symptoms.map((s, i) => i === index ? { ...s, severity: e.target.value } : s) })} /></Stack>)}
        {save.isError && <Alert severity="error">{save.error.message}</Alert>}
        {save.isSuccess && <Alert severity="success">{t('clinical.saved')}</Alert>}
        {editable && <Box><Button variant="contained" onClick={() => save.mutate()} disabled={save.isPending || !form.chief_complaint}>{t('clinical.saveBtn')}</Button></Box>}
        <DocumentsPanel id={id} editable={editable} />
  </Stack>}
    </Paper>}
    {section !== "clinical" && <Paper variant="outlined" sx={{ p: { xs: 2.5, md: 3 }, borderRadius: 3 }}><Typography variant="h6" sx={{ fontWeight: 700 }}>{t('clinical.labsTitle')}</Typography>
      <QueryState pending={labs.isPending} error={labs.error} retry={labs.refetch} />
      {labs.data?.map(row => <Typography key={row.id} sx={{ my: 1, fontVariantNumeric: 'tabular-nums' }}><strong>{row.test_name}:</strong> {row.value} {row.unit} · {t('clinical.reference')}: {row.reference_range || '—'}</Typography>)}
      {labs.data?.length === 0 && <Typography color="text.secondary" sx={{ my: 2 }}>{t('clinical.noLabs')}</Typography>}
      {editable && <Stack spacing={2} sx={{ mt: 2 }}>
        <Box sx={{ display: 'grid', gridTemplateColumns: { xs: '1fr', sm: 'repeat(2, 1fr)', md: 'repeat(4, 1fr)' }, gap: 2 }}>
          {([{k:'test_name',v:t('clinical.testName')},{k:'value',v:t('clinical.value')},{k:'unit',v:t('clinical.unit')},{k:'reference_range',v:t('clinical.referenceRange')}] as const).map(({k,v}) => <TextField key={k} label={v} value={lab[k as keyof typeof lab]} onChange={e => setLab({ ...lab, [k]: e.target.value })} />)}
        </Box>
        {addLab.isSuccess && <Alert severity="success">{t('clinical.labSaved')}</Alert>}
        {addLab.isError && <Alert severity="error">{addLab.error.message}</Alert>}
        <Box><Button variant="outlined" disabled={addLab.isPending || !lab.test_name || !lab.value} onClick={() => addLab.mutate()}>{t('clinical.addLab')}</Button></Box>
      </Stack>}
    </Paper>}
  </Stack>
}
