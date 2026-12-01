import { ViewerOverlays } from './ViewerOverlays'
import { useEffect, useRef, useState } from 'react'
import { Alert, Box, Button, Paper, Stack, TextField, Typography } from '@mui/material'
import { useQuery } from '@tanstack/react-query'
import { Link, useLocation, useParams, useSearchParams } from 'react-router-dom'
import { RenderingEngine, Enums, imageLoader, init, cache, metaData, utilities, type StackViewport, type Types } from '@cornerstonejs/core'
import { api } from '../../services/api/client'
import type { Study } from '../../services/api/types'
import { PageTitle, QueryState } from '../../components/common/QueryState'
import type { ImagingInstance } from './DicomPanel'
import { useTranslation } from 'react-i18next'

const descriptors = new Map<string, ImagingInstance>()
let initialized: Promise<boolean> | undefined
function initialize() {
  if (!initialized) {
    initialized = Promise.resolve(init())
    metaData.addProvider((type: string, imageId: string) => {
      const row = descriptors.get(imageId)
      if (!row) return undefined
      if (type === 'imagePlaneModule') return { rows: row.rows, columns: row.columns,
        rowPixelSpacing: row.row_pixel_spacing, columnPixelSpacing: row.column_pixel_spacing, rowCosines: [1,0,0], columnCosines: [0,1,0],
        imagePositionPatient: [0,0,0], imageOrientationPatient: [1,0,0,0,1,0] }
      if (type === 'imagePixelModule') return { rows: row.rows, columns: row.columns,
        samplesPerPixel: 1, photometricInterpretation: row.photometric, bitsAllocated: 32, bitsStored: 32, highBit: 31, pixelRepresentation: 1 }
      if (type === 'generalSeriesModule') return { modality: row.modality }
      if (type === 'modalityLutModule') return { rescaleSlope: 1, rescaleIntercept: 0 }
      return undefined
    }, 1000)
    imageLoader.registerImageLoader('medvision', imageId => ({ promise: (async (): Promise<Types.IImage> => {
      const row = descriptors.get(imageId)
      if (!row) throw new Error('Image is no longer available')
      const frame = Number(imageId.split(':')[2])
      const buffer = await api<ArrayBuffer>('/imaging/instances/' + row.id + '/frames/' + frame, {}, true, 'binary')
      const pixels = new Float32Array(buffer)
      let min = Infinity, max = -Infinity
      for (const value of pixels) { min = Math.min(min, value); max = Math.max(max, value) }
      return {
        imageId, voxelManager: utilities.VoxelManager.createImageVoxelManager({ scalarData: pixels, width: row.columns, height: row.rows, numberOfComponents: 1 }), minPixelValue: min, maxPixelValue: max, slope: 1, intercept: 0,
        windowCenter: row.window_center, windowWidth: row.window_width, voiLUTFunction: Enums.VOILUTFunctionType.LINEAR,
        getPixelData: () => pixels, getCanvas: () => document.createElement('canvas'),
        rows: row.rows, columns: row.columns, height: row.rows, width: row.columns,
        color: false, rgba: false, numberOfComponents: 1, columnPixelSpacing: row.column_pixel_spacing, rowPixelSpacing: row.row_pixel_spacing,
        invert: row.photometric === 'MONOCHROME1', photometricInterpretation: row.photometric,
        sizeInBytes: buffer.byteLength, dataType: 'Float32Array',
      }
    })() }))
  }
  return initialized
}

export default function ViewerPage() {
  const { t } = useTranslation('study')
  const { id = '' } = useParams()
  const location = useLocation()
  const [searchParams] = useSearchParams()
  const element = useRef<HTMLDivElement>(null)
  const viewport = useRef<StackViewport | null>(null)
  const [error, setError] = useState<Error | null>(null)
  const [ready, setReady] = useState(false)
  const [index, setIndex] = useState(0)
  const [center, setCenter] = useState(128)
  const [width, setWidth] = useState(256)
  const [invert, setInvert] = useState(false)
  const study = useQuery({ queryKey: ['study', id, false], queryFn: () => api<Study>('/studies/' + id) })
  const images = useQuery({ queryKey: ['imaging', id], queryFn: () => api<{ items: ImagingInstance[] }>('/studies/' + id + '/imaging') })
  const backEncounterId = searchParams.get('encounter') || study.data?.encounter_id || null
  const section = location.pathname.split('/')[1] || 'doctor'
  const backPath =
    section === 'doctor' && backEncounterId
      ? `/doctor/encounters/${backEncounterId}#section-results`
      : section === 'staff' && backEncounterId
        ? '/imaging/queue'
        : `/${section}/studies/${id}`
  const backLabel =
    section === 'doctor' && backEncounterId
      ? '← Quay lại Hồ sơ Ca khám'
      : section === 'staff' && backEncounterId
        ? '← Quay lại Hàng đợi Chẩn đoán hình ảnh'
        : '← Quay lại Chi tiết Ca ảnh'
  const total = images.data?.items.reduce((n, row) => n + row.frames, 0) ?? 0
  useEffect(() => {
    if (!images.data?.items.length || !element.current) return
    let disposed = false
    let engine: RenderingEngine | undefined
    const imageIds: string[] = []
    const observer = new ResizeObserver(() => engine?.resize(true, false))
    setReady(false); setError(null)
    void (async () => {
      await initialize()
      if (disposed || !element.current) return
      engine = new RenderingEngine('viewer-' + crypto.randomUUID())
      for (const row of images.data.items) for (let frame = 0; frame < row.frames; frame++) {
        const imageId = 'medvision:' + row.id + ':' + frame
        imageIds.push(imageId); descriptors.set(imageId, row)
      }
      engine.enableElement({ viewportId: 'stack', type: Enums.ViewportType.STACK, element: element.current })
      const view = engine.getViewport('stack') as StackViewport
      viewport.current = view
      await view.setStack(imageIds)
      if (disposed) return
      setCenter(images.data.items[0].window_center); setWidth(images.data.items[0].window_width)
      setInvert(images.data.items[0].photometric === 'MONOCHROME1')
      view.render(); observer.observe(element.current); setReady(true)
    })().catch(reason => { if (!disposed) setError(reason instanceof Error ? reason : new Error(t('viewer.renderFailed'))) })
    return () => {
      disposed = true; observer.disconnect(); viewport.current = null; engine?.destroy()
      for (const imageId of imageIds) { descriptors.delete(imageId); if (cache.getImageLoadObject(imageId)) cache.removeImageLoadObject(imageId) }
    }
  }, [images.data])
  const applyWindow = () => { viewport.current?.setProperties({ voiRange: { lower: center - width / 2, upper: center + width / 2 }, invert }); viewport.current?.render() }
  const changeImage = (next: number) => {
    if (!viewport.current || next < 0 || next >= total) return
    void viewport.current.setImageIdIndex(next).then(() => { setIndex(next); viewport.current?.render() }).catch(setError)
  }
  const zoom = (factor: number) => { const v = viewport.current; if (v) { v.setZoom(v.getZoom() * factor); v.render() } }
  const pan = (x: number, y: number) => { const v = viewport.current; if (v) { const p = v.getPan(); v.setPan([p[0] + x, p[1] + y]); v.render() } }
  return <>
    <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2} sx={{ mb: 1.5, alignItems: { sm: 'center' }, justifyContent: 'space-between' }}>
      <Box>
        <PageTitle title={t('viewer.title')} subtitle={t('viewer.subtitle')} />
      </Box>
      <Button component={Link} to={backPath} variant="outlined" sx={{ fontWeight: 700, alignSelf: { xs: 'flex-start', sm: 'center' } }}>
        {backLabel}
      </Button>
    </Stack>
    <QueryState pending={images.isPending} error={images.error || error} retry={images.refetch} />
    {images.data && !total && <Alert severity="info" sx={{ mb: 2 }}>{t('viewer.empty')}</Alert>}
    <Paper variant="outlined" sx={{ p: 2, mb: 2, borderRadius: 3 }}>
      <Stack direction="row" useFlexGap spacing={1} sx={{ mb: 1.5, flexWrap: 'wrap', alignItems: 'center' }}>
        <Button variant="outlined" size="small" disabled={!ready || index === 0} onClick={() => changeImage(index - 1)}>{t('viewer.previous')}</Button>
        <Typography sx={{ alignSelf: 'center', px: 1.5, fontWeight: 700, fontVariantNumeric: 'tabular-nums' }}>{total ? index + 1 : 0} / {total}</Typography>
        <Button variant="outlined" size="small" disabled={!ready || index >= total - 1} onClick={() => changeImage(index + 1)}>{t('viewer.next')}</Button>
        <Button variant="outlined" size="small" disabled={!ready} onClick={() => zoom(1.2)}>{t('viewer.zoomIn')}</Button><Button variant="outlined" size="small" disabled={!ready} onClick={() => zoom(1 / 1.2)}>{t('viewer.zoomOut')}</Button>
        <Button variant="outlined" size="small" disabled={!ready} onClick={() => pan(-30, 0)}>{t('viewer.left')}</Button><Button variant="outlined" size="small" disabled={!ready} onClick={() => pan(30, 0)}>{t('viewer.right')}</Button>
        <Button variant="outlined" size="small" disabled={!ready} onClick={() => pan(0, -30)}>{t('viewer.up')}</Button><Button variant="outlined" size="small" disabled={!ready} onClick={() => pan(0, 30)}>{t('viewer.down')}</Button>
        <Button variant="outlined" size="small" disabled={!ready} onClick={() => { viewport.current?.resetCamera(); viewport.current?.resetProperties(); viewport.current?.render() }}>{t('viewer.reset')}</Button>
      </Stack>
      <Stack direction="row" useFlexGap spacing={1.5} sx={{ flexWrap: 'wrap', alignItems: 'center' }}>
        <TextField size="small" label={t('viewer.windowCenter')} type="number" sx={{ width: { xs: '100%', sm: 170 } }} value={center} onChange={e => setCenter(Number(e.target.value))} />
        <TextField size="small" label={t('viewer.windowWidth')} type="number" sx={{ width: { xs: '100%', sm: 170 } }} value={width} onChange={e => setWidth(Math.max(1, Number(e.target.value)))} />
        <Button variant="contained" size="small" disabled={!ready} onClick={applyWindow}>{t('viewer.applyWindow')}</Button>
        <Button variant="outlined" size="small" disabled={!ready} onClick={() => { setInvert(!invert); viewport.current?.setProperties({ invert: !invert }); viewport.current?.render() }}>{t('viewer.invert')}</Button>
      </Stack>
    </Paper>
    <Box sx={{ height: { xs: '56vh', md: '68vh' }, minHeight: 360, bgcolor: '#050B14', position: 'relative', borderRadius: 3, overflow: 'hidden', border: '1px solid rgba(15, 52, 84, 0.24)', boxShadow: '0 12px 32px rgba(9, 30, 52, 0.16)' }}>
      <Box ref={element} sx={{ width: '100%', height: '100%' }} />
      <ViewerOverlays id={id} viewport={viewport} element={element} ready={ready} />
    </Box>
  </>
}
