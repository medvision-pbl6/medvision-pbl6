import type { ReactNode } from 'react'
import { Alert, Button, Dialog, DialogActions, DialogContent, DialogTitle } from '@mui/material'
export function ConfirmDialog({ open, title, children, confirmLabel, pending, error, onClose, onConfirm }: {
  open: boolean; title: string; children: ReactNode; confirmLabel: string; pending: boolean; error?: Error | null; onClose: () => void; onConfirm: () => void
}) {
  return <Dialog open={open} onClose={() => !pending && onClose()} fullWidth maxWidth="sm">
    <DialogTitle sx={{ fontWeight: 700 }}>{title}</DialogTitle><DialogContent>{children}{error && <Alert severity="error" role="alert" sx={{ mt: 2 }}>{error.message}</Alert>}</DialogContent>
    <DialogActions sx={{ px: 3, pb: 2.5, gap: 1 }}><Button disabled={pending} onClick={onClose}>Cancel</Button><Button variant="contained" aria-busy={pending} disabled={pending} onClick={onConfirm}>{pending ? 'Saving…' : confirmLabel}</Button></DialogActions>
  </Dialog>
}
