import { Button, Paper, Stack, Typography } from '@mui/material'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { api } from '../../services/api/client'
import { QueryState } from '../../components/common/QueryState'
import { useTranslation } from 'react-i18next'

interface Document { id: string; title: string; size_bytes: number }
export function DocumentsPanel({ id, editable }: { id: string; editable: boolean }) {
  const { t } = useTranslation('study')
  const cache = useQueryClient()
  const documents = useQuery({ queryKey: ['documents', id], queryFn: () => api<Document[]>('/studies/' + id + '/documents') })
  const upload = useMutation({ mutationFn: (file: File) => api('/studies/' + id + '/documents?title=' + encodeURIComponent(file.name), {
    method: 'POST', headers: { 'Content-Type': 'application/pdf' }, body: file,
  }), onSuccess: () => cache.invalidateQueries({ queryKey: ['documents', id] }) })
  const download = useMutation({ mutationFn: async (row: Document) => {
    const bytes = await api<ArrayBuffer>('/documents/' + row.id + '/file', {}, true, 'binary')
    const url = URL.createObjectURL(new Blob([bytes], { type: 'application/octet-stream' }))
    const anchor = document.createElement('a'); anchor.href = url; anchor.download = row.id + '.pdf'; anchor.click()
    setTimeout(() => URL.revokeObjectURL(url), 1000)
  } })
  return <Paper sx={{ p: 3 }}>
    <Typography variant="h6">{t('documents.title')}</Typography>
    <QueryState pending={documents.isPending} error={documents.error || upload.error || download.error} retry={documents.refetch} />
    {documents.data?.length === 0 && <Typography color="text.secondary">{t('documents.noDocuments')}</Typography>}
    {documents.data?.map(row => <Stack key={row.id} direction="row" spacing={2} sx={{ my: 1 }}>
      <Typography>{row.title} · {Math.ceil(row.size_bytes / 1024)} KB</Typography>
      <Button disabled={download.isPending} onClick={() => download.mutate(row)}>{t('documents.download')}</Button>
    </Stack>)}
    {editable && <Button component="label" disabled={upload.isPending}>{t('documents.upload')}
      <input hidden type="file" accept="application/pdf,.pdf" onChange={e => { const file = e.target.files?.[0]; if (file) upload.mutate(file); e.target.value = '' }} />
    </Button>}
  </Paper>
}
