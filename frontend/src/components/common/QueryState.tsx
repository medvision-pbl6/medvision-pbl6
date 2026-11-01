import { Alert, Box, Button, CircularProgress, Typography } from '@mui/material'
import { useTranslation } from 'react-i18next'
import { ApiError } from '../../services/api/client'
import { useWorkflowI18n } from '../../utils/workflowI18n'

export function QueryState({ pending, error, retry }: { pending: boolean; error: Error | null; retry: () => unknown }) {
  const { t } = useTranslation('common')
  const { error: translateError } = useWorkflowI18n()
  if (pending) return <Box sx={{ p: 5 }}><CircularProgress aria-label={t('loading')} /></Box>
  if (error) {
    const translated = error instanceof ApiError && error.code ? translateError(error.code) : ''
    const message = error instanceof ApiError && error.code
      ? (translated && translated !== error.code.replaceAll('_', ' ')
          ? `${translated} (${error.message} · ${error.code.replaceAll('_', ' ')})`
          : `${error.message} (${error.code.replaceAll('_', ' ')})`)
      : error.message
    return <Alert severity="error" action={<Button onClick={retry}>{t('retry')}</Button>}>{message}</Alert>
  }
  return null
}
export function PageTitle({ title, subtitle }: { title: string; subtitle?: string }) {
  return <Box sx={{ mb: 3 }}><Typography variant="h4" sx={{ fontWeight: 700 }}>{title}</Typography>
    {subtitle && <Typography color="text.secondary" sx={{ mt: 1 }}>{subtitle}</Typography>}</Box>
}
