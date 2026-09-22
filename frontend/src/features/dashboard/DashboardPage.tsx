import { useQueries } from '@tanstack/react-query'
import { Alert, Box, Button, Paper, Stack, Typography } from '@mui/material'
import { Link, useLocation, useOutletContext } from 'react-router-dom'
import { api, type CurrentUser } from '../../services/api/client'
import type { Page, Study } from '../../services/api/types'
import { PageTitle, QueryState } from '../../components/common/QueryState'
import { useTranslation } from 'react-i18next'

export function DashboardPage() {
  const { t } = useTranslation('dashboard')
  const me = useOutletContext<CurrentUser>()
  const role = useLocation().pathname.split('/')[1]
  const cards = role === 'doctor'
    ? [[t('cards.readyForReview'), 'READY_FOR_REVIEW'], [t('cards.reviewInProgress'), 'DOCTOR_REVIEWING'], [t('cards.reviewed'), 'REVIEWED']]
    : role === 'staff' ? [[t('cards.draftStudies'), 'DRAFT'], [t('cards.awaitingImages'), 'UPLOADING'], [t('cards.moreDataRequested'), 'NEED_MORE_DATA']]
    : [[t('cards.myStudies'), ''], [t('cards.releasedReports'), 'REPORTS']]
  const counts = useQueries({ queries: cards.map(([, status]) => ({
    queryKey: ['dashboard', role, status], queryFn: () => api<Page<Study>>(status === 'REPORTS' ? '/reports/released?page_size=1' : '/studies?page_size=1' + (role === 'patient' ? '&own=true' : '') + (status ? '&status=' + status : '')),
    refetchInterval: 15000,
  })) })
  const error = counts.find(q => q.error)?.error || null
  return <>
    <PageTitle title={role === 'patient' ? t('titlePatient') : role === 'doctor' ? t('titleDoctor') : t('titleStaff')} subtitle={t('subtitle', { name: me.display_name })} />
    <Button onClick={() => counts.forEach(q => void q.refetch())} disabled={counts.some(q => q.isFetching)} sx={{ mb: 2 }}>{t('refresh')}</Button>
    <QueryState pending={counts.some(q => q.isPending)} error={error} retry={() => counts.forEach(q => void q.refetch())} />
    {!error && <Box sx={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: 2 }}>
      {cards.map(([label, status], index) => <Paper variant="outlined" key={label} sx={{ p: 3 }}>
        <Typography color="text.secondary">{label}</Typography>
        <Typography variant="h3" sx={{ my: 2 }}>{counts[index].data?.total ?? t('noData', { defaultValue: '—' })}</Typography>
        <Button component={Link} to={status === 'REPORTS' ? '/patient/reports' : '/' + role + (role === 'doctor' ? '/worklist' : '/studies') + '?status=' + status}>{status === 'REPORTS' ? t('viewReports') : t('viewStudies')}</Button>
      </Paper>)}
    </Box>}
    <Stack direction="row" spacing={2} sx={{ my: 3 }}>
      {role === 'staff' && <><Button variant="contained" component={Link} to="/staff/patients">{t('managePatients')}</Button><Button variant="outlined" component={Link} to="/staff/studies/new">{t('createStudy')}</Button></>}
      {role === 'doctor' && <Button variant="contained" component={Link} to="/doctor/worklist">{t('openWorklist')}</Button>}
    </Stack>
    {role === 'patient' && <Alert severity="info">{t('patientAlert')}</Alert>}
  </>
}
