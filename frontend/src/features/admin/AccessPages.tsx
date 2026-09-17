import { useState } from 'react'
import { Button, Stack, TextField } from '@mui/material'
import { useQuery } from '@tanstack/react-query'
import { api } from '../../services/api/client'
import { PageTitle } from '../../components/common/QueryState'
import { DataTable } from '../../components/common/DataTable'
interface AccessRow { id: string; name: string; grants: string[] }
export function AccessPage({ permissions = false }: { permissions?: boolean }) {
  const [search, setSearch] = useState(''), [page, setPage] = useState(1)
  const query = useQuery({ queryKey: [permissions ? 'admin-permissions' : 'roles'], queryFn: async (): Promise<AccessRow[]> => {
    if (permissions) return (await api<{ id: string; code: string; roles: string[] }[]>('/admin/permissions')).map(r => ({ id: r.id, name: r.code, grants: r.roles }))
    return (await api<{ id: string; name: string; permissions: string[] }[]>('/admin/roles')).map(r => ({ id: r.id, name: r.name, grants: r.permissions }))
  } })
  const rows = query.data?.filter(r => (r.name + ' ' + r.grants.join(' ')).toLowerCase().includes(search.toLowerCase())) || []
  return <>
    <PageTitle title={permissions ? 'Permissions' : 'Roles'} subtitle="Configured access grants. Assign these roles from the Users page." />
    <Stack direction="row" spacing={2} sx={{ mb: 3 }}><TextField size="small" label={permissions ? 'Search permissions' : 'Search roles'} value={search} onChange={e => { setSearch(e.target.value); setPage(1) }} /><Button onClick={() => query.refetch()} disabled={query.isFetching}>Refresh access grants</Button></Stack>
    <DataTable rows={rows.slice((page - 1) * 20, page * 20)} total={rows.length} page={page} onPage={setPage} pending={query.isPending} error={query.error} retry={query.refetch}
      columns={[{ label: permissions ? 'Permission' : 'Role', render: r => r.name }, { label: permissions ? 'Granted to roles' : 'Permissions', render: r => r.grants.join(' · ') || 'No grants' }]} />
  </>
}
