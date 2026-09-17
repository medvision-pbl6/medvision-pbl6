import { Paper, Typography, Box } from '@mui/material'
import { useQuery } from '@tanstack/react-query'
import { api } from '../../services/api/client'
import type { Patient } from '../../services/api/types'
import { QueryState } from '../../components/common/QueryState'
export function PatientSummary({ id, includeHistory = false }: { id: string; includeHistory?: boolean }) {
  const patient = useQuery({ queryKey: ['patient', id], queryFn: () => api<Patient>('/patients/' + id) })
  const p = patient.data
  return <Paper variant="outlined" sx={{ p: 3, mb: 3 }}>
    <Typography variant="h6" sx={{ mb: 2 }}>Patient demographics</Typography>
    <QueryState pending={patient.isPending} error={patient.error} retry={patient.refetch} />
    {p && <Box component="dl" sx={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(190px, 1fr))', gap: 2, m: 0 }}>
      {Object.entries({ Name: p.full_name, Code: p.code, 'Date of birth': p.date_of_birth, Sex: p.sex, Phone: p.phone || 'Not recorded', Address: p.address || 'Not recorded', Status: p.is_active ? 'Active' : 'Inactive' }).map(([key,value]) => <Box key={key}><Typography component="dt" color="text.secondary" variant="body2">{key}</Typography><Typography component="dd" sx={{ m: 0 }}>{value}</Typography></Box>)}
    </Box>}
    {p && includeHistory && <Box sx={{ mt: 3 }}><Typography variant="subtitle1" sx={{ fontWeight: 700 }}>Medical history</Typography>{p.medical_history?.length ? p.medical_history.map(h => <Typography key={h.id}>{h.description}</Typography>) : <Typography color="text.secondary">No history recorded.</Typography>}<Typography variant="subtitle1" sx={{ mt: 2, fontWeight: 700 }}>Medications</Typography>{p.medications?.length ? p.medications.map(m => <Typography key={m.id}>{m.name} · {m.dose}</Typography>) : <Typography color="text.secondary">No medications recorded.</Typography>}</Box>}
  </Paper>
}
