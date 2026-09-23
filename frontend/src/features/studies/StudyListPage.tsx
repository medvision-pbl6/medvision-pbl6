import { useState } from 'react'
import { Button, MenuItem, Stack, TextField } from '@mui/material'
import { useQuery } from '@tanstack/react-query'
import { Link, useLocation, useOutletContext, useSearchParams } from 'react-router-dom'
import { api, type CurrentUser } from '../../services/api/client'
import type { Page, Study } from '../../services/api/types'
import { PageTitle } from '../../components/common/QueryState'
import { DataTable } from '../../components/common/DataTable'
import { StatusChip } from '../../components/common/StatusChip'
import { useTranslation } from 'react-i18next'
import { useStatusI18n } from '../../utils/statusI18n'

export function StudyListPage({ worklist = false, patientId }: { worklist?: boolean; patientId?: string }) {
  const { t } = useTranslation('study')
  const statusI18n = useStatusI18n()
  const me = useOutletContext<CurrentUser>(), location = useLocation()
  const [urlParams] = useSearchParams()
  const [search, setSearch] = useState(''), [status, setStatus] = useState(urlParams.get('status') ?? (worklist ? 'READY_FOR_REVIEW' : ''))
  const [priority, setPriority] = useState(''), [from, setFrom] = useState(''), [to, setTo] = useState(''), [page, setPage] = useState(1)
  const prefix = '/' + location.pathname.split('/')[1]
  const params = new URLSearchParams({ q: search, page: String(page) })
  if (prefix === "/patient") params.set("own", "true")
  if (status) params.set('status', status)
  if (priority) params.set('priority', priority)
  if (from) params.set('from_date', from)
  if (to) params.set('to_date', to)
  if (patientId) params.set('patient_id', patientId)
  const studies = useQuery({ queryKey: ['studies', params.toString()], queryFn: () => api<Page<Study>>('/studies?' + params), refetchInterval: 10000 })
  return <>
    <PageTitle title={worklist ? t('list.doctorWorklist') : prefix === '/patient' ? t('list.myStudies') : patientId ? t('list.patientStudies') : t('list.studies')} subtitle={t('list.subtitle')} />
    <Stack direction="row" sx={{ mb: 3, flexWrap: 'wrap', gap: 2 }}>
      <TextField size="small" label={t('list.searchLabel')} value={search} onChange={e => { setSearch(e.target.value); setPage(1) }} />
      <TextField select size="small" label={t('list.status')} value={status} onChange={e => { setStatus(e.target.value); setPage(1) }} sx={{ minWidth: 180 }}>
        <MenuItem value="">{t('list.allStates')}</MenuItem>{['DRAFT','UPLOADING','INGESTED','AI_QUEUED','AI_PROCESSING','AI_COMPLETED','HERMES_PROCESSING','NEED_MORE_DATA','READY_FOR_REVIEW','DOCTOR_REVIEWING','REVIEWED','SIGNED','RELEASED','ARCHIVED'].map(state => <MenuItem value={state} key={state}>{statusI18n(state)}</MenuItem>)}
      </TextField>
      <TextField select size="small" label={t('list.priority')} value={priority} onChange={e => { setPriority(e.target.value); setPage(1) }} sx={{ minWidth: 130 }}>
        <MenuItem value="">{t('list.allPriorities')}</MenuItem><MenuItem value="ROUTINE">{t('list.routine')}</MenuItem><MenuItem value="URGENT">{t('list.urgent')}</MenuItem>
      </TextField>
      <TextField size="small" type="date" label={t('list.fromDate')} slotProps={{ inputLabel: { shrink: true } }} value={from} onChange={e => { setFrom(e.target.value); setPage(1) }} />
      <TextField size="small" type="date" label={t('list.toDate')} slotProps={{ inputLabel: { shrink: true }, htmlInput: { min: from || undefined } }} value={to} onChange={e => { setTo(e.target.value); setPage(1) }} />
      <Button onClick={() => studies.refetch()} disabled={studies.isFetching}>{t('list.refresh')}</Button>
      {me.permissions.includes('studies.write') && <Button component={Link} to={'/staff/studies/new' + (patientId ? '?patient_id=' + patientId : '')} variant="contained">{t('list.newStudy')}</Button>}
    </Stack>
    <DataTable rows={studies.data?.items || []} total={studies.data?.total || 0} page={page} onPage={setPage} pending={studies.isPending} error={studies.error} retry={studies.refetch} empty={t('list.empty')}
      columns={[
        { label: t('list.columns.study'), render: s => <Button component={Link} to={prefix + '/studies/' + s.id}>{s.code}</Button> },
        { label: t('list.columns.patient'), render: s => s.patient_name },
        { label: t('list.columns.examination'), render: s => s.description },
        { label: t('list.columns.status'), render: s => <StatusChip status={s.status} /> },
        { label: t('list.columns.priority'), render: s => <StatusChip status={s.priority} /> },
        { label: t('list.columns.created'), render: s => new Date(s.created_at).toLocaleDateString() },
      ]} />
  </>
}
