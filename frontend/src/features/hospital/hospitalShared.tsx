import { Alert, Chip } from '@mui/material'
import { useTranslation } from 'react-i18next'
import { workflowLabel } from './labels'

export function StateBadge({ value }: { value: string }) {
  const { i18n } = useTranslation()
  const isSuccess = ['CALLED', 'READY', 'RESULTS_READY', 'VERIFIED', 'ADMITTED', 'DISPENSED', 'PAID'].includes(value)
  const isWarning = ['WAITING', 'REQUESTED', 'WAITING_CONSULTATION', 'WAITING_RECONSULTATION', 'PENDING'].includes(value)
  const isPrimary = ['IN_SERVICE', 'IN_PROGRESS', 'IN_CONSULTATION', 'PREPARING'].includes(value)

  return (
    <Chip
      size="small"
      label={workflowLabel(value, i18n.language)}
      color={isSuccess ? 'success' : isWarning ? 'warning' : isPrimary ? 'primary' : 'default'}
      sx={{
        fontWeight: 700,
        fontSize: '0.75rem',
        borderRadius: 1.5,
      }}
    />
  )
}

export function ErrorLine({ error }: { error: unknown }) {
  return error instanceof Error ? (
    <Alert severity="error" sx={{ borderRadius: 2 }}>
      {error.message}
    </Alert>
  ) : null
}
