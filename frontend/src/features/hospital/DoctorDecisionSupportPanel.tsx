import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Alert, Button, Card, CardContent, Chip, Stack, Typography } from '@mui/material'
import { api } from '../../services/api/client'
import { workflowLabel } from './labels'

type Suggestion = { id: string; condition: string; support_level: string; supporting_evidence: string; missing_evidence: string; suggested_tests: string }
type Run = { run: { id: string; provider: string; provider_version: string; limitations: string }; suggestions: Suggestion[] }
export function DoctorDecisionSupportPanel({ encounterId, active, onAddSuggestedTests }: { encounterId: string; active: boolean; onAddSuggestedTests?: (codes: string[]) => void }) {
  const cache = useQueryClient()
  const history = useQuery({ queryKey: ['clinical-ds', encounterId], queryFn: () => api<Run[]>('/encounters/' + encounterId + '/decision-support') })
  const run = useMutation({ mutationFn: () => api('/encounters/' + encounterId + '/decision-support', { method: 'POST' }), onSuccess: () => cache.invalidateQueries({ queryKey: ['clinical-ds', encounterId] }) })
  const latest = history.data?.[0]
  return <Card><CardContent><Stack spacing={2}><Typography variant="h6">Chẩn đoán phân biệt và gợi ý xét nghiệm</Typography><Alert severity="warning">GỢI Ý PHÁT TRIỂN / DEVELOPMENT MOCK. Đây không phải xác suất bệnh và không thay thế quyết định của bác sĩ.</Alert><Button variant="outlined" disabled={!active || run.isPending} onClick={() => run.mutate()}>Phân tích thông tin hiện có</Button>{run.error instanceof Error && <Alert severity="error">{run.error.message}</Alert>}{latest?.suggestions.map(item => { const codes = item.suggested_tests.split(';').map(value => value.trim()).filter(Boolean); return <Card variant="outlined" key={item.id}><CardContent><Stack spacing={1}><Stack direction="row" spacing={1} sx={{ alignItems: 'center' }}><Typography variant="h6" sx={{ flex: 1 }}>{item.condition}</Typography><Chip label={workflowLabel(item.support_level, 'vi')} /></Stack><Typography><b>Bằng chứng hỗ trợ:</b> {item.supporting_evidence}</Typography><Typography><b>Dữ liệu còn thiếu:</b> {item.missing_evidence}</Typography><Typography><b>Dịch vụ có thể cân nhắc:</b> {item.suggested_tests}</Typography>{onAddSuggestedTests && <Button sx={{ alignSelf: 'flex-start' }} onClick={() => onAddSuggestedTests(codes)}>Thêm vào phiếu chỉ định để bác sĩ xem lại</Button>}<Typography variant="caption">{latest.run.provider} · {latest.run.provider_version}</Typography></Stack></CardContent></Card> })}</Stack></CardContent></Card>
}
