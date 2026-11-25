import { HeatmapOverlay } from './HeatmapOverlay'
import { useEffect, useState, type RefObject } from 'react'
import { Alert, Checkbox, FormControlLabel, Stack, TextField } from '@mui/material'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useOutletContext } from 'react-router-dom'
import { Enums, utilities, type StackViewport } from '@cornerstonejs/core'
import { api, type CurrentUser } from '../../services/api/client'
import type { AIData } from '../studies/AnalysisPanel'
import type { ReviewData } from '../studies/ReviewPanel'
import { findingLabel } from '../studies/findingLabel'
import { useTranslation } from 'react-i18next'

export function ViewerOverlays({ id, viewport, element, ready }: {
  id: string; viewport: RefObject<StackViewport | null>; element: RefObject<HTMLDivElement | null>; ready: boolean
}) {
  const { t, i18n } = useTranslation('study')
  const me = useOutletContext<CurrentUser>(), cache = useQueryClient()
  const [showAI, setShowAI] = useState(false), [showDoctor, setShowDoctor] = useState(true), [note, setNote] = useState('')
  const [drawings, setDrawings] = useState<{ key: string; points: string; label: string; doctor: boolean }[]>([])
  const ai = useQuery({ queryKey: ['ai', id], queryFn: () => api<AIData>('/studies/' + id + '/ai') })
  const review = useQuery({ queryKey: ['review', id], queryFn: () => api<ReviewData>('/studies/' + id + '/review'), enabled: me.permissions.includes('reviews.write') })
  const canAnnotate = review.data?.review?.status === 'DRAFT' && review.data.review.doctor_id === me.id
  const save = useMutation({ mutationFn: (payload: { instance_id: string; frame: number; x: number; y: number; note: string }) =>
    api('/studies/' + id + '/review/annotations', { method: 'POST', body: JSON.stringify(payload) }),
    onSuccess: () => { setNote(''); void cache.invalidateQueries({ queryKey: ['review', id] }) } })
  useEffect(() => {
    const target = element.current
    if (!target || !ready) return
    const draw = () => {
      const view = viewport.current
      const imageId = view?.getCurrentImageId()
      const imageData = view?.getImageData()?.imageData
      if (!view || !imageId || !imageData) return
      const [,instanceId,frameText] = imageId.split(':')
      const frame = Number(frameText)
      const point = (x: number, y: number) => view.worldToCanvas(utilities.transformIndexToWorld(imageData, [x,y,0]))
      const items: { key: string; points: string; label: string; doctor: boolean }[] = []
      if (showAI) for (const result of ai.data?.results || []) for (const finding of result.findings) for (const loc of finding.localizations) {
        if (loc.kind !== 'BOX' || loc.instance_id !== instanceId || loc.geometry.frame !== frame) continue
        const g = loc.geometry
        const points = [point(g.x,g.y), point(g.x+g.width,g.y), point(g.x+g.width,g.y+g.height), point(g.x,g.y+g.height)]
        items.push({ key: loc.id, points: points.map(p => p.join(',')).join(' '), label: (result.is_mock ? t('viewer.mockAiLabel') : t('viewer.aiLabel')) + ': ' + findingLabel(finding.label, i18n.language), doctor: false })
      }
      if (showDoctor) for (const annotation of review.data?.annotations || []) {
        if (annotation.instance_id !== instanceId || annotation.geometry.frame !== frame) continue
        const p = point(annotation.geometry.x, annotation.geometry.y)
        items.push({ key: annotation.id, points: [p[0]+','+(p[1]-7),(p[0]+7)+','+p[1],p[0]+','+(p[1]+7),(p[0]-7)+','+p[1]].join(' '), label: t('viewer.doctorLabel') + ': ' + annotation.note, doctor: true })
      }
      setDrawings(items)
    }
    target.addEventListener(Enums.Events.IMAGE_RENDERED, draw)
    draw()
    return () => target.removeEventListener(Enums.Events.IMAGE_RENDERED, draw)
  }, [ai.data, review.data, showAI, showDoctor, ready, viewport, element, t, i18n.language])
  const annotate = (event: React.MouseEvent<SVGSVGElement>) => {
    const view = viewport.current, data = view?.getImageData()?.imageData, imageId = view?.getCurrentImageId()
    if (!view || !data || !imageId || !note.trim() || !canAnnotate || save.isPending) return
    const rect = event.currentTarget.getBoundingClientRect()
    const world = view.canvasToWorld([event.clientX-rect.left,event.clientY-rect.top])
    const pixel = utilities.transformWorldToIndex(data,world)
    const [,instance_id,frame] = imageId.split(':')
    save.mutate({ instance_id, frame: Number(frame), x: pixel[0], y: pixel[1], note })
  }
  return <>
    <HeatmapOverlay data={ai.data} viewport={viewport} element={element} ready={ready} visible={showAI} />
    <Stack direction="row" useFlexGap sx={{ position: 'absolute', top: 12, left: 12, right: 12, zIndex: 2, flexWrap: 'wrap', alignItems: 'center', gap: 1.5, bgcolor: 'rgba(255, 255, 255, 0.94)', backdropFilter: 'blur(10px)', borderRadius: 2.5, border: '1px solid rgba(15, 52, 84, 0.14)', boxShadow: '0 4px 16px rgba(15, 37, 55, 0.12)', px: 2, py: 1 }}>
      <FormControlLabel control={<Checkbox checked={showAI} onChange={e => setShowAI(e.target.checked)} />} label={t('viewer.aiOverlay')} />
      <FormControlLabel control={<Checkbox checked={showDoctor} onChange={e => setShowDoctor(e.target.checked)} />} label={t('viewer.doctorNotes')} />
      {canAnnotate && <TextField size="small" sx={{ minWidth: { xs: '100%', sm: 240 } }} label={t('viewer.noteThenClick')} value={note} onChange={e => setNote(e.target.value)} />}
    </Stack>
    {(ai.error || review.error || save.error) && <Alert severity="error" sx={{ position: 'absolute', bottom: 12, left: 12, right: 12, zIndex: 3 }}>{(ai.error || review.error || save.error)?.message}</Alert>}
    <svg onClick={annotate} aria-label={t('viewer.overlays')} style={{ position: 'absolute', inset: 0, width: '100%', height: '100%', pointerEvents: canAnnotate && note.trim() ? 'auto' : 'none', cursor: 'crosshair' }}>
      {drawings.map(row => { const [x,y] = row.points.split(' ')[0].split(',').map(Number); return <g key={row.key}>
        <polygon points={row.points} fill="none" stroke={row.doctor ? '#ffbf00' : '#00ffff'} strokeWidth="2" />
        <text x={x} y={Math.max(75,y-8)} fill={row.doctor ? '#ffbf00' : '#00ffff'} stroke="black" strokeWidth=".3" fontSize="14">{row.label}</text>
      </g> })}
    </svg>
  </>
}
