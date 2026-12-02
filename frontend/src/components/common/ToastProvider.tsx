import { createContext, useCallback, useContext, useMemo, useState, type ReactNode } from 'react'
import { Alert, Snackbar, type AlertColor } from '@mui/material'

export interface ToastContextValue {
  showToast: (message: string, severity?: AlertColor) => void
  success: (message: string) => void
  info: (message: string) => void
  warning: (message: string) => void
  error: (message: string) => void
}

const noopToast: ToastContextValue = {
  showToast: () => {},
  success: () => {},
  info: () => {},
  warning: () => {},
  error: () => {},
}

const ToastContext = createContext<ToastContextValue>(noopToast)

export function ToastProvider({ children }: { children: ReactNode }) {
  const [state, setState] = useState<{ open: boolean; message: string; severity: AlertColor; key: number }>({
    open: false,
    message: '',
    severity: 'success',
    key: 0,
  })

  const showToast = useCallback((message: string, severity: AlertColor = 'success') => {
    setState({ open: true, message, severity, key: Date.now() })
  }, [])

  const value = useMemo<ToastContextValue>(
    () => ({
      showToast,
      success: (message: string) => showToast(message, 'success'),
      info: (message: string) => showToast(message, 'info'),
      warning: (message: string) => showToast(message, 'warning'),
      error: (message: string) => showToast(message, 'error'),
    }),
    [showToast],
  )

  return (
    <ToastContext.Provider value={value}>
      {children}
      <Snackbar
        key={state.key}
        open={state.open}
        autoHideDuration={4000}
        onClose={(_, reason) => {
          if (reason === 'clickaway') return
          setState((prev) => ({ ...prev, open: false }))
        }}
        anchorOrigin={{ vertical: 'bottom', horizontal: 'right' }}
        sx={{ mb: { xs: 1, sm: 2 }, mr: { xs: 1, sm: 2 } }}
      >
        <Alert
          onClose={() => setState((prev) => ({ ...prev, open: false }))}
          severity={state.severity}
          variant="filled"
          elevation={6}
          sx={{
            width: '100%',
            maxWidth: 460,
            fontWeight: 600,
            fontSize: '0.9375rem',
            borderRadius: 2.5,
            alignItems: 'center',
            '& .MuiAlert-action .MuiIconButton-root': {
              minWidth: 44,
              minHeight: 44,
            },
          }}
        >
          {state.message}
        </Alert>
      </Snackbar>
    </ToastContext.Provider>
  )
}

export function useToast(): ToastContextValue {
  return useContext(ToastContext)
}
