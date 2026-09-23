import { useState } from 'react'
import { Button, Stack, TextField } from '@mui/material'
import { useQuery } from '@tanstack/react-query'
import { api } from '../../services/api/client'
import { PageTitle } from '../../components/common/QueryState'
import { DataTable } from '../../components/common/DataTable'
import type { Page } from '../../services/api/types'
import { useTranslation } from 'react-i18next'
import { useWorkflowI18n } from '../../utils/workflowI18n'

interface Audit { id: string; created_at: string; actor_id: string | null; action: string; resource: string; resource_id: string | null; request_id: string }
export function AuditPage() {
  const { t } = useTranslation('admin')
  const { auditAction, auditResource } = useWorkflowI18n()
  const [action, setAction] = useState(''), [page, setPage] = useState(1)
  const rows = useQuery({ queryKey: ['audit', action, page], queryFn: () => api<Page<Audit>>('/admin/audit?action=' + encodeURIComponent(action) + '&page=' + page) })
  return <><PageTitle title={t('audit.title')} subtitle={t('audit.subtitle')} />
    <Stack direction="row" spacing={2} sx={{ mb: 3 }}><TextField label={t('audit.filterAction')} size="small" value={action} onChange={e => { setAction(e.target.value); setPage(1) }} /><Button onClick={() => rows.refetch()} disabled={rows.isFetching}>{t('audit.refresh')}</Button></Stack>
    <DataTable rows={rows.data?.items || []} total={rows.data?.total || 0} page={page} pageSize={50} onPage={setPage} pending={rows.isPending} error={rows.error} retry={rows.refetch}
      columns={[
        { label: t('audit.cols.time'), render: r => new Date(r.created_at).toLocaleString() }, { label: t('audit.cols.action'), render: r => auditAction(r.action) },
        { label: t('audit.cols.actor'), render: r => r.actor_id || t('audit.system') }, { label: t('audit.cols.resource'), render: r => <>{auditResource(r.resource)}<br />{r.resource_id}</> }, { label: t('audit.cols.request'), render: r => r.request_id },
      ]} />
  </>
}
