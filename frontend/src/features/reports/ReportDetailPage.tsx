import { Button, Paper, Stack, Typography } from '@mui/material'
import { useQuery } from '@tanstack/react-query'
import { Link, useParams } from 'react-router-dom'
import { api } from '../../services/api/client'
import { PageTitle, QueryState } from '../../components/common/QueryState'
import { StatusChip } from '../../components/common/StatusChip'
import type { ReleasedReport } from './ReleasedReportsPage'
import { useTranslation } from 'react-i18next'

export function ReportDetailPage() {
  const { t } = useTranslation('report')
  const { id = '' } = useParams()
  const report = useQuery({ queryKey: ['released-report', id], queryFn: () => api<ReleasedReport>('/reports/released/' + id), retry: false })
  const r = report.data
  return <>
    <PageTitle title={t('detail.title')} subtitle={r ? t('detail.subtitle', { code: r.study_code, version: r.number }) : undefined} />
    <Button variant="outlined" component={Link} to="/patient/reports" sx={{ mb: 2.5 }}>{t('detail.back')}</Button>
    <QueryState pending={report.isPending} error={report.error} retry={report.refetch} />
    {r && <Paper variant="outlined" sx={{ p: { xs: 2.5, md: 4 }, borderRadius: 3 }}>
      <Stack direction="row" useFlexGap sx={{ mb: 2, flexWrap: 'wrap', gap: 1.5, alignItems: 'center' }}><StatusChip status="RELEASED" /><Typography sx={{ fontWeight: 700 }}>{r.description}</Typography></Stack>
      <Typography sx={{ fontWeight: 600 }}>{t('detail.doctor', { name: r.doctor_name })}</Typography>
      <Typography color="text.secondary" sx={{ mt: 0.5 }}>{t('detail.dates', { signed: new Date(r.signed_at).toLocaleString(), released: new Date(r.released_at).toLocaleString() })}</Typography>
      {r.amendment_reason && <Typography sx={{ mt: 2 }}>{t('detail.amendment', { reason: r.amendment_reason })}</Typography>}
      <Typography sx={{ whiteSpace: 'pre-wrap', my: 3.5, maxWidth: '72ch', lineHeight: 1.8 }}>{r.content}</Typography>
      <Button variant="contained" component={Link} to={'/patient/studies/' + r.study_id}>{t('detail.openStudy')}</Button>
    </Paper>}
  </>
}
