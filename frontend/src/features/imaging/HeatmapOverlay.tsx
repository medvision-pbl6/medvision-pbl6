import { useEffect, useState, type RefObject } from 'react'
import { Alert, MenuItem, Stack, TextField, Typography } from '@mui/material'
import { Enums, utilities, type StackViewport } from '@cornerstonejs/core'
import { useTranslation } from 'react-i18next'
import { api } from '../../services/api/client'
import type { AIData } from '../studies/AnalysisPanel'
import { findingLabel } from '../studies/findingLabel'
import { heatmapTransform } from './heatmapTransform'

export function HeatmapOverlay({ data, viewport, element, ready, visible }: {
  data?: AIData; viewport: RefObject<StackViewport | null>; element: RefObject<HTMLDivElement | null>
  ready: boolean; visible: boolean
}) {
  const { i18n } = useTranslation()
  const vi = i18n.language.startsWith('vi')
  const [imageId, setImageId] = useState('')
  const [selected, setSelected] = useState('')
  const [matrix, setMatrix] = useState<number[]>([])
  const [url, setUrl] = useState('')
  const [error, setError] = useState('')
  const [, instanceId, frame] = imageId.split(':')
  const choices = (data?.results || []).flatMap(result => result.findings.flatMap(finding =>
    finding.localizations.filter(loc => loc.kind === 'HEATMAP' && loc.instance_id === instanceId &&
      loc.geometry.frame === Number(frame)).map(loc => ({ loc, finding, result }))))
  const choice = choices.find(row => row.loc.id === selected) || choices[0]
  const loc = choice?.loc
  useEffect(() => {
    const target = element.current
    if (!target || !ready) return
    const draw = () => {
      const view = viewport.current, imageData = view?.getImageData()?.imageData
      if (!view || !imageData) return
      setImageId(view.getCurrentImageId() || '')
      if (!loc) { setMatrix([]); return }
      const g = loc.geometry
      setMatrix(heatmapTransform(g.width, g.height, g.map_width || 384, g.map_height || 384,
        (x,y) => view.worldToCanvas(utilities.transformIndexToWorld(imageData, [x,y,0]))))
    }
    target.addEventListener(Enums.Events.IMAGE_RENDERED, draw)
    draw()
    return () => target.removeEventListener(Enums.Events.IMAGE_RENDERED, draw)
  }, [element, viewport, ready, loc])
  useEffect(() => {
    setUrl(''); setError('')
    if (!visible || !loc?.artifact_url) return
    let disposed = false, objectUrl = ''
    void api<ArrayBuffer>(loc.artifact_url, {}, true, 'binary').then(bytes => {
      if (disposed) return
      objectUrl = URL.createObjectURL(new Blob([bytes], { type: 'image/png' }))
      setUrl(objectUrl)
    }).catch((reason: Error) => { if (!disposed) setError(reason.message) })
    return () => { disposed = true; if (objectUrl) URL.revokeObjectURL(objectUrl) }
  }, [loc?.artifact_url, visible])
  if (!visible || !choice) return null
  return <>
    {url && matrix.length === 6 && <svg aria-label="Grad-CAM heatmap" style={{ position: 'absolute', inset: 0, width: '100%', height: '100%', pointerEvents: 'none' }}>
      <image href={url} width={loc?.geometry.map_width || 384} height={loc?.geometry.map_height || 384}
        preserveAspectRatio="none" transform={'matrix(' + matrix.join(' ') + ')'} data-instance-id={instanceId} />
    </svg>}
    <Stack spacing={0.75} sx={{ position: 'absolute', bottom: 12, left: 12, maxWidth: { xs: 'calc(100% - 24px)', sm: 420 }, zIndex: 2, bgcolor: 'rgba(255, 255, 255, 0.95)', backdropFilter: 'blur(10px)', borderRadius: 2.5, border: '1px solid rgba(15, 52, 84, 0.14)', boxShadow: '0 4px 16px rgba(15, 37, 55, 0.14)', p: 1.5 }}>
      <TextField select size="small" label="Grad-CAM" value={choice.loc.id} onChange={e => setSelected(e.target.value)}>
        {choices.map(row => <MenuItem key={row.loc.id} value={row.loc.id}>
          {findingLabel(row.finding.label, i18n.language)} · {(row.finding.probability * 100).toFixed(1)}% · {row.result.model.version}
        </MenuItem>)}
      </TextField>
      <Typography variant="caption" color="text.secondary">{vi ? 'Định vị tương đối; không phải phân vùng hay hộp phát hiện tổn thương.' : 'Weak localization; not segmentation or detection boxes.'}</Typography>
      {error && <Alert severity="error">{error}</Alert>}
    </Stack>
  </>
}
