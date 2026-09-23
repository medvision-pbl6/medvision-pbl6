import { Chip } from '@mui/material'
import { useWorkflowI18n } from '../../utils/workflowI18n'
export function StatusChip({ status }: { status: string }) {
  const { status: translateStatus } = useWorkflowI18n()
  const color = ['RELEASED', 'COMPLETED', 'SIGNED'].includes(status) ? 'success' : ['FAILED', 'REJECTED'].includes(status) ? 'error' : ['NEED_MORE_DATA', 'URGENT'].includes(status) ? 'warning' : 'default'
  return <Chip size="small" label={translateStatus(status)} color={color} />
}
