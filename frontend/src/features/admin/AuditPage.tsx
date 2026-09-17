import { useState } from 'react'
import { Button, Stack, TextField } from '@mui/material'
import { useQuery } from '@tanstack/react-query'
import { api } from '../../services/api/client'
import { PageTitle } from '../../components/common/QueryState'
import { DataTable } from '../../components/common/DataTable'
import type { Page } from '../../services/api/types'
interface Audit { id: string; created_at: string; actor_id: string | null; action: string; resource: string; resource_id: string | null; request_id: string }
export function AuditPage() {
  const [action, setAction] = useState(''), [page, setPage] = useState(1)
  const rows = useQuery({ queryKey: ['audit', action, page], queryFn: () => api<Page<Audit>>('/admin/audit?action=' + encodeURIComponent(action) + '&page=' + page) })
  return <><PageTitle title="Audit trail" subtitle="Immutable access and workflow records." />
    <Stack direction="row" spacing={2} sx={{ mb: 3 }}><TextField label="Filter action" size="small" value={action} onChange={e => { setAction(e.target.value); setPage(1) }} /><Button onClick={() => rows.refetch()} disabled={rows.isFetching}>Refresh audit</Button></Stack>
    <DataTable rows={rows.data?.items || []} total={rows.data?.total || 0} page={page} pageSize={50} onPage={setPage} pending={rows.isPending} error={rows.error} retry={rows.refetch}
      columns={[
        { label: 'Time', render: r => new Date(r.created_at).toLocaleString() }, { label: 'Action', render: r => r.action },
        { label: 'Actor', render: r => r.actor_id || 'System' }, { label: 'Resource', render: r => <>{r.resource}<br />{r.resource_id}</> }, { label: 'Request', render: r => r.request_id },
      ]} />
  </>
}
