import { useEffect, useState } from 'react'
import { useMutation } from '@tanstack/react-query'
import { AlertTriangle, X } from 'lucide-react'
import { toast } from 'sonner'
import { api } from '@/lib/api'
import { Button } from '@/components/ui/Button'
import { Input } from '@/components/ui/Input'
import { LoadingSpinner } from '@/components/ui/LoadingSpinner'

type EstadoRegistro = 'PATIO' | 'DESPACHADO' | 'RETENIDO'

interface RegistroContenedor {
  id_registro: number
  codigo_contenedor: string | null
  fecha: string
  hora_ingreso: string | null
  hora_salida: string | null
  motivo: string | null
  id_chofer: number | null
  conductor: string | null
  brevete: string | null
  placa_tracto: string | null
  placa_carreta: string | null
  marca: string | null
  empresa_transportista: string | null
  guia_transportista: string | null
  guia_sunshine: string | null
  nave: string | null
  precinto_sunshine: string | null
  precinto_senasa: string | null
  precinto_aphis: string | null
  contenido: string | null
  destino: string | null
  observacion: string | null
  estado: EstadoRegistro
  nota_estado: string | null
}

interface SalidaForm {
  fecha: string
  codigo_contenedor: string
  hora_ingreso: string
  hora_salida: string
  motivo: string
  id_chofer: string
  conductor: string
  brevete: string
  placa_tracto: string
  placa_carreta: string
  marca: string
  empresa_transportista: string
  guia_transportista: string
  guia_sunshine: string
  nave: string
  precinto_sunshine: string
  precinto_senasa: string
  precinto_aphis: string
  contenido: string
  destino: string
  observacion: string
  nota_estado: string
}

const inputClass = 'h-10 w-full rounded-lg border border-gray-200 bg-white px-3 text-sm text-gray-900 outline-none transition placeholder:text-gray-400 focus:border-sunshine-500 focus:ring-2 focus:ring-sunshine-100'
const textareaClass = 'min-h-24 w-full resize-y rounded-lg border border-gray-200 bg-white px-3 py-2.5 text-sm text-gray-900 outline-none transition placeholder:text-gray-400 focus:border-sunshine-500 focus:ring-2 focus:ring-sunshine-100'

function nowTime() {
  const now = new Date()
  return `${String(now.getHours()).padStart(2, '0')}:${String(now.getMinutes()).padStart(2, '0')}`
}

function toForm(item: RegistroContenedor): SalidaForm {
  return {
    fecha: item.fecha,
    codigo_contenedor: item.codigo_contenedor || '',
    hora_ingreso: item.hora_ingreso?.slice(0, 5) || '',
    hora_salida: item.hora_salida?.slice(0, 5) || nowTime(),
    motivo: item.motivo || '',
    id_chofer: item.id_chofer?.toString() || '',
    conductor: item.conductor || '',
    brevete: item.brevete || '',
    placa_tracto: item.placa_tracto || '',
    placa_carreta: item.placa_carreta || '',
    marca: item.marca || '',
    empresa_transportista: item.empresa_transportista || '',
    guia_transportista: item.guia_transportista || '',
    guia_sunshine: item.guia_sunshine || '',
    nave: item.nave || '',
    precinto_sunshine: item.precinto_sunshine || '',
    precinto_senasa: item.precinto_senasa || '',
    precinto_aphis: item.precinto_aphis || '',
    contenido: item.contenido || '',
    destino: item.destino || '',
    observacion: item.observacion || '',
    nota_estado: item.nota_estado || ''
  }
}

const textFields: (keyof SalidaForm)[] = [
  'placa_carreta', 'marca', 'empresa_transportista', 'guia_transportista', 'guia_sunshine',
  'nave', 'precinto_sunshine', 'precinto_senasa', 'precinto_aphis', 'contenido', 'destino'
]

export function SalidaContenedorDialog({ codigoContenedor, onClose, onSaved }: { codigoContenedor: string | null; onClose: () => void; onSaved: () => void }) {
  const [form, setForm] = useState<SalidaForm | null>(null)
  const [registroId, setRegistroId] = useState<number | null>(null)
  const [isLoading, setIsLoading] = useState(false)
  const [loadError, setLoadError] = useState<string | null>(null)

  useEffect(() => {
    if (!codigoContenedor) {
      setForm(null)
      setRegistroId(null)
      setLoadError(null)
      setIsLoading(false)
      return
    }
    setIsLoading(true)
    setLoadError(null)
    api.get<RegistroContenedor>(`/registros-contenedores/ultimo/${codigoContenedor}`)
      .then((data) => {
        setRegistroId(data.id_registro)
        setForm(toForm(data))
      })
      .catch((err) => {
        setLoadError(err instanceof Error ? err.message : 'No se pudo cargar el movimiento')
      })
      .finally(() => setIsLoading(false))
  }, [codigoContenedor])

  const save = useMutation({
    mutationFn: (values: SalidaForm) => {
      if (registroId == null) throw new Error('ID de movimiento no disponible')
      const payload = {
        ...values,
        id_chofer: values.id_chofer ? Number(values.id_chofer) : null,
        hora_ingreso: values.hora_ingreso || null,
        hora_salida: values.hora_salida || null,
        estado: 'DESPACHADO' as EstadoRegistro,
        ...Object.fromEntries(Object.entries(values)
          .filter(([key]) => !['id_chofer', 'hora_ingreso', 'hora_salida'].includes(key))
          .map(([key, value]) => [key, String(value).trim() || null])),
      }
      return api.put(`/registros-contenedores/${registroId}`, payload)
    },
    onSuccess: () => {
      toast.success('Salida registrada, contenedor despachado')
      onSaved()
      onClose()
    },
    onError: (error) => toast.error(error instanceof Error ? error.message : 'No se pudo registrar la salida')
  })

  if (!codigoContenedor) return null

  const update = (field: keyof SalidaForm, value: string) => setForm((current) => current ? { ...current, [field]: value.toUpperCase() } : current)
  const setRaw = (field: keyof SalidaForm, value: string) => setForm((current) => current ? { ...current, [field]: value } : current)

  return <div className="fixed inset-0 z-[70] flex items-center justify-center bg-gray-950/45 p-3 sm:p-6" role="presentation" onMouseDown={(event) => { if (event.target === event.currentTarget && !save.isPending) onClose() }}>
    <section role="dialog" aria-modal="true" aria-labelledby="salida-contenedor-title" className="flex max-h-[94vh] w-full max-w-4xl flex-col overflow-hidden rounded-2xl bg-gray-50 shadow-2xl">
      <div className="flex items-start justify-between border-b border-gray-200 bg-white px-5 py-4 sm:px-7">
        <div>
          <p className="text-xs font-semibold uppercase tracking-[0.16em] text-sunshine-700">Salida de patio</p>
          <h2 id="salida-contenedor-title" className="mt-1 text-xl font-semibold text-gray-950">Registrar salida · {form?.codigo_contenedor || ''}</h2>
          <p className="mt-1 text-sm text-gray-500">Completa la documentación de salida. Al guardar, el movimiento queda despachado.</p>
        </div>
        <Button type="button" variant="ghost" aria-label="Cerrar" onClick={onClose} disabled={save.isPending || isLoading}><X className="h-4 w-4" /></Button>
      </div>

      {isLoading || (!form && !loadError) ? <div className="flex justify-center py-16"><LoadingSpinner size="lg" /></div> : loadError ? <div className="flex flex-col items-center justify-center py-20 text-center"><p className="text-sm text-red-600">{loadError}</p><Button onClick={onClose}>Cerrar</Button></div> : <form onSubmit={(event) => { event.preventDefault(); save.mutate(form) }} className="flex min-h-0 flex-1 flex-col">
        <div className="min-h-0 flex-1 space-y-4 overflow-y-auto p-4 sm:p-6">
          <section className="rounded-xl border border-gray-200 bg-white p-4 sm:p-5">
            <div className="mb-4 flex items-start gap-3"><span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-sunshine-50 text-xs font-bold text-sunshine-800">01</span><div><h3 className="text-sm font-semibold text-gray-900">Datos del ingreso</h3><p className="mt-0.5 text-xs text-gray-500">Movimiento abierto en patio</p></div></div>
            <div className="grid gap-3 text-sm sm:grid-cols-2 lg:grid-cols-4">
              <div><p className="text-xs text-gray-500">Contenedor</p><p className="font-semibold">{form.codigo_contenedor}</p></div>
              <div><p className="text-xs text-gray-500">Ingreso</p><p className="font-semibold">{form.fecha} · {form.hora_ingreso}</p></div>
              <div><p className="text-xs text-gray-500">Chofer</p><p className="font-semibold">{form.conductor || '—'} · {form.brevete || '—'}</p></div>
              <div><p className="text-xs text-gray-500">Placa tracto</p><p className="font-semibold">{form.placa_tracto || '—'}</p></div>
            </div>
            <div className="mt-4 grid gap-4 sm:grid-cols-2">
              <label className="block space-y-1.5 text-xs font-semibold text-gray-600">Hora de salida<span className="ml-1 text-red-600">*</span><Input required type="time" value={form.hora_salida} onChange={(event) => setRaw('hora_salida', event.target.value)} /></label>
              <label className="block space-y-1.5 text-xs font-semibold text-gray-600">Placa tracto<span className="ml-1 text-red-600">*</span><Input required value={form.placa_tracto} onChange={(event) => update('placa_tracto', event.target.value)} placeholder="Ej. F0F-711" className="font-mono" /></label>
            </div>
          </section>

          <section className="rounded-xl border border-gray-200 bg-white p-4 sm:p-5">
            <div className="mb-4 flex items-start gap-3"><span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-sunshine-50 text-xs font-bold text-sunshine-800">02</span><div><h3 className="text-sm font-semibold text-gray-900">Transporte y documentación de salida</h3><p className="mt-0.5 text-xs text-gray-500">Guía de remisión, placas, precintos, carga y destino</p></div></div>
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
              <label className="block space-y-1.5 text-xs font-semibold text-gray-600">Placa carreta<Input value={form.placa_carreta} onChange={(event) => update('placa_carreta', event.target.value)} className="font-mono" /></label>
              <label className="block space-y-1.5 text-xs font-semibold text-gray-600">Marca<Input value={form.marca} onChange={(event) => update('marca', event.target.value)} /></label>
              <label className="block space-y-1.5 text-xs font-semibold text-gray-600">Empresa transportista<Input value={form.empresa_transportista} onChange={(event) => update('empresa_transportista', event.target.value)} /></label>
              {textFields.filter((field) => ['guia_transportista', 'guia_sunshine', 'nave', 'precinto_sunshine', 'precinto_senasa', 'precinto_aphis', 'contenido', 'destino'].includes(field)).map((field) => <label key={field} className="block space-y-1.5 text-xs font-semibold text-gray-600">{labelFor(field)}<Input value={form[field]} onChange={(event) => update(field, event.target.value)} /></label>)}
            </div>
          </section>

          <section className="rounded-xl border border-gray-200 bg-white p-4 sm:p-5">
            <div className="mb-4 flex items-start gap-3"><span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-sunshine-50 text-xs font-bold text-sunshine-800">03</span><div><h3 className="text-sm font-semibold text-gray-900">Observaciones</h3><p className="mt-0.5 text-xs text-gray-500">Notas operativas</p></div></div>
            <label className="block space-y-1.5 text-xs font-semibold text-gray-600">Observación<textarea className={textareaClass} value={form.observacion} onChange={(event) => setRaw('observacion', event.target.value)} placeholder="Notas, incidencias o sustento de retención..." /></label>
          </section>

          <p className="flex items-center gap-2 text-xs text-gray-500"><AlertTriangle className="h-4 w-4 text-amber-500" />La hora de salida es obligatoria: sin ella no se puede marcar el contenedor como despachado.</p>
        </div>
        <div className="flex justify-end gap-2 border-t border-gray-200 bg-white px-5 py-4 sm:px-7">
          <Button type="button" variant="outline" onClick={onClose} disabled={save.isPending}>Cancelar</Button>
          <Button type="submit" disabled={save.isPending || !form.hora_salida || !form.placa_tracto}>{save.isPending ? 'Guardando…' : 'Confirmar salida'}</Button>
        </div>
      </form>}
    </section>
  </div>
}

function labelFor(field: keyof SalidaForm) {
  const labels: Partial<Record<keyof SalidaForm, string>> = {
    guia_transportista: 'Guía transportista N°',
    guia_sunshine: 'Guía Sunshine N°',
    nave: 'Nave',
    precinto_sunshine: 'N° precinto Sunshine',
    precinto_senasa: 'N° precinto SENASA',
    precinto_aphis: 'N° precinto APHIS',
    contenido: 'Contenido',
    destino: 'Destino',
  }
  return labels[field] || field
}
