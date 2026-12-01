import { useState } from 'react'
import { Alert, Button, Stack, Step, StepLabel, Stepper } from '@mui/material'
import { Link, Navigate, useOutletContext, useParams } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { api, type CurrentUser } from '../../services/api/client'
import type { Study } from '../../services/api/types'
import { PageTitle, QueryState } from '../../components/common/QueryState'
import { ClinicalPanel } from './ClinicalPanel'
import { DicomPanel } from '../imaging/DicomPanel'
import { useTranslation } from 'react-i18next'

export function StudySetupPage() {
  const { t } = useTranslation('study')
  const me = useOutletContext<CurrentUser>()
  const isImagingStaffOnly = me.roles.includes('IMAGING_STAFF') && !me.roles.includes('DOCTOR')
  const canClinical = !isImagingStaffOnly && me.permissions.includes('clinical.read')
  const canWriteClinical = !isImagingStaffOnly && me.permissions.includes('clinical.write')
  const { id = '' } = useParams()
  const [step, setStep] = useState(0)
  const effectiveStep = canClinical ? step : 2
  const study = useQuery({ queryKey: ['study', id], queryFn: () => api<Study>('/studies/' + id) })
  if (study.data?.encounter_id) {
    if (me.roles.includes('DOCTOR')) {
      return <Navigate to={`/doctor/encounters/${study.data.encounter_id}#section-results`} replace />
    }
    if (isImagingStaffOnly) {
      return <Navigate to="/imaging/queue" replace />
    }
  }
  const editable = !!study.data && canWriteClinical && ['DRAFT', 'UPLOADING', 'NEED_MORE_DATA'].includes(study.data.status)
  const detailPrefix = me.roles.includes('DOCTOR') ? '/doctor' : '/staff'
  return <>
    <PageTitle title={t('setup.title')} subtitle={study.data ? study.data.code + ' · ' + study.data.description : t('setup.loading')} />
    <QueryState pending={study.isPending} error={study.error} retry={study.refetch} />
    {study.data && <>
      {canClinical && <Stepper activeStep={effectiveStep} alternativeLabel sx={{ mb: 3 }}>{[t('setup.steps.clinical'), t('setup.steps.labs'), t('setup.steps.dicom')].map(label => <Step key={label}><StepLabel>{label}</StepLabel></Step>)}</Stepper>}
      <Alert severity="info" sx={{ mb: 3 }}>{t('setup.infoAlert')}</Alert>
      {effectiveStep < 2 ? <ClinicalPanel key={effectiveStep} id={id} editable={editable} section={effectiveStep === 0 ? 'clinical' : 'labs'} onSaved={effectiveStep === 0 ? () => setStep(1) : undefined} /> : <DicomPanel id={id} editable={me.permissions.includes('images.write') && ['DRAFT', 'UPLOADING'].includes(study.data.status)} />}
      <Stack direction="row" useFlexGap sx={{ mt: 3, flexWrap: 'wrap', gap: 1.5 }}>
        {canClinical && effectiveStep > 0 && <Button variant="outlined" onClick={() => setStep(effectiveStep - 1)}>{t('setup.prevStep')}</Button>}
        {canClinical && effectiveStep === 1 && <Button variant="contained" onClick={() => setStep(2)}>{t('setup.continueDicom')}</Button>}
        <Button variant="outlined" component={Link} to={detailPrefix + '/studies/' + id}>{effectiveStep === 2 ? t('setup.openDetail') : t('setup.returnToStudy')}</Button>
      </Stack>
    </>}
  </>
}
