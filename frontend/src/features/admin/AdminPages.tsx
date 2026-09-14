import { useState } from 'react'
import { Alert, Button, Checkbox, Dialog, DialogContent, DialogTitle, FormControlLabel, MenuItem, Paper, Stack, Table, TableBody, TableCell, TableHead, TableRow, TextField, Typography } from '@mui/material'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { api } from '../../services/api/client'
import { PageTitle, QueryState } from '../../components/common/QueryState'
import type { Page } from '../../services/api/types'

interface User { id: string; email: string; display_name: string; is_active: boolean; roles: string[] }
const blank = { id: '', email: '', display_name: '', password: '', is_active: true, role: 'PATIENT' }
export function UsersPage() {
  const [q, setQ] = useState(''), [page, setPage] = useState(1), [open, setOpen] = useState(false)
  const [form, setForm] = useState(blank)
  const cache = useQueryClient()
  const users = useQuery({ queryKey: ['admin-users', q, page], queryFn: () => api<Page<User>>('/admin/users?q=' + encodeURIComponent(q) + '&page=' + page) })
  const save = useMutation({ mutationFn: () => api('/admin/users' + (form.id ? '/' + form.id : ''), {
    method: form.id ? 'PATCH' : 'POST', body: JSON.stringify({ display_name: form.display_name, roles: [form.role],
      ...(form.id ? { is_active: form.is_active, password: form.password || null } : { email: form.email, password: form.password }) }),
  }), onSuccess: () => { setOpen(false); setForm(blank); void cache.invalidateQueries({ queryKey: ['admin-users'] }) } })
  return <>
    <PageTitle title="Users" subtitle="Manage accounts and roles. Updates revoke existing sessions." />
    <Stack direction="row" spacing={2} sx={{ mb: 2 }}><TextField label="Search users" value={q} onChange={e => { setQ(e.target.value); setPage(1) }} /><Button onClick={() => { setForm(blank); setOpen(true) }}>Create user</Button></Stack>
    <QueryState pending={users.isPending} error={users.error} retry={users.refetch} />
    <Paper><Table><TableHead><TableRow>{['User','Email','Roles','Status',''].map((h,i) => <TableCell key={i}>{h}</TableCell>)}</TableRow></TableHead>
      <TableBody>{users.data?.items.map(user => <TableRow key={user.id}><TableCell>{user.display_name}</TableCell><TableCell>{user.email}</TableCell><TableCell>{user.roles.join(', ')}</TableCell><TableCell>{user.is_active ? 'Active' : 'Inactive'}</TableCell>
        <TableCell><Button onClick={() => { setForm({ ...user, password: '', role: user.roles[0] || 'PATIENT' }); setOpen(true) }}>Edit</Button></TableCell></TableRow>)}</TableBody></Table>
      <Stack direction="row"><Button disabled={page === 1} onClick={() => setPage(page - 1)}>Previous</Button><Button disabled={!users.data || page * 20 >= users.data.total} onClick={() => setPage(page + 1)}>Next</Button></Stack>
    </Paper>
    <Dialog open={open} onClose={() => !save.isPending && setOpen(false)} fullWidth><DialogTitle>{form.id ? 'Edit user' : 'Create user'}</DialogTitle><DialogContent>
      <form onSubmit={e => { e.preventDefault(); save.mutate() }}><Stack spacing={2} sx={{ pt: 2 }}>
        <TextField label="Display name" required value={form.display_name} onChange={e => setForm({ ...form, display_name: e.target.value })} />
        <TextField label="Email" type="email" required disabled={!!form.id} value={form.email} onChange={e => setForm({ ...form, email: e.target.value })} />
        <TextField label={form.id ? 'New password (optional)' : 'Initial password (12+ characters)'} type="password" autoComplete="new-password" required={!form.id} value={form.password} onChange={e => setForm({ ...form, password: e.target.value })} />
        <TextField select label="Role" value={form.role} onChange={e => setForm({ ...form, role: e.target.value })}>{['PATIENT','STAFF','DOCTOR','ADMIN'].map(role => <MenuItem key={role} value={role}>{role}</MenuItem>)}</TextField>
        {form.id && <FormControlLabel control={<Checkbox checked={form.is_active} onChange={e => setForm({ ...form, is_active: e.target.checked })} />} label="Active" />}
        {save.error && <Alert severity="error">{save.error.message}</Alert>}<Button type="submit" variant="contained" disabled={save.isPending}>Save user</Button>
      </Stack></form>
    </DialogContent></Dialog>
  </>
}
interface Audit { id: string; created_at: string; actor_id: string | null; action: string; resource: string; resource_id: string | null; request_id: string }
export function AuditPage() {
  const [action, setAction] = useState(''), [page, setPage] = useState(1)
  const rows = useQuery({ queryKey: ['audit', action, page], queryFn: () => api<Page<Audit>>('/admin/audit?action=' + encodeURIComponent(action) + '&page=' + page) })
  return <><PageTitle title="Audit trail" subtitle="Immutable access and workflow records." />
    <TextField label="Filter action" value={action} onChange={e => { setAction(e.target.value); setPage(1) }} sx={{ mb: 2 }} />
    <QueryState pending={rows.isPending} error={rows.error} retry={rows.refetch} />
    <Paper sx={{ overflowX: 'auto' }}><Table size="small"><TableHead><TableRow>{['Time','Action','Actor','Resource','Request'].map(h => <TableCell key={h}>{h}</TableCell>)}</TableRow></TableHead>
      <TableBody>{rows.data?.items.map(row => <TableRow key={row.id}><TableCell>{new Date(row.created_at).toLocaleString()}</TableCell><TableCell>{row.action}</TableCell><TableCell>{row.actor_id || 'System'}</TableCell><TableCell>{row.resource}<br />{row.resource_id}</TableCell><TableCell>{row.request_id}</TableCell></TableRow>)}</TableBody></Table>
    </Paper><Stack direction="row"><Button disabled={page === 1} onClick={() => setPage(page - 1)}>Previous</Button><Button disabled={!rows.data || page * 50 >= rows.data.total} onClick={() => setPage(page + 1)}>Next</Button></Stack></>
}
export function RolesPage() {
  const roles = useQuery({ queryKey: ['roles'], queryFn: () => api<{ id: string; name: string; permissions: string[] }[]>('/admin/roles') })
  return <><PageTitle title="Roles and permissions" /><QueryState pending={roles.isPending} error={roles.error} retry={roles.refetch} />
    <Stack spacing={2}>{roles.data?.map(role => <Paper key={role.id} sx={{ p: 3 }}><Typography variant="h6">{role.name}</Typography><Typography>{role.permissions.join(' · ')}</Typography></Paper>)}</Stack></>
}
interface Dashboard { users: number; studies: Record<string, number>; ai_jobs: Record<string, number>; image_bytes: number; integration_mode: string; ai_configured: boolean; hermes_configured: boolean; models: { id: string; name: string; version: string; is_mock: boolean }[]; thresholds: { id: string; version: string }[] }
export function AdminDashboard() {
  const data = useQuery({ queryKey: ['admin-dashboard'], queryFn: () => api<Dashboard>('/admin/dashboard'), refetchInterval: 10000 })
  return <><PageTitle title="Administration" /><QueryState pending={data.isPending} error={data.error} retry={data.refetch} />
    {data.data && <Stack spacing={2}>
      {data.data.integration_mode === 'mock' && <Alert severity="warning">Development mocks enabled. No AI inference or Hermes reasoning performed.</Alert>}
      <Paper sx={{ p: 3 }}><Typography variant="h6">{data.data.users} users · {(data.data.image_bytes / 1048576).toFixed(2)} MiB original images</Typography></Paper>
      <Paper sx={{ p: 3 }}><Typography variant="h6">Study status</Typography>{Object.entries(data.data.studies).map(([key,n]) => <Typography key={key}>{key}: {n}</Typography>)}</Paper>
      <Paper sx={{ p: 3 }}><Typography variant="h6">AI jobs</Typography>{Object.entries(data.data.ai_jobs).map(([key,n]) => <Typography key={key}>{key}: {n}</Typography>)}</Paper>
      <Paper sx={{ p: 3 }}><Typography variant="h6">Integrations and provenance</Typography><Typography>Mode: {data.data.integration_mode} · AI endpoint: {data.data.ai_configured ? 'Configured' : 'Not configured'} · Hermes endpoint: {data.data.hermes_configured ? 'Configured' : 'Not configured'}</Typography>
        {data.data.models.map(model => <Typography key={model.id}>Model: {model.name} / {model.version} {model.is_mock ? '(mock)' : ''}</Typography>)}
        {data.data.thresholds.map(row => <Typography key={row.id}>Threshold: {row.version}</Typography>)}
      </Paper>
    </Stack>}
  </>
}
