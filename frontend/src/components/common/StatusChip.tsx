import { Chip } from '@mui/material'
export function StatusChip({ status }: { status: string }) {
  const color = ['RELEASED', 'COMPLETED', 'SIGNED'].includes(status) ? 'success' : ['FAILED', 'REJECTED'].includes(status) ? 'error' : ['NEED_MORE_DATA', 'URGENT'].includes(status) ? 'warning' : 'default'
  return <Chip size="small" label={status.replaceAll('_', ' ')} color={color} />
}
