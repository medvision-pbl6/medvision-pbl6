import { useState } from 'react'
import { Alert, Button, LinearProgress, Paper, Stack, Typography } from '@mui/material'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { api } from '../../services/api/client'
import { QueryState } from '../../components/common/QueryState'
import { DataTable } from '../../components/common/DataTable'
import { useTranslation } from 'react-i18next'
import { useWorkflowI18n } from '../../utils/workflowI18n'

export interface ImagingInstance {
  row_pixel_spacing: number; column_pixel_spacing: number; modality: string; spacing_calibrated: boolean
  id: string; rows: number; columns: number; frames: number; photometric: string
  view_position: string; body_part_examined: string; ai_compatibility_code: string
  window_center: number; window_width: number; sop_instance_uid: string
}
export function DicomPanel({ id, editable, onChanged }: { id: string; editable: boolean; onChanged?: () => void }) {
  const { t } = useTranslation('study')
  const { error: translateError } = useWorkflowI18n()
  const cache = useQueryClient()
  const [outcomes, setOutcomes] = useState<{ name: string; error?: string }[]>([])
  const [total, setTotal] = useState(0), [page, setPage] = useState(1)
  const images = useQuery({ queryKey: ['imaging', id], queryFn: () => api<{ items: ImagingInstance[] }>('/studies/' + id + '/imaging') })
  const incompatible = images.data?.items.find(row => row.ai_compatibility_code)
  const refresh = () => { void cache.invalidateQueries({ queryKey: ['imaging', id] }); void cache.invalidateQueries({ queryKey: ['study', id] }); void cache.invalidateQueries({ queryKey: ['timeline', id] }); onChanged?.() }
  const upload = useMutation({ mutationFn: async (files: File[]) => {
    setOutcomes([]); setTotal(files.length)
    for (const file of files) {
      let error: string | undefined
      try {
        if (file.size > 64 * 1024 * 1024) throw new Error(t('dicom.tooLarge'))
        if (!file.size) throw new Error(t('dicom.emptyFile'))
        const header = new Uint8Array(await file.slice(128, 132).arrayBuffer())
        if (String.fromCharCode(...header) !== 'DICM') throw new Error(t('dicom.originalRequired'))
        await api('/studies/' + id + '/dicom', { method: 'POST', body: file, headers: { 'Content-Type': 'application/dicom' } })
      } catch (cause) { error = cause instanceof Error ? cause.message : t('dicom.failed') }
      setOutcomes(rows => [...rows, { name: file.name, error }])
    }
  }, onSettled: refresh })
  const ingest = useMutation({ mutationFn: () => api('/studies/' + id + '/ingest', { method: 'POST' }), onSuccess: refresh })
  return <Paper variant="outlined" sx={{ p: { xs: 2.5, md: 3 }, mt: 3, borderRadius: 3 }}>
    <Typography variant="h6" sx={{ fontWeight: 700 }}>{t('dicom.title')}</Typography>
    <Typography color="text.secondary" sx={{ my: 1 }}>{t('dicom.uploadedCount', { count: images.data?.items.length ?? 0 })}</Typography>
    {editable && <Stack direction="row" useFlexGap sx={{ my: 2, flexWrap: 'wrap', gap: 1.5 }}>
      <Button component="label" variant="outlined" disabled={upload.isPending || ingest.isPending}>{t('dicom.upload')}
        <input aria-label={t('dicom.upload')} hidden type="file" multiple accept=".dcm,application/dicom" onChange={e => { const files = Array.from(e.target.files || []); if (files.length) upload.mutate(files); e.target.value = '' }} />
      </Button>
      <Button variant="contained" disabled={!images.data?.items.length || upload.isPending || ingest.isPending} onClick={() => ingest.mutate()}>{t('dicom.finish')}</Button>
    </Stack>}
    <QueryState pending={false} error={ingest.error} retry={() => ingest.mutate()} />
    {ingest.isSuccess && <Alert severity="success" sx={{ my: 1.5 }}>{t('dicom.completed')}</Alert>}
    {upload.isPending && <><LinearProgress variant="determinate" value={total ? outcomes.length / total * 100 : 0} aria-label="DICOM file progress" sx={{ my: 1 }} /><Typography role="status">{t('dicom.progress', { done: outcomes.length, total })}</Typography></>}
    {outcomes.map((row, index) => <Alert key={index} severity={row.error ? 'error' : 'success'} sx={{ my: 1 }}>{row.name}: {row.error || t('dicom.uploaded')}</Alert>)}
    <Typography variant="caption" component="p" color="text.secondary" sx={{ my: 2 }}>{t('dicom.requirements')}</Typography>
    {incompatible && <Alert severity="warning" sx={{ mb: 2 }}>{t('dicom.aiIncompatible', { reason: translateError(incompatible.ai_compatibility_code) })}</Alert>}
    <DataTable rows={images.data?.items.slice((page - 1) * 10, page * 10) || []} total={images.data?.items.length || 0} page={page} pageSize={10} onPage={setPage} pending={images.isPending} error={images.error} retry={images.refetch} empty={t('dicom.empty')}
      columns={[
        { label: t('dicom.instanceUid'), render: row => <Typography component="span" sx={{ fontFamily: 'monospace', fontSize: '0.85rem', wordBreak: 'break-all' }}>{row.sop_instance_uid}</Typography> },
        { label: t('dicom.modality'), render: row => row.modality },
        { label: t('dicom.viewPosition'), render: row => row.view_position || t('dicom.unknown') },
        { label: t('dicom.dimensions'), render: row => row.columns + ' × ' + row.rows },
        { label: t('dicom.frames'), render: row => row.frames },
        { label: t('dicom.aiCompatible'), render: row => row.ai_compatibility_code ? t('dicom.aiNotReady') : t('dicom.aiReady') },
      ]} />
  </Paper>
}
