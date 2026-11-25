import { useState } from 'react'
import {
  Alert,
  Button,
  Chip,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
  MenuItem,
  Paper,
  Stack,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  TextField,
} from '@mui/material'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Link, useOutletContext } from 'react-router-dom'
import { api, type CurrentUser } from '../../services/api/client'
import type { Page, Patient } from '../../services/api/types'
import { PageTitle, QueryState } from '../../components/common/QueryState'
import { useTranslation } from 'react-i18next'
import {
  useDebouncedValue,
  validateVnBirthDate,
  validateVnPhone,
  vnTodayIso,
} from '../../utils/vnMedicalValidation'

const empty = { full_name: '', date_of_birth: '', sex: 'UNKNOWN', phone: '', address: '' }

export function PatientsPage() {
  const { t } = useTranslation(['patient', 'common'])
  const me = useOutletContext<CurrentUser>()
  const canWritePatient = me.permissions.includes('patients.write')
  const [search, setSearch] = useState('')
  const [page, setPage] = useState(1)
  const [open, setOpen] = useState(false)
  const [form, setForm] = useState(empty)
  const client = useQueryClient()
  const debouncedSearch = useDebouncedValue(search.trim(), 300)
  const dobError = form.date_of_birth ? validateVnBirthDate(form.date_of_birth) : ''
  const phoneError = validateVnPhone(form.phone)

  const patients = useQuery({
    queryKey: ['patients', debouncedSearch, page],
    queryFn: () =>
      api<Page<Patient>>('/patients/lookup', {
        method: 'POST',
        body: JSON.stringify({ q: debouncedSearch, page, page_size: 20 }),
      }),
  })

  const create = useMutation({
    mutationFn: () => api<Patient>('/patients', { method: 'POST', body: JSON.stringify(form) }),
    onSuccess: () => {
      setOpen(false)
      setForm(empty)
      void client.invalidateQueries({ queryKey: ['patients'] })
    },
  })

  return (
    <>
      <PageTitle title={t('title')} subtitle={t('subtitle')} />
      <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2} sx={{ mb: 3 }}>
        <TextField
          label={t('searchLabel')}
          size="small"
          autoComplete="off"
          spellCheck={false}
          value={search}
          onChange={(e) => {
            setSearch(e.target.value)
            setPage(1)
          }}
          sx={{ flex: 1 }}
        />
        {canWritePatient && (
          <Button
            variant="contained"
            onClick={() => {
              create.reset()
              setOpen(true)
            }}
          >
            {t('newPatient')}
          </Button>
        )}
      </Stack>

      {create.isSuccess && (
        <Alert severity="success" sx={{ mb: 2 }} role="status" aria-live="polite">
          {t('createdSuccess')}
        </Alert>
      )}

      <QueryState pending={patients.isPending} error={patients.error} retry={patients.refetch} />

      {patients.data && (
        <Paper variant="outlined">
          <TableContainer>
            <Table>
              <TableHead>
                <TableRow>
                  <TableCell>{t('table.patient')}</TableCell>
                  <TableCell>{t('table.code')}</TableCell>
                  <TableCell>{t('table.dob')}</TableCell>
                  <TableCell>{t('table.status')}</TableCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {patients.data.items.map((patient) => (
                  <TableRow key={patient.id} hover>
                    <TableCell>
                      <Button component={Link} to={'/staff/patients/' + patient.id} sx={{ justifyContent: 'flex-start', px: 1, mx: -1 }}>
                        {patient.full_name}
                      </Button>
                    </TableCell>
                    <TableCell>{patient.code}</TableCell>
                    <TableCell>{patient.date_of_birth}</TableCell>
                    <TableCell>
                      <Chip
                        size="small"
                        color={patient.is_active ? 'success' : 'default'}
                        label={patient.is_active ? t('status.active') : t('status.inactive')}
                      />
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </TableContainer>
          {!patients.data.items.length && (
            <Alert severity="info" sx={{ m: 2 }}>
              {t('noPatients')}
            </Alert>
          )}
          <Stack direction="row" spacing={2} sx={{ p: 2, justifyContent: 'flex-end' }}>
            <Button variant="outlined" size="small" disabled={page === 1} onClick={() => setPage(page - 1)}>
              {t('previous')}
            </Button>
            <Button variant="outlined" size="small" disabled={page * 20 >= patients.data.total} onClick={() => setPage(page + 1)}>
              {t('next')}
            </Button>
          </Stack>
        </Paper>
      )}

      <Dialog open={open} onClose={() => !create.isPending && setOpen(false)} fullWidth maxWidth="sm">
        <DialogTitle>{t('newPatient')}</DialogTitle>
        <form
          onSubmit={(e) => {
            e.preventDefault()
            create.mutate()
          }}
        >
          <DialogContent>
            <Stack spacing={2.25} sx={{ pt: 1 }}>
              <TextField
                label={t('form.fullName')}
                autoComplete="name"
                required
                slotProps={{ htmlInput: { maxLength: 150 } }}
                value={form.full_name}
                onChange={(e) => setForm({ ...form, full_name: e.target.value })}
              />
              <TextField
                label={t('table.dob')}
                type="date"
                required
                error={Boolean(dobError)}
                helperText={dobError || undefined}
                slotProps={{
                  inputLabel: { shrink: true },
                  htmlInput: { min: '1900-01-01', max: vnTodayIso() },
                }}
                value={form.date_of_birth}
                onChange={(e) => setForm({ ...form, date_of_birth: e.target.value })}
              />
              <TextField
                select
                label={t('form.sex')}
                value={form.sex}
                onChange={(e) => setForm({ ...form, sex: e.target.value })}
              >
                {['UNKNOWN', 'FEMALE', 'MALE', 'OTHER'].map((sex) => (
                  <MenuItem key={sex} value={sex}>
                    {t(`sex.${sex}`)}
                  </MenuItem>
                ))}
              </TextField>
              <TextField
                label={t('form.phone')}
                type="tel"
                autoComplete="tel"
                error={Boolean(phoneError)}
                helperText={phoneError || undefined}
                slotProps={{ htmlInput: { inputMode: 'tel' } }}
                value={form.phone}
                onChange={(e) => setForm({ ...form, phone: e.target.value })}
              />
              <TextField
                label={t('form.address')}
                autoComplete="street-address"
                value={form.address}
                onChange={(e) => setForm({ ...form, address: e.target.value })}
              />
              {create.isError && <Alert severity="error">{create.error.message}</Alert>}
            </Stack>
          </DialogContent>
          <DialogActions>
            <Button type="button" disabled={create.isPending} onClick={() => setOpen(false)}>
              {t('common:cancel', { defaultValue: 'Hủy' })}
            </Button>
            <Button variant="contained" type="submit" disabled={create.isPending || Boolean(dobError) || Boolean(phoneError)}>
              {t('form.create')}
            </Button>
          </DialogActions>
        </form>
      </Dialog>
    </>
  )
}
