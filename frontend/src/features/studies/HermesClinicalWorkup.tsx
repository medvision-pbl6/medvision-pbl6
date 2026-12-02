import { useState } from 'react'
import { Alert, Button, Checkbox, FormControlLabel, Paper, Stack, Typography } from '@mui/material'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useTranslation } from 'react-i18next'
import { Link } from 'react-router-dom'
import { api } from '../../services/api/client'
import { ConfirmDialog } from '../../components/common/ConfirmDialog'
import { useToast } from '../../components/common/ToastProvider'

interface ClinicalWorkupTest {
  id: string
  service_code: string
  reason: string
  status: 'CANDIDATE' | 'ORDERED' | 'DECLINED'
}

interface ClinicalWorkup {
  id: string
  assessment_id: string
  encounter_id: string | null
  status: 'PROPOSED' | 'ORDERED' | 'RESULTS_VERIFIED_APP'
  reassessment_state: 'NOT_REQUESTED' | 'BLOCKED_PROVIDER'
  tests: ClinicalWorkupTest[]
}

interface WorkupView {
  workup: ClinicalWorkup | null
  reassessment_gate: string
  result_confirmation?: string
}

export function HermesClinicalWorkup({ studyId }: { studyId: string }) {
  const { t } = useTranslation('study')
  const cache = useQueryClient()
  const toast = useToast()
  const [selected, setSelected] = useState<string[]>([])
  const [confirmOpen, setConfirmOpen] = useState(false)
  const query = useQuery({
    queryKey: ['hermes-clinical-workup', studyId],
    queryFn: () => api<WorkupView>('/studies/' + studyId + '/hermes-workup'),
    retry: false,
    refetchInterval: 7000,
  })
  const workup = query.data?.workup
  const approve = useMutation({
    mutationFn: () => api('/studies/' + studyId + '/hermes-workup/approve', {
      method: 'POST',
      body: JSON.stringify({ assessment_id: workup?.assessment_id, service_codes: selected }),
    }),
    onSuccess: () => {
      setConfirmOpen(false)
      toast.success('Đã phê duyệt và tạo chỉ định cận lâm sàng.')
      for (const key of ['hermes-clinical-workup', 'study', 'timeline']) {
        void cache.invalidateQueries({ queryKey: [key, studyId] })
      }
    },
  })
  if (query.error) return <Alert severity="error">{query.error.message}</Alert>
  if (!workup) return null
  return <Paper sx={{ p: 3 }}>
    <Stack spacing={2}>
      <Typography variant="h6">{t('analysis.clinicalWorkupTitle')}</Typography>
      <Alert severity="warning">{t('analysis.clinicalWorkupReview')}</Alert>
      {workup.status === 'PROPOSED' && <>
        {workup.tests.map(item => <FormControlLabel key={item.id}
          control={<Checkbox sx={{ minWidth: 44, minHeight: 44 }} checked={selected.includes(item.service_code)} onChange={event => setSelected(current =>
            event.target.checked ? [...current, item.service_code] : current.filter(code => code !== item.service_code))} />}
          label={`${item.service_code} — ${item.reason}`} />)}
        <Button variant="contained" sx={{ alignSelf: 'flex-start' }} disabled={!selected.length || approve.isPending}
          onClick={() => setConfirmOpen(true)}>
          {t('analysis.clinicalWorkupApprove')}
        </Button>
      </>}
      {approve.error && <Alert severity="error">{approve.error.message}</Alert>}
      {workup.status !== 'PROPOSED' && <>
        <Alert severity="info">{workup.status === 'RESULTS_VERIFIED_APP'
          ? t('analysis.clinicalWorkupResultsVerified') : t('analysis.clinicalWorkupOrdered')}</Alert>
        {workup.encounter_id && <Button component={Link} to={'/doctor/encounters/' + workup.encounter_id}
          sx={{ alignSelf: 'flex-start' }}>{t('analysis.clinicalWorkupOpenEncounter')}</Button>}
      </>}
      <Typography variant="caption">{t('analysis.clinicalWorkupGate')}: {query.data?.reassessment_gate}</Typography>
    </Stack>
    <ConfirmDialog
      open={confirmOpen}
      title={t('analysis.clinicalWorkupApprove')}
      confirmLabel={t('analysis.clinicalWorkupApprove')}
      pending={approve.isPending}
      error={approve.error}
      onClose={() => setConfirmOpen(false)}
      onConfirm={() => approve.mutate()}
    >
      <Typography>{t('analysis.clinicalWorkupConfirm')}</Typography>
    </ConfirmDialog>
  </Paper>
}
