import { useState } from 'react'
import { Alert, Button, Stack, TextField } from '@mui/material'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { api } from '../../services/api/client'
import { PageTitle } from '../../components/common/QueryState'
import { DataTable } from '../../components/common/DataTable'
import type { Page } from '../../services/api/types'
import { UserEditor, type User } from './UserEditor'
import { useTranslation } from 'react-i18next'

export function UsersPage() {
  const { t } = useTranslation('admin')
  const { t: tc } = useTranslation('common')
  const [q, setQ] = useState(''), [page, setPage] = useState(1), [open, setOpen] = useState(false), [selected, setSelected] = useState<User | null>(null), [saved, setSaved] = useState(false)
  const cache = useQueryClient()
  const users = useQuery({ queryKey: ['admin-users', q, page], queryFn: () => api<Page<User>>('/admin/users?q=' + encodeURIComponent(q) + '&page=' + page) })
  return <>
    <PageTitle title={t('users.title')} subtitle={t('users.subtitle')} />
    <Stack direction="row" useFlexGap sx={{ gap: 2, flexWrap: 'wrap', mb: 3, alignItems: 'center' }}><TextField label={t('users.search')} size="small" spellCheck={false} value={q} onChange={e => { setQ(e.target.value); setPage(1) }} />
      <Button variant="contained" onClick={() => { setSelected(null); setOpen(true); setSaved(false) }}>{t('users.create')}</Button><Button variant="outlined" onClick={() => users.refetch()} disabled={users.isFetching}>{t('users.refresh')}</Button></Stack>
    {saved && <Alert severity="success" sx={{ mb: 2 }}>{t('users.saved')}</Alert>}
    <DataTable rows={users.data?.items || []} total={users.data?.total || 0} page={page} onPage={setPage} pending={users.isPending} error={users.error} retry={users.refetch}
      columns={[
        { label: t('users.cols.user'), render: r => r.display_name }, { label: t('users.cols.email'), render: r => r.email }, { label: t('users.cols.roles'), render: r => r.roles.map(role => tc('roles.' + role)).join(', ') }, { label: t('users.cols.status'), render: r => r.is_active ? t('users.active') : t('users.inactive') },
        { label: t('users.cols.actions'), render: r => <Button onClick={() => { setSelected(r); setOpen(true); setSaved(false) }}>{t('users.edit')}</Button> },
      ]} />
    {open && <UserEditor user={selected} onClose={() => setOpen(false)} onSaved={() => { setOpen(false); setSaved(true); void cache.invalidateQueries({ queryKey: ['admin-users'] }); void cache.invalidateQueries({ queryKey: ['admin-dashboard'] }) }} />}
  </>
}
