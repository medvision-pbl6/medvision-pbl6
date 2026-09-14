import { useState } from 'react'
import { Alert, Button, Paper, Stack, Typography } from '@mui/material'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { api } from '../../services/api/client'
import { QueryState } from '../../components/common/QueryState'

export interface ImagingInstance {
  row_pixel_spacing: number; column_pixel_spacing: number; modality: string; spacing_calibrated: boolean
  id: string; rows: number; columns: number; frames: number; photometric: string
  window_center: number; window_width: number; sop_instance_uid: string
}
export function DicomPanel({ id, editable }: { id: string; editable: boolean }) {
  const cache = useQueryClient()
  const [uploaded, setUploaded] = useState(0)
  const images = useQuery({ queryKey: ['imaging', id], queryFn: () => api<{ items: ImagingInstance[] }>('/studies/' + id + '/imaging') })
  const refresh = () => { void cache.invalidateQueries({ queryKey: ['imaging', id] }); void cache.invalidateQueries({ queryKey: ['study', id] }) }
  const upload = useMutation({ mutationFn: async (files: File[]) => {
    setUploaded(0)
    for (const file of files) {
      await api('/studies/' + id + '/dicom', { method: 'POST', body: file, headers: { 'Content-Type': 'application/dicom' } })
      setUploaded(n => n + 1)
    }
  }, onSettled: refresh })
  const ingest = useMutation({ mutationFn: () => api('/studies/' + id + '/ingest', { method: 'POST' }), onSuccess: refresh })
  return <Paper sx={{ p: 3, mt: 3 }}>
    <Typography variant="h6">DICOM images</Typography>
    <QueryState pending={images.isPending} error={images.error || upload.error || ingest.error} retry={images.refetch} />
    <Typography>{images.data?.items.length ?? 0} instances uploaded</Typography>
    {editable && <Stack direction="row" spacing={2} sx={{ my: 2 }}>
      <Button component="label" variant="outlined" disabled={upload.isPending || ingest.isPending}>Upload DICOM
        <input hidden type="file" multiple accept=".dcm,application/dicom" onChange={e => { const files = Array.from(e.target.files || []); if (files.length) upload.mutate(files); e.target.value = '' }} />
      </Button>
      <Button disabled={!images.data?.items.length || upload.isPending || ingest.isPending} onClick={() => ingest.mutate()}>Finish ingestion</Button>
    </Stack>}
    {upload.isPending && <Alert severity="info">Uploading… {uploaded} completed. Keep this page open.</Alert>}
    {upload.isSuccess && <Alert severity="success">{uploaded} files uploaded.</Alert>}
    <Typography variant="caption">Original monochrome, uncompressed little-endian DICOM; maximum 64 MiB per file. Finishing ingestion locks image uploads.</Typography>
  </Paper>
}
