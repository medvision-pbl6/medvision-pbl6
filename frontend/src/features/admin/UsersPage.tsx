import { useState } from 'react'
import { Alert, Button, Stack, TextField } from '@mui/material'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { api } from '../../services/api/client'
import { PageTitle } from '../../components/common/QueryState'
import { DataTable } from '../../components/common/DataTable'
import type { Page } from '../../services/api/types'
import { UserEditor, type User } from './UserEditor'
export function UsersPage() {
  const [q, setQ] = useState(''), [page, setPage] = useState(1), [open, setOpen] = useState(false), [selected, setSelected] = useState<User | null>(null), [saved, setSaved] = useState(false)
  const cache = useQueryClient()
  const users = useQuery({ queryKey: ['admin-users', q, page], queryFn: () => api<Page<User>>('/admin/users?q=' + encodeURIComponent(q) + '&page=' + page) })
  return <>
    <PageTitle title="Users" subtitle="Manage accounts and roles. Updates revoke existing sessions." />
    <Stack direction="row" sx={{ gap: 2, flexWrap: 'wrap', mb: 3 }}><TextField label="Search users" size="small" value={q} onChange={e => { setQ(e.target.value); setPage(1) }} />
      <Button variant="contained" onClick={() => { setSelected(null); setOpen(true); setSaved(false) }}>Create user</Button><Button onClick={() => users.refetch()} disabled={users.isFetching}>Refresh users</Button></Stack>
    {saved && <Alert severity="success" sx={{ mb: 2 }}>User saved successfully.</Alert>}
    <DataTable rows={users.data?.items || []} total={users.data?.total || 0} page={page} onPage={setPage} pending={users.isPending} error={users.error} retry={users.refetch}
      columns={[
        { label: 'User', render: r => r.display_name }, { label: 'Email', render: r => r.email }, { label: 'Roles', render: r => r.roles.join(', ') }, { label: 'Status', render: r => r.is_active ? 'Active' : 'Inactive' },
        { label: 'Actions', render: r => <Button onClick={() => { setSelected(r); setOpen(true); setSaved(false) }}>Edit</Button> },
      ]} />
    {open && <UserEditor user={selected} onClose={() => setOpen(false)} onSaved={() => { setOpen(false); setSaved(true); void cache.invalidateQueries({ queryKey: ['admin-users'] }); void cache.invalidateQueries({ queryKey: ['admin-dashboard'] }) }} />}
  </>
}
