import { useState } from 'react'
import { Alert, Button, Stack, Step, StepLabel, Stepper } from '@mui/material'
import { Link, useParams } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { api } from '../../services/api/client'
import type { Study } from '../../services/api/types'
import { PageTitle, QueryState } from '../../components/common/QueryState'
import { ClinicalPanel } from './ClinicalPanel'
import { DicomPanel } from '../imaging/DicomPanel'
export function StudySetupPage() {
  const { id = '' } = useParams(), [step, setStep] = useState(0)
  const study = useQuery({ queryKey: ['study', id], queryFn: () => api<Study>('/studies/' + id) })
  const editable = !!study.data && ['DRAFT', 'UPLOADING', 'NEED_MORE_DATA'].includes(study.data.status)
  return <>
    <PageTitle title="Prepare study" subtitle={study.data ? study.data.code + ' · ' + study.data.description : 'Loading study'} />
    <QueryState pending={study.isPending} error={study.error} retry={study.refetch} />
    {study.data && <>
      <Stepper activeStep={step} alternativeLabel sx={{ mb: 3 }}>{['Symptoms and clinical information', 'Laboratory results', 'DICOM upload'].map(label => <Step key={label}><StepLabel>{label}</StepLabel></Step>)}</Stepper>
      <Alert severity="info" sx={{ mb: 3 }}>The study has been created. Save each section before continuing; saved data remains available when you reopen the study.</Alert>
      {step < 2 ? <ClinicalPanel key={step} id={id} editable={editable} section={step === 0 ? 'clinical' : 'labs'} onSaved={step === 0 ? () => setStep(1) : undefined} /> : <DicomPanel id={id} editable={['DRAFT', 'UPLOADING'].includes(study.data.status)} />}
      <Stack direction="row" spacing={2} sx={{ mt: 3 }}>
        {step > 0 && <Button onClick={() => setStep(step - 1)}>Previous step</Button>}
        {step === 1 && <Button variant="contained" onClick={() => setStep(2)}>Continue to DICOM</Button>}
        <Button component={Link} to={'/staff/studies/' + id}>{step === 2 ? 'Open study detail' : 'Return to study'}</Button>
      </Stack>
    </>}
  </>
}
