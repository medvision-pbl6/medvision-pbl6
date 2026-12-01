import { PatientSummary } from '../patients/PatientSummary'
import { ReviewPanel } from './ReviewPanel'
import { ReportsPanel } from './ReportsPanel'
import { AnalysisPanel } from './AnalysisPanel'
import { Button, Chip, Paper, Stack, Typography } from '@mui/material'
import { useQuery } from '@tanstack/react-query'
import { Link, Navigate, useLocation, useOutletContext, useParams } from 'react-router-dom'
import { api, type CurrentUser } from '../../services/api/client'
import type { Study, TimelineEvent } from '../../services/api/types'
import { PageTitle, QueryState } from '../../components/common/QueryState'
import { DicomPanel } from '../imaging/DicomPanel'
import { ClinicalPanel } from './ClinicalPanel'
import { useTranslation } from 'react-i18next'
import { useStatusI18n } from '../../utils/statusI18n'
import { useWorkflowI18n } from '../../utils/workflowI18n'

export function StudyDetailPage() {
  const { t } = useTranslation('study')
  const statusI18n = useStatusI18n()
  const { reason: timelineReason } = useWorkflowI18n()
  const { id = '' } = useParams()
  const me = useOutletContext<CurrentUser>()
  const patientView = useLocation().pathname.startsWith('/patient/')
  const study = useQuery({ queryKey: ['study', id, patientView], queryFn: () => api<Study>('/studies/' + id + (patientView ? '?own=true' : '')), refetchInterval: 5000 })
  const internal = !patientView && me.permissions.includes('studies.read')
  const events = useQuery({ queryKey: ['timeline', id], queryFn: () => api<TimelineEvent[]>('/studies/' + id + '/timeline'), enabled: internal && !study.data?.encounter_id, refetchInterval: 5000 })
  if (!patientView && study.data?.encounter_id) {
    if (me.roles.includes('DOCTOR')) {
      return <Navigate to={`/doctor/encounters/${study.data.encounter_id}#section-results`} replace />
    }
    if (me.roles.includes('IMAGING_STAFF')) {
      return <Navigate to="/imaging/queue" replace />
    }
  }
  const prefix = me.roles.includes('DOCTOR') ? '/doctor' : '/staff'
  return <>
    <QueryState pending={study.isPending} error={study.error} retry={study.refetch} />
    {study.data && <>
      <PageTitle title={study.data.code} subtitle={study.data.patient_name + ' · ' + study.data.description} />
      <Stack direction="row" useFlexGap sx={{ mb: 3, flexWrap: 'wrap', gap: 1.5, alignItems: 'center' }}>
        <Chip label={statusI18n(study.data.status)} color="primary" sx={{ fontWeight: 600 }} />
        <Chip label={t(`new.${study.data.priority.toLowerCase()}`, study.data.priority)} variant="outlined" sx={{ fontWeight: 600 }} />
        {!patientView && me.permissions.includes('images.read') && <Button variant="contained" component={Link} to={prefix + '/studies/' + id + '/viewer'}>{t('detail.openViewer')}</Button>}
      </Stack>
      {!patientView && me.permissions.includes('patients.read') && <PatientSummary id={study.data.patient_id} includeHistory />}
      {!patientView && me.permissions.includes('clinical.read') && <ClinicalPanel id={id} editable={!patientView && me.permissions.includes('clinical.write') && ['DRAFT','UPLOADING','NEED_MORE_DATA'].includes(study.data.status)} />}
      {!patientView && me.permissions.includes('images.read') && <DicomPanel id={id} editable={!patientView && me.permissions.includes('images.write') && ['DRAFT','UPLOADING'].includes(study.data.status)} />}
      {!patientView && me.permissions.includes('images.read') && <AnalysisPanel id={id} status={study.data.status} canQueue={!patientView && me.permissions.includes('jobs.write')} canReview={!patientView && me.permissions.includes('reviews.write')} isDoctor={!patientView && me.roles.includes('DOCTOR')} />}
      {!patientView && me.permissions.includes('reviews.write') && <ReviewPanel id={id} status={study.data.status} doctorId={me.id} />}
      {(me.permissions.includes('reports.write') || me.permissions.includes('reports.read-own')) && <ReportsPanel id={id} status={study.data.status} canWrite={!patientView && me.permissions.includes('reports.write')} />}
      {internal && <Paper variant="outlined" sx={{ p: { xs: 2.5, md: 3 }, mt: 3, borderRadius: 3 }}><Typography variant="h6" sx={{ fontWeight: 700, mb: 1.5 }}>{t('detail.timeline')}</Typography>
        <QueryState pending={events.isPending} error={events.error} retry={events.refetch} />
        {events.data?.map(event => <Typography key={event.id} sx={{ mt: 1, fontVariantNumeric: 'tabular-nums', color: 'text.secondary' }}>{new Date(event.created_at).toLocaleString()} · <strong style={{ color: '#0F2537' }}>{statusI18n(event.to_state)}</strong>{event.reason && <> · {timelineReason(event.reason)}</>}</Typography>)}
      </Paper>}
    </>}
  </>
}
