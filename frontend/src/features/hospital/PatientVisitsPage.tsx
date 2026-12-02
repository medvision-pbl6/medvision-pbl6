import { useState } from 'react'
import { useMutation, useQuery } from '@tanstack/react-query'
import {
  Alert,
  Box,
  Button,
  Card,
  CardContent,
  Chip,
  Paper,
  Stack,
  Typography,
} from '@mui/material'
import { Link } from 'react-router-dom'
import { api } from '../../services/api/client'
import { Encounter } from './types'
import { QueryState } from '../../components/common/QueryState'
import { IconUser } from '../../components/common/MedicalIcons'
import { ErrorLine, StateBadge } from './hospitalShared'

export function PatientVisitsPage() {
  const [selectedId, setSelectedId] = useState<string>('')
  const query = useQuery({
    queryKey: ['patient-visits'],
    queryFn: () => api<Encounter[]>('/patient/visits'),
  })
  const detail = useQuery({
    queryKey: ['patient-visit-detail', selectedId],
    queryFn: () => api<Encounter>('/encounters/' + selectedId),
    enabled: !!selectedId,
  })
  const downloadLabFile = useMutation({
    mutationFn: async (att: { id: string; title: string; mime_type: string }) => {
      const content = await api<ArrayBuffer>('/diagnostic-attachments/' + att.id + '/file', {}, true, 'binary')
      const url = URL.createObjectURL(new Blob([content], { type: att.mime_type }))
      const anchor = document.createElement('a')
      anchor.href = url
      anchor.download = att.title
      anchor.click()
      URL.revokeObjectURL(url)
    },
  })

  return (
    <Stack spacing={3}>
      <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
        <Box
          sx={{
            width: 44,
            height: 44,
            borderRadius: 3,
            bgcolor: 'rgba(36, 120, 207, 0.1)',
            color: 'primary.main',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
          }}
        >
          <IconUser sx={{ fontSize: 24 }} />
        </Box>
        <Box>
          <Typography variant="h4" component="h1" sx={{ fontWeight: 800, color: 'primary.dark' }}>
            Lịch sử các lần khám của tôi
          </Typography>
          <Typography variant="body2" color="text.secondary">
            Danh sách tất cả các đợt khám bệnh, kết quả xét nghiệm, đơn thuốc và chi phí tại bệnh viện MedVision.
          </Typography>
        </Box>
      </Box>

      <ErrorLine error={downloadLabFile.error} />
      <QueryState
        pending={query.isPending}
        error={query.error instanceof Error ? query.error : null}
        retry={() => query.refetch()}
      />

      <Stack spacing={2}>
        {!query.isPending && !query.isError && query.data?.length === 0 && (
          <Alert severity="info" sx={{ borderRadius: 2 }}>
            Bạn chưa có lần khám nào được ghi nhận trên hệ thống.
          </Alert>
        )}

        {query.data?.map((visit) => {
          const isOpen = selectedId === visit.id
          return (
            <Card key={visit.id} sx={{ borderRadius: 3, border: '1px solid', borderColor: isOpen ? 'primary.main' : 'divider' }}>
              <CardContent sx={{ p: 2.5 }}>
                <Stack spacing={2}>
                  <Stack
                    direction={{ xs: 'column', sm: 'row' }}
                    spacing={2}
                    sx={{ alignItems: { sm: 'center' }, justifyContent: 'space-between' }}
                  >
                    <Box>
                      <Stack direction="row" spacing={1} useFlexGap sx={{ alignItems: 'center', flexWrap: 'wrap' }}>
                        <Typography variant="h6" sx={{ fontWeight: 800, color: 'primary.dark' }}>
                          {visit.code}
                        </Typography>
                        {visit.created_at && (
                          <Chip
                            size="small"
                            variant="outlined"
                            label={new Date(visit.created_at).toLocaleString('vi-VN')}
                            sx={{ fontVariantNumeric: 'tabular-nums' }}
                          />
                        )}
                      </Stack>
                      <Typography variant="body2" color="text.secondary" sx={{ mt: 0.5 }}>
                        Lý do khám: <b>{visit.reason_for_visit}</b>
                        {visit.department_name ? ` · Khoa: ${visit.department_name}` : ''}
                        {visit.attending_doctor_name ? ` · BS phụ trách: ${visit.attending_doctor_name}` : ''}
                      </Typography>
                    </Box>
                    <Stack direction="row" spacing={1.5} sx={{ alignItems: 'center' }}>
                      <StateBadge value={visit.status} />
                      <Button
                        size="small"
                        variant={isOpen ? 'contained' : 'outlined'}
                        onClick={() => setSelectedId(isOpen ? '' : visit.id)}
                        sx={{ fontWeight: 700 }}
                      >
                        {isOpen ? 'Thu gọn' : 'Xem chi tiết & Đơn thuốc'}
                      </Button>
                    </Stack>
                  </Stack>

                  {isOpen && (
                    <QueryState
                      pending={detail.isPending}
                      error={detail.error instanceof Error ? detail.error : null}
                      retry={() => detail.refetch()}
                    />
                  )}

                  {isOpen && detail.data && (
                    <Box sx={{ pt: 2, borderTop: '1px dashed', borderColor: 'divider' }}>
                      <Stack spacing={2}>
                        {/* Diagnoses */}
                        <Box>
                          <Typography variant="subtitle2" sx={{ fontWeight: 800, color: 'primary.dark', mb: 0.5 }}>
                            Chẩn đoán của bác sĩ
                          </Typography>
                          {detail.data.diagnoses?.length ? (
                            detail.data.diagnoses.map((d) => (
                              <Typography key={d.id} variant="body2">
                                • {d.code ? `[${d.code}] ` : ''}
                                <b>{d.name}</b>
                                {d.notes ? ` — ${d.notes}` : ''}
                              </Typography>
                            ))
                          ) : (
                            <Typography variant="body2" color="text.secondary">
                              Chưa có chẩn đoán xác định.
                            </Typography>
                          )}
                        </Box>

                        {/* Diagnostic Results */}
                        <Box>
                          <Typography variant="subtitle2" sx={{ fontWeight: 800, color: 'primary.dark', mb: 0.5 }}>
                            Kết quả xét nghiệm & Cận lâm sàng
                          </Typography>
                          {detail.data.diagnostic_items?.length ? (
                            <Stack spacing={1}>
                              {detail.data.diagnostic_items.map((di) => (
                                <Paper key={di.id} elevation={0} sx={{ p: 1.5, bgcolor: 'background.default', borderRadius: 2 }}>
                                  <Stack direction={{ xs: 'column', sm: 'row' }} sx={{ justifyContent: 'space-between', gap: 1 }}>
                                    <Typography variant="body2" sx={{ fontWeight: 700 }}>
                                      {di.service.name_vi}
                                    </Typography>
                                    {di.result ? (
                                      <Typography variant="body2" color="success.main" sx={{ fontWeight: 700 }}>
                                        Kết quả: {di.result.value} {di.result.unit}
                                        {di.result.reference_range ? ` (Tham chiếu: ${di.result.reference_range})` : ''}
                                      </Typography>
                                    ) : (
                                      <StateBadge value={di.status} />
                                    )}
                                  </Stack>
                                  {di.attachments && di.attachments.length > 0 && (
                                    <Stack direction="row" spacing={1} useFlexGap sx={{ mt: 1, flexWrap: 'wrap' }}>
                                      {di.attachments.map((att) => (
                                        <Button
                                          key={att.id}
                                          size="small"
                                          variant="outlined"
                                          disabled={downloadLabFile.isPending}
                                          onClick={() => downloadLabFile.mutate(att)}
                                        >
                                          Tải tệp XN: {att.title}
                                        </Button>
                                      ))}
                                    </Stack>
                                  )}
                                </Paper>
                              ))}
                            </Stack>
                          ) : (
                            <Typography variant="body2" color="text.secondary">
                              Không có chỉ định cận lâm sàng trong lượt khám này.
                            </Typography>
                          )}
                        </Box>

                        {/* Released Radiology Reports */}
                        {detail.data.studies && detail.data.studies.some((st) => st.report_version?.released_at) && (
                          <Box>
                            <Typography variant="subtitle2" sx={{ fontWeight: 800, color: 'primary.dark', mb: 0.5 }}>
                              Báo cáo Chẩn đoán hình ảnh đã phát hành
                            </Typography>
                            <Stack spacing={1}>
                              {detail.data.studies
                                .filter((st) => st.report_version?.released_at)
                                .map((st) => (
                                  <Paper key={st.id} elevation={0} sx={{ p: 1.5, bgcolor: 'background.default', borderRadius: 2 }}>
                                    <Stack direction={{ xs: 'column', sm: 'row' }} sx={{ justifyContent: 'space-between', alignItems: { sm: 'center' }, gap: 1 }}>
                                      <Typography variant="body2" sx={{ fontWeight: 700 }}>
                                        {st.code} · {st.description}
                                      </Typography>
                                      {st.report_version && (
                                        <Button
                                          component={Link}
                                          to={'/patient/reports/' + st.report_version.id}
                                          size="small"
                                          variant="outlined"
                                        >
                                          Mở chi tiết báo cáo
                                        </Button>
                                      )}
                                    </Stack>
                                    {st.report_version?.content && (
                                      <Typography variant="body2" sx={{ mt: 1, whiteSpace: 'pre-wrap' }}>
                                        {st.report_version.content}
                                      </Typography>
                                    )}
                                  </Paper>
                                ))}
                            </Stack>
                          </Box>
                        )}

                        {/* Prescriptions & Care Instructions */}
                        <Box>
                          <Typography variant="subtitle2" sx={{ fontWeight: 800, color: 'primary.dark', mb: 0.5 }}>
                            Đơn thuốc & Hướng dẫn điều trị
                          </Typography>
                          {detail.data.prescription_items?.length ? (
                            <Stack spacing={1}>
                              {detail.data.prescription_items.map((med) => (
                                <Paper key={med.id} elevation={0} sx={{ p: 1.5, bgcolor: 'background.default', borderRadius: 2 }}>
                                  <Typography variant="body2" sx={{ fontWeight: 700 }}>
                                    {med.medication} {med.strength} — Số lượng: {med.quantity} {med.form || ''}
                                  </Typography>
                                  <Typography variant="caption" color="text.secondary">
                                    Liều dùng: {med.dose} · {med.frequency} · {med.duration}
                                    {med.instructions ? ` · Hướng dẫn: ${med.instructions}` : ''}
                                  </Typography>
                                </Paper>
                              ))}
                            </Stack>
                          ) : (
                            <Typography variant="body2" color="text.secondary">
                              Không có đơn thuốc.
                            </Typography>
                          )}
                          {detail.data.care_instruction && (
                            <Alert severity="info" sx={{ mt: 1, borderRadius: 2 }}>
                              {detail.data.care_instruction.activity_advice && (
                                <div><b>Chế độ sinh hoạt:</b> {detail.data.care_instruction.activity_advice}</div>
                              )}
                              {detail.data.care_instruction.diet_advice && (
                                <div><b>Dinh dưỡng:</b> {detail.data.care_instruction.diet_advice}</div>
                              )}
                              {detail.data.care_instruction.follow_up && (
                                <div><b>Hẹn tái khám:</b> {detail.data.care_instruction.follow_up}</div>
                              )}
                              {detail.data.care_instruction.warning_signs && (
                                <div><b>Dấu hiệu cần tái khám ngay:</b> {detail.data.care_instruction.warning_signs}</div>
                              )}
                            </Alert>
                          )}
                        </Box>

                        {/* Invoice Summary */}
                        {detail.data.invoice && (
                          <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', pt: 1 }}>
                            <Typography variant="body2" color="text.secondary">
                              Chi phí khám & CLS: <b>{Number(detail.data.invoice.total).toLocaleString('vi-VN')} ₫</b>
                            </Typography>
                            <StateBadge value={detail.data.invoice.status} />
                          </Box>
                        )}
                      </Stack>
                    </Box>
                  )}
                </Stack>
              </CardContent>
            </Card>
          )
        })}
      </Stack>
    </Stack>
  )
}
