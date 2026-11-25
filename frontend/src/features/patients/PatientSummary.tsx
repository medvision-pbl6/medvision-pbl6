import { Paper, Typography, Box } from '@mui/material'
import { useQuery } from '@tanstack/react-query'
import { api } from '../../services/api/client'
import type { Patient } from '../../services/api/types'
import { QueryState } from '../../components/common/QueryState'
import { useTranslation } from 'react-i18next'

export function PatientSummary({ id, includeHistory = false }: { id: string; includeHistory?: boolean }) {
  const { t } = useTranslation(['patient', 'common'])
  const patient = useQuery({ queryKey: ['patient', id], queryFn: () => api<Patient>('/patients/' + id) })
  const p = patient.data
  return <Paper variant="outlined" sx={{ p: { xs: 2.5, md: 3 }, mb: 3, borderRadius: 3 }}>
    <Typography variant="h6" sx={{ mb: 2, fontWeight: 700 }}>{t('detail.demographics')}</Typography>
    <QueryState pending={patient.isPending} error={patient.error} retry={patient.refetch} />
    {p && <Box component="dl" sx={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(190px, 1fr))', gap: 2, m: 0 }}>
      {Object.entries({ [t('table.patient')]: p.full_name, [t('table.code')]: p.code, [t('table.dob')]: p.date_of_birth, [t('form.sex')]: t(`sex.${p.sex}`), [t('form.phone')]: p.phone || t('detail.notRecorded'), [t('form.address')]: p.address || t('detail.notRecorded'), [t('table.status')]: p.is_active ? t('status.active') : t('status.inactive') }).map(([key,value]) => <Box key={key}><Typography component="dt" color="text.secondary" variant="body2">{key}</Typography><Typography component="dd" sx={{ m: 0 }}>{value}</Typography></Box>)}
    </Box>}
    {p && includeHistory && <Box sx={{ mt: 3 }}><Typography variant="subtitle1" sx={{ fontWeight: 700 }}>{t('detail.history')}</Typography>{p.medical_history?.length ? p.medical_history.map(h => <Typography key={h.id}>{h.description}</Typography>) : <Typography color="text.secondary">{t('detail.noHistory')}</Typography>}<Typography variant="subtitle1" sx={{ mt: 2, fontWeight: 700 }}>{t('detail.medications')}</Typography>{p.medications?.length ? p.medications.map(m => <Typography key={m.id}>{m.name} · {m.dose}</Typography>) : <Typography color="text.secondary">{t('detail.noMedications')}</Typography>}</Box>}
  </Paper>
}
