import { useState } from 'react'
import { Button, Stack, TextField } from '@mui/material'
import { useQuery } from '@tanstack/react-query'
import { useTranslation } from 'react-i18next'
import { api } from '../../services/api/client'
import { PageTitle } from '../../components/common/QueryState'
import { DataTable } from '../../components/common/DataTable'
interface AccessRow { id: string; name: string; grants: string[] }
export function AccessPage({ permissions = false }: { permissions?: boolean }) {
  const { i18n } = useTranslation()
  const isVi = i18n.language === 'vi'
  const [search, setSearch] = useState(''), [page, setPage] = useState(1)
  const query = useQuery({ queryKey: [permissions ? 'admin-permissions' : 'roles'], queryFn: async (): Promise<AccessRow[]> => {
    if (permissions) return (await api<{ id: string; code: string; roles: string[] }[]>('/admin/permissions')).map(r => ({ id: r.id, name: r.code, grants: r.roles }))
    return (await api<{ id: string; name: string; permissions: string[] }[]>('/admin/roles')).map(r => ({ id: r.id, name: r.name, grants: r.permissions }))
  } })
  const rows = query.data?.filter(r => (r.name + ' ' + r.grants.join(' ')).toLowerCase().includes(search.toLowerCase())) || []
  return <>
    <PageTitle
      title={permissions ? (isVi ? 'Quyền truy cập (Permissions)' : 'Permissions') : (isVi ? 'Vai trò hệ thống (Roles)' : 'Roles')}
      subtitle={isVi ? 'Danh sách phân quyền bảo mật RBAC hiện hành. Gán vai trò cho tài khoản tại mục Người dùng.' : 'Configured access grants. Assign these roles from the Users page.'}
    />
    <Stack direction="row" useFlexGap sx={{ mb: 3, flexWrap: 'wrap', gap: 2, alignItems: 'center' }}>
      <TextField size="small" spellCheck={false} label={permissions ? (isVi ? 'Tìm quyền truy cập' : 'Search permissions') : (isVi ? 'Tìm vai trò' : 'Search roles')} value={search} onChange={e => { setSearch(e.target.value); setPage(1) }} />
      <Button variant="outlined" onClick={() => query.refetch()} disabled={query.isFetching}>{isVi ? 'Làm mới phân quyền' : 'Refresh access grants'}</Button>
    </Stack>
    <DataTable rows={rows.slice((page - 1) * 50, page * 50)} pageSize={50} total={rows.length} page={page} onPage={setPage} pending={query.isPending} error={query.error} retry={query.refetch}
      columns={[{ label: permissions ? (isVi ? 'Mã quyền (Permission)' : 'Permission') : (isVi ? 'Vai trò (Role)' : 'Role'), render: r => r.name }, { label: permissions ? (isVi ? 'Cấp cho các vai trò' : 'Granted to roles') : (isVi ? 'Danh sách quyền' : 'Permissions'), render: r => r.grants.join(' · ') || (isVi ? 'Chưa có quyền' : 'No grants') }]} />
  </>
}
