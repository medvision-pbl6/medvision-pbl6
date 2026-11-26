import { DocumentsPanel } from './DocumentsPanel'
import { useState } from 'react'
import { Alert, Box, Button, ListSubheader, MenuItem, Paper, Stack, TextField, Typography } from '@mui/material'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { api } from '../../services/api/client'
import type { Clinical, Laboratory } from '../../services/api/types'
import { QueryState } from '../../components/common/QueryState'
import { useTranslation } from 'react-i18next'

interface LabPreset {
  category: string
  test_name: string
  unit: string
  reference_range: string
}

const LAB_PRESETS: LabPreset[] = [
  { category: 'Huyết học & Viêm nhiễm', test_name: 'Số lượng bạch cầu (WBC)', unit: 'G/L', reference_range: '4.0 - 10.0' },
  { category: 'Huyết học & Viêm nhiễm', test_name: 'Bạch cầu đa nhân trung tính (Neutrophil %)', unit: '%', reference_range: '40.0 - 74.0' },
  { category: 'Huyết học & Viêm nhiễm', test_name: 'Bạch cầu Lympho (Lymphocyte %)', unit: '%', reference_range: '19.0 - 48.0' },
  { category: 'Huyết học & Viêm nhiễm', test_name: 'Định lượng CRP độ nhạy cao (hs-CRP)', unit: 'mg/L', reference_range: '< 5.0' },
  { category: 'Huyết học & Viêm nhiễm', test_name: 'Procalcitonin (PCT)', unit: 'ng/mL', reference_range: '< 0.05' },
  { category: 'Huyết học & Viêm nhiễm', test_name: 'Tốc độ máu lắng (ESR - 1 giờ)', unit: 'mm/giờ', reference_range: '< 15' },
  { category: 'Huyết học & Viêm nhiễm', test_name: 'Huyết sắc tố (Hemoglobin - Hb)', unit: 'g/L', reference_range: '125 - 165' },
  { category: 'Huyết học & Viêm nhiễm', test_name: 'Số lượng tiểu cầu (PLT)', unit: 'G/L', reference_range: '150 - 400' },
  { category: 'Huyết học & Viêm nhiễm', test_name: 'D-Dimer', unit: 'ng/mL FEU', reference_range: '< 500' },
  { category: 'Khí máu & Hô hấp', test_name: 'Khí máu động mạch - pH', unit: '', reference_range: '7.35 - 7.45' },
  { category: 'Khí máu & Hô hấp', test_name: 'Khí máu động mạch - PaO2', unit: 'mmHg', reference_range: '80 - 100' },
  { category: 'Khí máu & Hô hấp', test_name: 'Khí máu động mạch - PaCO2', unit: 'mmHg', reference_range: '35 - 45' },
  { category: 'Khí máu & Hô hấp', test_name: 'Khí máu động mạch - HCO3-', unit: 'mmol/L', reference_range: '22 - 26' },
  { category: 'Khí máu & Hô hấp', test_name: 'Khí máu động mạch - SaO2', unit: '%', reference_range: '95 - 100' },
  { category: 'Khí máu & Hô hấp', test_name: 'Lactate máu động mạch', unit: 'mmol/L', reference_range: '0.5 - 2.2' },
  { category: 'Vi sinh hô hấp', test_name: 'Nhuộm Gram và cấy đờm định danh vi khuẩn', unit: 'Qualitative', reference_range: 'Âm tính / Vi hệ bình thường' },
  { category: 'Vi sinh hô hấp', test_name: 'Soi đờm tìm trực khuẩn kháng cồn kháng toan (AFB)', unit: 'Qualitative', reference_range: 'Âm tính' },
  { category: 'Vi sinh hô hấp', test_name: 'Xét nghiệm GeneXpert MTB/RIF (Đờm)', unit: 'Qualitative', reference_range: 'Không phát hiện MTB' },
  { category: 'Vi sinh hô hấp', test_name: 'Cấy máu tìm vi khuẩn (2 vị trí)', unit: 'Qualitative', reference_range: 'Vô trùng (Âm tính)' },
  { category: 'Tim mạch & Sinh hóa', test_name: 'NT-proBNP', unit: 'pg/mL', reference_range: '< 125' },
  { category: 'Tim mạch & Sinh hóa', test_name: 'Troponin I siêu nhạy (hs-TnI)', unit: 'ng/L', reference_range: '< 19.0' },
  { category: 'Tim mạch & Sinh hóa', test_name: 'Glucose máu lúc đói', unit: 'mmol/L', reference_range: '3.9 - 5.6' },
  { category: 'Tim mạch & Sinh hóa', test_name: 'Urea máu', unit: 'mmol/L', reference_range: '2.5 - 7.5' },
  { category: 'Tim mạch & Sinh hóa', test_name: 'Creatinine huyết thanh', unit: 'µmol/L', reference_range: '62 - 115' },
  { category: 'Tim mạch & Sinh hóa', test_name: 'Men gan AST (GOT)', unit: 'U/L', reference_range: '< 37' },
  { category: 'Tim mạch & Sinh hóa', test_name: 'Men gan ALT (GPT)', unit: 'U/L', reference_range: '< 40' },
]

export function ClinicalPanel({ id, editable, section = "all", onSaved }: { id: string; editable: boolean; section?: "all" | "clinical" | "labs"; onSaved?: () => void }) {
  const { t } = useTranslation('study')
  const cache = useQueryClient()
  const clinical = useQuery({ queryKey: ['clinical', id], queryFn: () => api<Clinical>('/studies/' + id + '/clinical') })
  const labs = useQuery({ queryKey: ['labs', id], queryFn: () => api<Laboratory[]>('/studies/' + id + '/laboratory') })
  const [draft, setDraft] = useState<Clinical | null>(null)
  const [lab, setLab] = useState({ test_name: '', value: '', unit: '', reference_range: '', notes: '' })
  const [customLabMode, setCustomLabMode] = useState(false)
  const form = draft || clinical.data || { chief_complaint: '', history: '', notes: '', symptoms: [] }
  const save = useMutation({ mutationFn: () => api('/studies/' + id + '/clinical', { method: 'PUT', body: JSON.stringify(form) }),
    onSuccess: () => { setDraft(null); cache.invalidateQueries({ queryKey: ['clinical', id] }); onSaved?.() } })
  const addLab = useMutation({ mutationFn: () => api('/studies/' + id + '/laboratory', { method: 'POST', body: JSON.stringify(lab) }),
    onSuccess: () => { setLab({ test_name: '', value: '', unit: '', reference_range: '', notes: '' }); setCustomLabMode(false); cache.invalidateQueries({ queryKey: ['labs', id] }) } })
  const categories = Array.from(new Set(LAB_PRESETS.map(item => item.category)))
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
        <Stack direction={{ xs: 'column', md: 'row' }} spacing={2}>
          <TextField
            select
            label={t('clinical.testName')}
            value={customLabMode ? '__CUSTOM__' : (LAB_PRESETS.some(p => p.test_name === lab.test_name) ? lab.test_name : '')}
            onChange={e => {
              const val = e.target.value
              if (val === '__CUSTOM__') {
                setCustomLabMode(true)
                setLab(current => ({ ...current, test_name: '', unit: '', reference_range: '' }))
                return
              }
              setCustomLabMode(false)
              const matched = LAB_PRESETS.find(item => item.test_name === val)
              if (matched) {
                setLab(current => ({
                  ...current,
                  test_name: matched.test_name,
                  unit: matched.unit,
                  reference_range: matched.reference_range,
                }))
              }
            }}
            slotProps={{
              select: {
                MenuProps: {
                  slotProps: {
                    paper: {
                      sx: { maxHeight: 340 },
                    },
                  },
                },
              },
            }}
            sx={{ flex: 2, minWidth: 260 }}
          >
            {categories.flatMap(category => [
              <ListSubheader key={`header-${category}`} sx={{ fontWeight: 700, color: 'primary.main', bgcolor: 'background.paper', lineHeight: '32px' }}>
                {category}
              </ListSubheader>,
              ...LAB_PRESETS.filter(item => item.category === category).map(option => (
                <MenuItem key={option.test_name} value={option.test_name} sx={{ py: 1 }}>
                  <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', width: '100%', gap: 2 }}>
                    <Typography variant="body2" sx={{ fontWeight: 500 }}>{option.test_name}</Typography>
                    <Typography variant="caption" color="text.secondary" sx={{ whiteSpace: 'nowrap' }}>
                      {option.unit ? `${option.unit} · ` : ''}TC: {option.reference_range}
                    </Typography>
                  </Box>
                </MenuItem>
              )),
            ])}
            <ListSubheader sx={{ fontWeight: 700, color: 'text.secondary', bgcolor: 'background.paper', lineHeight: '32px' }}>
              Khác
            </ListSubheader>
            <MenuItem value="__CUSTOM__">Tự nhập tên xét nghiệm khác...</MenuItem>
          </TextField>
          {customLabMode && (
            <TextField
              label="Nhập tên xét nghiệm"
              value={lab.test_name}
              onChange={e => setLab({ ...lab, test_name: e.target.value })}
              sx={{ flex: 1.5, minWidth: 200 }}
            />
          )}
          <TextField label={t('clinical.value')} value={lab.value} onChange={e => setLab({ ...lab, value: e.target.value })} sx={{ flex: 1, minWidth: 140 }} />
          <TextField label={t('clinical.unit')} value={lab.unit} onChange={e => setLab({ ...lab, unit: e.target.value })} sx={{ flex: 1, minWidth: 120 }} />
          <TextField label={t('clinical.referenceRange')} value={lab.reference_range} onChange={e => setLab({ ...lab, reference_range: e.target.value })} sx={{ flex: 1.2, minWidth: 160 }} />
        </Stack>
        {addLab.isSuccess && <Alert severity="success">{t('clinical.labSaved')}</Alert>}
        {addLab.isError && <Alert severity="error">{addLab.error.message}</Alert>}
        <Button variant="outlined" sx={{ alignSelf: 'flex-start' }} disabled={addLab.isPending || !lab.test_name || !lab.value} onClick={() => addLab.mutate()}>{t('clinical.addLab')}</Button>
      </Stack>}
    </Paper>}
  </Stack>
}
