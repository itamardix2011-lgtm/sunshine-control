import { useMemo, useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { AlertTriangle, ArrowRight, Container, DoorOpen, RefreshCw, Truck, Warehouse } from 'lucide-react'
import { toast } from 'sonner'
import { api } from '@/lib/api'
import { useAuth } from '@/providers/AuthProvider'
import { SalidaContenedorDialog } from '@/components/contenedores/SalidaContenedorDialog'
import { RecordImage } from '@/components/ui/RecordImage'
import { Badge } from '@/components/ui/Badge'
import { Button } from '@/components/ui/Button'
import { Card } from '@/components/ui/Card'
import { LoadingSpinner } from '@/components/ui/LoadingSpinner'

type StateName = 'EN_PATIO' | 'EN_OBSERVACION' | 'RETENIDO' | 'EN_CARGA' | 'DESPACHADO' | 'EN_TRANSITO'
interface YardItem { id_estado: number; id_ingreso: number; estado: StateName; zona?: string; posicion?: string; fecha_estado_actual: string; ingreso_placa?: string; ingreso_tracto?: string; ingreso_carreta?: string; ingreso_chofer?: string; codigo_contenedor?: string; temperatura_actual?: number | null; precintos_verificados?: boolean }
interface YardDashboard { total_en_patio: number; total_en_observacion: number; total_retenidos: number; total_en_carga: number; total_despachados: number; total_en_transito: number; retenidos_sin_motivo: number; observacion_mas_24h: number; reefers_sin_temperatura: number; ultimos_movimientos: { tipo: string; placa_identificador: string; estado_anterior?: StateName; estado_nuevo: StateName; realizado_por: string; realizado_en: string; zona?: string }[] }
interface YardState { id_ingreso: number; tipo: 'vehiculo' | 'contenedor'; identifier: string; estado: StateName; fecha: string; zona?: string; position?: string; chofer?: string; temperatura?: number | null }
const states: StateName[] = ['EN_PATIO', 'EN_OBSERVACION', 'RETENIDO', 'EN_CARGA', 'DESPACHADO', 'EN_TRANSITO']
const label = (value?: string) => value?.replace(/_/g, ' ').toLowerCase().replace(/(^|\s)\S/g, (letter: string) => letter.toUpperCase()) || '—'
const stateBadge: Record<StateName, 'info' | 'warning' | 'destructive' | 'default' | 'success' | 'secondary'> = { EN_PATIO: 'info', EN_OBSERVACION: 'warning', RETENIDO: 'destructive', EN_CARGA: 'default', DESPACHADO: 'success', EN_TRANSITO: 'secondary' }

export function Patio({ tipoInicial }: { tipoInicial?: 'vehiculo' | 'contenedor' }) {
  const queryClient = useQueryClient()
  const { user } = useAuth()
  const [filter, setFilter] = useState('TODOS')
  const [selected, setSelected] = useState<YardState | null>(null)
  const [nextState, setNextState] = useState<StateName>('EN_OBSERVACION')
  const [zone, setZone] = useState('')
  const [position, setPosition] = useState('')
  const [reason, setReason] = useState('')
  const [salidaId, setSalidaId] = useState<string | null>(null)
  const canUpdateContenedor = user?.permissions?.includes('contenedor:update') ?? false

  const dashboard = useQuery({ queryKey: ['patioDashboard'], queryFn: () => api.get<YardDashboard>('/patio/dashboard'), refetchInterval: 60000 })
  const vehicles = useQuery({ queryKey: ['patioVehicles'], queryFn: () => api.get<YardItem[]>('/patio/vehiculos', { searchParams: { page_size: '200' } }), refetchInterval: 60000 })
  const containers = useQuery({ queryKey: ['patioContainers'], queryFn: () => api.get<YardItem[]>('/patio/contenedores-movimientos', { searchParams: { page_size: '200' } }), refetchInterval: 60000 })

  const allRows = useMemo<YardState[]>(() => [
    ...(vehicles.data ?? []).map((item) => ({ id_ingreso: item.id_ingreso, tipo: 'vehiculo' as const, identifier: item.ingreso_placa || `Ingreso #${item.id_ingreso}`, estado: item.estado, fecha: item.fecha_estado_actual, zona: item.zona, position: item.posicion, chofer: item.ingreso_chofer })),
    ...(containers.data ?? []).map((item) => ({ id_ingreso: item.id_registro, tipo: 'contenedor' as const, identifier: item.codigo_contenedor || `${item.ingreso_tracto || 'Tracto'} / ${item.ingreso_carreta || ''}`, estado: item.estado, fecha: item.fecha_estado_actual, zona: item.zona, position: item.posicion, chofer: item.ingreso_chofer, temperatura: item.temperatura_actual }))
  ].sort((a, b) => b.fecha.localeCompare(a.fecha)), [vehicles.data, containers.data])
  const scopedRows = useMemo(() => allRows.filter((item) => !tipoInicial || item.tipo === tipoInicial), [allRows, tipoInicial])
  const patioRows = useMemo(() => scopedRows.filter((item) => item.tipo !== 'contenedor' || item.estado !== 'DESPACHADO'), [scopedRows])
  const rows = useMemo(() => patioRows.filter((item) => filter === 'TODOS' || item.estado === filter), [patioRows, filter])

  const changeState = useMutation({
    mutationFn: () => {
      if (!selected) throw new Error('Selecciona un recurso')
      if (selected.tipo === 'contenedor') {
        return api.post('/patio/contenedores-movimientos/cambio-estado', { id_registro: selected.id_ingreso, nuevo_estado: nextState, motivo: reason || undefined })
      }
      return api.post('/patio/cambio-estado-rapido', { id_ingreso: selected.id_ingreso, tipo: selected.tipo, nuevo_estado: nextState, zona: zone || undefined, posicion: position || undefined, motivo: reason || undefined })
    },
    onSuccess: async () => {
      await Promise.all([queryClient.invalidateQueries({ queryKey: ['patioDashboard'] }), queryClient.invalidateQueries({ queryKey: ['patioVehicles'] }), queryClient.invalidateQueries({ queryKey: ['patioContainers'] }), queryClient.invalidateQueries({ queryKey: ['dashboardStats'] })])
      toast.success('Estado de patio actualizado')
      setSelected(null)
    },
    onError: (error) => toast.error(error instanceof Error ? error.message : 'No se pudo cambiar el estado')
  })
  const isLoading = dashboard.isLoading || vehicles.isLoading || containers.isLoading
  const d = dashboard.data
  const recentMovements = d?.ultimos_movimientos?.filter((movement) => !tipoInicial || (tipoInicial === 'vehiculo' ? /veh[ií]culo/i.test(movement.tipo) : /contenedor/i.test(movement.tipo))) ?? []
  const stateStats = [
    { name: 'EN_PATIO', label: 'En patio', value: patioRows.filter((item) => item.estado === 'EN_PATIO').length, tone: 'border-l-blue-500' },
    { name: 'EN_OBSERVACION', label: 'En observación', value: patioRows.filter((item) => item.estado === 'EN_OBSERVACION').length, tone: 'border-l-amber-500' },
    { name: 'RETENIDO', label: 'Retenidos', value: patioRows.filter((item) => item.estado === 'RETENIDO').length, tone: 'border-l-red-500' },
    { name: 'EN_CARGA', label: 'En carga', value: patioRows.filter((item) => item.estado === 'EN_CARGA').length, tone: 'border-l-violet-500' },
    { name: 'DESPACHADO', label: 'Despachados', value: patioRows.filter((item) => item.estado === 'DESPACHADO').length, tone: 'border-l-emerald-500' },
    { name: 'EN_TRANSITO', label: 'En tránsito', value: patioRows.filter((item) => item.estado === 'EN_TRANSITO').length, tone: 'border-l-cyan-500' }
  ]

  return <div className="mx-auto max-w-[1600px] space-y-6">
    <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-end"><div><p className="mb-2 text-xs font-semibold uppercase tracking-[0.18em] text-sunshine-700">Control operacional</p><h1 className="text-3xl font-semibold tracking-tight text-gray-950">{tipoInicial === 'contenedor' ? 'Patio de contenedores' : tipoInicial === 'vehiculo' ? 'Patio de unidades de planta' : 'Patio'}</h1><p className="mt-2 text-sm text-gray-500">{tipoInicial ? 'Seguimiento de estado, zona y posición de los recursos seleccionados.' : 'Seguimiento en planta de vehículos y contenedores.'}</p></div><Button variant="outline" onClick={() => { dashboard.refetch(); vehicles.refetch(); containers.refetch() }}><RefreshCw className="mr-2 h-4 w-4" />Actualizar</Button></div>
    {isLoading ? <div className="flex h-56 items-center justify-center"><LoadingSpinner size="lg" /></div> : <>
      {dashboard.isError && <div className="rounded-xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-800">No se pudieron cargar los indicadores. Revisa el permiso patio:read y la conexión con la API.</div>}
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3 2xl:grid-cols-6">{stateStats.map((stat) => <button key={stat.name} onClick={() => setFilter(filter === stat.name ? 'TODOS' : stat.name)} className={`rounded-xl border border-gray-200 border-l-4 ${stat.tone} bg-white p-4 text-left shadow-sm transition hover:-translate-y-0.5 hover:shadow-md ${filter === stat.name ? 'ring-2 ring-sunshine-200' : ''}`}><p className="text-xs font-medium text-gray-500">{stat.label}</p><p className="mt-2 text-2xl font-semibold text-gray-900">{stat.value.toLocaleString('es-PE')}</p></button>)}</div>
      {!tipoInicial && ((d?.retenidos_sin_motivo ?? 0) > 0 || (d?.observacion_mas_24h ?? 0) > 0 || (d?.reefers_sin_temperatura ?? 0) > 0) && <div className="grid gap-3 md:grid-cols-3"><Alert value={d?.retenidos_sin_motivo ?? 0} text="Retenciones sin motivo" /><Alert value={d?.observacion_mas_24h ?? 0} text="Observaciones de más de 24 h" /><Alert value={d?.reefers_sin_temperatura ?? 0} text="Reefers sin temperatura actual" /></div>}
      <div className="grid gap-5 xl:grid-cols-[1.4fr_0.6fr]">
        <Card className="overflow-hidden"><div className="flex flex-col justify-between gap-3 border-b border-gray-100 p-5 sm:flex-row sm:items-center"><div><h2 className="text-lg font-semibold text-gray-900">Recursos en patio</h2><p className="mt-1 text-sm text-gray-500">{rows.length} elementos {filter !== 'TODOS' ? `· ${label(filter)}` : 'activos o con historial'}</p></div><select value={filter} onChange={(event) => setFilter(event.target.value)} className="h-10 rounded-lg border border-gray-200 bg-white px-3 text-sm"><option value="TODOS">Todos los estados</option>{states.map((state) => <option key={state} value={state}>{label(state)}</option>)}</select></div>
          {(tipoInicial !== 'vehiculo' && containers.isError) || (tipoInicial !== 'contenedor' && vehicles.isError) ? <div className="p-10 text-center text-sm text-red-700">No fue posible obtener el listado de patio. Revisa los permisos del perfil.</div> : <div className="overflow-x-auto"><table className="w-full min-w-[760px] text-left text-sm"><thead className="bg-gray-50 text-xs uppercase tracking-wide text-gray-500"><tr><th className="px-5 py-3 font-semibold">Unidad</th><th className="px-5 py-3 font-semibold">Tipo</th><th className="px-5 py-3 font-semibold">Estado</th><th className="px-5 py-3 font-semibold">Zona / posición</th><th className="px-5 py-3 font-semibold">Actualizado</th><th className="px-5 py-3 text-right font-semibold">Acción</th></tr></thead><tbody className="divide-y divide-gray-100">{rows.map((item) => <tr key={`${item.tipo}-${item.id_ingreso}`} className="hover:bg-gray-50/70"><td className="px-5 py-4 font-mono font-semibold text-gray-900"><div className="flex items-center gap-3"><RecordImage kind={item.tipo === 'vehiculo' ? 'vehicle' : 'container'} seed={`${item.tipo}-${item.id_ingreso}`} className="h-9 w-9"/><span>{item.identifier}<div className="mt-1 font-sans text-xs font-normal text-gray-500">{item.chofer || (item.temperatura != null ? `Temperatura: ${item.temperatura} °C` : '—')}</div></span></div></td><td className="px-5 py-4"><span className="inline-flex items-center gap-2 text-gray-600">{item.tipo === 'vehiculo' ? <Truck className="h-4 w-4" /> : <Container className="h-4 w-4" />}{item.tipo === 'vehiculo' ? 'Vehículo' : 'Contenedor'}</span></td><td className="px-5 py-4"><Badge variant={stateBadge[item.estado]}>{label(item.estado)}</Badge></td><td className="px-5 py-4 text-gray-600">{item.zona || 'Sin zona'}{item.position ? ` · ${item.position}` : ''}</td><td className="px-5 py-4 text-xs text-gray-500">{new Date(item.fecha).toLocaleString('es-PE')}</td><td className="px-5 py-4 text-right"><div className="flex justify-end gap-1">{item.tipo === 'contenedor' && item.estado === 'EN_PATIO' && canUpdateContenedor && <Button size="sm" onClick={() => setSalidaId(item.identifier)}>Salida <DoorOpen className="ml-1 h-3.5 w-3.5" /></Button>}<Button size="sm" variant="outline" onClick={() => { setSelected(item); setNextState(item.tipo === 'contenedor' ? (item.estado === 'EN_PATIO' ? 'DESPACHADO' : 'EN_PATIO') : (item.estado === 'EN_PATIO' ? 'EN_OBSERVACION' : 'EN_PATIO')); setZone(item.zona || ''); setPosition(item.position || ''); setReason('') }}>Cambiar estado <ArrowRight className="ml-1 h-3.5 w-3.5" /></Button></div></td></tr>)}{rows.length === 0 && <tr><td colSpan={6} className="px-5 py-12 text-center text-gray-500">No hay registros para este estado.</td></tr>}</tbody></table></div>}
        </Card>
        <Card className="p-5"><div className="mb-4 flex items-center gap-2"><Warehouse className="h-5 w-5 text-sunshine-700" /><div><h2 className="font-semibold text-gray-900">Actividad reciente</h2><p className="text-xs text-gray-500">Cambios registrados en las últimas horas</p></div></div><div className="space-y-4">{recentMovements.length ? recentMovements.map((movement, index) => <div key={`${movement.placa_identificador}-${movement.realizado_en}-${index}`} className="relative border-l border-gray-200 pl-4"><span className="absolute -left-[5px] top-1 h-2.5 w-2.5 rounded-full border-2 border-white bg-sunshine-600 ring-1 ring-sunshine-200" /><p className="text-sm font-medium text-gray-800">{movement.placa_identificador}</p><p className="mt-0.5 text-xs text-gray-500">{label(movement.estado_anterior)} <ArrowRight className="inline h-3 w-3" /> {label(movement.estado_nuevo)}{movement.zona ? ` · ${movement.zona}` : ''}</p><p className="mt-1 text-[11px] text-gray-400">{movement.realizado_por} · {new Date(movement.realizado_en).toLocaleString('es-PE')}</p></div>) : <p className="rounded-lg bg-gray-50 p-4 text-sm text-gray-500">No hay movimientos recientes.</p>}</div></Card>
      </div>
    </>}
    <SalidaContenedorDialog codigoContenedor={salidaId} onClose={() => setSalidaId(null)} onSaved={() => { void Promise.all([queryClient.invalidateQueries({ queryKey: ['registro-contenedor'] }), queryClient.invalidateQueries({ queryKey: ['patioContainers'] }), queryClient.invalidateQueries({ queryKey: ['patioDashboard'] }), queryClient.invalidateQueries({ queryKey: ['registros-contenedores'] }), queryClient.invalidateQueries({ queryKey: ['dashboardStats'] })]) }} />
    {selected && <div className="fixed inset-0 z-[60] flex items-center justify-center bg-gray-950/45 p-4"><section role="dialog" aria-modal="true" aria-labelledby="yard-modal-title" className="w-full max-w-lg rounded-2xl bg-white shadow-2xl"><form onSubmit={(event) => { event.preventDefault(); changeState.mutate() }}><div className="border-b border-gray-100 px-6 py-5"><h2 id="yard-modal-title" className="text-lg font-semibold text-gray-900">Actualizar estado</h2><p className="mt-1 text-sm text-gray-500">{selected.identifier} · {selected.tipo === 'vehiculo' ? 'Vehículo' : 'Contenedor'}</p></div><div className="space-y-4 px-6 py-5"><label className="block space-y-1.5 text-sm font-medium text-gray-700">Nuevo estado<select value={nextState} onChange={(event) => setNextState(event.target.value as StateName)} className="h-10 w-full rounded-lg border border-gray-200 bg-white px-3">{(selected.tipo === 'contenedor' ? (['EN_PATIO', 'DESPACHADO', 'RETENIDO'] as StateName[]) : states).filter((state) => state !== selected.estado).map((state) => <option value={state} key={state}>{label(state)}</option>)}</select></label>{selected.tipo === 'vehiculo' && <div className="grid gap-4 sm:grid-cols-2"><label className="space-y-1.5 text-sm font-medium text-gray-700">Zona<input value={zone} onChange={(event) => setZone(event.target.value)} maxLength={50} className="h-10 w-full rounded-lg border border-gray-200 px-3" /></label><label className="space-y-1.5 text-sm font-medium text-gray-700">Posición<input value={position} onChange={(event) => setPosition(event.target.value)} maxLength={50} className="h-10 w-full rounded-lg border border-gray-200 px-3" /></label></div>}<label className="block space-y-1.5 text-sm font-medium text-gray-700">Motivo / observación<textarea value={reason} onChange={(event) => setReason(event.target.value)} rows={3} className="w-full rounded-lg border border-gray-200 px-3 py-2" placeholder="Deja una nota para el historial" /></label></div><div className="flex justify-end gap-2 border-t border-gray-100 px-6 py-4"><Button type="button" variant="outline" onClick={() => setSelected(null)}>Cancelar</Button><Button type="submit" disabled={changeState.isPending}>{changeState.isPending ? 'Guardando…' : 'Guardar cambio'}</Button></div></form></section></div>}
  </div>
}

function Alert({ value, text }: { value: number; text: string }) { return <div className="flex items-center gap-3 rounded-xl border border-amber-200 bg-amber-50 p-4"><AlertTriangle className="h-4 w-4 shrink-0 text-amber-600" /><div><p className="text-lg font-semibold leading-none text-amber-900">{value}</p><p className="mt-1 text-xs text-amber-800">{text}</p></div></div> }
