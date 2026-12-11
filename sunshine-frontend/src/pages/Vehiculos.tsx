'use client'

import { useState } from 'react'
import { useDebouncedValue } from '@/hooks/useDebouncedValue'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { api } from '@/lib/api'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { Button } from '@/components/ui/Button'
import { Input } from '@/components/ui/Input'
import { Select } from '@/components/ui/Select'
import { Card } from '@/components/ui/Card'
import { Badge } from '@/components/ui/Badge'
import { LoadingSpinner } from '@/components/ui/LoadingSpinner'
import { formatDate } from '@/lib/utils'
import { toast } from 'sonner'
import { useAuth } from '@/providers/AuthProvider'
import {
  Plus,
  Search,
  Edit,
  Trash2,
  Loader2,
} from 'lucide-react'

function VehicleArtwork({ vehicle }: { vehicle: Vehiculo }) {
  const hue = (Math.abs(vehicle.id_vehiculo) * 47) % 360
  const palette = [`hsl(${hue} 38% 94%)`, `hsl(${hue} 32% 32%)`, `hsl(${(hue + 32) % 360} 72% 59%)`]
  const isTruck = /camion|tractor/i.test(vehicle.tipo_vehiculo?.nombre || vehicle.modelo)
  return <div className="relative h-36 overflow-hidden rounded-t-2xl" style={{ background: `linear-gradient(145deg, ${palette[0]}, #fff)` }}>
    <div className="absolute -right-7 -top-12 h-36 w-36 rounded-full opacity-70" style={{ background: palette[0] }} />
    <svg aria-hidden="true" viewBox="0 0 360 150" className="relative h-full w-full" preserveAspectRatio="xMidYMid slice">
      <path d="M0 119 Q100 94 182 114 T360 107 V150 H0Z" fill="#ffffff" opacity=".7" />
      <path d="M0 132 H360" stroke={palette[1]} strokeOpacity=".16" strokeWidth="2" />
      {isTruck ? <g transform="translate(60 16)"><path d="M18 33h124v66H18z" rx="8" fill={palette[1]} /><path d="M142 55h43l32 28v16h-75z" fill={palette[1]} /><path d="M155 62h25l23 19h-48z" fill="#dceded" /><path d="M24 40h111v51H24z" fill={palette[2]} opacity=".9" /><path d="M35 48h91" stroke="#fff" strokeOpacity=".5" strokeWidth="3" /><circle cx="62" cy="101" r="14" fill="#25352c"/><circle cx="62" cy="101" r="6" fill="#dce4dd"/><circle cx="177" cy="101" r="14" fill="#25352c"/><circle cx="177" cy="101" r="6" fill="#dce4dd"/></g> : <g transform="translate(66 18)"><path d="M20 87 34 59q5-10 18-12l51-4q14 0 22 12l18 25q7 5 7 13v11H17V91z" fill={palette[1]} /><path d="m48 55 48-4q10 0 15 8l10 15H38z" fill="#dcebec"/><path d="M25 84h118v17H25z" fill={palette[2]} opacity=".94"/><circle cx="48" cy="103" r="14" fill="#25352c"/><circle cx="48" cy="103" r="6" fill="#dce4dd"/><circle cx="127" cy="103" r="14" fill="#25352c"/><circle cx="127" cy="103" r="6" fill="#dce4dd"/></g>}
      <text x="180" y="137" textAnchor="middle" fill={palette[1]} opacity=".55" fontSize="9" fontWeight="700" letterSpacing="2">SUNSHINE · FLOTA</text>
    </svg>
    <span className="absolute right-3 top-3 rounded-full bg-white/85 px-2.5 py-1 font-mono text-[11px] font-semibold tracking-wide text-gray-700 shadow-sm">{vehicle.placa}</span>
  </div>
}

const vehiculoSchema = z.object({
  id_tipo_vehiculo: z.coerce.number().min(1, 'Tipo requerido'),
  id_categoria: z.coerce.number().min(1, 'Categoría requerida'),
  placa: z.string().min(1, 'Placa requerida').toUpperCase(),
  marca: z.string().min(1, 'Marca requerida'),
  modelo: z.string().min(1, 'Modelo requerido')
})

type VehiculoForm = z.infer<typeof vehiculoSchema>

interface Vehiculo {
  id_vehiculo: number
  id_tipo_vehiculo: number
  id_categoria: number
  placa: string
  marca: string
  modelo: string
  tipo_vehiculo?: { nombre: string }
  categoria?: { nombre: string }
  estado_actual?: 'DENTRO' | 'FUERA'
  creado_en: string
  actualizado_en: string
}

interface TipoVehiculo {
  id_tipo_vehiculo: number
  nombre: 'CAMIONETA' | 'CAMION'
}

interface CategoriaVehiculo {
  id_categoria: number
  nombre: 'PLANTA' | 'INTERNO' | 'EXTERNO'
}

export function Vehiculos({ plantaOnly = false }: { plantaOnly?: boolean }) {
  const queryClient = useQueryClient()
  const { user } = useAuth()
  const [searchTerm, setSearchTerm] = useState('')
  const debouncedSearchTerm = useDebouncedValue(searchTerm.trim())
  const [showModal, setShowModal] = useState(false)
  const [editingVehiculo, setEditingVehiculo] = useState<Vehiculo | null>(null)
  const [isSubmitting, setIsSubmitting] = useState(false)
  const canCreate = user?.permissions?.includes('vehiculo:create') ?? false
  const canUpdate = user?.permissions?.includes('vehiculo:update') ?? false
  const canDelete = user?.permissions?.includes('vehiculo:delete') ?? false

  const { data: vehiculos, isLoading } = useQuery({
    queryKey: ['vehiculos', plantaOnly, debouncedSearchTerm],
    queryFn: () => api.get<Vehiculo[]>('/vehiculos', { searchParams: { q: debouncedSearchTerm || undefined, tipo: plantaOnly ? 'CAMIONETA' : undefined, categoria: plantaOnly ? 'PLANTA' : undefined, page_size: '100' } })
  })

  const { data: tiposVehiculo } = useQuery({
    queryKey: ['tiposVehiculo'],
    queryFn: () => api.get<TipoVehiculo[]>('/catalogos/tipos-vehiculo')
  })

  const { data: categoriasVehiculo } = useQuery({
    queryKey: ['categoriasVehiculo'],
    queryFn: () => api.get<CategoriaVehiculo[]>('/catalogos/categorias-vehiculo')
  })

  const createMutation = useMutation({
    mutationFn: (data: VehiculoForm) => api.post<Vehiculo>('/vehiculos', data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['vehiculos'] })
      toast.success('Vehículo creado')
      setShowModal(false)
    },
    onError: () => toast.error('Error al crear vehículo')
  })

  const updateMutation = useMutation({
    mutationFn: ({ id, data }: { id: number; data: Partial<VehiculoForm> }) =>
      api.put<Vehiculo>(`/vehiculos/${id}`, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['vehiculos'] })
      toast.success('Vehículo actualizado')
      setEditingVehiculo(null)
    },
    onError: () => toast.error('Error al actualizar')
  })

  const deleteMutation = useMutation({
    mutationFn: (id: number) => api.delete(`/vehiculos/${id}`),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['vehiculos'] })
      toast.success('Vehículo eliminado')
    },
    onError: () => toast.error('Error al eliminar')
  })

  const form = useForm<VehiculoForm>({
    resolver: zodResolver(vehiculoSchema)
  })

  const onSubmit = async (data: VehiculoForm) => {
    setIsSubmitting(true)
    try {
      if (editingVehiculo) {
        await updateMutation.mutateAsync({ id: editingVehiculo.id_vehiculo, data })
      } else {
        const typeId = plantaOnly ? tiposVehiculo?.find((item) => item.nombre === 'CAMIONETA')?.id_tipo_vehiculo : data.id_tipo_vehiculo
        const categoryId = plantaOnly ? categoriasVehiculo?.find((item) => item.nombre === 'PLANTA')?.id_categoria : data.id_categoria
        if (!typeId || !categoryId) throw new Error('Faltan los catálogos de tipo o categoría')
        await createMutation.mutateAsync({ ...data, id_tipo_vehiculo: typeId, id_categoria: categoryId })
      }
    } catch {
      // Error handled by mutation
    } finally {
      setIsSubmitting(false)
    }
  }

  const openCreateModal = () => {
    const fixedType = tiposVehiculo?.find((item) => item.nombre === 'CAMIONETA')?.id_tipo_vehiculo
    const fixedCategory = categoriasVehiculo?.find((item) => item.nombre === 'PLANTA')?.id_categoria
    form.reset(plantaOnly ? { id_tipo_vehiculo: fixedType, id_categoria: fixedCategory, placa: '', marca: '', modelo: '' } as VehiculoForm : undefined)
    setEditingVehiculo(null)
    setShowModal(true)
  }

  const handleEdit = (vehiculo: Vehiculo) => {
    form.reset({
      id_tipo_vehiculo: vehiculo.id_tipo_vehiculo,
      id_categoria: vehiculo.id_categoria,
      placa: vehiculo.placa,
      marca: vehiculo.marca,
      modelo: vehiculo.modelo
    })
    setEditingVehiculo(vehiculo)
    setShowModal(true)
  }

  const handleDelete = (id: number) => {
    if (confirm('¿Eliminar este vehículo?')) {
      deleteMutation.mutate(id)
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 mb-6">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">{plantaOnly ? 'Unidades de planta' : 'Vehículos'}</h1>
          <p className="text-gray-500 mt-1">{plantaOnly ? 'Registro exclusivo de camionetas asignadas a planta' : 'Gestión del parque vehicular'}</p>
        </div>
        <div className="flex items-center gap-3">
          <img
            src="/images/sunshine-vehicle-gate.jpg"
            alt="Ingreso y salida de vehículos"
            className="hidden h-16 w-32 rounded-lg border border-gray-200 object-cover shadow-sm lg:block"
          />
          {canCreate && <Button onClick={openCreateModal}>
            <Plus className="w-4 h-4 mr-2" />
            {plantaOnly ? 'Nueva camioneta' : 'Nuevo vehículo'}
          </Button>}
        </div>
      </div>

      <div className="mb-4">
        <Input
          placeholder="Buscar por placa, marca, modelo..."
          value={searchTerm}
          onChange={(e) => setSearchTerm(e.target.value)}
          className="max-w-xs"
        />
      </div>

      {isLoading ? (
        <div className="flex justify-center py-12">
          <LoadingSpinner size="lg" />
        </div>
      ) : (
        <>
          {vehiculos?.length ? <div className="grid gap-5 sm:grid-cols-2 xl:grid-cols-3">
            {vehiculos.map((vehiculo) => <Card key={vehiculo.id_vehiculo} className="overflow-hidden rounded-2xl border border-gray-200/80 transition duration-200 hover:-translate-y-0.5 hover:shadow-lg">
              <VehicleArtwork vehicle={vehiculo} />
              <div className="p-4">
                <div className="flex items-start justify-between gap-3">
                  <div><p className="text-xs font-semibold uppercase tracking-[.15em] text-gray-400">{vehiculo.tipo_vehiculo?.nombre || 'Vehículo'}</p><h2 className="mt-1 text-lg font-semibold text-gray-900">{vehiculo.marca} <span className="font-medium text-gray-600">{vehiculo.modelo}</span></h2></div>
                  <Badge variant={vehiculo.estado_actual === 'DENTRO' ? 'success' : 'default'}>{vehiculo.estado_actual || 'FUERA'}</Badge>
                </div>
                <div className="mt-3 flex items-center justify-between border-t border-gray-100 pt-3">
                  <div className="flex flex-wrap gap-2">{!plantaOnly && vehiculo.categoria?.nombre && <Badge variant="outline">{vehiculo.categoria.nombre}</Badge>}<span className="text-xs text-gray-400">Registro #{vehiculo.id_vehiculo}</span></div>
                  {(canUpdate || canDelete) && <div className="flex items-center gap-1">{canUpdate && <Button variant="ghost" size="sm" aria-label={`Editar ${vehiculo.placa}`} onClick={() => handleEdit(vehiculo)}><Edit className="h-4 w-4" /></Button>}{canDelete && <Button variant="ghost" size="sm" aria-label={`Eliminar ${vehiculo.placa}`} onClick={() => handleDelete(vehiculo.id_vehiculo)}><Trash2 className="h-4 w-4 text-red-600" /></Button>}</div>}
                </div>
              </div>
            </Card>)}
          </div> : null}

          {vehiculos?.length === 0 && !isLoading && (
            <div className="text-center py-12 text-gray-500">
              No se encontraron vehículos
            </div>
          )}

          {/* Modal */}
          {showModal && (
            <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50">
              <div className="bg-white rounded-xl shadow-xl max-w-md w-full mx-4 max-h-[90vh] overflow-y-auto">
                <div className="p-6 border-b">
                  <h3 className="text-lg font-semibold">
                    {editingVehiculo ? 'Editar Vehículo' : 'Nuevo Vehículo'}
                  </h3>
                </div>
                <form onSubmit={form.handleSubmit(onSubmit)} className="p-6 space-y-4">
                  <div className="grid gap-4">
                    {!plantaOnly && <div>
                      <label className="block text-sm font-medium text-gray-700 mb-1">
                        Tipo de Vehículo
                      </label>
                      <Select
                        {...form.register('id_tipo_vehiculo')}
                        options={tiposVehiculo?.map(t => ({ value: t.id_tipo_vehiculo.toString(), label: t.nombre })) || []}
                        placeholder="Seleccionar tipo"
                      />
                    </div>}
                    {!plantaOnly && <div>
                      <label className="block text-sm font-medium text-gray-700 mb-1">
                        Categoría
                      </label>
                      <Select
                        {...form.register('id_categoria')}
                        options={categoriasVehiculo?.map(c => ({ value: c.id_categoria.toString(), label: c.nombre })) || []}
                        placeholder="Seleccionar categoría"
                      />
                    </div>}
                    <div>
                      <label className="block text-sm font-medium text-gray-700 mb-1">
                        Placa
                      </label>
                      <Input
                        {...form.register('placa')}
                        placeholder="ABC-123"
                      />
                    </div>
                    <div>
                      <label className="block text-sm font-medium text-gray-700 mb-1">
                        Marca
                      </label>
                      <Input
                        {...form.register('marca')}
                        placeholder="Toyota, Ford, etc."
                      />
                    </div>
                    <div>
                      <label className="block text-sm font-medium text-gray-700 mb-1">
                        Modelo
                      </label>
                      <Input
                        {...form.register('modelo')}
                        placeholder="Hilux, Ranger, FH16, etc."
                      />
                    </div>
                  </div>
                  <div className="flex justify-end gap-3 pt-4 border-t">
                    <Button
                      type="button"
                      variant="outline"
                      onClick={() => setShowModal(false)}
                    >
                      Cancelar
                    </Button>
                    <Button type="submit" disabled={isSubmitting}>
                      {isSubmitting ? (
                        <>
                          <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                          Guardando...
                        </>
                      ) : (
                        editingVehiculo ? 'Actualizar' : 'Crear'
                      )}
                    </Button>
                  </div>
                </form>
              </div>
            </div>
        )}
      </>
      )}
      </div>
    )
}
