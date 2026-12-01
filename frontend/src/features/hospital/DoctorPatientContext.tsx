import { useState } from 'react'
import { Alert, Box, Button, Card, CardContent, Chip, Divider, Grid, MenuItem, Paper, Stack, TextField, Typography } from '@mui/material'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { useTranslation } from 'react-i18next'
import { Link } from 'react-router-dom'
import { api } from '../../services/api/client'
import { workflowLabel } from './labels'
import { Encounter, PreviousEncounterSummary } from './types'

function formatDiagnosis(diag: unknown): string {
  if (!diag) return 'Chưa có chẩn đoán cuối'
  if (typeof diag === 'string') return diag
  if (typeof diag === 'object' && diag !== null) {
    const d = diag as { code?: string; name?: string; notes?: string }
    return `${d.code ? `[${d.code}] ` : ''}${d.name || d.notes || 'Chẩn đoán xác định'}`
  }
  return 'Chưa có chẩn đoán cuối'
}

export function DoctorPatientContext({
  encounter,
  onReusePrevious,
}: {
  encounter: Encounter
  onReusePrevious?: (prior: PreviousEncounterSummary) => void
}) {
  const { i18n } = useTranslation()
  const cache = useQueryClient()
  const patient = encounter.patient
  const [historyText, setHistoryText] = useState('')
  const [medName, setMedName] = useState('')
  const [medDose, setMedDose] = useState('')

  const previousList = encounter.previous_encounters || []
  const [compareOpen, setCompareOpen] = useState(previousList.length > 0)
  const [selectedPriorId, setSelectedPriorId] = useState(previousList[0]?.id || '')
  const activePrior = previousList.find((item) => item.id === selectedPriorId) || previousList[0] || null

  const addHistory = useMutation({
    mutationFn: () => api('/patients/' + patient?.id + '/history', { method: 'POST', body: JSON.stringify({ description: historyText.trim() }) }),
    onSuccess: () => {
      setHistoryText('')
      void cache.invalidateQueries({ queryKey: ['encounter', encounter.id] })
      if (patient?.id) void cache.invalidateQueries({ queryKey: ['patient', patient.id] })
    },
  })

  const addMedication = useMutation({
    mutationFn: () => api('/patients/' + patient?.id + '/medications', { method: 'POST', body: JSON.stringify({ name: medName.trim(), dose: medDose.trim() }) }),
    onSuccess: () => {
      setMedName('')
      setMedDose('')
      void cache.invalidateQueries({ queryKey: ['encounter', encounter.id] })
      if (patient?.id) void cache.invalidateQueries({ queryKey: ['patient', patient.id] })
    },
  })

  return (
    <Grid container spacing={2}>
      <Grid size={12}>
        <Paper variant="outlined" sx={{ p: 2, borderRadius: 2.5, bgcolor: 'rgba(14, 116, 144, 0.04)' }}>
          <Stack direction={{ xs: 'column', sm: 'row' }} spacing={1.5} sx={{ alignItems: { sm: 'center' }, justifyContent: 'space-between', flexWrap: 'wrap' }}>
            <Typography variant="subtitle2" sx={{ fontWeight: 800, color: 'primary.dark' }}>
              Chuỗi ký xác nhận & Trách nhiệm ca khám ({encounter.code})
            </Typography>
            <Stack direction="row" spacing={1} useFlexGap sx={{ flexWrap: 'wrap' }}>
              <Chip
                size="small"
                variant="outlined"
                label={`Lễ tân tiếp đón: ${encounter.registered_by_name || 'Chưa ghi nhận'}`}
              />
              <Chip
                size="small"
                color={encounter.attending_doctor_name ? 'primary' : 'default'}
                label={`Bác sĩ nhận ca: ${encounter.attending_doctor_name || 'Chưa nhận ca'}`}
              />
              {encounter.claimed_at && (
                <Chip
                  size="small"
                  variant="outlined"
                  label={`Giờ nhận ca: ${new Date(encounter.claimed_at).toLocaleString('vi-VN')}`}
                />
              )}
              {previousList.length > 0 && (
                <Chip size="small" color="warning" label={`Bệnh nhân tái khám (${previousList.length} lần trước)`} />
              )}
            </Stack>
          </Stack>
        </Paper>
      </Grid>

      <Grid size={{ xs: 12, lg: 5 }}>
        <Card sx={{ height: '100%' }}>
          <CardContent>
            <Typography variant="h6">Tóm tắt người bệnh</Typography>
            <Stack spacing={1} sx={{ mt: 2 }}>
              <Typography variant="h5">{patient?.full_name}</Typography>
              <Typography>Mã người bệnh: <b>{patient?.code}</b></Typography>
              <Typography>Ngày sinh: {patient?.date_of_birth || 'Chưa cập nhật'}</Typography>
              <Typography>Lý do khám: {encounter.reason_for_visit}</Typography>
              <Divider />
              <Typography sx={{ fontWeight: 700 }}>Tiền sử</Typography>
              {encounter.medical_history?.length
                ? encounter.medical_history.map((row, index) => (
                    <Typography key={index}>• {row.description || row.condition}{row.notes ? ` — ${row.notes}` : ''}</Typography>
                  ))
                : <Typography color="text.secondary">Chưa ghi nhận tiền sử.</Typography>}
              {patient?.id && (
                <Stack direction={{ xs: 'column', sm: 'row' }} spacing={1} sx={{ pt: 0.5 }}>
                  <TextField size="small" label="Thêm tiền sử bệnh nền" value={historyText} onChange={e => setHistoryText(e.target.value)} fullWidth />
                  <Button size="small" variant="outlined" disabled={!historyText.trim() || addHistory.isPending} onClick={() => addHistory.mutate()} sx={{ whiteSpace: 'nowrap', fontWeight: 700 }}>Thêm tiền sử</Button>
                </Stack>
              )}
              {addHistory.isError && <Alert severity="error">{addHistory.error.message}</Alert>}
              <Typography sx={{ fontWeight: 700, mt: 1 }}>Thuốc đang dùng</Typography>
              {encounter.current_medications?.length
                ? encounter.current_medications.map((row, index) => (
                    <Typography key={index}>• {row.name} {row.dose} {row.frequency}</Typography>
                  ))
                : <Typography color="text.secondary">Chưa ghi nhận thuốc đang dùng.</Typography>}
              {patient?.id && (
                <Stack direction={{ xs: 'column', sm: 'row' }} spacing={1} sx={{ pt: 0.5 }}>
                  <TextField size="small" label="Tên thuốc đang dùng" value={medName} onChange={e => setMedName(e.target.value)} sx={{ flex: 1.2 }} />
                  <TextField size="small" label="Liều dùng" value={medDose} onChange={e => setMedDose(e.target.value)} sx={{ flex: 1 }} />
                  <Button size="small" variant="outlined" disabled={!medName.trim() || !medDose.trim() || addMedication.isPending} onClick={() => addMedication.mutate()} sx={{ whiteSpace: 'nowrap', fontWeight: 700 }}>Thêm thuốc</Button>
                </Stack>
              )}
              {addMedication.isError && <Alert severity="error">{addMedication.error.message}</Alert>}
            </Stack>
          </CardContent>
        </Card>
      </Grid>

      <Grid size={{ xs: 12, lg: 7 }}>
        <Card sx={{ height: '100%' }}>
          <CardContent>
            <Typography variant="h6">Dòng thời gian ca khám</Typography>
            <Stack spacing={1.5} sx={{ mt: 2 }}>
              {encounter.events?.length
                ? encounter.events.map(event => (
                    <Stack key={event.id} direction={{ xs: 'column', md: 'row' }} spacing={2} sx={{ alignItems: { md: 'center' } }}>
                      <Typography color="text.secondary" sx={{ minWidth: 150 }}>{new Date(event.created_at).toLocaleString('vi-VN')}</Typography>
                      <Chip size="small" label={workflowLabel(event.to_state || event.to_status || '', i18n.language)} />
                      <Typography><b>{event.actor_name || 'Hệ thống'}</b>{(event.reason || event.note) ? ` — ${event.reason || event.note}` : ''}</Typography>
                    </Stack>
                  ))
                : <Typography color="text.secondary">Chưa có sự kiện.</Typography>}
            </Stack>
          </CardContent>
        </Card>
      </Grid>

      <Grid size={12}>
        <Card variant="outlined" sx={{ borderRadius: 3 }}>
          <CardContent>
            <Stack direction={{ xs: 'column', sm: 'row' }} spacing={1.5} sx={{ justifyContent: 'space-between', alignItems: { sm: 'center' }, mb: 2 }}>
              <Box>
                <Typography variant="h6" sx={{ fontWeight: 800, color: 'primary.dark' }}>
                  Lịch sử tái khám & Đối chiếu 2 bản song song ({previousList.length} lần trước)
                </Typography>
                <Typography variant="body2" color="text.secondary">
                  Chọn bất kỳ lần khám trước nào để đối chiếu trực tiếp kết quả X-quang, xét nghiệm, Hermes và chẩn đoán với ca hiện tại.
                </Typography>
              </Box>
              {previousList.length > 0 && (
                <Button
                  variant={compareOpen ? 'contained' : 'outlined'}
                  size="small"
                  onClick={() => setCompareOpen((v) => !v)}
                  sx={{ fontWeight: 700 }}
                >
                  {compareOpen ? 'Thu gọn đối chiếu 2 bản' : 'Mở đối chiếu 2 bản (Trước ↔ Hiện tại)'}
                </Button>
              )}
            </Stack>

            {previousList.length === 0 ? (
              <Typography color="text.secondary">Đây là lần khám đầu tiên của bệnh nhân (chưa có lịch sử tái khám).</Typography>
            ) : (
              <Stack spacing={2}>
                {compareOpen && activePrior && (
                  <Grid container spacing={2}>
                    <Grid size={{ xs: 12, md: 6 }}>
                      <Paper variant="outlined" sx={{ p: 2, borderRadius: 2.5, bgcolor: 'rgba(245, 158, 11, 0.04)', borderColor: 'warning.main', height: '100%' }}>
                        <Stack spacing={1.5}>
                          <Stack direction={{ xs: 'column', sm: 'row' }} spacing={1} sx={{ justifyContent: 'space-between', alignItems: { sm: 'center' } }}>
                            <Chip size="small" color="warning" label="BẢN KHÁM TRƯỚC (ĐỐI CHIẾU)" sx={{ fontWeight: 800 }} />
                            <TextField
                              select
                              size="small"
                              label="Chọn lần khám trước"
                              value={activePrior.id}
                              onChange={(e) => setSelectedPriorId(e.target.value)}
                              sx={{ minWidth: 220 }}
                            >
                              {previousList.map((item, idx) => (
                                <MenuItem key={item.id} value={item.id}>
                                  Lần trước #{idx + 1} · {item.code} ({item.created_at ? new Date(item.created_at).toLocaleDateString('vi-VN') : '—'})
                                </MenuItem>
                              ))}
                            </TextField>
                          </Stack>

                          <Typography variant="body2">
                            <b>Mã ca:</b> {activePrior.code} · <b>Bác sĩ khám:</b> {activePrior.attending_doctor_name || 'Chưa ghi nhận'}
                          </Typography>
                          <Typography variant="body2"><b>Lý do khám:</b> {activePrior.reason_for_visit}</Typography>
                          {activePrior.initial_symptoms && <Typography variant="body2"><b>Triệu chứng:</b> {activePrior.initial_symptoms}</Typography>}
                          {activePrior.vital_signs && <Typography variant="body2"><b>Sinh hiệu:</b> {activePrior.vital_signs}</Typography>}
                          <Typography variant="body2"><b>Chẩn đoán trước:</b> {formatDiagnosis(activePrior.final_diagnosis)}</Typography>
                          <Typography variant="body2"><b>Đơn thuốc trước:</b> {activePrior.medications?.length ? activePrior.medications.join(', ') : 'Không có'}</Typography>

                          {activePrior.diagnostic_items && activePrior.diagnostic_items.length > 0 && (
                            <Box>
                              <Typography variant="caption" sx={{ fontWeight: 800, color: 'text.secondary' }}>KẾT QUẢ CẬN LÂM SÀNG LẦN TRƯỚC:</Typography>
                              {activePrior.diagnostic_items.map((d) => (
                                <Typography key={d.id} variant="body2" sx={{ mt: 0.5 }}>
                                  • <b>{d.service_name}:</b> {d.value || workflowLabel(d.status, i18n.language)} {d.unit} {d.flag ? `[${d.flag}]` : ''}
                                  {d.verified_by_name ? ` (Ký: ${d.verified_by_name})` : ''}
                                </Typography>
                              ))}
                            </Box>
                          )}

                          {activePrior.studies && activePrior.studies.length > 0 && (
                            <Box>
                              <Typography variant="caption" sx={{ fontWeight: 800, color: 'text.secondary' }}>X-QUANG / AI / HERMES LẦN TRƯỚC:</Typography>
                              {activePrior.studies.map((st) => (
                                <Paper key={st.id} variant="outlined" sx={{ p: 1.25, mt: 0.75, borderRadius: 1.5, bgcolor: 'background.paper' }}>
                                  <Stack direction="row" spacing={1} sx={{ justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap' }}>
                                    <Typography variant="body2" sx={{ fontWeight: 700 }}>{st.code} · {st.description}</Typography>
                                    <Button component={Link} to={`/doctor/studies/${st.id}/viewer`} size="small" variant="text">Xem phim cũ</Button>
                                  </Stack>
                                  {st.ai_positive_findings.length > 0 && (
                                    <Typography variant="caption" color="warning.dark" sx={{ display: 'block' }}>
                                      AI dương tính: {st.ai_positive_findings.join(', ')}
                                    </Typography>
                                  )}
                                  {st.hermes_round2 && (
                                    <Typography variant="caption" color="success.dark" sx={{ display: 'block', mt: 0.5, whiteSpace: 'pre-wrap' }}>
                                      Hermes Lượt 2: {st.hermes_round2.slice(0, 260)}{st.hermes_round2.length > 260 ? '…' : ''}
                                    </Typography>
                                  )}
                                  {st.report_content && (
                                    <Typography variant="caption" color="text.secondary" sx={{ display: 'block', mt: 0.5, whiteSpace: 'pre-wrap' }}>
                                      Báo cáo cũ: {st.report_content.slice(0, 260)}{st.report_content.length > 260 ? '…' : ''}
                                    </Typography>
                                  )}
                                </Paper>
                              ))}
                            </Box>
                          )}

                          {onReusePrevious && (
                            <Button
                              variant="outlined"
                              size="small"
                              color="warning"
                              onClick={() => onReusePrevious(activePrior)}
                              sx={{ alignSelf: 'flex-start', fontWeight: 700 }}
                            >
                              Kế thừa / Tham khảo triệu chứng & chẩn đoán từ lần khám này
                            </Button>
                          )}
                        </Stack>
                      </Paper>
                    </Grid>

                    <Grid size={{ xs: 12, md: 6 }}>
                      <Paper variant="outlined" sx={{ p: 2, borderRadius: 2.5, bgcolor: 'rgba(14, 116, 144, 0.04)', borderColor: 'primary.main', height: '100%' }}>
                        <Stack spacing={1.5}>
                          <Chip size="small" color="primary" label="BẢN KHÁM HIỆN TẠI" sx={{ fontWeight: 800, alignSelf: 'flex-start' }} />
                          <Typography variant="body2">
                            <b>Mã ca:</b> {encounter.code} · <b>Bác sĩ phụ trách:</b> {encounter.attending_doctor_name || 'Chưa nhận ca'}
                          </Typography>
                          <Typography variant="body2"><b>Lý do khám:</b> {encounter.reason_for_visit}</Typography>
                          <Typography variant="body2"><b>Triệu chứng:</b> {encounter.initial_symptoms || 'Chưa nhập'}</Typography>
                          <Typography variant="body2"><b>Sinh hiệu:</b> {encounter.vital_signs || 'Chưa nhập'}</Typography>
                          <Typography variant="body2">
                            <b>Chẩn đoán hiện tại:</b> {encounter.diagnoses?.length ? encounter.diagnoses.map((d) => formatDiagnosis(d)).join('; ') : 'Chưa chốt'}
                          </Typography>
                          <Typography variant="body2">
                            <b>Đơn thuốc hiện tại:</b> {encounter.prescription_items?.length ? encounter.prescription_items.map((m) => m.medication).join(', ') : 'Chưa kê đơn'}
                          </Typography>
                          {encounter.diagnostic_items && encounter.diagnostic_items.length > 0 && (
                            <Box>
                              <Typography variant="caption" sx={{ fontWeight: 800, color: 'text.secondary' }}>CẬN LÂM SÀNG HIỆN TẠI:</Typography>
                              {encounter.diagnostic_items.map((d) => (
                                <Typography key={d.id} variant="body2" sx={{ mt: 0.5 }}>
                                  • <b>{d.service.name_vi}:</b> {d.result ? `${d.result.value} ${d.result.unit} ${d.result.flag ? `[${d.result.flag}]` : ''}` : workflowLabel(d.status, i18n.language)}
                                  {d.verified_by_name ? ` (Ký: ${d.verified_by_name})` : ''}
                                </Typography>
                              ))}
                            </Box>
                          )}
                          {encounter.studies && encounter.studies.length > 0 && (
                            <Box>
                              <Typography variant="caption" sx={{ fontWeight: 800, color: 'text.secondary' }}>CA ẢNH X-QUANG HIỆN TẠI:</Typography>
                              {encounter.studies.map((st) => (
                                <Typography key={st.id} variant="body2" sx={{ mt: 0.5 }}>
                                  • <b>{st.code}</b> ({workflowLabel(st.status, i18n.language)})
                                  {st.performed_by_name ? ` · Chụp: ${st.performed_by_name}` : ''}
                                </Typography>
                              ))}
                            </Box>
                          )}
                        </Stack>
                      </Paper>
                    </Grid>
                  </Grid>
                )}

                {!compareOpen && previousList.map(previous => (
                  <Card key={previous.id} variant="outlined">
                    <CardContent>
                      <Stack direction={{ xs: 'column', md: 'row' }} spacing={2} sx={{ alignItems: { md: 'center' } }}>
                        <Typography sx={{ fontWeight: 700 }}>{previous.code}</Typography>
                        <Typography sx={{ flex: 1 }}>{previous.reason_for_visit}</Typography>
                        <Typography>{formatDiagnosis(previous.final_diagnosis)}</Typography>
                        <Button
                          size="small"
                          variant="outlined"
                          onClick={() => {
                            setSelectedPriorId(previous.id)
                            setCompareOpen(true)
                          }}
                        >
                          Đối chiếu
                        </Button>
                      </Stack>
                    </CardContent>
                  </Card>
                ))}
              </Stack>
            )}
          </CardContent>
        </Card>
      </Grid>
    </Grid>
  )
}
