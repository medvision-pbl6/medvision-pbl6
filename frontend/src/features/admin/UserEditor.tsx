import { useState } from 'react'
import { Alert, Button, Checkbox, Dialog, DialogContent, DialogTitle, FormControlLabel, Stack, TextField, Typography } from '@mui/material'
import { useMutation } from '@tanstack/react-query'
import { api } from '../../services/api/client'
export interface User { id: string; email: string; display_name: string; is_active: boolean; roles: string[] }
export function UserEditor({ user, onClose, onSaved }: { user: User | null; onClose: () => void; onSaved: () => void }) {
  const [form, setForm] = useState({ id: user?.id || '', email: user?.email || '', display_name: user?.display_name || '', is_active: user?.is_active ?? true, roles: user?.roles || ['PATIENT'], password: '' })
  const save = useMutation({ mutationFn: () => api('/admin/users' + (form.id ? '/' + form.id : ''), {
    method: form.id ? 'PATCH' : 'POST', body: JSON.stringify({ display_name: form.display_name.trim(), roles: form.roles,
      ...(form.id ? { is_active: form.is_active, password: form.password || null } : { email: form.email, password: form.password }) }),
  }), onSuccess: onSaved })
  const valid = !!form.display_name.trim() && form.roles.length > 0 && (form.password.length >= 12 || (!!form.id && !form.password))
  return <Dialog open onClose={() => !save.isPending && onClose()} fullWidth><DialogTitle>{form.id ? 'Edit user' : 'Create user'}</DialogTitle><DialogContent>
    <form onSubmit={e => { e.preventDefault(); if (valid) save.mutate() }}><Stack spacing={2} sx={{ pt: 2 }}>
      <TextField label="Display name" required slotProps={{ htmlInput: { maxLength: 150 } }} value={form.display_name} onChange={e => setForm({ ...form, display_name: e.target.value })} />
      <TextField label="Email" type="email" required disabled={!!form.id} value={form.email} onChange={e => setForm({ ...form, email: e.target.value })} />
      <TextField label={form.id ? 'New password (optional)' : 'Initial password (12+ characters)'} type="password" autoComplete="new-password" required={!form.id} slotProps={{ htmlInput: { minLength: 12, maxLength: 128 } }} value={form.password} onChange={e => setForm({ ...form, password: e.target.value })} />
      <Typography>Roles (select at least one)</Typography>
      <Stack direction="row" sx={{ flexWrap: 'wrap' }}>{['PATIENT','STAFF','DOCTOR','ADMIN'].map(role => <FormControlLabel key={role} label={role} control={<Checkbox checked={form.roles.includes(role)} onChange={(_, checked) => setForm({ ...form, roles: checked ? [...form.roles, role] : form.roles.filter(r => r !== role) })} />} />)}</Stack>
      {form.id && <FormControlLabel control={<Checkbox checked={form.is_active} onChange={e => setForm({ ...form, is_active: e.target.checked })} />} label="Active" />}
      {save.error && <Alert severity="error">{save.error.message}</Alert>}
      <Stack direction="row" spacing={2}><Button type="submit" variant="contained" disabled={save.isPending || !valid}>{save.isPending ? 'Saving user…' : 'Save user'}</Button><Button disabled={save.isPending} onClick={onClose}>Cancel</Button></Stack>
    </Stack></form>
  </DialogContent></Dialog>
}
