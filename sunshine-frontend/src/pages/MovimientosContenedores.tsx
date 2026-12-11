import { useEffect, useMemo, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { AlertTriangle, ArrowLeft, ArrowRight, Box, ClipboardList, Download, Edit2, Eye, Plus, Search, Trash2, ChevronDown, X, Loader2 } from 'lucide-react'
import { toast } from 'sonner'
import { api } from '@/lib/api'
import { RecordImage } from '@/components/ui/RecordImage'
import { Button } from '@/components/ui/Button'
import { Card } from '@/components/ui/Card'
import { Input } from '@/components/ui/Input'
import { Badge } from '@/components/ui/Badge'
import { LoadingSpinner } from '@/components/ui/LoadingSpinner'
import { useAuth } from '@/providers/AuthProvider'
import { RegistrationWizard } from '@/components/contenedores/RegistrationWizard'

type EstadoRegistro = 'PATIO' | 'DESPACHADO' | 'RETENIDO'
type EstadoFiltro = 'TODOS' | EstadoRegistro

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

interface RegistroPage {
  items: RegistroContenedor[]
  total: number
  page: number
  page_size: number
  en_patio: number
  despachados: number
  retenidos: number
}

interface Chofer {
  id_chofer: number
  brevete: string
  nombre_completo: string
  activo: boolean
}
interface ContenedorCarga { id_contenedor_carga: number; codigo: string }

const stateLabels: Record<EstadoRegistro, string> = { PATIO: 'En patio', DESPACHADO: 'Despachado', RETENIDO: 'Retenido' }
const MOTIVO_OPTIONS = ['EXPORTACIÓN', 'TRASLADO'] as const
function normalizeMotivo(value?: string | null): string { return value && value.toLowerCase().includes('traslado') ? 'TRASLADO' : 'EXPORTACIÓN' }
const stateVariants: Record<EstadoRegistro, 'info' | 'success' | 'warning'> = { PATIO: 'info', DESPACHADO: 'success', RETENIDO: 'warning' }

function blankIfEmpty(value: string) { return value.trim() || null }
function display(value?: string | null) { return value?.trim() || '—' }
function dateLabel(value: string) { return new Date(`${value}T00:00:00`).toLocaleDateString('es-PE') }

function toForm(item: RegistroContenedor) {
  return {
    fecha: item.fecha,
    codigo_contenedor: item.codigo_contenedor || '',
    hora_ingreso: item.hora_ingreso?.slice(0, 5) || '',
    hora_salida: item.hora_salida?.slice(0, 5) || '',
    motivo: normalizeMotivo(item.motivo), id_chofer: item.id_chofer?.toString() || '', conductor: item.conductor || '', brevete: item.brevete || '',
    placa_tracto: item.placa_tracto || '', placa_carreta: item.placa_carreta || '', marca: item.marca || '',
    empresa_transportista: item.empresa_transportista || '', guia_transportista: item.guia_transportista || '',
    guia_sunshine: item.guia_sunshine || '', nave: item.nave || '', precinto_sunshine: item.precinto_sunshine || '',
    precinto_senasa: item.precinto_senasa || '', precinto_aphis: item.precinto_aphis || '', contenido: item.contenido || '',
    destino: item.destino || '', observacion: item.observacion || '', estado: item.estado, nota_estado: item.nota_estado || ''
  }
}

type FormStage = 'INGRESO' | 'SALIDA' | 'EDICION'

function toPayload(form: any, stage: FormStage) {
  const values = stage === 'INGRESO' ? { ...form, hora_salida: '', estado: 'PATIO' as EstadoRegistro } : form
  return {
    ...values,
    id_chofer: values.id_chofer ? Number(values.id_chofer) : null,
    hora_ingreso: values.hora_ingreso || null,
    hora_salida: values.hora_salida || null,
    ...Object.fromEntries(Object.entries(values).filter(([key]) => key !== 'id_chofer' && key !== 'estado' && key !== 'fecha' && key !== 'hora_ingreso' && key !== 'hora_salida').map(([key, value]) => [key, blankIfEmpty(value)])),
  }
}

export function MovimientosContenedores() {
  const queryClient = useQueryClient()
  const { user } = useAuth()
  const [search, setSearch] = useState('')
  const [debouncedSearch, setDebouncedSearch] = useState('')
  const [status, setStatus] = useState<EstadoFiltro>(() => {
    const params = new URLSearchParams(window.location.search)
    const requested = params.get('estado') || (params.get('tab') === 'salida' ? 'PATIO' : null)
    return requested === 'PATIO' || requested === 'DESPACHADO' || requested === 'RETENIDO' ? requested : 'TODOS'
  })
  const [page, setPage] = useState(1)
  const [editing, setEditing] = useState<RegistroContenedor | null>(null)
  const [viewing, setViewing] = useState<RegistroContenedor | null>(null)
  const [wizardOpen, setWizardOpen] = useState(false)
  const [searchParams, setSearchParams] = useSearchParams()

  useEffect(() => {
    const timer = window.setTimeout(() => setDebouncedSearch(search.trim()), 300)
    return () => window.clearTimeout(timer)
  }, [search])

  const { data, isLoading, isError, refetch } = useQuery({
    queryKey: ['registros-contenedores', debouncedSearch, status, page],
    queryFn: () => api.get<RegistroPage>('/registros-contenedores', { timeout: 90000, searchParams: {
      q: debouncedSearch || undefined,
      estado: status === 'TODOS' ? undefined : status,
      page: String(page), page_size: '25'
    } })
  })
  const records = data?.items || []
  const totalPages = Math.max(1, Math.ceil((data?.total || 0) / (data?.page_size || 25)))
  const canCreate = user?.permissions?.includes('contenedor:create') ?? false
  const canUpdate = user?.permissions?.includes('contenedor:update') ?? false
  const canDelete = user?.permissions?.includes('contenedor:delete') ?? false

  const save = useMutation({
    mutationFn: (values: any) => editing
      ? api.put(`/registros-contenedores/${editing.id_registro}`, values)
      : api.post('/registros-contenedores', values),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ['registros-contenedores'] })
      await queryClient.invalidateQueries({ queryKey: ['contenedores'] })
      toast.success(editing ? 'Registro actualizado' : 'Movimiento registrado')
      setWizardOpen(false)
    },
    onError: (error) => toast.error(error instanceof Error ? error.message : 'No se pudo guardar el registro')
  })
  const remove = useMutation({
    mutationFn: (id: number) => api.delete(`/registros-contenedores/${id}`),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ['registros-contenedores'] })
      toast.success('Registro eliminado')
    },
    onError: (error) => toast.error(error instanceof Error ? error.message : 'No se pudo eliminar el registro')
  })

  const openCreate = () => { setEditing(null); setWizardOpen(true) }
  const openEdit = (item: RegistroContenedor) => { setEditing(item); setWizardOpen(true) }
  const openExit = (item: RegistroContenedor) => { setEditing(item); setWizardOpen(true) }

  const handleWizardSave = () => {
    queryClient.invalidateQueries({ queryKey: ['registros-contenedores'] })
    queryClient.invalidateQueries({ queryKey: ['contenedores'] })
  }

  const handleWizardClose = () => { setWizardOpen(false); setEditing(null) }

  const exportCsv = () => {
    const headings = ['CONTENEDOR', 'FECHA', 'HORA INGRESO', 'HORA SALIDA', 'MOTIVO', 'CONDUCTOR', 'BREVETE', 'PLACA TRACTO', 'PLACA CARRETA', 'MARCA', 'EMPRESA TRANSPORTISTA', 'GUIA TRANSPORTISTA N°', 'GUIA SUNSHINE N°', 'NAVE', 'N° PRECINTO SUNSHINE', 'N° PRECINTO SENASA', 'N° PRECINTO APHIS', 'CONTENIDO', 'DESTINO', 'OBSERVACION', 'ESTADO']
    const rows = records.map((item) => [item.codigo_contenedor, item.fecha, item.hora_ingreso, item.hora_salida, item.motivo, item.conductor, item.brevete, item.placa_tracto, item.placa_carreta, item.marca, item.empresa_transportista, item.guia_transportista, item.guia_sunshine, item.nave, item.precinto_sunshine, item.precinto_senasa, item.precinto_aphis, item.contenido, item.destino, item.observacion, item.estado])
    const csv = [headings, ...rows].map((row) => row.map((cell) => `"${String(cell ?? '').replace(/"/g, '""')}"`).join(',')).join('\r\n')
    const link = document.createElement('a')
    link.href = URL.createObjectURL(new Blob(['\uFEFF', csv], { type: 'text/csv;charset=utf-8' }))
    link.download = `registro-contenedores-${new Date().toISOString().split('T')[0]}.csv`
    link.click()
    URL.revokeObjectURL(link.href)
  }

  useEffect(() => {
    if (searchParams.get('new') === '1' && canCreate) {
      openCreate()
      setSearchParams((current) => { current.delete('new'); return current }, { replace: true })
    }
  }, [searchParams, setSearchParams, canCreate])

  useEffect(() => {
    const exportCurrentPage = () => exportCsv()
    window.addEventListener('sunshine:export-containers', exportCurrentPage)
    return () => window.removeEventListener('sunshine:export-containers', exportCurrentPage)
  }, [records])

  const filteredDescription = useMemo(() => status === 'TODOS' ? 'Todos los estados' : stateLabels[status], [status])

  return (
    <div className="mx-auto max-w-[1600px] space-y-6">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
        <div>
          <p className="mb-2 text-xs font-semibold uppercase tracking-[0.18em] text-sunshine-700">Logística · Portería</p>
          <h1 className="text-3xl font-semibold tracking-tight text-gray-950">Movimientos de contenedores</h1>
          <p className="mt-2 text-sm text-gray-500">Control de ingresos, viajes, documentación y despacho.</p>
        </div>
        <div className="flex flex-wrap gap-2">
          <Button variant="outline" onClick={exportCsv} disabled={records.length === 0}><Download className="mr-2 h-4 w-4" />Exportar página</Button>
          {canCreate && <Button onClick={openCreate}><Plus className="mr-2 h-4 w-4" />Nuevo movimiento</Button>}
        </div>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <Summary label="Total de movimientos" value={data?.total || 0} icon={<ClipboardList className="h-4 w-4" />} />
        <Summary label="En patio" value={data?.en_patio || 0} tone="text-sky-700" />
        <Summary label="Despachados" value={data?.despachados || 0} tone="text-emerald-700" />
        <Summary label="Retenidos" value={data?.retenidos || 0} tone="text-amber-700" />
      </div>

      <Card className="overflow-hidden">
        <div className="flex flex-col gap-3 border-b border-gray-100 p-4 sm:flex-row sm:items-center sm:justify-between sm:p-5">
          <div className="relative w-full sm:max-w-md"><Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-gray-400" /><Input value={search} onChange={(event) => { setSearch(event.target.value); setPage(1) }} className="pl-9" placeholder="Buscar placa, guía, empresa o contenido" /></div>
          <div className="flex items-center gap-3">
            <label className="sr-only" htmlFor="filter-state">Estado</label>
            <select id="filter-state" value={status} onChange={(event) => { setStatus(event.target.value as EstadoFiltro); setPage(1) }} className="h-10 rounded-lg border border-gray-200 bg-white px-3 text-sm text-gray-700"><option value="TODOS">Todos los estados</option><option value="PATIO">En patio</option><option value="DESPACHADO">Despachados</option><option value="RETENIDO">Retenidos</option></select>
          </div>
        </div>
        {isLoading ? <div className="flex justify-center py-16"><LoadingSpinner size="lg" /></div> : isError ? <ErrorState onRetry={() => refetch()} /> : (
          <>
            <div className="overflow-x-auto">
              <table className="w-full min-w-[1500px] text-left text-sm">
                <thead className="bg-gray-50 text-[11px] uppercase tracking-wide text-gray-500"><tr>
                  {['Fecha', 'Contenedor', 'Placa', 'Cliente / transportista', 'Contenido', 'Nave', 'Destino', 'Motivo', 'Ingreso', 'Salida', 'Estado', ''].map((heading, index) => <th key={`${heading}-${index}`} className="px-4 py-3 font-semibold">{heading}</th>)}
                </tr></thead>
                <tbody className="divide-y divide-gray-100">
                  {records.map((item) => <tr key={item.id_registro} className="transition-colors hover:bg-gray-50/70">
                    <td className="whitespace-nowrap px-4 py-4 text-gray-600">{dateLabel(item.fecha)}</td>
                    <td className="px-4 py-3 font-mono font-semibold text-gray-900"><div className="flex items-center gap-2"><RecordImage kind="container" seed={item.id_registro} className="h-9 w-9" />{item.codigo_contenedor || 'Sin dato'}</div></td>
                    <td className="px-4 py-4"><span className="block font-mono font-semibold text-gray-900">{display(item.placa_tracto)}</span><span className="mt-1 block font-mono text-xs text-gray-500">{display(item.placa_carreta)}</span></td>
                    <td className="max-w-52 px-4 py-4 text-gray-700">{display(item.empresa_transportista)}<span className="mt-1 block truncate text-xs text-gray-400">{display(item.conductor)}</span></td>
                    <td className="px-4 py-4 text-gray-700">{display(item.contenido)}</td>
                    <td className="px-4 py-4 text-gray-600">{display(item.nave)}</td>
                    <td className="px-4 py-4 text-gray-600">{display(item.destino)}</td>
                    <td className="max-w-56 px-4 py-4 text-gray-600"><span className="line-clamp-2">{display(item.motivo)}</span></td>
                    <td className="whitespace-nowrap px-4 py-4 text-gray-600">{display(item.hora_ingreso?.slice(0, 5))}</td>
                    <td className="whitespace-nowrap px-4 py-4 text-gray-600">{display(item.hora_salida?.slice(0, 5))}</td>
                    <td className="px-4 py-4"><Badge variant={stateVariants[item.estado]}>{stateLabels[item.estado]}</Badge>{item.estado === 'RETENIDO' && item.nota_estado && <span className="mt-1 block max-w-32 truncate text-xs text-amber-700" title={item.nota_estado}>{item.nota_estado}</span>}</td>
                    <td className="px-3 py-4"><div className="flex justify-end gap-1"><Button variant="ghost" size="icon" aria-label="Ver detalle" onClick={() => setViewing(item)}><Eye className="h-4 w-4" /></Button>{canUpdate && !item.hora_salida && <Button variant="outline" size="sm" aria-label="Registrar salida" onClick={() => openExit(item)}><ArrowRight className="mr-1 h-4 w-4" />Salida</Button>}{canUpdate && <Button variant="ghost" size="icon" aria-label="Editar registro" onClick={() => openEdit(item)}><Edit2 className="h-4 w-4" /></Button>}{canDelete && <Button variant="ghost" size="icon" aria-label="Eliminar registro" onClick={() => { if (window.confirm('¿Eliminar este registro operativo?')) remove.mutate(item.id_registro) }}><Trash2 className="h-4 w-4 text-red-600" /></Button>}</div></td>
                  </tr>)}
                  {records.length === 0 && <tr><td colSpan={12} className="px-5 py-14 text-center"><Box className="mx-auto mb-3 h-8 w-8 text-gray-300" /><p className="font-medium text-gray-700">No hay movimientos para mostrar</p><p className="mt-1 text-sm text-gray-500">Ajusta la búsqueda o registra un nuevo movimiento.</p></td></tr>}
                </tbody>
              </table>
            </div>
            <div className="flex flex-col gap-3 border-t border-gray-100 px-4 py-3 text-sm text-gray-500 sm:flex-row sm:items-center sm:justify-between">
              <span>Mostrando {data?.total ? (page - 1) * (data.page_size) + 1 : 0}–{Math.min(page * (data?.page_size || 25), data?.total || 0)} de {data?.total || 0} registros · {filteredDescription}</span>
              <div className="flex items-center justify-end gap-2"><Button variant="outline" size="sm" onClick={() => setPage((value) => Math.max(1, value - 1))} disabled={page <= 1}><ArrowLeft className="mr-1 h-4 w-4" />Anterior</Button><span className="min-w-20 text-center">Página {page} de {totalPages}</span><Button variant="outline" size="sm" onClick={() => setPage((value) => Math.min(totalPages, value + 1))} disabled={page >= totalPages}>Siguiente<ArrowRight className="ml-1 h-4 w-4" /></Button></div>
            </div>
          </>
        )}
      </Card>

      {/* Wizard de registro */}
      {wizardOpen && (
        <RegistrationWizard
          onClose={handleWizardClose}
          onSaved={handleWizardSave}
        />
      )}

      {viewing && <DetailDialog item={viewing} onClose={() => setViewing(null)} />}
    </div>
  )
}

function Summary({ label, value, tone = 'text-gray-950', icon }: { label: string; value: number; tone?: string; icon?: React.ReactNode }) {
  return <Card className="flex items-center justify-between p-5"><div><p className="text-sm text-gray-500">{label}</p><p className={`mt-2 text-2xl font-semibold ${tone}`}>{value.toLocaleString('es-PE')}</p></div><div className="rounded-xl bg-gray-50 p-2.5 text-gray-400">{icon || <Box className="h-4 w-4" />}</div></Card>
}

function ErrorState({ onRetry }: { onRetry: () => void }) {
  return <div className="p-10 text-center"><p className="font-medium text-gray-800">No se pudo cargar el registro</p><p className="mt-1 text-sm text-gray-500">Verifica la conexión e inténtalo de nuevo.</p><Button className="mt-4" variant="outline" onClick={onRetry}>Reintentar</Button></div>
}

function DetailDialog({ item, onClose }: { item: RegistroContenedor; onClose: () => void }) {
  const sections: { title: string; values: [string, string | null | undefined][] }[] = [
    { title: 'Operación', values: [['Fecha', dateLabel(item.fecha)], ['Hora ingreso', item.hora_ingreso?.slice(0, 5)], ['Hora salida', item.hora_salida?.slice(0, 5)], ['Motivo', item.motivo], ['Estado', stateLabels[item.estado]], ['Nota de estado', item.nota_estado]] },
    { title: 'Transporte', values: [['Conductor', item.conductor], ['Brevete', item.brevete], ['Placa tracto', item.placa_tracto], ['Placa carreta', item.placa_carreta], ['Marca', item.marca], ['Empresa transportista', item.empresa_transportista]] },
    { title: 'Carga y documentos', values: [['Guía transportista N°', item.guia_transportista], ['Guía Sunshine N°', item.guia_sunshine], ['Nave', item.nave], ['Precinto Sunshine', item.precinto_sunshine], ['Precinto SENASA', item.precinto_senasa], ['Precinto APHIS', item.precinto_aphis], ['Contenido', item.contenido], ['Destino', item.destino]] },
    { title: 'Observaciones', values: [['Observación', item.observacion]] },
  ]
  return <div className="fixed inset-0 z-[70] flex items-center justify-center bg-gray-950/45 p-4" role="presentation" onMouseDown={(event) => { if (event.target === event.currentTarget) onClose() }}><section role="dialog" aria-modal="true" aria-labelledby="registro-detail-title" className="flex max-h-[90vh] w-full max-w-4xl flex-col overflow-hidden rounded-2xl border border-white/80 bg-white/95 shadow-2xl backdrop-blur-xl">
    <header className="flex items-center justify-between border-b border-gray-100 px-5 py-4 sm:px-7"><div><p className="text-xs font-semibold uppercase tracking-[0.16em] text-sunshine-700">Detalle de movimiento</p><h2 id="registro-detail-title" className="mt-1 text-xl font-semibold text-gray-950">{display(item.placa_tracto)} · {display(item.placa_carreta)}</h2></div><Button type="button" variant="outline" onClick={onClose}>Cerrar</Button></header>
    <div className="min-h-0 flex-1 space-y-4 overflow-y-auto p-4 sm:p-6">{sections.map((section) => <section key={section.title} className="rounded-xl border border-gray-100 bg-white/70 p-4"><h3 className="mb-3 text-sm font-semibold text-gray-900">{section.title}</h3><div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">{section.values.map(([label, value]) => <div key={label} className={label === 'Observación' ? 'sm:col-span-2 lg:col-span-3' : ''}><p className="text-[11px] font-semibold uppercase tracking-wide text-gray-400">{label}</p><p className="mt-1 whitespace-pre-wrap break-words text-sm text-gray-800">{display(value)}</p></div>)}</div></section>)}</div>
  </section></div>
}
