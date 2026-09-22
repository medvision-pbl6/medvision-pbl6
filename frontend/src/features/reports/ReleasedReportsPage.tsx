import { useState } from 'react'
import { Button, Stack, TextField } from '@mui/material'
import { useQuery } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { api } from '../../services/api/client'
import type { Page } from '../../services/api/types'
import { PageTitle } from '../../components/common/QueryState'
import { DataTable } from '../../components/common/DataTable'
import { useTranslation } from 'react-i18next'

export interface ReleasedReport { id: string; study_id: string; study_code: string; description: string; number: number; signed_at: string; released_at: string; doctor_name: string; content: string; amendment_reason: string }
export function ReleasedReportsPage() {
  const { t } = useTranslation('report')
  const [search, setSearch] = useState(''), [page, setPage] = useState(1), [from, setFrom] = useState(''), [to, setTo] = useState('')
  const params = new URLSearchParams({ q: search, page: String(page) })
  if (from) params.set('from_date', from)
  if (to) params.set('to_date', to)
  const reports = useQuery({ queryKey: ['released-reports', params.toString()], queryFn: () => api<Page<ReleasedReport>>('/reports/released?' + params) })
  return <>
    <PageTitle title={t('list.title')} subtitle={t('list.subtitle')} />
    <Stack direction="row" sx={{ gap: 2, flexWrap: 'wrap', mb: 3 }}>
      <TextField size="small" label={t('list.search')} value={search} onChange={e => { setSearch(e.target.value); setPage(1) }} />
      <TextField size="small" label={t('list.releasedFrom')} type="date" slotProps={{ inputLabel: { shrink: true } }} value={from} onChange={e => { setFrom(e.target.value); setPage(1) }} />
      <TextField size="small" label={t('list.releasedTo')} type="date" slotProps={{ inputLabel: { shrink: true }, htmlInput: { min: from || undefined } }} value={to} onChange={e => { setTo(e.target.value); setPage(1) }} />
      <Button onClick={() => reports.refetch()} disabled={reports.isFetching}>{t('list.refresh')}</Button>
    </Stack>
    <DataTable rows={reports.data?.items || []} total={reports.data?.total || 0} page={page} onPage={setPage} pending={reports.isPending} error={reports.error} retry={reports.refetch} empty={t('list.empty')}
      columns={[
        { label: t('list.cols.report'), render: r => <Button component={Link} to={'/patient/reports/' + r.id}>{t('list.reportLink', { code: r.study_code, version: r.number })}</Button> },
        { label: t('list.cols.examination'), render: r => r.description },
        { label: t('list.cols.doctor'), render: r => r.doctor_name },
        { label: t('list.cols.released'), render: r => new Date(r.released_at).toLocaleString() },
      ]} />
  </>
}
