import { useState } from 'react'
import { Alert, Button, LinearProgress, Paper, Stack, Typography } from '@mui/material'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { api } from '../../services/api/client'
import { QueryState } from '../../components/common/QueryState'
import { DataTable } from '../../components/common/DataTable'

export interface ImagingInstance {
  row_pixel_spacing: number; column_pixel_spacing: number; modality: string; spacing_calibrated: boolean
  id: string; rows: number; columns: number; frames: number; photometric: string
  window_center: number; window_width: number; sop_instance_uid: string
}
export function DicomPanel({ id, editable }: { id: string; editable: boolean }) {
  const cache = useQueryClient()
  const [outcomes, setOutcomes] = useState<{ name: string; error?: string }[]>([])
  const [total, setTotal] = useState(0), [page, setPage] = useState(1)
  const images = useQuery({ queryKey: ['imaging', id], queryFn: () => api<{ items: ImagingInstance[] }>('/studies/' + id + '/imaging') })
  const refresh = () => { void cache.invalidateQueries({ queryKey: ['imaging', id] }); void cache.invalidateQueries({ queryKey: ['study', id] }); void cache.invalidateQueries({ queryKey: ['timeline', id] }) }
  const upload = useMutation({ mutationFn: async (files: File[]) => {
    setOutcomes([]); setTotal(files.length)
    for (const file of files) {
      let error: string | undefined
      try {
        if (file.size > 64 * 1024 * 1024) throw new Error('File exceeds 64 MiB.')
        if (!file.size) throw new Error('File is empty.')
        const header = new Uint8Array(await file.slice(128, 132).arrayBuffer())
        if (String.fromCharCode(...header) !== 'DICM') throw new Error('Select an original DICOM Part 10 file.')
        await api('/studies/' + id + '/dicom', { method: 'POST', body: file, headers: { 'Content-Type': 'application/dicom' } })
      } catch (cause) { error = cause instanceof Error ? cause.message : 'Upload failed.' }
      setOutcomes(rows => [...rows, { name: file.name, error }])
    }
  }, onSettled: refresh })
  const ingest = useMutation({ mutationFn: () => api('/studies/' + id + '/ingest', { method: 'POST' }), onSuccess: refresh })
  return <Paper sx={{ p: 3, mt: 3 }}>
    <Typography variant="h6">DICOM images</Typography>
    <Typography sx={{ my: 1 }}>{images.data?.items.length ?? 0} instances uploaded</Typography>
    {editable && <Stack direction="row" spacing={2} sx={{ my: 2 }}>
      <Button component="label" variant="outlined" disabled={upload.isPending || ingest.isPending}>Upload DICOM
        <input aria-label="DICOM files" hidden type="file" multiple accept=".dcm,application/dicom" onChange={e => { const files = Array.from(e.target.files || []); if (files.length) upload.mutate(files); e.target.value = '' }} />
      </Button>
      <Button disabled={!images.data?.items.length || upload.isPending || ingest.isPending} onClick={() => ingest.mutate()}>Finish ingestion</Button>
    </Stack>}
    <QueryState pending={false} error={ingest.error} retry={() => ingest.mutate()} />
    {ingest.isSuccess && <Alert severity="success">Ingestion completed. Original images are locked.</Alert>}
    {upload.isPending && <><LinearProgress variant="determinate" value={total ? outcomes.length / total * 100 : 0} aria-label="DICOM file progress" /><Typography role="status">{outcomes.length} of {total} files processed. Keep this page open.</Typography></>}
    {outcomes.map((row, index) => <Alert key={index} severity={row.error ? 'error' : 'success'} sx={{ my: 1 }}>{row.name}: {row.error || 'Uploaded successfully.'}</Alert>)}
    <Typography variant="caption" component="p" sx={{ my: 2 }}>Original monochrome, uncompressed little-endian DICOM; maximum 64 MiB per file. Finishing ingestion locks image uploads.</Typography>
    <DataTable rows={images.data?.items.slice((page - 1) * 10, page * 10) || []} total={images.data?.items.length || 0} page={page} pageSize={10} onPage={setPage} pending={images.isPending} error={images.error} retry={images.refetch} empty="No DICOM images uploaded."
      columns={[
        { label: 'Instance UID', render: row => row.sop_instance_uid },
        { label: 'Modality', render: row => row.modality },
        { label: 'Dimensions', render: row => row.columns + ' × ' + row.rows },
        { label: 'Frames', render: row => row.frames },
      ]} />
  </Paper>
}
