'use client'

import { useState } from 'react'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { useSearchParams } from 'react-router-dom'
import { api } from '@/lib/api'
import { RecordImage } from '@/components/ui/RecordImage'
import { Button } from '@/components/ui/Button'
import { Input } from '@/components/ui/Input'
import { Select } from '@/components/ui/Select'
import { Card } from '@/components/ui/Card'
import { Badge } from '@/components/ui/Badge'
import { Table } from '@/components/ui/Table'
import { LoadingSpinner } from '@/components/ui/LoadingSpinner'
import { formatDate, formatTime } from '@/lib/utils'
import { toast } from 'sonner'
import {
  Search,
  Container,
  LogIn,
  LogOut,
  BadgeCheck,
  AlertTriangle,
  Search as SearchIcon,
  Download,
  Eye,
  Plus,
  Filter,
  X,
  Truck,
  Ship,
  Anchor,
  Warehouse,
  ClipboardList,
} from 'lucide-react'

// ============================================================
// SCHEMAS
// ============================================================

const ingresoContenedorSchema = z.object({
  id_contenedor: z.string().min(1, 'Seleccione un contenedor'),
  id_chofer: z.string().min(1, 'Seleccione un chofer'),
  ingresado_en: z.string().min(1, 'Fecha y hora requerida'),
  observacion: z.string().optional(),
})

type IngresoContenedorForm = z.infer<typeof ingresoContenedorSchema>

const salidaContenedorSchema = z.object({
  id_ingreso: z.string().min(1, 'Seleccione un ingreso'),
  salido_en: z.string().min(1, 'Fecha y hora requerida'),
  tipo_producto: z.string().min(1, 'Tipo de producto requerido'),
  destino: z.string().min(1, 'Destino requerido'),
  observacion: z.string().optional(),
  id_naviera: z.string().optional(),
  id_tipo_nave: z.string().optional(),
})

type SalidaContenedorForm = z.infer<typeof salidaContenedorSchema>

const searchSchema = z.object({
  q: z.string().optional(),
  estado: z.enum(['TODOS', 'DENTRO', 'SALIO']).default('TODOS'),
})

type SearchForm = z.infer<typeof searchSchema>

const contenedorSchema = z.object({
  placa_tracto: z.string().min(1, 'Placa del tracto requerida').max(15).toUpperCase(),
  placa_carreta: z.string().min(1, 'Placa de la carreta requerida').max(15).toUpperCase(),
  marca_contenedor: z.string().min(1, 'Marca requerida').max(80),
})

type ContenedorForm = z.infer<typeof contenedorSchema>

const toLocalDateTimeInputValue = (date: Date) => {
  const localDate = new Date(date.getTime() - date.getTimezoneOffset() * 60000)
  return localDate.toISOString().slice(0, 16)
}

const localDateTimeToIso = (value: string) => new Date(value).toISOString()

// ============================================================
// TYPES
// ============================================================

interface Contenedor {
  id_contenedor: number
  placa_tracto: string
  placa_carreta: string
  marca_contenedor: string
  estado_actual?: 'DENTRO' | 'SALIO' | 'FUERA'
}

interface Chofer {
  id_chofer: number
  brevete: string
  nombre_completo: string
  activo: boolean
}

interface Naviera {
  id_naviera: number
  nombre: string
}

interface TipoNave {
  id_tipo_nave: number
  nombre: string
}

interface IngresoContenedor {
  id_ingreso: number
  id_contenedor: number
  id_chofer: number
  ingresado_en: string
  observacion?: string
  estado: 'DENTRO' | 'SALIO'
  contenedor: Contenedor
  chofer: Chofer
  salida?: SalidaContenedor
}

interface SalidaContenedor {
  id_salida: number
  id_ingreso: number
  salido_en: string
  tipo_producto: string
  destino: string
  observacion?: string
  id_naviera?: number
  id_tipo_nave?: number
  naviera?: Naviera
  tipo_nave?: TipoNave
  ingreso: IngresoContenedor
  precintos: Precinto[]
  guias_remision: GuiaRemision[]
}

interface Precinto {
  id_precinto: number
  id_salida: number
  tipo: 'SUNSHINE' | 'APHIS' | 'SENASA'
  codigo: string
}

interface GuiaRemision {
  id_guia: number
  id_salida: number
  numero: string
}

interface ContenedoresStats {
  total_contenedores: number
  contenedores_dentro: number
  contenedores_fuera: number
  ingresos_hoy: number
  salidas_hoy: number
}

// ============================================================
// COMPONENT
// ============================================================

export function PorteriaContenedores() {
  const queryClient = useQueryClient()
  const [searchParams, setSearchParams] = useSearchParams()
  
  // Initialize activeTab from URL query param
  const initialTab = searchParams.get('tab') as 'ingreso' | 'salida' | 'en-planta' | 'historial' | null
  const [activeTab, setActiveTab] = useState<'ingreso' | 'salida' | 'en-planta' | 'historial'>(
    initialTab || 'ingreso'
  )
  
  // Update URL when tab changes
  const handleTabChange = (tab: 'ingreso' | 'salida' | 'en-planta' | 'historial') => {
    setActiveTab(tab)
    setSearchParams({ tab }, { replace: true })
  }
  
  const searchForm = useForm<SearchForm>({ resolver: zodResolver(searchSchema) })
  const ingresoForm = useForm<IngresoContenedorForm>({
    resolver: zodResolver(ingresoContenedorSchema),
    defaultValues: { id_contenedor: '', id_chofer: '' },
  })
  const salidaForm = useForm<SalidaContenedorForm>({
    resolver: zodResolver(salidaContenedorSchema),
    defaultValues: { id_ingreso: '', id_naviera: '', id_tipo_nave: '' },
  })
  const contenedorForm = useForm<ContenedorForm>({ resolver: zodResolver(contenedorSchema) })
  const [showContenedorModal, setShowContenedorModal] = useState(false)
  const [isCreatingContenedor, setIsCreatingContenedor] = useState(false)
  const [selectedIngresoForExit, setSelectedIngresoForExit] = useState<IngresoContenedor | null>(null)

  // ============================================================
  // DATA FETCHING
  // ============================================================

  const { data: stats, isLoading: statsLoading, isError: statsError } = useQuery({
    queryKey: ['contenedoresStats'],
    queryFn: () => api.get<ContenedoresStats>('/reportes/dashboard'),
    refetchInterval: 30000,
  })

  const { data: contenedores, isError: contenedoresError } = useQuery({
    queryKey: ['contenedores'],
    queryFn: () => api.get<Contenedor[]>('/contenedores'),
  })

  const { data: choferes, isError: choferesError } = useQuery({
    queryKey: ['choferes'],
    queryFn: () => api.get<Chofer[]>('/choferes'),
  })

  const { data: navieras } = useQuery({
    queryKey: ['navieras'],
    queryFn: () => api.get<Naviera[]>('/catalogos/navieras'),
  })

  const { data: tiposNave } = useQuery({
    queryKey: ['tiposNave'],
    queryFn: () => api.get<TipoNave[]>('/catalogos/tipos-nave'),
  })

  const { data: ingresosAbiertos } = useQuery({
    queryKey: ['ingresosAbiertos'],
    queryFn: () => api.get<IngresoContenedor[]>('/ingresos/contenedor/abiertos/lista'),
    refetchInterval: 30000,
  })

  const { data: movimientos } = useQuery({
    queryKey: ['movimientosContenedores'],
    queryFn: () => api.get<IngresoContenedor[]>('/ingresos/contenedor?page_size=100'),
  })

  const { data: salidas } = useQuery({
    queryKey: ['salidasContenedores'],
    queryFn: () => api.get<SalidaContenedor[]>('/salidas/contenedor?page_size=100'),
  })

  // ============================================================
  // HANDLERS
  // ============================================================

  const handleIngreso = async (data: IngresoContenedorForm) => {
    try {
      await api.post('/ingresos/contenedor', {
        id_contenedor: parseInt(data.id_contenedor),
        id_chofer: parseInt(data.id_chofer),
        ingresado_en: localDateTimeToIso(data.ingresado_en),
        observacion: data.observacion || undefined,
      })
      toast.success('Ingreso de contenedor registrado')
      queryClient.invalidateQueries({ queryKey: ['ingresosAbiertos'] })
      queryClient.invalidateQueries({ queryKey: ['contenedoresStats'] })
      queryClient.invalidateQueries({ queryKey: ['movimientosContenedores'] })
      ingresoForm.reset()
    } catch (error) {
      toast.error(error instanceof Error ? error.message : 'Error al registrar ingreso')
    }
  }

  const handleCrearContenedor = async (data: ContenedorForm) => {
    setIsCreatingContenedor(true)
    try {
      const created = await api.post<Contenedor>('/contenedores', data)
      toast.success('Contenedor registrado')
      ingresoForm.setValue('id_contenedor', String(created.id_contenedor))
      contenedorForm.reset()
      setShowContenedorModal(false)
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: ['contenedores'] }),
        queryClient.invalidateQueries({ queryKey: ['contenedoresStats'] }),
      ])
    } catch (error) {
      toast.error(error instanceof Error ? error.message : 'Error al registrar contenedor')
    } finally {
      setIsCreatingContenedor(false)
    }
  }

  const handleSalida = async (data: SalidaContenedorForm) => {
    try {
      await api.post('/salidas/contenedor', {
        id_ingreso: parseInt(data.id_ingreso),
        salido_en: localDateTimeToIso(data.salido_en),
        tipo_producto: data.tipo_producto,
        destino: data.destino,
        observacion: data.observacion || undefined,
        id_naviera: data.id_naviera ? parseInt(data.id_naviera) : undefined,
        id_tipo_nave: data.id_tipo_nave ? parseInt(data.id_tipo_nave) : undefined,
      })
      toast.success('Salida de contenedor registrada')
      queryClient.invalidateQueries({ queryKey: ['ingresosAbiertos'] })
      queryClient.invalidateQueries({ queryKey: ['contenedoresStats'] })
      queryClient.invalidateQueries({ queryKey: ['movimientosContenedores'] })
      queryClient.invalidateQueries({ queryKey: ['salidasContenedores'] })
      salidaForm.reset()
      setSelectedIngresoForExit(null)
    } catch (error) {
      toast.error(error instanceof Error ? error.message : 'Error al registrar salida')
    }
  }

  const handleDeleteIngreso = async (ingresoId: number) => {
    if (!confirm('¿Eliminar este ingreso? Solo se puede si está DENTRO y sin salida.')) return
    try {
      await api.delete(`/ingresos/contenedor/${ingresoId}`)
      toast.success('Ingreso eliminado')
      queryClient.invalidateQueries({ queryKey: ['ingresosAbiertos'] })
      queryClient.invalidateQueries({ queryKey: ['contenedoresStats'] })
    } catch (error) {
      toast.error(error instanceof Error ? error.message : 'Error al eliminar ingreso')
    }
  }

  const handleDeleteSalida = async (salidaId: number) => {
    if (!confirm('¿Eliminar esta salida? Esto revertirá el ingreso a DENTRO.')) return
    try {
      await api.delete(`/salidas/contenedor/${salidaId}`)
      toast.success('Salida eliminada, ingreso revertido a DENTRO')
      queryClient.invalidateQueries({ queryKey: ['ingresosAbiertos'] })
      queryClient.invalidateQueries({ queryKey: ['salidasContenedores'] })
      queryClient.invalidateQueries({ queryKey: ['contenedoresStats'] })
    } catch (error) {
      toast.error(error instanceof Error ? error.message : 'Error al eliminar salida')
    }
  }

  // ============================================================
  // SELECT OPTIONS
  // ============================================================

  const contenedorOptions = contenedores?.filter(c => c.estado_actual !== 'DENTRO').map(c => ({
    value: String(c.id_contenedor),
    label: `${c.placa_tracto} / ${c.placa_carreta} · ${c.marca_contenedor} ${c.estado_actual ? `(${c.estado_actual})` : ''}`,
  })) || []

  const choferOptions = choferes?.map(c => ({
    value: String(c.id_chofer),
    label: `${c.brevete} - ${c.nombre_completo}`,
  })) || []

  const navieraOptions = navieras?.map(n => ({
    value: String(n.id_naviera),
    label: n.nombre,
  })) || []

  const tipoNaveOptions = tiposNave?.map(t => ({
    value: String(t.id_tipo_nave),
    label: t.nombre,
  })) || []

  const ingresoOptions = ingresosAbiertos?.map(i => ({
    value: String(i.id_ingreso),
    label: `${i.contenedor.placa_tracto} / ${i.contenedor.placa_carreta} · Chofer: ${i.chofer.nombre_completo} · Ingreso: ${formatDate(i.ingresado_en)} ${formatTime(i.ingresado_en)}`,
  })) || []

  // ============================================================
  // RENDER
  // ============================================================

  if (statsLoading) {
    return (
      <div className="flex items-center justify-center h-64">
        <LoadingSpinner size="lg" />
      </div>
    )
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 mb-6">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Portería - Contenedores</h1>
          <p className="text-gray-500 mt-1">Control de ingreso y salida de contenedores</p>
        </div>
        <div className="flex flex-wrap items-center gap-3">
          <img
            src="/images/shipping-container.webp"
            alt="Contenedor de carga"
            className="hidden h-16 w-28 rounded-lg border border-gray-200 bg-white object-contain sm:block"
          />
          <div className="flex gap-2">
            <Button onClick={() => {
              contenedorForm.reset()
              setShowContenedorModal(true)
            }}>
              <Plus className="w-4 h-4 mr-2" />
              Nuevo Contenedor
            </Button>
            <Button variant="outline" onClick={() => window.print()}>
              <Download className="w-4 h-4 mr-2" />
              Imprimir Reporte
            </Button>
          </div>
        </div>
      </div>

      {(statsError || contenedoresError || choferesError) && (
        <div role="alert" className="rounded-lg border border-amber-300 bg-amber-50 p-4 text-sm text-amber-900">
          No se pudieron cargar todos los datos del registro. Verifique la conexión y los permisos de su cuenta, y vuelva a cargar la página.
          <Button variant="outline" size="sm" className="ml-3" onClick={() => window.location.reload()}>
            Recargar
          </Button>
        </div>
      )}

      {/* Stats Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4 mb-6">
        <Card>
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm font-medium text-gray-500">Total Contenedores</p>
              <p className="text-3xl font-bold text-gray-900">{stats?.total_contenedores || 0}</p>
            </div>
            <div className="p-3 bg-sunshine-100 rounded-xl">
              <Container className="w-6 h-6 text-sunshine-700" />
            </div>
          </div>
        </Card>
        <Card>
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm font-medium text-gray-500">En Planta (DENTRO)</p>
              <p className="text-3xl font-bold text-gray-900">{stats?.contenedores_dentro || 0}</p>
            </div>
            <div className="p-3 bg-green-100 rounded-xl">
              <Anchor className="w-6 h-6 text-green-600" />
            </div>
          </div>
        </Card>
        <Card>
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm font-medium text-gray-500">Fuera (SALIO)</p>
              <p className="text-3xl font-bold text-gray-900">{stats?.contenedores_fuera || 0}</p>
            </div>
            <div className="p-3 bg-gray-100 rounded-xl">
              <Truck className="w-6 h-6 text-gray-600" />
            </div>
          </div>
        </Card>
        <Card>
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm font-medium text-gray-500">Ingresos Hoy</p>
              <p className="text-3xl font-bold text-gray-900">{stats?.ingresos_hoy || 0}</p>
            </div>
            <div className="p-3 bg-sunshine-orange-100 rounded-xl">
              <LogIn className="w-6 h-6 text-sunshine-orange-700" />
            </div>
          </div>
        </Card>
        <Card>
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm font-medium text-gray-500">Salidas Hoy</p>
              <p className="text-3xl font-bold text-gray-900">{stats?.salidas_hoy || 0}</p>
            </div>
            <div className="p-3 bg-red-100 rounded-xl">
              <LogOut className="w-6 h-6 text-red-600" />
            </div>
          </div>
        </Card>
      </div>

      {/* Tabs */}
      <div className="border-b border-gray-200 mb-6">
        <nav className="flex gap-1" role="tablist">
          {[
            { id: 'ingreso', label: 'Registrar Ingreso', icon: LogIn },
            { id: 'salida', label: 'Registrar Salida', icon: LogOut },
            { id: 'en-planta', label: 'En Planta (DENTRO)', icon: BadgeCheck },
            { id: 'historial', label: 'Historial', icon: ClipboardList },
          ].map((tab) => (
            <button
              key={tab.id}
              onClick={() => handleTabChange(tab.id as typeof activeTab)}
              className={`px-4 py-2 text-sm font-medium rounded-t-lg transition-colors ${
                activeTab === tab.id
                  ? 'bg-white border-b-2 border-sunshine-600 text-sunshine-600'
                  : 'text-gray-500 hover:text-gray-700 hover:bg-gray-50'
              }`}
              role="tab"
              aria-selected={activeTab === tab.id}
            >
              <tab.icon className="w-4 h-4 mr-2 inline" />
              {tab.label}
            </button>
          ))}
        </nav>
      </div>

      {/* Tab Content */}
      {activeTab === 'ingreso' && (
        <Card>
          <form onSubmit={ingresoForm.handleSubmit(handleIngreso)} className="space-y-4 max-w-3xl">
            <h3 className="text-lg font-semibold text-gray-900 mb-4">Registrar Ingreso de Contenedor</h3>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Contenedor *</label>
                <Select
                  {...ingresoForm.register('id_contenedor')}
                  options={contenedorOptions}
                  placeholder="Seleccionar contenedor (placa tracto / placa carreta)"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Chofer *</label>
                <Select
                  {...ingresoForm.register('id_chofer')}
                  options={choferOptions}
                  placeholder="Seleccionar chofer"
                />
              </div>
              <div className="sm:col-span-2">
                <label className="block text-sm font-medium text-gray-700 mb-1">Fecha y Hora de Ingreso *</label>
                <Input
                  type="datetime-local"
                  {...ingresoForm.register('ingresado_en')}
                  defaultValue={toLocalDateTimeInputValue(new Date())}
                />
              </div>
              <div className="sm:col-span-2">
                <label className="block text-sm font-medium text-gray-700 mb-1">Observación (opcional)</label>
                <textarea
                  {...ingresoForm.register('observacion')}
                  rows={3}
                  className="w-full px-4 py-2 bg-gray-50 border border-gray-200 rounded-lg text-gray-900 placeholder-gray-400 focus:outline-none focus:ring-2 focus:ring-sunshine-500 focus:border-transparent"
                  placeholder="Observaciones adicionales"
                />
              </div>
            </div>
            <div className="flex justify-end gap-3 pt-4 border-t">
              <Button type="submit">
                <LogIn className="w-4 h-4 mr-2" />
                Registrar Ingreso
              </Button>
            </div>
          </form>
        </Card>
      )}

      {activeTab === 'salida' && (
        <Card>
          <form onSubmit={salidaForm.handleSubmit(handleSalida)} className="space-y-4 max-w-3xl">
            <h3 className="text-lg font-semibold text-gray-900 mb-4">Registrar Salida de Contenedor</h3>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Ingreso a Cerrar *</label>
                <Select
                  {...salidaForm.register('id_ingreso')}
                  options={ingresoOptions}
                  placeholder="Seleccionar ingreso abierto (DENTRO)"
                />
              </div>
              <div className="sm:col-span-2">
                <label className="block text-sm font-medium text-gray-700 mb-1">Fecha y Hora de Salida *</label>
                <Input
                  type="datetime-local"
                  {...salidaForm.register('salido_en')}
                  defaultValue={toLocalDateTimeInputValue(new Date())}
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Tipo de Producto *</label>
                <Input
                  {...salidaForm.register('tipo_producto')}
                  placeholder="Ej: Uva, Arándano, Mango, Carga general"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Destino *</label>
                <Input
                  {...salidaForm.register('destino')}
                  placeholder="Ej: Puerto Callao, Puerto Paita, Cliente XYZ"
                />
              </div>
              <div className="sm:col-span-2">
                <label className="block text-sm font-medium text-gray-700 mb-1">Naviera (opcional)</label>
                <Select
                  {...salidaForm.register('id_naviera')}
                  options={navieraOptions}
                  placeholder="Seleccionar naviera"
                />
              </div>
              <div className="sm:col-span-2">
                <label className="block text-sm font-medium text-gray-700 mb-1">Tipo de Nave (opcional)</label>
                <Select
                  {...salidaForm.register('id_tipo_nave')}
                  options={tipoNaveOptions}
                  placeholder="Seleccionar tipo de nave"
                />
              </div>
              <div className="sm:col-span-2">
                <label className="block text-sm font-medium text-gray-700 mb-1">Observación (opcional)</label>
                <textarea
                  {...salidaForm.register('observacion')}
                  rows={3}
                  className="w-full px-4 py-2 bg-gray-50 border border-gray-200 rounded-lg text-gray-900 placeholder-gray-400 focus:outline-none focus:ring-2 focus:ring-sunshine-500 focus:border-transparent"
                  placeholder="Observaciones adicionales"
                />
              </div>
            </div>
            <div className="flex justify-end gap-3 pt-4 border-t">
              <Button type="submit">
                <LogOut className="w-4 h-4 mr-2" />
                Registrar Salida
              </Button>
            </div>
          </form>
        </Card>
      )}

      {activeTab === 'en-planta' && (
        <Card>
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-lg font-semibold text-gray-900">
              Contenedores En Planta (DENTRO) <Badge variant="success">{ingresosAbiertos?.length || 0}</Badge>
            </h3>
          </div>
          <Table>
            <thead>
              <tr>
                <th>Placa Tracto</th>
                <th>Placa Carreta</th>
                <th>Marca</th>
                <th>Chofer</th>
                <th>Fecha Ingreso</th>
                <th>Hora Ingreso</th>
                <th>Observación</th>
                <th>Acciones</th>
              </tr>
            </thead>
            <tbody>
              {ingresosAbiertos?.map((ingreso) => (
                <tr key={ingreso.id_ingreso}>
                  <td className="font-mono font-medium"><div className="flex items-center gap-2"><RecordImage kind="container" seed={ingreso.id_ingreso} className="h-8 w-8"/>{ingreso.contenedor.placa_tracto}</div></td>
                  <td className="font-mono font-medium">{ingreso.contenedor.placa_carreta}</td>
                  <td className="font-medium">{ingreso.contenedor.marca_contenedor}</td>
                  <td className="font-medium">{ingreso.chofer.nombre_completo} <Badge variant="outline">{ingreso.chofer.brevete}</Badge></td>
                  <td className="text-sm text-gray-500">{formatDate(ingreso.ingresado_en)}</td>
                  <td className="text-sm text-gray-500">{formatTime(ingreso.ingresado_en)}</td>
                  <td className="text-sm text-gray-500 max-w-xs truncate">{ingreso.observacion || '-'}</td>
                  <td>
                    <div className="flex items-center gap-2">
                      <Button
                        variant="outline"
                        size="sm"
                        onClick={() => {
                          setSelectedIngresoForExit(ingreso)
                          salidaForm.setValue('id_ingreso', String(ingreso.id_ingreso))
                          handleTabChange('salida')
                        }}
                      >
                        <LogOut className="w-4 h-4" />
                      </Button>
                      <Button
                        variant="destructive"
                        size="sm"
                        onClick={() => handleDeleteIngreso(ingreso.id_ingreso)}
                      >
                        <X className="w-4 h-4" />
                      </Button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </Table>
          {ingresosAbiertos?.length === 0 && (
            <div className="text-center py-8 text-gray-500">
              <Container className="w-12 h-12 mx-auto mb-2 opacity-50" />
              <p>No hay contenedores en planta</p>
            </div>
          )}
        </Card>
      )}

      {activeTab === 'historial' && (
        <Card>
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-lg font-semibold text-gray-900">Historial de Movimientos</h3>
          </div>
          <Table>
            <thead>
              <tr>
                <th>Tipo</th>
                <th>Placa Tracto / Carreta</th>
                <th>Chofer</th>
                <th>Fecha</th>
                <th>Hora</th>
                <th>Estado</th>
                <th>Detalles</th>
                <th>Acciones</th>
              </tr>
            </thead>
            <tbody>
              {/* Ingresos */}
              {movimientos?.map((ingreso) => (
                <tr key={`ingreso-${ingreso.id_ingreso}`}>
                  <td><Badge variant="secondary"><LogIn className="w-3 h-3 mr-1" /> Ingreso</Badge></td>
                  <td className="font-mono font-medium"><div className="flex items-center gap-2"><RecordImage kind="container" seed={ingreso.id_ingreso} className="h-8 w-8"/>{ingreso.contenedor.placa_tracto} / {ingreso.contenedor.placa_carreta}</div></td>
                  <td className="font-medium">{ingreso.chofer.nombre_completo}</td>
                  <td className="text-sm text-gray-500">{formatDate(ingreso.ingresado_en)}</td>
                  <td className="text-sm text-gray-500">{formatTime(ingreso.ingresado_en)}</td>
                  <td><Badge variant={ingreso.estado === 'DENTRO' ? 'success' : 'default'}>{ingreso.estado}</Badge></td>
                  <td className="text-sm text-gray-500 max-w-xs truncate">{ingreso.observacion || '-'}</td>
                  <td>
                    <div className="flex items-center gap-1">
                      {ingreso.estado === 'DENTRO' && !ingreso.salida && (
                        <Button variant="outline" size="sm" onClick={() => setSelectedIngresoForExit(ingreso)}>
                          <LogOut className="w-3 h-3" />
                        </Button>
                      )}
                      {ingreso.estado === 'DENTRO' && !ingreso.salida && (
                        <Button variant="destructive" size="sm" onClick={() => handleDeleteIngreso(ingreso.id_ingreso)}>
                          <X className="w-3 h-3" />
                        </Button>
                      )}
                    </div>
                  </td>
                </tr>
              ))}
              {/* Salidas */}
              {salidas?.map((salida) => (
                <tr key={`salida-${salida.id_salida}`}>
                  <td><Badge variant="destructive"><LogOut className="w-3 h-3 mr-1" /> Salida</Badge></td>
                  <td className="font-mono font-medium"><div className="flex items-center gap-2"><RecordImage kind="container" seed={salida.id_salida} className="h-8 w-8"/>{salida.ingreso.contenedor.placa_tracto} / {salida.ingreso.contenedor.placa_carreta}</div></td>
                  <td className="font-medium">{salida.ingreso.chofer.nombre_completo}</td>
                  <td className="text-sm text-gray-500">{formatDate(salida.salido_en)}</td>
                  <td className="text-sm text-gray-500">{formatTime(salida.salido_en)}</td>
                  <td><Badge variant="default">SALIO</Badge></td>
                  <td className="text-sm text-gray-500 max-w-xs truncate">
                    {salida.tipo_producto} → {salida.destino}
                    {salida.naviera && ` · ${salida.naviera.nombre}`}
                    {salida.tipo_nave && ` · ${salida.tipo_nave.nombre}`}
                  </td>
                  <td>
                    <div className="flex items-center gap-1">
                      <Button variant="outline" size="sm" onClick={() => handleDeleteSalida(salida.id_salida)}>
                        <X className="w-3 h-3" />
                      </Button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </Table>
          {(movimientos?.length === 0 && salidas?.length === 0) && (
            <div className="text-center py-8 text-gray-500">
              <ClipboardList className="w-12 h-12 mx-auto mb-2 opacity-50" />
              <p>No hay movimientos registrados</p>
            </div>
          )}
        </Card>
      )}

      {/* Modal para registrar el contenedor base */}
      {showContenedorModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50">
          <div className="bg-white rounded-xl shadow-xl max-w-xl w-full mx-4">
            <div className="p-6 border-b flex items-center justify-between">
              <h3 className="text-lg font-semibold">Registrar Contenedor</h3>
              <Button variant="ghost" size="sm" onClick={() => setShowContenedorModal(false)}>
                <X className="w-5 h-5" />
              </Button>
            </div>
            <form onSubmit={contenedorForm.handleSubmit(handleCrearContenedor)} className="p-6 space-y-4">
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Placa Tracto *</label>
                  <Input
                    {...contenedorForm.register('placa_tracto')}
                    placeholder="Ej: ABC-123"
                    className="uppercase"
                  />
                  {contenedorForm.formState.errors.placa_tracto && (
                    <p className="text-xs text-red-600 mt-1">{contenedorForm.formState.errors.placa_tracto.message}</p>
                  )}
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Placa Carreta *</label>
                  <Input
                    {...contenedorForm.register('placa_carreta')}
                    placeholder="Ej: XYZ-456"
                    className="uppercase"
                  />
                  {contenedorForm.formState.errors.placa_carreta && (
                    <p className="text-xs text-red-600 mt-1">{contenedorForm.formState.errors.placa_carreta.message}</p>
                  )}
                </div>
                <div className="sm:col-span-2">
                  <label className="block text-sm font-medium text-gray-700 mb-1">Marca del Contenedor *</label>
                  <Input
                    {...contenedorForm.register('marca_contenedor')}
                    placeholder="Ej: MAERSK, MSC, CMA CGM"
                  />
                  {contenedorForm.formState.errors.marca_contenedor && (
                    <p className="text-xs text-red-600 mt-1">{contenedorForm.formState.errors.marca_contenedor.message}</p>
                  )}
                </div>
              </div>
              <div className="flex justify-end gap-3 pt-4 border-t">
                <Button type="button" variant="outline" onClick={() => setShowContenedorModal(false)}>
                  Cancelar
                </Button>
                <Button type="submit" disabled={isCreatingContenedor}>
                  <Plus className="w-4 h-4 mr-2" />
                  {isCreatingContenedor ? 'Registrando...' : 'Registrar Contenedor'}
                </Button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Modal para registrar salida desde "En Planta" o "Historial" */}
      {selectedIngresoForExit && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50">
          <div className="bg-white rounded-xl shadow-xl max-w-2xl w-full mx-4 max-h-[90vh] overflow-y-auto">
            <div className="p-6 border-b flex items-center justify-between">
              <h3 className="text-lg font-semibold">Registrar Salida de Contenedor</h3>
              <Button variant="ghost" size="sm" onClick={() => setSelectedIngresoForExit(null)}>
                <X className="w-5 h-5" />
              </Button>
            </div>
            <form onSubmit={salidaForm.handleSubmit(handleSalida)} className="p-6 space-y-4">
              <input type="hidden" {...salidaForm.register('id_ingreso')} defaultValue={String(selectedIngresoForExit.id_ingreso)} />
              
              <div className="bg-gray-50 p-4 rounded-lg">
                <p className="font-medium">Contenedor: {selectedIngresoForExit.contenedor.placa_tracto} / {selectedIngresoForExit.contenedor.placa_carreta}</p>
                <p className="text-sm text-gray-500">Chofer: {selectedIngresoForExit.chofer.nombre_completo} ({selectedIngresoForExit.chofer.brevete})</p>
                <p className="text-sm text-gray-500">Ingreso: {formatDate(selectedIngresoForExit.ingresado_en)} {formatTime(selectedIngresoForExit.ingresado_en)}</p>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div className="sm:col-span-2">
                  <label className="block text-sm font-medium text-gray-700 mb-1">Fecha y Hora de Salida *</label>
                  <Input
                    type="datetime-local"
                    {...salidaForm.register('salido_en')}
                    defaultValue={new Date().toISOString().slice(0, 16)}
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Tipo de Producto *</label>
                  <Input
                    {...salidaForm.register('tipo_producto')}
                    placeholder="Ej: Uva, Arándano, Mango"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Destino *</label>
                  <Input
                    {...salidaForm.register('destino')}
                    placeholder="Ej: Puerto Callao, Cliente XYZ"
                  />
                </div>
                <div className="sm:col-span-2">
                  <label className="block text-sm font-medium text-gray-700 mb-1">Naviera (opcional)</label>
                  <Select
                    {...salidaForm.register('id_naviera')}
                    options={navieraOptions}
                    placeholder="Seleccionar naviera"
                  />
                </div>
                <div className="sm:col-span-2">
                  <label className="block text-sm font-medium text-gray-700 mb-1">Tipo de Nave (opcional)</label>
                  <Select
                    {...salidaForm.register('id_tipo_nave')}
                    options={tipoNaveOptions}
                    placeholder="Seleccionar tipo de nave"
                  />
                </div>
                <div className="sm:col-span-2">
                  <label className="block text-sm font-medium text-gray-700 mb-1">Observación (opcional)</label>
                  <textarea
                    {...salidaForm.register('observacion')}
                    rows={3}
                    className="w-full px-4 py-2 bg-gray-50 border border-gray-200 rounded-lg text-gray-900 placeholder-gray-400 focus:outline-none focus:ring-2 focus:ring-sunshine-500 focus:border-transparent"
                    placeholder="Observaciones adicionales"
                  />
                </div>
              </div>
              <div className="flex justify-end gap-3 pt-4 border-t">
                <Button type="button" variant="outline" onClick={() => setSelectedIngresoForExit(null)}>
                  Cancelar
                </Button>
                <Button type="submit">
                  <LogOut className="w-4 h-4 mr-2" />
                  Registrar Salida
                </Button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  )
}
