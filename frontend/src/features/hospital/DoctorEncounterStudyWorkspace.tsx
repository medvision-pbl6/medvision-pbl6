import { useEffect } from 'react'
import { Box, Button, Chip, Paper, Stack, Typography } from '@mui/material'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { api } from '../../services/api/client'
import type { Study } from '../../services/api/types'
import { QueryState } from '../../components/common/QueryState'
import { DicomPanel } from '../imaging/DicomPanel'
import { AnalysisPanel } from '../studies/AnalysisPanel'
import { ReviewPanel } from '../studies/ReviewPanel'
import { ReportsPanel } from '../studies/ReportsPanel'
import { useStatusI18n } from '../../utils/statusI18n'

export function DoctorEncounterStudyWorkspace({
  studyId,
  encounterId,
  doctorId,
}: {
  studyId: string
  encounterId: string
  doctorId: string
}) {
  const statusI18n = useStatusI18n()
  const cache = useQueryClient()
  const study = useQuery({
    queryKey: ['study', studyId, false],
    queryFn: () => api<Study>('/studies/' + studyId),
    refetchInterval: 5000,
  })

  useEffect(() => {
    if (study.data?.status) {
      void cache.invalidateQueries({ queryKey: ['encounter', encounterId] })
    }
  }, [study.data?.status, encounterId, cache])

  return (
    <Paper
      variant="outlined"
      sx={{
        p: { xs: 2, sm: 2.5 },
        mt: 1.5,
        borderRadius: 3,
        bgcolor: 'rgba(248, 251, 254, 0.9)',
        borderColor: 'primary.light',
      }}
    >
      <QueryState pending={study.isPending} error={study.error} retry={study.refetch} />
      {study.data && (
        <Stack spacing={2}>
          <Stack
            direction={{ xs: 'column', sm: 'row' }}
            spacing={1.5}
            sx={{ alignItems: { sm: 'center' }, justifyContent: 'space-between' }}
          >
            <Box>
              <Stack direction="row" spacing={1} sx={{ alignItems: 'center', flexWrap: 'wrap', gap: 0.75 }}>
                <Typography variant="subtitle1" sx={{ fontWeight: 800, color: 'primary.dark' }}>
                  Bàn đọc phim X-quang, AI Vision E2 & Hermes: {study.data.code}
                </Typography>
                <Chip size="small" color="primary" label={statusI18n(study.data.status)} sx={{ fontWeight: 700 }} />
                {study.data.performed_by_name && (
                  <Chip size="small" variant="outlined" label={`KTV chụp: ${study.data.performed_by_name}`} />
                )}
              </Stack>
              <Typography variant="caption" color="text.secondary">
                Tích hợp trực tiếp trong hồ sơ khám: Bác sĩ xem ảnh DICOM, chạy AI Vision E2 + Hermes 2 lượt, duyệt 14 nhãn AI và ký phát hành báo cáo ngay tại đây.
              </Typography>
            </Box>
            <Button
              component={Link}
              to={`/doctor/studies/${studyId}/viewer?encounter=${encounterId}`}
              variant="contained"
              size="small"
              sx={{ fontWeight: 700, whiteSpace: 'nowrap' }}
            >
              Mở trình xem DICOM & Grad-CAM
            </Button>
          </Stack>

          <DicomPanel id={studyId} editable={false} />
          <AnalysisPanel
            id={studyId}
            status={study.data.status}
            canQueue={true}
            canReview={true}
            isDoctor={true}
          />
          <ReviewPanel id={studyId} status={study.data.status} doctorId={doctorId} />
          <ReportsPanel
            id={studyId}
            status={study.data.status}
            canWrite={true}
            onChanged={() => void cache.invalidateQueries({ queryKey: ['encounter', encounterId] })}
          />
        </Stack>
      )}
    </Paper>
  )
}
