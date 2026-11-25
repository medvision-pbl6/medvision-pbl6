import { Chip } from '@mui/material'
import { useWorkflowI18n } from '../../utils/workflowI18n'

export function StatusChip({ status }: { status: string }) {
  const { status: translateStatus } = useWorkflowI18n()
  const color = ['RELEASED', 'COMPLETED', 'SIGNED', 'PAID', 'DISPENSED', 'VERIFIED', 'ADMITTED'].includes(status)
    ? 'success'
    : ['FAILED', 'REJECTED', 'CANCELLED', 'NO_SHOW'].includes(status)
      ? 'error'
      : ['NEED_MORE_DATA', 'URGENT', 'UPLOADING'].includes(status)
        ? 'warning'
        : ['AI_PROCESSING', 'HERMES_PROCESSING', 'PROCESSING', 'DOCTOR_REVIEWING', 'IN_CONSULTATION', 'CALLED', 'IN_PROGRESS'].includes(status)
          ? 'info'
          : ['READY_FOR_REVIEW', 'AI_COMPLETED', 'REVIEWED', 'INGESTED', 'QUEUED', 'WAITING', 'READY'].includes(status)
            ? 'primary'
            : 'default'
  return <Chip size="small" label={translateStatus(status)} color={color} sx={{ fontWeight: 600 }} />
}
