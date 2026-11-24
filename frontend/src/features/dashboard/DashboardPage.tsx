import { useQueries } from '@tanstack/react-query'
import {
  Alert,
  Box,
  Button,
  Card,
  CardContent,
  Stack,
  Typography,
} from '@mui/material'
import { Link, useLocation, useOutletContext } from 'react-router-dom'
import { api, type CurrentUser } from '../../services/api/client'
import type { Page, Study } from '../../services/api/types'
import { PageTitle, QueryState } from '../../components/common/QueryState'
import { useTranslation } from 'react-i18next'
import {
  IconActivity,
  IconRadiology,
  IconReceipt,
  IconStethoscope,
  IconUser,
} from '../../components/common/MedicalIcons'

export function DashboardPage() {
  const { t } = useTranslation('dashboard')
  const me = useOutletContext<CurrentUser>()
  const role = useLocation().pathname.split('/')[1]

  const cards =
    role === 'doctor'
      ? [
          [t('cards.readyForReview'), 'READY_FOR_REVIEW'],
          [t('cards.reviewInProgress'), 'DOCTOR_REVIEWING'],
          [t('cards.reviewed'), 'REVIEWED'],
        ]
      : role === 'staff'
        ? [
            [t('cards.draftStudies'), 'DRAFT'],
            [t('cards.awaitingImages'), 'UPLOADING'],
            [t('cards.moreDataRequested'), 'NEED_MORE_DATA'],
          ]
        : [
            [t('cards.myStudies'), ''],
            [t('cards.releasedReports'), 'REPORTS'],
          ]

  const counts = useQueries({
    queries: cards.map(([, status]) => ({
      queryKey: ['dashboard', role, status],
      queryFn: () =>
        api<Page<Study>>(
          status === 'REPORTS'
            ? '/reports/released?page_size=1'
            : '/studies?page_size=1' +
                (role === 'patient' ? '&own=true' : '') +
                (status ? '&status=' + status : '')
        ),
      refetchInterval: 15000,
    })),
  })

  const error = counts.find((q) => q.error)?.error || null

  const getRoleIcon = () => {
    if (role === 'doctor') return <IconStethoscope sx={{ fontSize: 24 }} />
    if (role === 'staff') return <IconRadiology sx={{ fontSize: 24 }} />
    return <IconUser sx={{ fontSize: 24 }} />
  }

  return (
    <Stack spacing={3}>
      <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: 2 }}>
        <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
          <Box
            sx={{
              width: 46,
              height: 46,
              borderRadius: 3,
              bgcolor: 'rgba(36, 120, 207, 0.1)',
              color: 'primary.main',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
            }}
          >
            {getRoleIcon()}
          </Box>
          <Box>
            <PageTitle
              title={role === 'patient' ? t('titlePatient') : role === 'doctor' ? t('titleDoctor') : t('titleStaff')}
              subtitle={t('subtitle', { name: me.display_name })}
            />
          </Box>
        </Box>

        <Button
          variant="outlined"
          size="small"
          onClick={() => counts.forEach((q) => void q.refetch())}
          disabled={counts.some((q) => q.isFetching)}
          sx={{ borderRadius: 2, fontWeight: 700 }}
        >
          {t('refresh')}
        </Button>
      </Box>

      <QueryState
        pending={counts.some((q) => q.isPending)}
        error={error}
        retry={() => counts.forEach((q) => void q.refetch())}
      />

      {/* Bento Grid Metrics */}
      {!error && (
        <Box
          sx={{
            display: 'grid',
            gridTemplateColumns: { xs: '1fr', sm: 'repeat(2, 1fr)', md: `repeat(${cards.length}, 1fr)` },
            gap: 2.5,
          }}
        >
          {cards.map(([label, status], index) => {
            const countVal = counts[index].data?.total
            const isReports = status === 'REPORTS'
            const targetUrl = isReports
              ? '/patient/reports'
              : '/' + role + (role === 'doctor' ? '/worklist' : '/studies') + (status ? '?status=' + status : '')

            return (
              <Card
                key={label}
                sx={{
                  borderRadius: 3.5,
                  border: '1px solid',
                  borderColor: 'divider',
                  boxShadow: '0 8px 24px -4px rgba(18, 59, 93, 0.05)',
                  transition: 'transform 0.2s ease, box-shadow 0.2s ease',
                  '&:hover': {
                    transform: 'translateY(-2px)',
                    boxShadow: '0 12px 32px -4px rgba(18, 59, 93, 0.1)',
                  },
                }}
              >
                <CardContent sx={{ p: 3 }}>
                  <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', mb: 1.5 }}>
                    <Typography variant="body2" sx={{ fontWeight: 700, color: 'text.secondary' }}>
                      {label}
                    </Typography>
                    <Box
                      sx={{
                        width: 32,
                        height: 32,
                        borderRadius: 2,
                        bgcolor: 'background.default',
                        display: 'flex',
                        alignItems: 'center',
                        justifyContent: 'center',
                        color: 'primary.main',
                      }}
                    >
                      {isReports ? (
                        <IconReceipt sx={{ fontSize: 18 }} />
                      ) : role === 'doctor' ? (
                        <IconActivity sx={{ fontSize: 18 }} />
                      ) : (
                        <IconRadiology sx={{ fontSize: 18 }} />
                      )}
                    </Box>
                  </Box>

                  <Typography
                    variant="h3"
                    sx={{
                      fontWeight: 900,
                      color: 'primary.dark',
                      letterSpacing: -0.5,
                      fontVariantNumeric: 'tabular-nums',
                      my: 1.5,
                    }}
                  >
                    {countVal !== undefined ? countVal : t('noData', { defaultValue: '—' })}
                  </Typography>

                  <Button
                    component={Link}
                    to={targetUrl}
                    variant="text"
                    size="small"
                    sx={{ px: 0, fontWeight: 700, color: 'primary.main' }}
                  >
                    {isReports ? t('viewReports') : t('viewStudies')} →
                  </Button>
                </CardContent>
              </Card>
            )
          })}
        </Box>
      )}

      {/* Role Action Shortcuts */}
      <Stack direction="row" spacing={2} sx={{ pt: 1, flexWrap: 'wrap', gap: 1.5 }}>
        {role === 'staff' && (
          <>
            <Button
              variant="contained"
              component={Link}
              to="/staff/patients"
              sx={{ fontWeight: 700, borderRadius: 2 }}
            >
              {t('managePatients')}
            </Button>
            <Button
              variant="outlined"
              component={Link}
              to="/staff/studies/new"
              sx={{ fontWeight: 700, borderRadius: 2 }}
            >
              {t('createStudy')}
            </Button>
          </>
        )}
        {role === 'doctor' && (
          <Button
            variant="contained"
            component={Link}
            to="/doctor/worklist"
            sx={{ fontWeight: 700, borderRadius: 2 }}
          >
            {t('openWorklist')}
          </Button>
        )}
      </Stack>

      {role === 'patient' && (
        <Alert severity="info" sx={{ borderRadius: 2.5 }}>
          {t('patientAlert')}
        </Alert>
      )}
    </Stack>
  )
}
