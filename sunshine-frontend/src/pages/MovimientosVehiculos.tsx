import { useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { ArrowDownToLine, ArrowUpFromLine, Camera, ImagePlus, Truck, X } from 'lucide-react'
import { toast } from 'sonner'
import { api } from '@/lib/api'
import { RecordImage } from '@/components/ui/RecordImage'
import { Button } from '@/components/ui/Button'
import { Card } from '@/components/ui/Card'
import { LoadingSpinner } from '@/components/ui/LoadingSpinner'

type Driver = { id_chofer: number; nombres: string; apellidos: string; brevete: string; activo: boolean }
type Unit = { id_vehiculo: number; placa: string; marca: string; modelo: string; categoria?: { nombre: string } }
type Entry = { id_ingreso: number; id_vehiculo: number; id_chofer: number; ingresado_en: string; procedencia: string; estado: string; vehiculo_placa?: string; chofer_nombre?: string; chofer_brevete?: string }
type Exit = { id_salida: number; id_ingreso: number; id_chofer: number; salido_en: string; destino: string; chofer_brevete?: string }
type NewEntry = { id_ingreso: number }
type NewExit = { id_salida: number }
const input = 'h-10 w-full rounded-lg border border-gray-200 bg-white px-3 text-sm text-gray-900 outline-none focus:border-sunshine-500 focus:ring-2 focus:ring-sunshine-100'
function timestamp(value: string) { return new Date(value).toLocaleString('es-PE') }

export function MovimientosVehiculos() {
  const qc = useQueryClient()
  const [mode, setMode] = useState<'ingreso' | 'salida'>('ingreso')
  const [vehicle, setVehicle] = useState('')
  const [driver, setDriver] = useState('')
  const [origin, setOrigin] = useState('')
  const [destination, setDestination] = useState('')
  const [observation, setObservation] = useState('')
  const [photo, setPhoto] = useState<File | null>(null)
  const { data: units = [], isLoading: loadingUnits } = useQuery({ queryKey: ['vehiculos', 'plant-only'], queryFn: () => api.get<Unit[]>('/vehiculos', { searchParams: { tipo: 'CAMIONETA', categoria: 'PLANTA', page_size: '100' } }) })
  const { data: drivers = [] } = useQuery({ queryKey: ['choferes', 'activos'], queryFn: () => api.get<Driver[]>('/choferes', { searchParams: { page_size: '100' } }) })
  const { data: open = [], isLoading: loadingOpen } = useQuery({ queryKey: ['ingresos-vehiculo', 'abiertos'], queryFn: () => api.get<Entry[]>('/ingresos/vehiculo/abiertos/lista') })
  const { data: history = [] } = useQuery({ queryKey: ['ingresos-vehiculo', 'historial-planta'], queryFn: () => api.get<Entry[]>('/ingresos/vehiculo', { searchParams: { page_size: '100' } }) })
  const { data: exits = [] } = useQuery({ queryKey: ['salidas-vehiculo', 'historial-planta'], queryFn: () => api.get<Exit[]>('/salidas/vehiculo', { searchParams: { page_size: '100' } }) })
  const activeUnits = units
  const openPlant = open.filter((item) => activeUnits.some((unit) => unit.id_vehiculo === item.id_vehiculo))
  const unitForEntry = (entry: Entry) => activeUnits.find((unit) => unit.id_vehiculo === entry.id_vehiculo)
  const save = useMutation({
    mutationFn: async () => {
      const date = new Date().toISOString()
      if (mode === 'ingreso') {
        const ingreso = await api.post<NewEntry>('/ingresos/vehiculo', { id_vehiculo: Number(vehicle), id_chofer: Number(driver), ingresado_en: date, procedencia: origin.trim(), observacion_condicion: observation.trim() || undefined })
        const photoSaved = photo ? await uploadPhoto(ingreso.id_ingreso, 'INGRESO', undefined, photo) : null
        return { photoSaved }
      }
      const selected = openPlant.find((item) => item.id_ingreso.toString() === vehicle)
      if (!selected) throw new Error('Selecciona una unidad que esté dentro de planta')
      const salida = await api.post<NewExit>('/salidas/vehiculo', { id_ingreso: selected.id_ingreso, id_chofer: Number(driver), salido_en: date, destino: destination.trim(), observacion: observation.trim() || undefined })
      const photoSaved = photo ? await uploadPhoto(selected.id_ingreso, 'SALIDA', salida.id_salida, photo) : null
      return { photoSaved }
    },
    onSuccess: async ({ photoSaved }) => { await qc.invalidateQueries({ queryKey: ['ingresos-vehiculo'] }); await qc.invalidateQueries({ queryKey: ['vehiculos'] }); setVehicle(''); setDriver(''); setOrigin(''); setDestination(''); setObservation(''); setPhoto(null); toast.success(mode === 'ingreso' ? 'Ingreso registrado' : 'Salida registrada'); if (photoSaved === false) toast.error('El movimiento se guardó, pero no se pudo adjuntar la imagen.') },
    onError: (e) => toast.error(e instanceof Error ? e.message : 'No se pudo registrar el movimiento')
  })
  const valid = Boolean(driver && (mode === 'ingreso' ? vehicle && origin.trim() : vehicle && destination.trim()) && !(photo && mode === 'ingreso' && !observation.trim()))
  return <div className="mx-auto max-w-6xl space-y-6">
    <div><p className="text-xs font-semibold uppercase tracking-[.18em] text-sunshine-700">Operación · Flota propia</p><h1 className="mt-2 text-3xl font-semibold text-gray-950">Movimientos de unidades</h1><p className="mt-2 text-sm text-gray-500">Cada ingreso y salida abre un ciclo independiente y conserva el chofer de ese tramo.</p></div>
    <div className="grid gap-5 lg:grid-cols-[minmax(0,1fr)_minmax(320px,.85fr)]">
      <Card className="p-5 sm:p-6"><div className="mb-5 flex gap-2"><Button type="button" variant={mode === 'ingreso' ? 'default' : 'outline'} onClick={() => { setMode('ingreso'); setVehicle(''); setPhoto(null) }}><ArrowDownToLine className="mr-2 h-4 w-4"/>Registrar ingreso</Button><Button type="button" variant={mode === 'salida' ? 'default' : 'outline'} onClick={() => { setMode('salida'); setVehicle(''); setPhoto(null) }}><ArrowUpFromLine className="mr-2 h-4 w-4"/>Registrar salida</Button></div>
        <form className="space-y-4" onSubmit={(e) => { e.preventDefault(); if (valid) save.mutate() }}>
          <label className="block space-y-1.5 text-xs font-semibold text-gray-600">{mode === 'ingreso' ? 'Camioneta' : 'Unidad actualmente en planta'}<select required className={input} value={vehicle} onChange={(e) => setVehicle(e.target.value)}><option value="">Seleccionar unidad</option>{(mode === 'ingreso' ? activeUnits : openPlant.map((entry) => unitForEntry(entry)).filter((unit): unit is Unit => Boolean(unit))).map((unit) => <option value={mode === 'ingreso' ? unit.id_vehiculo : openPlant.find((entry) => entry.id_vehiculo === unit.id_vehiculo)?.id_ingreso} key={unit.id_vehiculo}>{unit.placa} · {unit.marca} {unit.modelo}{mode === 'salida' ? ' · dentro' : ''}</option>)}</select></label>
          <label className="block space-y-1.5 text-xs font-semibold text-gray-600">Chofer de este movimiento<select required className={input} value={driver} onChange={(e) => setDriver(e.target.value)}><option value="">Seleccionar chofer</option>{drivers.filter((item) => item.activo).map((item) => <option key={item.id_chofer} value={item.id_chofer}>{item.nombres} {item.apellidos} · {item.brevete}</option>)}</select></label>
          {mode === 'ingreso' ? <label className="block space-y-1.5 text-xs font-semibold text-gray-600">Procedencia<InputLike value={origin} onChange={setOrigin} placeholder="Lugar de procedencia" /></label> : <label className="block space-y-1.5 text-xs font-semibold text-gray-600">Destino<InputLike value={destination} onChange={setDestination} placeholder="Lugar de destino" /></label>}
          <label className="block space-y-1.5 text-xs font-semibold text-gray-600">Observación de condición / movimiento<textarea className="min-h-20 w-full rounded-lg border border-gray-200 bg-white px-3 py-2 text-sm outline-none focus:border-sunshine-500" value={observation} onChange={(e) => setObservation(e.target.value)} placeholder="Opcional" /></label>
          <div className="space-y-2 rounded-xl border border-dashed border-orange-200 bg-orange-50/50 p-3.5"><p className="text-xs font-semibold text-[#973712]">{mode === 'ingreso' ? 'Imagen del ingreso (opcional)' : 'Imagen de la salida (opcional)'}</p><div className="flex flex-wrap gap-2"><label className="inline-flex min-h-9 cursor-pointer items-center gap-2 rounded-lg border border-orange-200 bg-white px-3 text-xs font-semibold text-[#783b18] transition hover:bg-orange-50"><Camera className="h-4 w-4"/>Tomar foto<input type="file" accept="image/jpeg,image/png,image/webp" capture="environment" className="sr-only" onChange={(event) => setPhoto(event.target.files?.[0] ?? null)} /></label><label className="inline-flex min-h-9 cursor-pointer items-center gap-2 rounded-lg border border-gray-200 bg-white px-3 text-xs font-semibold text-gray-700 transition hover:bg-gray-50"><ImagePlus className="h-4 w-4 text-[#285b40]"/>Elegir imagen<input type="file" accept="image/jpeg,image/png,image/webp" className="sr-only" onChange={(event) => setPhoto(event.target.files?.[0] ?? null)} /></label></div><p className="text-[11px] text-gray-500">JPEG, PNG o WebP · máximo 10 MB</p>{photo && <div className="flex items-center justify-between gap-2 rounded-lg bg-white px-3 py-2 text-xs text-gray-700"><span className="min-w-0 truncate">{photo.name}</span><button type="button" onClick={() => setPhoto(null)} className="rounded p-1 text-gray-400 hover:bg-gray-100 hover:text-gray-700" aria-label="Quitar foto"><X className="h-4 w-4"/></button></div>}{photo && mode === 'ingreso' && !observation.trim() && <p className="text-[11px] font-medium text-orange-800">Para adjuntar una foto de ingreso, agrega una observación de condición.</p>}</div>
          <Button disabled={!valid || save.isPending} className="w-full">{save.isPending ? 'Guardando…' : mode === 'ingreso' ? 'Confirmar ingreso' : 'Confirmar salida'}</Button>
        </form>
      </Card>
      <Card className="overflow-hidden"><div className="border-b border-gray-100 p-5"><h2 className="font-semibold text-gray-900">Unidades dentro de planta</h2><p className="mt-1 text-xs text-gray-500">Puedes asignar un chofer distinto en cada siguiente ciclo.</p></div>{loadingOpen || loadingUnits ? <div className="flex justify-center py-12"><LoadingSpinner/></div> : <div className="divide-y divide-gray-100">{openPlant.map((entry) => { const unit = unitForEntry(entry); return <div key={entry.id_ingreso} className="flex items-start gap-3 p-4"><RecordImage kind="vehicle" seed={entry.id_ingreso} className="h-9 w-9"/><div className="min-w-0 flex-1"><p className="font-mono text-sm font-semibold text-gray-900">{unit?.placa || entry.vehiculo_placa}</p><p className="mt-1 truncate text-xs text-gray-500">Chofer: {(() => { const person = drivers.find((item) => item.id_chofer === entry.id_chofer); return person ? `${person.nombres} ${person.apellidos}` : `chofer #${entry.id_chofer}` })()} · ingresó {timestamp(entry.ingresado_en)}</p></div></div>})}{openPlant.length === 0 && <p className="p-8 text-center text-sm text-gray-500">Todas las camionetas están fuera.</p>}</div>}</Card>
    </div>
    <Card className="overflow-hidden"><div className="border-b border-gray-100 p-5"><h2 className="font-semibold text-gray-900">Historial reciente</h2><p className="mt-1 text-xs text-gray-500">Cada ingreso conserva su chofer y, al salir, se registra también el chofer de salida.</p></div><div className="overflow-x-auto"><table className="w-full min-w-[900px] text-left text-sm"><thead className="bg-gray-50 text-xs uppercase text-gray-500"><tr><th className="px-5 py-3">Unidad</th><th className="px-5 py-3">Chofer de ingreso</th><th className="px-5 py-3">Ingreso</th><th className="px-5 py-3">Chofer de salida</th><th className="px-5 py-3">Salida</th><th className="px-5 py-3">Estado</th></tr></thead><tbody className="divide-y divide-gray-100">{history.filter((item) => activeUnits.some((unit) => unit.id_vehiculo === item.id_vehiculo)).map((item) => { const exit = exits.find((candidate) => candidate.id_ingreso === item.id_ingreso); return <tr key={item.id_ingreso}><td className="px-5 py-3 font-mono font-semibold"><div className="flex items-center gap-2"><RecordImage kind="vehicle" seed={item.id_ingreso} className="h-8 w-8"/>{unitForEntry(item)?.placa || item.vehiculo_placa}</div></td><td className="px-5 py-3">{(() => { const person = drivers.find((candidate) => candidate.id_chofer === item.id_chofer); return person ? `${person.nombres} ${person.apellidos}` : `chofer #${item.id_chofer}` })()}</td><td className="px-5 py-3 text-gray-500">{timestamp(item.ingresado_en)}</td><td className="px-5 py-3">{exit ? (() => { const person = drivers.find((candidate) => candidate.id_chofer === exit.id_chofer); return person ? `${person.nombres} ${person.apellidos}` : `chofer #${exit.id_chofer}` })() : '—'}</td><td className="px-5 py-3 text-gray-500">{exit ? timestamp(exit.salido_en) : '—'}</td><td className="px-5 py-3">{item.estado === 'DENTRO' ? 'Dentro' : 'Salió'}</td></tr>})}</tbody></table></div></Card>
  </div>
}
function InputLike({ value, onChange, placeholder }: { value: string; onChange: (value: string) => void; placeholder: string }) { return <input required className={input} value={value} onChange={(e) => onChange(e.target.value)} placeholder={placeholder}/> }

async function uploadPhoto(ingresoId: number, evento: 'INGRESO' | 'SALIDA', salidaId: number | undefined, photo: File): Promise<boolean> {
  const form = new FormData()
  form.append('ingreso_id', String(ingresoId))
  form.append('evento', evento)
  if (salidaId !== undefined) form.append('salida_id', String(salidaId))
  form.append('file', photo)
  try {
    await api.postForm('/fotos', form)
    return true
  } catch {
    return false
  }
}
