import { useEffect, useRef, useState } from 'react'
import { AlertTriangle, Camera, CheckCircle2, FileImage, Loader2, ScanLine, Upload, X } from 'lucide-react'
import { toast } from 'sonner'
import { api } from '@/lib/api'
import { Button } from '@/components/ui/Button'

export interface OcrDocumentResult {
  tipo_documento: string
  numero_documento: string
  nombres: string | null
  apellidos: string | null
  fecha_nacimiento: string | null
  sexo: string | null
  fecha_emision: string | null
  fecha_vencimiento: string | null
  domicilio: string | null
  restrictivo: string | null
  nacionalidad: string | null
  categoria: string | null
  confianza: number
  visitante_existente: boolean
  raw_text: string | null
}

const DOCUMENT_TYPE_LABELS: Record<string, string> = {
  DNI: 'DNI',
  CE: 'Carné de Extranjería',
  LICENCIA: 'Licencia de conducir',
  PASAPORTE: 'Pasaporte',
  RUC: 'RUC',
  DESCONOCIDO: 'Documento no identificado',
}

export function OcrDocumentUpload({ onData }: { onData: (result: OcrDocumentResult) => void }) {
  const [file, setFile] = useState<File | null>(null)
  const [preview, setPreview] = useState<string | null>(null)
  const [isProcessing, setIsProcessing] = useState(false)
  const [result, setResult] = useState<OcrDocumentResult | null>(null)
  const [cameraOpen, setCameraOpen] = useState(false)
  const [cameraError, setCameraError] = useState<string | null>(null)
  const videoRef = useRef<HTMLVideoElement>(null)
  const streamRef = useRef<MediaStream | null>(null)

  const stopCamera = () => {
    streamRef.current?.getTracks().forEach((track) => track.stop())
    streamRef.current = null
    setCameraOpen(false)
  }

  const startCamera = async () => {
    setCameraError(null)
    if (!navigator.mediaDevices?.getUserMedia) {
      setCameraError('Este navegador no permite usar la cámara. Puedes subir una foto existente.')
      return
    }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: {
          facingMode: { ideal: 'environment' },
          width: { ideal: 1920 },
          height: { ideal: 1080 },
        },
        audio: false,
      })
      streamRef.current = stream
      setCameraOpen(true)
      requestAnimationFrame(() => {
        if (videoRef.current) {
          videoRef.current.srcObject = stream
          void videoRef.current.play().catch(() => undefined)
        }
      })
    } catch (error) {
      const message = error instanceof DOMException && error.name === 'NotAllowedError'
        ? 'Permiso de cámara denegado. Habilítala en el navegador o sube una foto existente.'
        : 'No se pudo abrir la cámara. Revisa el permiso o conecta una cámara disponible.'
      setCameraError(message)
    }
  }

  const capturePhoto = async () => {
    const video = videoRef.current
    if (!video || video.videoWidth === 0 || video.videoHeight === 0) {
      setCameraError('La cámara todavía se está iniciando. Espera un momento e inténtalo de nuevo.')
      return
    }
    const canvas = document.createElement('canvas')
    canvas.width = video.videoWidth
    canvas.height = video.videoHeight
    const context = canvas.getContext('2d')
    if (!context) return
    context.drawImage(video, 0, 0, canvas.width, canvas.height)
    const blob = await new Promise<Blob | null>((resolve) => canvas.toBlob(resolve, 'image/jpeg', 0.92))
    if (!blob) {
      setCameraError('No se pudo capturar la foto. Inténtalo nuevamente.')
      return
    }
    setFile(new File([blob], `documento-camara-${Date.now()}.jpg`, { type: 'image/jpeg' }))
    setResult(null)
    stopCamera()
    toast.success('Foto capturada. Pulsa “Extraer datos” para procesarla con OCR.')
  }

  useEffect(() => {
    return () => {
      streamRef.current?.getTracks().forEach((track) => track.stop())
    }
  }, [])

  useEffect(() => {
    if (!file) {
      setPreview(null)
      return
    }
    const url = URL.createObjectURL(file)
    setPreview(url)
    return () => URL.revokeObjectURL(url)
  }, [file])

  const processDocument = async () => {
    if (!file) {
      toast.error('Selecciona primero una imagen del documento')
      return
    }
    setIsProcessing(true)
    setResult(null)
    try {
      const body = new FormData()
      body.append('file', file, file.name)
      const data = await api.postForm<OcrDocumentResult>('/visitantes/porteria/ocr-documento', body)
      setResult(data)
      onData(data)
      if (data.visitante_existente) {
        toast.info('El documento ya está registrado. Revisa la información antes de continuar.')
      } else {
        toast.success('Datos extraídos y formulario completado')
      }
    } catch (error) {
      const rawMessage = error instanceof Error ? error.message : ''
      const isNetworkOrTimeout =
        rawMessage === 'Failed to fetch' ||
        rawMessage.includes('NetworkError') ||
        (error instanceof Error && (error.name === 'TimeoutError' || error.name === 'AbortError'))
      const message = isNetworkOrTimeout
        ? 'No se pudo conectar con el servidor OCR (tiempo agotado, reinicio o límite de memoria). Intenta nuevamente en unos segundos o con una imagen más pequeña.'
        : rawMessage || 'No se pudo procesar el documento'
      toast.error(message)
    } finally {
      setIsProcessing(false)
    }
  }

  return (
    <section className="rounded-xl border border-sunshine-200 bg-sunshine-50/70 p-4" aria-labelledby="ocr-title">
      <div className="flex items-start gap-3">
        <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-white text-sunshine-700 shadow-sm">
          <ScanLine className="h-5 w-5" />
        </span>
        <div>
          <h3 id="ocr-title" className="text-sm font-semibold text-gray-900">Escanear documento con OCR</h3>
          <p className="mt-1 text-xs leading-5 text-gray-500">Sube una foto legible del DNI, Carné de Extranjería, Licencia de conducir o Pasaporte. Los datos se completarán automáticamente.</p>
        </div>
      </div>

      <div className="mt-3 flex justify-end">
        <Button type="button" variant="outline" size="sm" onClick={() => void startCamera()} disabled={isProcessing || cameraOpen}>
          <Camera className="mr-2 h-4 w-4" />Usar cámara
        </Button>
      </div>

      {cameraError && <p className="mt-3 rounded-lg border border-amber-200 bg-amber-50 p-3 text-xs text-amber-800" role="alert">{cameraError}</p>}

      <div className="mt-4 grid gap-4 sm:grid-cols-[1fr_auto] sm:items-end">
        <label className="flex min-h-24 cursor-pointer flex-col items-center justify-center rounded-lg border border-dashed border-sunshine-300 bg-white/80 px-4 py-3 text-center transition hover:bg-white">
          <Upload className="mb-2 h-5 w-5 text-sunshine-600" />
          <span className="text-sm font-medium text-gray-700">{file ? 'Cambiar imagen' : 'Seleccionar imagen del documento'}</span>
          <span className="mt-1 text-xs text-gray-400">JPG, PNG o WEBP · máximo 10 MB</span>
          <input
            type="file"
            accept="image/jpeg,image/png,image/webp"
            capture="environment"
            className="sr-only"
            disabled={isProcessing}
            onChange={(event) => {
              const selected = event.target.files?.[0] || null
              setFile(selected)
              setResult(null)
            }}
          />
        </label>

        {preview && (
          <div className="relative mx-auto h-28 w-40 overflow-hidden rounded-lg border border-gray-200 bg-white shadow-sm">
            <img src={preview} alt="Vista previa del documento" className="h-full w-full object-contain" />
          </div>
        )}
      </div>

      {file && (
        <div className="mt-3 flex items-center justify-between gap-3">
          <span className="flex min-w-0 items-center gap-2 text-xs text-gray-600">
            <FileImage className="h-4 w-4 shrink-0 text-sunshine-600" />
            <span className="truncate">{file.name}</span>
          </span>
          <Button type="button" size="sm" onClick={() => void processDocument()} disabled={isProcessing}>
            {isProcessing ? <><Loader2 className="mr-2 h-4 w-4 animate-spin" />Leyendo…</> : <><ScanLine className="mr-2 h-4 w-4" />Extraer datos</>}
          </Button>
        </div>
      )}

      {result && (
        <div className={`mt-4 rounded-lg border p-3 text-xs ${result.visitante_existente ? 'border-amber-200 bg-amber-50 text-amber-900' : 'border-emerald-200 bg-emerald-50 text-emerald-900'}`}>
          <div className="flex items-center gap-2 font-semibold">
            {result.visitante_existente ? <AlertTriangle className="h-4 w-4" /> : <CheckCircle2 className="h-4 w-4" />}
            {result.visitante_existente ? 'Documento ya registrado' : 'Lectura completada'}
            <span className="ml-auto font-normal">Confianza: {Math.round(result.confianza * 100)}%</span>
          </div>
          <p className="mt-2">Documento: <strong>{DOCUMENT_TYPE_LABELS[result.tipo_documento] || result.tipo_documento} {result.numero_documento || 'no detectado'}</strong></p>
          {(result.nombres || result.apellidos) && <p className="mt-1">Nombre: {[result.nombres, result.apellidos].filter(Boolean).join(' ')}</p>}
          {result.visitante_existente && <p className="mt-1">Verifica si deseas actualizar el registro existente en lugar de crear uno nuevo.</p>}
        </div>
      )}

      {cameraOpen && (
        <div className="fixed inset-0 z-[90] flex items-center justify-center bg-gray-950/70 p-4" role="presentation">
          <section role="dialog" aria-modal="true" aria-labelledby="camera-title" className="w-full max-w-2xl overflow-hidden rounded-2xl bg-gray-950 shadow-2xl">
            <div className="flex items-center justify-between border-b border-white/10 px-5 py-4 text-white">
              <div>
                <h3 id="camera-title" className="font-semibold">Capturar documento</h3>
                <p className="mt-1 text-xs text-gray-300">Centra el documento completo y evita reflejos o desenfoque.</p>
              </div>
              <button type="button" onClick={stopCamera} className="rounded-lg p-2 text-gray-300 hover:bg-white/10 hover:text-white" aria-label="Cerrar cámara"><X className="h-5 w-5" /></button>
            </div>
            <video ref={videoRef} autoPlay playsInline muted className="aspect-video w-full bg-black object-contain" />
            <div className="flex flex-wrap justify-end gap-2 bg-gray-900 px-5 py-4">
              <Button type="button" variant="outline" onClick={stopCamera}>Cancelar</Button>
              <Button type="button" onClick={() => void capturePhoto()}><Camera className="mr-2 h-4 w-4" />Capturar foto</Button>
            </div>
          </section>
        </div>
      )}
    </section>
  )
}
