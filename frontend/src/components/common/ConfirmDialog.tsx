import type { ReactNode } from 'react'
import { Alert, Button, Dialog, DialogActions, DialogContent, DialogTitle } from '@mui/material'
import { useTranslation } from 'react-i18next'

export function ConfirmDialog({
  open,
  title,
  children,
  confirmLabel,
  cancelLabel,
  confirmColor = 'primary',
  pending,
  error,
  onClose,
  onConfirm,
}: {
  open: boolean
  title: string
  children: ReactNode
  confirmLabel: string
  cancelLabel?: string
  confirmColor?: 'primary' | 'error' | 'warning' | 'success'
  pending: boolean
  error?: Error | null
  onClose: () => void
  onConfirm: () => void
}) {
  const { i18n } = useTranslation()
  const isEn = i18n.language?.startsWith('en')
  return (
    <Dialog open={open} onClose={() => !pending && onClose()} fullWidth maxWidth="sm">
      <DialogTitle sx={{ fontWeight: 700 }}>{title}</DialogTitle>
      <DialogContent>
        {children}
        {error && (
          <Alert severity="error" role="alert" sx={{ mt: 2 }}>
            {error.message}
          </Alert>
        )}
      </DialogContent>
      <DialogActions sx={{ px: 3, pb: 2.5, gap: 1 }}>
        <Button disabled={pending} onClick={onClose} sx={{ minHeight: 44 }}>
          {cancelLabel ?? (isEn ? 'Cancel' : 'Hủy')}
        </Button>
        <Button
          variant="contained"
          color={confirmColor}
          aria-busy={pending}
          disabled={pending}
          onClick={onConfirm}
          sx={{ minHeight: 44 }}
        >
          {pending ? (isEn ? 'Saving…' : 'Đang xử lý…') : confirmLabel}
        </Button>
      </DialogActions>
    </Dialog>
  )
}
