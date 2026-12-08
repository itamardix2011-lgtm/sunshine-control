import { useMemo, useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { Download, FileBarChart2, Search } from 'lucide-react'
import { api } from '@/lib/api'
import { RecordImage } from '@/components/ui/RecordImage'
import { Badge } from '@/components/ui/Badge'
import { Button } from '@/components/ui/Button'
import { Card } from '@/components/ui/Card'
import { Input } from '@/components/ui/Input'
import { LoadingSpinner } from '@/components/ui/LoadingSpinner'

type ReportTab = 'vehiculos' | 'contenedores' | 'permanencia' | 'permanencia-contenedores'
interface VehicleReport { id_vehiculo: number; placa: string; marca: string; modelo: string; tipo: string; categoria: string; estado: string; ultimo_ingreso?: string | null }
interface ContainerReport { id_contenedor: number; placa_tracto: string; placa_carreta: string; marca: string; estado: string; ultimo_ingreso?: string | null }
interface StayReport { placa?: string; placa_tracto?: string; placa_carreta?: string; marca?: string; modelo?: string; ingresado_en: string; salido_en: string; horas_permanencia: number; chofer_ingreso?: string; destino?: string; naviera?: string }
interface StayResponse { estadisticas: { promedio_horas: number; min_horas: number; max_horas: number; total_registros: number }; detalle: StayReport[] }
const tabs: { key: ReportTab; title: string }[] = [{ key: 'vehiculos', title: 'Estado de vehículos' }, { key: 'contenedores', title: 'Estado de contenedores' }, { key: 'permanencia', title: 'Permanencia de vehículos' }, { key: 'permanencia-contenedores', title: 'Permanencia de contenedores' }]

export function Reportes() {
  const [tab, setTab] = useState<ReportTab>('vehiculos')
  const [search, setSearch] = useState('')
  const vehicleQuery = useQuery({ queryKey: ['reportes', 'vehiculos-estado'], queryFn: () => api.get<{ total: number; vehiculos: VehicleReport[] }>('/reportes/vehiculos/estado'), enabled: tab === 'vehiculos' })
  const containerQuery = useQuery({ queryKey: ['reportes', 'contenedores-estado'], queryFn: () => api.get<{ total: number; contenedores: ContainerReport[] }>('/reportes/contenedores/estado'), enabled: tab === 'contenedores' })
  const isStayReport = tab === 'permanencia' || tab === 'permanencia-contenedores'
  const stayQuery = useQuery({ queryKey: ['reportes', tab], queryFn: () => api.get<StayResponse>(tab === 'permanencia' ? '/reportes/permanencia/vehiculos' : '/reportes/permanencia/contenedores'), enabled: isStayReport })
  const vehicleRows = vehicleQuery.data?.vehiculos ?? []
  const containerRows = containerQuery.data?.contenedores ?? []
  const stayRows = stayQuery.data?.detalle ?? []
  const isLoading = tab === 'vehiculos' ? vehicleQuery.isLoading : tab === 'contenedores' ? containerQuery.isLoading : stayQuery.isLoading
  const isError = tab === 'vehiculos' ? vehicleQuery.isError : tab === 'contenedores' ? containerQuery.isError : stayQuery.isError
  const filteredVehicles = useMemo(() => vehicleRows.filter((item) => `${item.placa} ${item.marca} ${item.modelo} ${item.estado}`.toLowerCase().includes(search.toLowerCase())), [vehicleRows, search])
  const filteredContainers = useMemo(() => containerRows.filter((item) => `${item.placa_tracto} ${item.placa_carreta} ${item.marca} ${item.estado}`.toLowerCase().includes(search.toLowerCase())), [containerRows, search])
  const filteredStays = useMemo(() => stayRows.filter((item) => `${item.placa || ''} ${item.placa_tracto || ''} ${item.placa_carreta || ''} ${item.marca || ''} ${item.destino || ''}`.toLowerCase().includes(search.toLowerCase())), [stayRows, search])

  const rowsForExport = tab === 'vehiculos' ? filteredVehicles : tab === 'contenedores' ? filteredContainers : filteredStays
  const download = () => {
    if (rowsForExport.length === 0) return
    const exportRecords = rowsForExport as unknown as Record<string, unknown>[]
    const columns = Object.keys(exportRecords[0])
    const escapeCell = (value: unknown) => `"${String(value ?? '').replace(/"/g, '""')}"`
    const csv = [columns.map(escapeCell).join(','), ...exportRecords.map((row) => columns.map((key) => escapeCell(row[key])).join(','))].join('\r\n')
    const blob = new Blob(['\ufeff', csv], { type: 'text/csv;charset=utf-8' })
    const link = document.createElement('a')
    link.href = URL.createObjectURL(blob)
    link.download = `sunshine-reporte-${tab}-${new Date().toISOString().slice(0, 10)}.csv`
    link.click()
    URL.revokeObjectURL(link.href)
  }
  const retry = () => { if (tab === 'vehiculos') vehicleQuery.refetch(); else if (tab === 'contenedores') containerQuery.refetch(); else stayQuery.refetch() }

  return <div className="mx-auto max-w-[1600px] space-y-6">
    <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-end"><div><p className="mb-2 text-xs font-semibold uppercase tracking-[0.18em] text-sunshine-700">Inteligencia operativa</p><h1 className="text-3xl font-semibold tracking-tight text-gray-950">Reportes</h1><p className="mt-2 text-sm text-gray-500">Consulta el estado de planta y analiza los tiempos de permanencia.</p></div><Button variant="outline" onClick={download} disabled={rowsForExport.length === 0}><Download className="mr-2 h-4 w-4" />Exportar CSV</Button></div>
    <div className="flex flex-wrap gap-2 border-b border-gray-200">{tabs.map((item) => <button key={item.key} onClick={() => { setTab(item.key); setSearch('') }} className={`-mb-px border-b-2 px-3 py-3 text-sm font-medium transition-colors ${tab === item.key ? 'border-sunshine-700 text-sunshine-800' : 'border-transparent text-gray-500 hover:text-gray-800'}`}>{item.title}</button>)}</div>
    {isStayReport && stayQuery.data && <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4"><Metric label="Viajes completados" value={stayQuery.data.estadisticas.total_registros} /><Metric label="Permanencia promedio" value={`${Number(stayQuery.data.estadisticas.promedio_horas).toFixed(1)} h`} /><Metric label="Mínimo" value={`${Number(stayQuery.data.estadisticas.min_horas).toFixed(1)} h`} /><Metric label="Máximo" value={`${Number(stayQuery.data.estadisticas.max_horas).toFixed(1)} h`} /></div>}
    <Card className="overflow-hidden"><div className="flex flex-col gap-3 border-b border-gray-100 p-4 sm:flex-row sm:items-center sm:justify-between sm:p-5"><div className="relative w-full sm:max-w-sm"><Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-gray-400" /><Input className="pl-9" value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Buscar en el reporte" /></div><div className="text-xs text-gray-500">{rowsForExport.length.toLocaleString('es-PE')} filas</div></div>
      {isLoading ? <div className="flex justify-center py-16"><LoadingSpinner size="lg" /></div> : isError ? <div className="p-12 text-center"><FileBarChart2 className="mx-auto mb-3 h-8 w-8 text-gray-300" /><p className="font-medium text-gray-800">No se pudo consultar el reporte</p><p className="mt-1 text-sm text-gray-500">Verifica el permiso de reportes y la conexión.</p><Button variant="outline" className="mt-4" onClick={retry}>Reintentar</Button></div> : <div className="overflow-x-auto"><table className="w-full min-w-[760px] text-left text-sm">
        {tab === 'vehiculos' && <><thead className="bg-gray-50 text-xs uppercase tracking-wide text-gray-500"><tr>{['Placa', 'Vehículo', 'Tipo', 'Categoría', 'Estado', 'Último ingreso'].map((heading) => <th key={heading} className="px-5 py-3 font-semibold">{heading}</th>)}</tr></thead><tbody className="divide-y divide-gray-100">{filteredVehicles.map((item) => <tr key={item.id_vehiculo}><td className="px-5 py-4 font-mono font-semibold"><div className="flex items-center gap-2"><RecordImage kind="vehicle" seed={item.id_vehiculo} className="h-8 w-8"/>{item.placa}</div></td><td className="px-5 py-4">{item.marca} {item.modelo}</td><td className="px-5 py-4 text-gray-600">{item.tipo}</td><td className="px-5 py-4 text-gray-600">{item.categoria}</td><td className="px-5 py-4"><Status value={item.estado} /></td><td className="px-5 py-4 text-xs text-gray-500">{item.ultimo_ingreso ? new Date(item.ultimo_ingreso).toLocaleString('es-PE') : 'Sin movimientos'}</td></tr>)}</tbody></>}
        {tab === 'contenedores' && <><thead className="bg-gray-50 text-xs uppercase tracking-wide text-gray-500"><tr>{['Tracto', 'Carreta / contenedor', 'Marca', 'Estado', 'Último ingreso'].map((heading) => <th key={heading} className="px-5 py-3 font-semibold">{heading}</th>)}</tr></thead><tbody className="divide-y divide-gray-100">{filteredContainers.map((item) => <tr key={item.id_contenedor}><td className="px-5 py-4 font-mono font-semibold"><div className="flex items-center gap-2"><RecordImage kind="container" seed={item.placa_tracto} className="h-8 w-8"/>{item.placa_tracto}</div></td><td className="px-5 py-4 font-mono">{item.placa_carreta}</td><td className="px-5 py-4 text-gray-600">{item.marca}</td><td className="px-5 py-4"><Status value={item.estado} /></td><td className="px-5 py-4 text-xs text-gray-500">{item.ultimo_ingreso ? new Date(item.ultimo_ingreso).toLocaleString('es-PE') : 'Sin movimientos'}</td></tr>)}</tbody></>}
        {isStayReport && <><thead className="bg-gray-50 text-xs uppercase tracking-wide text-gray-500"><tr>{['Unidad', 'Marca / modelo', 'Ingreso', 'Salida', 'Permanencia', 'Destino / naviera'].map((heading) => <th key={heading} className="px-5 py-3 font-semibold">{heading}</th>)}</tr></thead><tbody className="divide-y divide-gray-100">{filteredStays.map((item, index) => <tr key={`${item.placa || item.placa_tracto}-${item.ingresado_en}-${index}`}><td className="px-5 py-4 font-mono font-semibold"><div className="flex items-center gap-2"><RecordImage kind={item.placa ? 'vehicle' : 'container'} seed={`${item.placa || item.placa_tracto}-${item.ingresado_en}-${index}`} className="h-8 w-8"/>{item.placa || `${item.placa_tracto || ''} / ${item.placa_carreta || ''}`}</div></td><td className="px-5 py-4 text-gray-600">{item.marca || '—'} {item.modelo || ''}</td><td className="px-5 py-4 text-xs text-gray-500">{new Date(item.ingresado_en).toLocaleString('es-PE')}</td><td className="px-5 py-4 text-xs text-gray-500">{new Date(item.salido_en).toLocaleString('es-PE')}</td><td className="px-5 py-4 font-medium">{Number(item.horas_permanencia).toFixed(1)} h</td><td className="px-5 py-4 text-gray-600">{item.destino || item.naviera || '—'}</td></tr>)}</tbody></>}
        {rowsForExport.length === 0 && <tbody><tr><td className="px-5 py-12 text-center text-gray-500" colSpan={6}>No hay filas para mostrar.</td></tr></tbody>}
      </table></div>}
    </Card>
  </div>
}

function Metric({ label, value }: { label: string; value: string | number }) { return <Card className="p-4"><p className="text-xs text-gray-500">{label}</p><p className="mt-2 text-xl font-semibold text-gray-900">{value}</p></Card> }
function Status({ value }: { value: string }) { return <Badge variant={value === 'DENTRO' ? 'success' : 'secondary'}>{value === 'DENTRO' ? 'En planta' : 'Fuera'}</Badge> }
