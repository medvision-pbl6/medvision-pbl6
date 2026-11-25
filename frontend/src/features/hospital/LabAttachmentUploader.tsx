import { useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Alert, Box, Button, Stack, Typography } from '@mui/material'
import { api } from '../../services/api/client'

type Attachment = { id: string; title: string; mime_type: string; size_bytes: number }

export function LabAttachmentUploader({ itemId }: { itemId: string }) {
  const cache = useQueryClient()
  const [file, setFile] = useState<File | null>(null)
  const list = useQuery({
    queryKey: ['lab-attachments', itemId],
    queryFn: () => api<Attachment[]>('/diagnostic-items/' + itemId + '/attachments'),
  })

  const download = useMutation({
    mutationFn: async (row: Attachment) => {
      const content = await api<ArrayBuffer>('/diagnostic-attachments/' + row.id + '/file', {}, true, 'binary')
      const url = URL.createObjectURL(new Blob([content], { type: row.mime_type }))
      const anchor = document.createElement('a')
      anchor.href = url
      anchor.download = row.title
      anchor.click()
      URL.revokeObjectURL(url)
    },
  })

  const upload = useMutation({
    mutationFn: () => {
      if (!file) throw new Error('Chọn tệp trước khi tải lên')
      const lower = file.name.toLowerCase()
      const mime = file.type || (lower.endsWith('.pdf') ? 'application/pdf' : lower.endsWith('.png') ? 'image/png' : 'image/jpeg')
      return api(
        '/diagnostic-items/' + itemId + '/attachments?title=' + encodeURIComponent(file.name),
        { method: 'POST', headers: { 'Content-Type': mime }, body: file }
      )
    },
    onSuccess: () => {
      setFile(null)
      void cache.invalidateQueries({ queryKey: ['lab-attachments', itemId] })
    },
  })

  return (
    <Box sx={{ p: 2, borderRadius: 2.5, bgcolor: 'background.default', border: '1px solid', borderColor: 'divider' }}>
      <Stack spacing={1.25}>
        <Typography variant="subtitle2" sx={{ fontWeight: 700 }}>
          Tệp kết quả đính kèm (PDF, JPEG, PNG)
        </Typography>
        <Stack direction={{ xs: 'column', sm: 'row' }} spacing={1.5} sx={{ alignItems: { sm: 'center' } }}>
          <input
            aria-label="Chọn tệp kết quả"
            type="file"
            accept="application/pdf,image/jpeg,image/png"
            onChange={(event) => setFile(event.target.files?.[0] || null)}
            style={{ fontSize: '0.9rem' }}
          />
          <Button
            variant="outlined"
            size="small"
            disabled={!file || upload.isPending}
            onClick={() => upload.mutate()}
          >
            {upload.isPending ? 'Đang tải…' : 'Tải tệp lên hồ sơ'}
          </Button>
        </Stack>
        {upload.error instanceof Error && <Alert severity="error">{upload.error.message}</Alert>}
        {list.error instanceof Error && (
          <Alert
            severity="error"
            action={
              <Button color="inherit" size="small" onClick={() => void list.refetch()}>
                Thử lại
              </Button>
            }
          >
            Không thể tải danh sách tệp đính kèm: {list.error.message}
          </Alert>
        )}
        {list.data?.map((row) => (
          <Button
            key={row.id}
            size="small"
            disabled={download.isPending}
            sx={{ alignSelf: 'flex-start' }}
            onClick={() => download.mutate(row)}
          >
            Tải xuống {row.title} · {Math.ceil(row.size_bytes / 1024)} KB
          </Button>
        ))}
        {download.error instanceof Error && <Alert severity="error">{download.error.message}</Alert>}
      </Stack>
    </Box>
  )
}
