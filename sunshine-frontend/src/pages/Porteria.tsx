'use client'

import { useState } from 'react'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { api } from '@/lib/api'
import { RecordImage } from '@/components/ui/RecordImage'
import { OcrDocumentUpload } from '@/components/visitantes/OcrDocumentUpload'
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
  UserPlus,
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
  Container
} from 'lucide-react'

const TIPOS_DOCUMENTO = ['DNI', 'CE', 'LICENCIA', 'PASAPORTE', 'RUC'] as const

const searchSchema = z.object({
  tipo_documento: z.enum(TIPOS_DOCUMENTO),
  numero_documento: z.string().min(1, 'Número de documento requerido')
})

type SearchForm = z.infer<typeof searchSchema>

const ingresoSchema = z.object({
  tipo_documento: z.enum(TIPOS_DOCUMENTO),
  numero_documento: z.string().min(1, 'Requerido'),
  proposito: z.string().min(1, 'Propósito requerido'),
  area_destino: z.string().min(1, 'Área destino requerida'),
  contacto_interno: z.string().min(1, 'Contacto interno requerido'),
  id_chofer_acompanante: z.string().optional(),
  id_vehiculo: z.string().optional(),
  observacion_ingreso: z.string().optional()
})

type IngresoForm = z.infer<typeof ingresoSchema>

interface Visitante {
  id_visitante: number
  tipo_documento: string
  numero_documento: string
  nombres: string
  apellidos: string
  nombre_completo: string
  empresa?: string
  cargo?: string
  tipo_visitante: string
  activo: boolean
}

interface Visita {
  id_visita: number
  id_visitante: number
  fecha_programada: string
  hora_ingreso_programada?: string
  estado: string
  proposito: string
  area_destino: string
  contacto_interno: string
  badge_numero?: string
  badge_entregado: boolean
  ingresado_en?: string
  visitante: Visitante
}

interface PorteriaDashboard {
  visitas_programadas_hoy: number
  visitas_en_planta: number
  visitas_pendientes_salida: number
  alertas?: Array<{
    tipo: string
    mensaje: string
    nivel: string
    recurso_tipo: string
    recurso_id: number
  }>
}

interface BusquedaVisitanteRapida {
  visitante: Visitante | null
  autorizacion_vigente: { fecha_hasta: string } | null
  visita_programada_hoy: Visita | null
  visita_en_curso: Visita | null
  alertas: string[]
}

export function Porteria() {
  const queryClient = useQueryClient()
  const [activeTab, setActiveTab] = useState<'buscar' | 'ingreso' | 'salida' | 'en-planta'>('buscar')
  const searchForm = useForm<SearchForm>({ resolver: zodResolver(searchSchema) })
  const ingresoForm = useForm<IngresoForm>({ resolver: zodResolver(ingresoSchema) })
  const [showIngresoModal, setShowIngresoModal] = useState(false)
  const [selectedVisitForExit, setSelectedVisitForExit] = useState<Visita | null>(null)
  const [ocrNombres, setOcrNombres] = useState<{ nombres: string | null; apellidos: string | null }>({
    nombres: null,
    apellidos: null
  })

  // Data fetching
  const { data: dashboard } = useQuery({
    queryKey: ['porteriaDashboard'],
    queryFn: () => api.get<PorteriaDashboard>('/visitantes/porteria/dashboard'),
    refetchInterval: 30000
  })

  const { data: enPlanta } = useQuery({
    queryKey: ['visitasEnPlanta'],
    queryFn: () => api.get<Visita[]>('/visitantes/porteria/en-planta')
  })

  const { data: programadasHoy } = useQuery({
    queryKey: ['visitasProgramadasHoy'],
    queryFn: () => api.get<Visita[]>('/visitantes/porteria/programadas-hoy')
  })

  const buscarVisitante = async (data: SearchForm) => {
    try {
      const response = await api.get<BusquedaVisitanteRapida>(
        `/visitantes/porteria/buscar/${data.tipo_documento}/${data.numero_documento}`
      )
      return response
    } catch {
      return null
    }
  }

  const handleSearch = async (data: SearchForm) => {
    const result = await buscarVisitante(data)
    if (result) {
      setSearchResult(result)
    } else {
      toast.error('Visitante no encontrado')
    }
  }

  const handleIngreso = async (data: IngresoForm) => {
    try {
      const payload = {
        tipo_documento: data.tipo_documento,
        numero_documento: data.numero_documento,
        proposito: data.proposito || undefined,
        area_destino: data.area_destino || undefined,
        contacto_interno: data.contacto_interno || undefined,
        observacion: data.observacion_ingreso || undefined,
        nombres: ocrNombres.nombres || undefined,
        apellidos: ocrNombres.apellidos || undefined
      }
      const response = await api.post<{ badge_numero: string }>('/visitantes/porteria/ingreso-rapido', payload)
      toast.success(`Ingreso registrado. Badge: ${response.badge_numero}`)
      setShowIngresoModal(false)
      ingresoForm.reset()
      setOcrNombres({ nombres: null, apellidos: null })
      // Refresh data
      queryClient.invalidateQueries({ queryKey: ['porteriaDashboard'] })
      queryClient.invalidateQueries({ queryKey: ['visitasEnPlanta'] })
      queryClient.invalidateQueries({ queryKey: ['visitasProgramadasHoy'] })
    } catch (error) {
      toast.error(error instanceof Error ? error.message : 'Error al registrar ingreso')
    }
  }

  const handleSalida = async (visita: Visita) => {
    try {
      await api.post('/visitantes/porteria/salida-rapida', {
        badge_numero: visita.badge_numero,
        observacion: 'Salida registrada desde portería'
      })
      toast.success('Salida registrada')
      queryClient.invalidateQueries({ queryKey: ['porteriaDashboard'] })
      queryClient.invalidateQueries({ queryKey: ['visitasEnPlanta'] })
      queryClient.invalidateQueries({ queryKey: ['visitasProgramadasHoy'] })
    } catch {
      toast.error('Error al registrar salida')
    }
  }

  const [searchResult, setSearchResult] = useState<BusquedaVisitanteRapida | null>(null)

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 mb-6">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Portería</h1>
          <p className="text-gray-500 mt-1">Control de accesos y visitantes</p>
        </div>
        <div className="flex gap-2">
          <Button variant="outline" onClick={() => window.print()}>
            <Download className="w-4 h-4 mr-2" />
            Imprimir Reporte
          </Button>
        </div>
      </div>

      {/* Dashboard Stats */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
        <Card>
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm font-medium text-gray-500">Programadas Hoy</p>
              <p className="text-3xl font-bold text-gray-900">{dashboard?.visitas_programadas_hoy || 0}</p>
            </div>
            <div className="p-3 bg-sunshine-100 rounded-xl">
              <Container className="w-6 h-6 text-sunshine-700" />
            </div>
          </div>
        </Card>
        <Card>
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm font-medium text-gray-500">En Planta</p>
              <p className="text-3xl font-bold text-gray-900">{dashboard?.visitas_en_planta || 0}</p>
            </div>
            <div className="p-3 bg-green-100 rounded-xl">
              <Container className="w-6 h-6 text-green-600" />
            </div>
          </div>
        </Card>
        <Card>
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm font-medium text-gray-500">Pendientes Salida</p>
              <p className="text-3xl font-bold text-gray-900">{dashboard?.visitas_pendientes_salida || 0}</p>
            </div>
            <div className="p-3 bg-yellow-100 rounded-xl">
              <AlertTriangle className="w-6 h-6 text-yellow-600" />
            </div>
          </div>
        </Card>
        <Card>
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm font-medium text-gray-500">Alertas</p>
              <p className="text-3xl font-bold text-gray-900">{dashboard?.alertas?.length || 0}</p>
            </div>
            <div className="p-3 bg-red-100 rounded-xl">
              <AlertTriangle className="w-6 h-6 text-red-600" />
            </div>
          </div>
        </Card>
      </div>

        {/* Alerts */}
        {dashboard && dashboard.alertas && dashboard.alertas.length > 0 && (
          <div className="mb-6">
            <h3 className="text-lg font-semibold text-gray-900 mb-3">Alertas</h3>
            <div className="space-y-2">
              {dashboard?.alertas?.map((alerta, index) => (
                <div
                  key={index}
                  className={`p-3 rounded-lg border-l-4 ${
                    alerta.nivel === 'danger' ? 'bg-red-50 border-red-400' :
                    alerta.nivel === 'warning' ? 'bg-yellow-50 border-yellow-400' :
                    'bg-sunshine-50 border-sunshine-400'
                  }`}
                >
                  <div className="flex items-start gap-3">
                    <div className="flex-shrink-0">
                      {alerta.nivel === 'danger' && <AlertTriangle className="w-5 h-5 text-red-500" />}
                      {alerta.nivel === 'warning' && <AlertTriangle className="w-5 h-5 text-yellow-500" />}
                    </div>
                    <div className="flex-1">
                      <p className="text-sm font-medium text-gray-900">{alerta.mensaje}</p>
                      <p className="text-xs text-gray-500 mt-1">{alerta.recurso_tipo} #{alerta.recurso_id}</p>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Tabs */}
        <div className="border-b border-gray-200 mb-6">
          <nav className="flex gap-1" role="tablist">
            {[
              { id: 'buscar', label: 'Buscar Visitante', icon: SearchIcon },
              { id: 'ingreso', label: 'Registrar Ingreso', icon: LogIn },
              { id: 'salida', label: 'Registrar Salida', icon: LogOut },
              { id: 'en-planta', label: 'En Planta', icon: BadgeCheck }
            ].map((tab) => (
              <button
                key={tab.id}
                onClick={() => setActiveTab(tab.id as typeof activeTab)}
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
        {activeTab === 'buscar' && (
          <Card>
            <form onSubmit={searchForm.handleSubmit(handleSearch)} className="space-y-4">
              <div className="grid grid-cols-1 sm:grid-cols-4 gap-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">
                    Tipo Documento
                  </label>
                  <Select
                    {...searchForm.register('tipo_documento')}
                    options={[
                      { value: 'DNI', label: 'DNI' },
                      { value: 'CE', label: 'Carné de Extranjería' },
                      { value: 'LICENCIA', label: 'Licencia de conducir' },
                      { value: 'PASAPORTE', label: 'Pasaporte' },
                      { value: 'RUC', label: 'RUC' }
                    ]}
                    placeholder="Seleccionar"
                  />
                </div>
                <div className="sm:col-span-2">
                  <label className="block text-sm font-medium text-gray-700 mb-1">
                    Número de Documento
                  </label>
                  <Input
                    {...searchForm.register('numero_documento')}
                    placeholder="Ingrese número de documento"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">
                    &nbsp;
                  </label>
                  <Button type="submit" className="w-full">
                    <SearchIcon className="w-4 h-4 mr-2" />
                    Buscar
                  </Button>
                </div>
              </div>
            </form>

            {searchResult && (
              <div className="mt-6 space-y-4">
                <div className="p-4 bg-gray-50 rounded-lg">
                  <h4 className="font-medium text-gray-900 mb-2">
                    {searchResult.visitante?.nombre_completo}
                    <Badge className="ml-2" variant={searchResult.visitante?.activo ? 'success' : 'destructive'}>
                      {searchResult.visitante?.activo ? 'Activo' : 'Inactivo'}
                    </Badge>
                  </h4>
                  <p className="text-sm text-gray-500">
                    {searchResult.visitante?.tipo_documento} {searchResult.visitante?.numero_documento}
                    {searchResult.visitante?.empresa && ` · ${searchResult.visitante.empresa}`}
                  </p>
                </div>

                {searchResult.autorizacion_vigente && (
                  <div className="p-3 bg-green-50 border border-green-200 rounded-lg">
                    <p className="text-sm font-medium text-green-800">Autorización vigente</p>
                    <p className="text-xs text-green-700 mt-1">
                      Válida hasta: {formatDate(searchResult.autorizacion_vigente?.fecha_hasta)}
                    </p>
                  </div>
                )}

                {searchResult.alertas.length > 0 && (
                  <div className="space-y-2">
                    {searchResult.alertas.map((alerta, i) => (
                      <div key={i} className="p-3 bg-yellow-50 border border-yellow-200 rounded-lg flex items-center gap-2">
                        <AlertTriangle className="w-5 h-5 text-yellow-600" />
                        <span className="text-sm text-yellow-800">{alerta}</span>
                      </div>
                    ))}
                  </div>
                )}

                {searchResult.visita_en_curso && (
                  <div className="p-4 bg-green-50 border border-green-200 rounded-lg">
                    <p className="font-medium text-green-800 mb-1">VISITA EN CURSO</p>
                    <p className="text-sm text-green-700">
                      Ingresó: {formatDate(searchResult.visita_en_curso.ingresado_en!)} {formatTime(searchResult.visita_en_curso.ingresado_en!)}
                    </p>
                    <Button
                      variant="outline"
                      className="mt-2"
                      onClick={() => setSelectedVisitForExit(searchResult.visita_en_curso!)}
                    >
                      <LogOut className="w-4 h-4 mr-2" />
                      Registrar Salida
                    </Button>
                  </div>
                )}

                {searchResult.visita_programada_hoy && !searchResult.visita_en_curso && (
                  <div className="p-4 bg-sunshine-50 border border-sunshine-200 rounded-lg">
                    <p className="font-medium text-sunshine-800 mb-1">VISITA PROGRAMADA HOY</p>
                    <p className="text-sm text-sunshine-700">
                      Hora: {searchResult.visita_programada_hoy.hora_ingreso_programada ? formatTime(searchResult.visita_programada_hoy.hora_ingreso_programada) : 'Sin hora'}
                    </p>
                    <Button
                      className="mt-2"
                      onClick={() => setShowIngresoModal(true)}
                    >
                      <LogIn className="w-4 h-4 mr-2" />
                      Registrar Ingreso
                    </Button>
                  </div>
                )}
              </div>
            )}
          </Card>
        )}

        {activeTab === 'ingreso' && (
          <Card>
            <form onSubmit={ingresoForm.handleSubmit(handleIngreso)} className="space-y-4 max-w-2xl">
              <h3 className="text-lg font-semibold text-gray-900 mb-4">Registrar Ingreso de Visitante</h3>
              <OcrDocumentUpload
                onData={(result) => {
                  const isSupported = (TIPOS_DOCUMENTO as readonly string[]).includes(result.tipo_documento)
                  if (isSupported) {
                    ingresoForm.setValue('tipo_documento', result.tipo_documento as IngresoForm['tipo_documento'], { shouldValidate: true })
                  }
                  if (result.numero_documento) {
                    ingresoForm.setValue('numero_documento', result.numero_documento, { shouldValidate: true })
                  }
                  setOcrNombres({ nombres: result.nombres, apellidos: result.apellidos })
                }}
              />
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Tipo Documento</label>
                  <Select
                    {...ingresoForm.register('tipo_documento')}
                    options={[
                      { value: 'DNI', label: 'DNI' },
                      { value: 'CE', label: 'Carné de Extranjería' },
                      { value: 'LICENCIA', label: 'Licencia de conducir' },
                      { value: 'PASAPORTE', label: 'Pasaporte' },
                      { value: 'RUC', label: 'RUC' }
                    ]}
                    placeholder="Seleccionar"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">Número Documento</label>
                  <Input {...ingresoForm.register('numero_documento')} placeholder="Ingresar número" />
                </div>
                <div className="sm:col-span-2">
                  <label className="block text-sm font-medium text-gray-700 mb-1">Propósito</label>
                  <Input {...ingresoForm.register('proposito')} placeholder="Motivo de la visita" />
                </div>
                <div className="sm:col-span-2">
                  <label className="block text-sm font-medium text-gray-700 mb-1">Área Destino</label>
                  <Input {...ingresoForm.register('area_destino')} placeholder="Ej: Almacén 1, Oficina Gerencia" />
                </div>
                <div className="sm:col-span-2">
                  <label className="block text-sm font-medium text-gray-700 mb-1">Contacto Interno</label>
                  <Input {...ingresoForm.register('contacto_interno')} placeholder="Persona que recibe" />
                </div>
                <div className="sm:col-span-2">
                  <label className="block text-sm font-medium text-gray-700 mb-1">Observación (opcional)</label>
                  <textarea
                    {...ingresoForm.register('observacion_ingreso')}
                    rows={3}
                    className="w-full px-4 py-2 bg-gray-50 border border-gray-200 rounded-lg text-gray-900 placeholder-gray-400 focus:outline-none focus:ring-2 focus:ring-sunshine-500 focus:border-transparent"
                    placeholder="Observaciones adicionales"
                  />
                </div>
              </div>
              <div className="flex justify-end gap-3 pt-4 border-t">
                <Button type="button" variant="outline" onClick={() => setShowIngresoModal(false)}>
                  Cancelar
                </Button>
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
            <div className="space-y-4">
              <h3 className="text-lg font-semibold text-gray-900">Registrar Salida por Badge</h3>
              <form onSubmit={(e) => {
                e.preventDefault()
                const formData = new FormData(e.currentTarget)
                const badge = formData.get('badge')
                if (badge && selectedVisitForExit) {
                  handleSalida(selectedVisitForExit)
                }
              }}>
                <div className="flex gap-2">
                  <Input
                    name="badge"
                    placeholder="Escanear o ingresar número de badge (ej: V-A1B2C3D4)"
                    className="flex-1 font-mono"
                    required
                  />
                  <Button type="submit">
                    <LogOut className="w-4 h-4 mr-2" />
                    Registrar Salida
                  </Button>
                </div>
              </form>
              <p className="text-sm text-gray-500">Ingrese el número de badge (ej: V-A1B2C3D4) para registrar la salida</p>
            </div>
          </Card>
        )}

          {activeTab === 'en-planta' && (
            <Card>
              <div className="flex items-center justify-between mb-4">
                <h3 className="text-lg font-semibold text-gray-900">
                  Visitantes En Planta ({enPlanta?.length || 0})
                </h3>
              </div>
              <Table>
                <thead>
                  <tr>
                    <th>Badge</th>
                    <th>Visitante</th>
                    <th>Documento</th>
                    <th>Empresa</th>
                    <th>Ingreso</th>
                    <th>Área</th>
                    <th>Contacto</th>
                    <th>Acciones</th>
                  </tr>
                </thead>
                <tbody>
                  {enPlanta?.map((visita) => (
                    <tr key={visita.id_visita}>
                      <td>
                        <Badge variant="outline">{visita.badge_numero || 'N/A'}</Badge>
                      </td>
                      <td className="font-medium"><div className="flex items-center gap-3"><RecordImage kind="person" seed={visita.id_visita} />{visita.visitante?.nombre_completo}</div></td>
                      <td className="text-sm text-gray-500">
                        {visita.visitante?.tipo_documento} {visita.visitante?.numero_documento}
                      </td>
                      <td className="text-sm text-gray-500">{visita.visitante?.empresa || '-'}</td>
                      <td className="text-sm text-gray-500">
                        {formatDate(visita.ingresado_en!)} {formatTime(visita.ingresado_en!)}
                      </td>
                      <td className="text-sm text-gray-500">{visita.area_destino}</td>
                      <td className="text-sm text-gray-500">{visita.contacto_interno}</td>
                      <td>
                        <Button
                          variant="outline"
                          size="sm"
                          onClick={() => setSelectedVisitForExit(visita)}
                        >
                          <LogOut className="w-4 h-4" />
                        </Button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </Table>
              {enPlanta?.length === 0 && (
                <div className="text-center py-8 text-gray-500">
                  No hay visitantes en planta
                </div>
              )}
            </Card>
          )}
        </div>
    )
}
