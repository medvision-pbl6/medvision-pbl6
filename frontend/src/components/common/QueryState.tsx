import { Alert, Box, Button, Skeleton, Stack, Typography } from '@mui/material'
import { useTranslation } from 'react-i18next'
import { ApiError } from '../../services/api/client'
import { useWorkflowI18n } from '../../utils/workflowI18n'

export function QueryState({ pending, error, retry }: { pending: boolean; error: Error | null; retry: () => unknown }) {
  const { t } = useTranslation('common')
  const { error: translateError } = useWorkflowI18n()
  if (pending) {
    return (
      <Stack spacing={1.5} role="status" aria-busy="true" aria-label={t('loading')} sx={{ py: 2.5, px: 2 }}>
        <Skeleton variant="rounded" height={28} width="38%" />
        <Skeleton variant="rounded" height={52} />
        <Skeleton variant="rounded" height={52} width="92%" />
      </Stack>
    )
  }
  if (error) {
    const translated = error instanceof ApiError && error.code ? translateError(error.code) : ''
    const message = error instanceof ApiError && error.code
      ? (translated && translated !== error.code.replaceAll('_', ' ')
          ? `${translated} (${error.message} · ${error.code.replaceAll('_', ' ')})`
          : `${error.message} (${error.code.replaceAll('_', ' ')})`)
      : error.message
    return <Alert severity="error" role="alert" action={<Button onClick={retry}>{t('retry')}</Button>}>{message}</Alert>
  }
  return null
}

export function PageTitle({ title, subtitle }: { title: string; subtitle?: string }) {
  return (
    <Box sx={{ mb: 3 }}>
      <Typography variant="h4" component="h1" sx={{ fontWeight: 800, color: 'primary.dark', letterSpacing: '-0.02em' }}>
        {title}
      </Typography>
      {subtitle && (
        <Typography color="text.secondary" sx={{ mt: 0.75, maxWidth: '72ch', lineHeight: 1.6 }}>
          {subtitle}
        </Typography>
      )}
    </Box>
  )
}
