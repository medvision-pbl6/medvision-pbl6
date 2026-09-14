import { ReviewPanel } from './ReviewPanel'
import { ReportsPanel } from './ReportsPanel'
import { AnalysisPanel } from './AnalysisPanel'
import { Button, Chip, Paper, Stack, Typography } from '@mui/material'
import { useQuery } from '@tanstack/react-query'
import { Link, useOutletContext, useParams } from 'react-router-dom'
import { api, type CurrentUser } from '../../services/api/client'
import type { Study, TimelineEvent } from '../../services/api/types'
import { PageTitle, QueryState } from '../../components/common/QueryState'
import { DicomPanel } from '../imaging/DicomPanel'
import { ClinicalPanel } from './ClinicalPanel'

export function StudyDetailPage() {
  const { id = '' } = useParams()
  const me = useOutletContext<CurrentUser>()
  const study = useQuery({ queryKey: ['study', id], queryFn: () => api<Study>('/studies/' + id), refetchInterval: 5000 })
  const internal = me.permissions.includes('studies.read')
  const events = useQuery({ queryKey: ['timeline', id], queryFn: () => api<TimelineEvent[]>('/studies/' + id + '/timeline'), enabled: internal, refetchInterval: 5000 })
  const prefix = me.roles.includes('DOCTOR') ? '/doctor' : '/staff'
  return <>
    <QueryState pending={study.isPending} error={study.error} retry={study.refetch} />
    {study.data && <>
      <PageTitle title={study.data.code} subtitle={study.data.patient_name + ' · ' + study.data.description} />
      <Stack direction="row" spacing={2} sx={{ mb: 3 }}>
        <Chip label={study.data.status.replaceAll('_', ' ')} color="primary" />
        <Chip label={study.data.priority} variant="outlined" />
        {me.permissions.includes('images.read') && <Button component={Link} to={prefix + '/studies/' + id + '/viewer'}>Open viewer</Button>}
      </Stack>
      {me.permissions.includes('clinical.read') && <ClinicalPanel id={id} editable={me.permissions.includes('clinical.write') && ['DRAFT','UPLOADING','NEED_MORE_DATA'].includes(study.data.status)} />}
      {me.permissions.includes('images.read') && <DicomPanel id={id} editable={me.permissions.includes('images.write') && ['DRAFT','UPLOADING'].includes(study.data.status)} />}
      {me.permissions.includes('images.read') && <AnalysisPanel id={id} status={study.data.status} canQueue={me.permissions.includes('jobs.write')} canReview={me.permissions.includes('reviews.write')} />}
      {me.permissions.includes('reviews.write') && <ReviewPanel id={id} status={study.data.status} doctorId={me.id} />}
      {(me.permissions.includes('reports.write') || me.permissions.includes('reports.read-own')) && <ReportsPanel id={id} status={study.data.status} canWrite={me.permissions.includes('reports.write')} />}
      {internal && <Paper sx={{ p: 3, mt: 3 }}><Typography variant="h6">Timeline</Typography>
        <QueryState pending={events.isPending} error={events.error} retry={events.refetch} />
        {events.data?.map(event => <Typography key={event.id} sx={{ mt: 1 }}>{new Date(event.created_at).toLocaleString()} · {event.to_state.replaceAll('_',' ')} · {event.reason}</Typography>)}
      </Paper>}
    </>}
  </>
}
