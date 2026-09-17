import { DocumentsPanel } from './DocumentsPanel'
import { useState } from 'react'
import { Alert, Button, Paper, Stack, TextField, Typography } from '@mui/material'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { api } from '../../services/api/client'
import type { Clinical, Laboratory } from '../../services/api/types'
import { QueryState } from '../../components/common/QueryState'

export function ClinicalPanel({ id, editable, section = "all", onSaved }: { id: string; editable: boolean; section?: "all" | "clinical" | "labs"; onSaved?: () => void }) {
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
    {section !== "labs" && <Paper sx={{ p: 3 }}><Typography variant="h6" sx={{ mb: 2 }}>Clinical information</Typography>
      <QueryState pending={clinical.isPending} error={clinical.error} retry={clinical.refetch} />
      {clinical.data && <Stack spacing={2}>
        <TextField label="Chief complaint" multiline minRows={2} value={form.chief_complaint} disabled={!editable} onChange={e => setDraft({ ...form, chief_complaint: e.target.value })} />
        <TextField label="History" multiline minRows={2} value={form.history} disabled={!editable} onChange={e => setDraft({ ...form, history: e.target.value })} />
        <TextField label="Clinical notes" multiline minRows={2} value={form.notes} disabled={!editable} onChange={e => setDraft({ ...form, notes: e.target.value })} />
        <TextField label="Symptoms (one per line)" multiline value={form.symptoms.map(s => s.name).join('\n')} disabled={!editable} onChange={e => setDraft({ ...form, symptoms: e.target.value.split('\n').filter(Boolean).map(name => form.symptoms.find(s => s.name === name) || ({ name, duration: '', severity: '' })) })} />
        {form.symptoms.map((symptom, index) => <Stack key={index} direction={{ xs: "column", sm: "row" }} spacing={2}><TextField label={symptom.name + " duration"} value={symptom.duration} disabled={!editable} onChange={e => setDraft({ ...form, symptoms: form.symptoms.map((s, i) => i === index ? { ...s, duration: e.target.value } : s) })} /><TextField label={symptom.name + " severity"} value={symptom.severity} disabled={!editable} onChange={e => setDraft({ ...form, symptoms: form.symptoms.map((s, i) => i === index ? { ...s, severity: e.target.value } : s) })} /></Stack>)}
        {save.isError && <Alert severity="error">{save.error.message}</Alert>}
        {save.isSuccess && <Alert severity="success">Clinical information saved.</Alert>}
        {editable && <Button variant="contained" onClick={() => save.mutate()} disabled={save.isPending || !form.chief_complaint}>Save clinical information</Button>}
        <DocumentsPanel id={id} editable={editable} />
  </Stack>}
    </Paper>}
    {section !== "clinical" && <Paper sx={{ p: 3 }}><Typography variant="h6">Laboratory results</Typography>
      <QueryState pending={labs.isPending} error={labs.error} retry={labs.refetch} />
      {labs.data?.map(row => <Typography key={row.id} sx={{ my: 1 }}>{row.test_name}: {row.value} {row.unit} · Reference: {row.reference_range || '—'}</Typography>)}
      {labs.data?.length === 0 && <Typography color="text.secondary" sx={{ my: 2 }}>No laboratory results recorded.</Typography>}
      {editable && <Stack spacing={2} sx={{ mt: 2 }}>
        <Stack direction="row" spacing={2}>{(['test_name','value','unit','reference_range'] as const).map(key => <TextField key={key} label={key.replaceAll('_',' ')} value={lab[key]} onChange={e => setLab({ ...lab, [key]: e.target.value })} />)}</Stack>
        {addLab.isSuccess && <Alert severity="success">Laboratory result saved.</Alert>}
        {addLab.isError && <Alert severity="error">{addLab.error.message}</Alert>}
        <Button disabled={addLab.isPending || !lab.test_name || !lab.value} onClick={() => addLab.mutate()}>Add laboratory result</Button>
      </Stack>}
    </Paper>}
  </Stack>
}
