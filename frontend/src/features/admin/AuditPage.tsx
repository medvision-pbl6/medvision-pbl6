import { useState } from 'react'
import { Button, Stack, TextField, Typography } from '@mui/material'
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
    <Stack direction="row" useFlexGap sx={{ mb: 3, flexWrap: 'wrap', gap: 2, alignItems: 'center' }}><TextField label={t('audit.filterAction')} size="small" spellCheck={false} value={action} onChange={e => { setAction(e.target.value); setPage(1) }} /><Button variant="outlined" onClick={() => rows.refetch()} disabled={rows.isFetching}>{t('audit.refresh')}</Button></Stack>
    <DataTable rows={rows.data?.items || []} total={rows.data?.total || 0} page={page} pageSize={50} onPage={setPage} pending={rows.isPending} error={rows.error} retry={rows.refetch}
      columns={[
        { label: t('audit.cols.time'), render: r => <Typography component="span" sx={{ fontVariantNumeric: 'tabular-nums', fontSize: '0.9rem' }}>{new Date(r.created_at).toLocaleString()}</Typography> }, { label: t('audit.cols.action'), render: r => <strong>{auditAction(r.action)}</strong> },
        { label: t('audit.cols.actor'), render: r => <Typography component="span" sx={{ fontFamily: r.actor_id ? 'monospace' : 'inherit', fontSize: '0.85rem' }}>{r.actor_id || t('audit.system')}</Typography> }, { label: t('audit.cols.resource'), render: r => <>{auditResource(r.resource)}<br /><Typography component="span" color="text.secondary" sx={{ fontFamily: 'monospace', fontSize: '0.8rem' }}>{r.resource_id}</Typography></> }, { label: t('audit.cols.request'), render: r => <Typography component="span" sx={{ fontFamily: 'monospace', fontSize: '0.82rem' }}>{r.request_id}</Typography> },
      ]} />
  </>
}
