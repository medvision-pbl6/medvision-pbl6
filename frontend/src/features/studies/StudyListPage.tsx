import { useState } from 'react'
import { Button, Chip, MenuItem, Stack, TextField } from '@mui/material'
import { useQuery } from '@tanstack/react-query'
import { Link, useLocation, useOutletContext, useSearchParams } from 'react-router-dom'
import { api, type CurrentUser } from '../../services/api/client'
import type { Page, Study } from '../../services/api/types'
import type { Encounter } from '../hospital/types'
import { workflowLabel } from '../hospital/labels'
import { PageTitle } from '../../components/common/QueryState'
import { DataTable } from '../../components/common/DataTable'
import { StatusChip } from '../../components/common/StatusChip'
import { useTranslation } from 'react-i18next'
import { useStatusI18n } from '../../utils/statusI18n'

const ENCOUNTER_STATES = [
  'WAITING_CONSULTATION',
  'IN_CONSULTATION',
  'WAITING_DIAGNOSTICS',
  'WAITING_RECONSULTATION',
  'IN_RECONSULTATION',
  'DIAGNOSED',
  'TREATMENT_PLANNED',
  'ADMISSION_REQUESTED',
  'COMPLETED',
] as const

type EncounterListItem = Encounter & { created_at?: string }

function DoctorEncounterWorklistPage() {
  const { i18n } = useTranslation()
  const [urlParams] = useSearchParams()
  const initialStatus = urlParams.get('status') ?? ''
  const [search, setSearch] = useState('')
  const [status, setStatus] = useState(
    ENCOUNTER_STATES.includes(initialStatus as (typeof ENCOUNTER_STATES)[number]) ? initialStatus : ''
  )
  const [page, setPage] = useState(1)

  const params = new URLSearchParams({ q: search, page: String(page) })
  if (status) params.set('status', status)

  const encounters = useQuery({
    queryKey: ['doctor-encounters-worklist', params.toString()],
    queryFn: () => api<Page<EncounterListItem>>('/encounters?' + params.toString()),
    refetchInterval: 8000,
  })

  return (
    <>
      <PageTitle
        title="Danh sách Hồ sơ Ca khám (Bàn làm việc Bác sĩ)"
        subtitle="Theo dõi thống nhất toàn bộ ca khám lâm sàng, chờ kết quả CLS, đọc phim X-quang AI/Hermes và chẩn đoán kết luận."
      />
      <Stack direction="row" sx={{ mb: 3, flexWrap: 'wrap', gap: 2, alignItems: 'center' }}>
        <TextField
          size="small"
          label="Tìm mã ca (E-...) hoặc tên bệnh nhân"
          value={search}
          onChange={(e) => {
            setSearch(e.target.value)
            setPage(1)
          }}
          sx={{ minWidth: 260 }}
        />
        <TextField
          select
          size="small"
          label="Trạng thái vòng đời ca khám"
          value={status}
          onChange={(e) => {
            setStatus(e.target.value)
            setPage(1)
          }}
          sx={{ minWidth: 240 }}
        >
          <MenuItem value="">Tất cả trạng thái</MenuItem>
          {ENCOUNTER_STATES.map((state) => (
            <MenuItem value={state} key={state}>
              {workflowLabel(state, i18n.language)}
            </MenuItem>
          ))}
        </TextField>
        <Button variant="outlined" onClick={() => void encounters.refetch()} disabled={encounters.isFetching}>
          Làm mới
        </Button>
        <Button component={Link} to="/doctor/queue" variant="contained" sx={{ fontWeight: 700 }}>
          Mở Hàng đợi Phòng khám
        </Button>
      </Stack>

      <DataTable
        rows={encounters.data?.items || []}
        total={encounters.data?.total || 0}
        page={page}
        onPage={setPage}
        pending={encounters.isPending}
        error={encounters.error}
        retry={encounters.refetch}
        empty="Chưa có hồ sơ ca khám nào khớp bộ lọc."
        columns={[
          {
            label: 'Mã ca khám',
            render: (enc) => (
              <Button
                component={Link}
                to={'/doctor/encounters/' + enc.id}
                variant="outlined"
                size="small"
                sx={{ fontWeight: 700 }}
              >
                {enc.code}
              </Button>
            ),
          },
          { label: 'Bệnh nhân', render: (enc) => enc.patient_name || enc.patient?.full_name || '—' },
          { label: 'Lý do khám', render: (enc) => enc.reason_for_visit || '—' },
          {
            label: 'Bác sĩ phụ trách',
            render: (enc) => enc.attending_doctor_name || 'Chưa nhận ca',
          },
          {
            label: 'Trạng thái',
            render: (enc) => (
              <Chip
                size="small"
                label={workflowLabel(enc.status, i18n.language)}
                color={
                  ['WAITING_RECONSULTATION', 'IN_CONSULTATION', 'IN_RECONSULTATION'].includes(enc.status)
                    ? 'primary'
                    : enc.status === 'WAITING_CONSULTATION'
                      ? 'warning'
                      : ['DIAGNOSED', 'COMPLETED'].includes(enc.status)
                        ? 'success'
                        : 'default'
                }
                sx={{ fontWeight: 700 }}
              />
            ),
          },
          { label: 'Ưu tiên', render: (enc) => <StatusChip status={enc.priority} /> },
          {
            label: 'Thời gian tiếp nhận',
            render: (enc) => (enc.created_at ? new Date(enc.created_at).toLocaleString('vi-VN') : '—'),
          },
        ]}
      />
    </>
  )
}

export function StudyListPage({ worklist = false, patientId }: { worklist?: boolean; patientId?: string }) {
  const { t } = useTranslation('study')
  const statusI18n = useStatusI18n()
  const me = useOutletContext<CurrentUser>(), location = useLocation()
  const [urlParams] = useSearchParams()
  const [search, setSearch] = useState(''), [status, setStatus] = useState(urlParams.get('status') ?? '')
  const [priority, setPriority] = useState(''), [from, setFrom] = useState(''), [to, setTo] = useState(''), [page, setPage] = useState(1)
  const prefix = '/' + location.pathname.split('/')[1]
  const params = new URLSearchParams({ q: search, page: String(page) })
  if (prefix === "/patient") params.set("own", "true")
  if (status) params.set('status', status)
  if (priority) params.set('priority', priority)
  if (from) params.set('from_date', from)
  if (to) params.set('to_date', to)
  if (patientId) params.set('patient_id', patientId)
  const studies = useQuery({ queryKey: ['studies', params.toString()], queryFn: () => api<Page<Study>>('/studies?' + params), enabled: !worklist, refetchInterval: 10000 })

  if (worklist) {
    return <DoctorEncounterWorklistPage />
  }

  return <>
    <PageTitle title={prefix === '/patient' ? t('list.myStudies') : patientId ? t('list.patientStudies') : t('list.studies')} subtitle={t('list.subtitle')} />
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
      {me.permissions.includes('studies.write') && !me.roles.includes('IMAGING_STAFF') && <Button component={Link} to={'/staff/studies/new' + (patientId ? '?patient_id=' + patientId : '')} variant="contained">{t('list.newStudy')}</Button>}
    </Stack>
    <DataTable rows={studies.data?.items || []} total={studies.data?.total || 0} page={page} onPage={setPage} pending={studies.isPending} error={studies.error} retry={studies.refetch} empty={t('list.empty')}
      columns={[
        {
          label: t('list.columns.study'),
          render: s => (
            <Button
              component={Link}
              to={
                prefix === '/doctor' && s.encounter_id
                  ? `/doctor/encounters/${s.encounter_id}#section-results`
                  : prefix + '/studies/' + s.id
              }
            >
              {s.code}
            </Button>
          ),
        },
        { label: t('list.columns.patient'), render: s => s.patient_name },
        { label: t('list.columns.examination'), render: s => s.description },
        { label: t('list.columns.status'), render: s => <StatusChip status={s.status} /> },
        { label: t('list.columns.priority'), render: s => <StatusChip status={s.priority} /> },
        { label: t('list.columns.created'), render: s => new Date(s.created_at).toLocaleDateString() },
      ]} />
  </>
}
