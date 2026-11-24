import { useState } from 'react'
import { Alert, Button, Stack, Step, StepLabel, Stepper } from '@mui/material'
import { Link, useParams } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { api } from '../../services/api/client'
import type { Study } from '../../services/api/types'
import { PageTitle, QueryState } from '../../components/common/QueryState'
import { ClinicalPanel } from './ClinicalPanel'
import { DicomPanel } from '../imaging/DicomPanel'
import { useTranslation } from 'react-i18next'

export function StudySetupPage() {
  const { t } = useTranslation('study')
  const { id = '' } = useParams(), [step, setStep] = useState(0)
  const study = useQuery({ queryKey: ['study', id], queryFn: () => api<Study>('/studies/' + id) })
  const editable = !!study.data && ['DRAFT', 'UPLOADING', 'NEED_MORE_DATA'].includes(study.data.status)
  return <>
    <PageTitle title={t('setup.title')} subtitle={study.data ? study.data.code + ' · ' + study.data.description : t('setup.loading')} />
    <QueryState pending={study.isPending} error={study.error} retry={study.refetch} />
    {study.data && <>
      <Stepper activeStep={step} alternativeLabel sx={{ mb: 3 }}>{[t('setup.steps.clinical'), t('setup.steps.labs'), t('setup.steps.dicom')].map(label => <Step key={label}><StepLabel>{label}</StepLabel></Step>)}</Stepper>
      <Alert severity="info" sx={{ mb: 3 }}>{t('setup.infoAlert')}</Alert>
      {step < 2 ? <ClinicalPanel key={step} id={id} editable={editable} section={step === 0 ? 'clinical' : 'labs'} onSaved={step === 0 ? () => setStep(1) : undefined} /> : <DicomPanel id={id} editable={['DRAFT', 'UPLOADING'].includes(study.data.status)} />}
      <Stack direction="row" useFlexGap sx={{ mt: 3, flexWrap: 'wrap', gap: 1.5 }}>
        {step > 0 && <Button variant="outlined" onClick={() => setStep(step - 1)}>{t('setup.prevStep')}</Button>}
        {step === 1 && <Button variant="contained" onClick={() => setStep(2)}>{t('setup.continueDicom')}</Button>}
        <Button variant="outlined" component={Link} to={'/staff/studies/' + id}>{step === 2 ? t('setup.openDetail') : t('setup.returnToStudy')}</Button>
      </Stack>
    </>}
  </>
}
