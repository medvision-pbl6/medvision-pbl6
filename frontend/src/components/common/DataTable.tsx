import type { ReactNode } from 'react'
import { Alert, Paper, Table, TableBody, TableCell, TableContainer, TableHead, TablePagination, TableRow } from '@mui/material'
import { QueryState } from './QueryState'

export function DataTable<T extends { id: string }>({ rows, columns, total, page, pageSize = 20, onPage, pending, error, retry, empty = 'No records match these filters.' }: {
  rows: T[]; columns: { label: string; render: (row: T) => ReactNode }[]; total: number; page: number; pageSize?: number; onPage: (page: number) => void
  pending: boolean; error: Error | null; retry: () => unknown; empty?: string
}) {
  return <Paper variant="outlined" sx={{ borderRadius: 3, overflow: 'hidden' }}>
    <QueryState pending={pending} error={error} retry={retry} />
    {!pending && !error && <>
      <TableContainer sx={{ overflowX: 'auto' }}><Table><TableHead><TableRow>{columns.map(column => <TableCell key={column.label}>{column.label}</TableCell>)}</TableRow></TableHead>
        <TableBody>{rows.map(row => <TableRow key={row.id} hover>{columns.map(column => <TableCell key={column.label}>{column.render(row)}</TableCell>)}</TableRow>)}</TableBody>
      </Table></TableContainer>
      {!rows.length && <Alert severity="info" sx={{ m: 2.5 }}>{empty}</Alert>}
      <TablePagination component="div" sx={{ borderTop: '1px solid', borderColor: 'divider' }} count={total} page={page - 1} rowsPerPage={pageSize} rowsPerPageOptions={[pageSize]} onPageChange={(_, next) => onPage(next + 1)} />
    </>}
  </Paper>
}
