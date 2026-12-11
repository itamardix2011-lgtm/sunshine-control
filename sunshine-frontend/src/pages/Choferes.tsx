'use client'

import { useState } from 'react'
import { useDebouncedValue } from '@/hooks/useDebouncedValue'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { api } from '@/lib/api'
import { Button } from '@/components/ui/Button'
import { Input } from '@/components/ui/Input'
import { Select } from '@/components/ui/Select'
import { Card } from '@/components/ui/Card'
import { Table } from '@/components/ui/Table'
import { Badge } from '@/components/ui/Badge'
import { LoadingSpinner } from '@/components/ui/LoadingSpinner'
import { formatDate } from '@/lib/utils'
import { toast } from 'sonner'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { useAuth } from '@/providers/AuthProvider'
import { RecordImage } from '@/components/ui/RecordImage'
import {
  Plus,
  Search,
  Edit,
  Trash2,
  UserPlus,
  Loader2
} from 'lucide-react'

const choferSchema = z.object({
  brevete: z.string().min(1, 'Breveté es requerido'),
  nombres: z.string().min(1, 'Nombres requeridos'),
  apellidos: z.string().min(1, 'Apellidos requeridos'),
  activo: z.boolean().default(true)
})

type ChoferForm = z.infer<typeof choferSchema>

interface Chofer {
  id_chofer: number
  brevete: string
  nombres: string
  apellidos: string
  nombre_completo: string
  activo: boolean
  creado_en: string
  actualizado_en: string
}

export function Choferes() {
  const queryClient = useQueryClient()
  const { user } = useAuth()
  const [searchTerm, setSearchTerm] = useState('')
  const debouncedSearchTerm = useDebouncedValue(searchTerm.trim())
  const [showModal, setShowModal] = useState(false)
  const [editingChofer, setEditingChofer] = useState<Chofer | null>(null)
  const [isSubmitting, setIsSubmitting] = useState(false)
  const canCreate = user?.permissions?.includes('chofer:create') ?? false
  const canUpdate = user?.permissions?.includes('chofer:update') ?? false
  const canDelete = user?.permissions?.includes('chofer:delete') ?? false

  const { data: choferes, isLoading } = useQuery({
    queryKey: ['choferes', debouncedSearchTerm],
    queryFn: () => api.get<Chofer[]>('/choferes', { searchParams: { q: debouncedSearchTerm || undefined } })
  })

  const createMutation = useMutation({
    mutationFn: (data: ChoferForm) => api.post<Chofer>('/choferes', data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['choferes'] })
      toast.success('Chofer creado')
      setShowModal(false)
    },
    onError: () => toast.error('Error al crear chofer')
  })

  const updateMutation = useMutation({
    mutationFn: ({ id, data }: { id: number; data: Partial<ChoferForm> }) =>
      api.put<Chofer>(`/choferes/${id}`, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['choferes'] })
      toast.success('Chofer actualizado')
      setEditingChofer(null)
    },
    onError: () => toast.error('Error al actualizar')
  })

  const deleteMutation = useMutation({
    mutationFn: (id: number) => api.delete(`/choferes/${id}`),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['choferes'] })
      toast.success('Chofer eliminado')
    },
    onError: () => toast.error('Error al eliminar')
  })

  const form = useForm<ChoferForm>({
    resolver: zodResolver(choferSchema),
    defaultValues: {
      activo: true
    }
  })

  const onSubmit = async (data: ChoferForm) => {
    setIsSubmitting(true)
    try {
      if (editingChofer) {
        await updateMutation.mutateAsync({ id: editingChofer.id_chofer, data })
      } else {
        await createMutation.mutateAsync(data)
      }
    } catch {
      // Error handled by mutation
    }
  }

  const openCreateModal = () => {
    form.reset({ activo: true })
    setEditingChofer(null)
    setShowModal(true)
  }

  const handleEdit = (chofer: Chofer) => {
    form.reset({
      brevete: chofer.brevete,
      nombres: chofer.nombres,
      apellidos: chofer.apellidos,
      activo: chofer.activo,
    })
    setEditingChofer(chofer)
    setShowModal(true)
  }

  const handleDelete = (id: number) => {
    if (confirm('¿Eliminar este chofer?')) {
      deleteMutation.mutate(id)
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 mb-6">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Choferes</h1>
          <p className="text-gray-500 mt-1">Gestión de choferes</p>
        </div>
        {canCreate && <Button onClick={openCreateModal}>
          <UserPlus className="w-4 h-4 mr-2" />
          Nuevo Chofer
        </Button>}
      </div>

      {/* Search */}
      <div className="mb-4">
        <Input
          placeholder="Buscar por brevete, nombres o apellidos..."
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
        <div>
          <Card>
            <Table>
              <thead>
                <tr>
                  <th>Breveté</th>
                  <th>Nombre Completo</th>
                  <th>Estado</th>
                  <th>Creado</th>
                  {(canUpdate || canDelete) && <th className="text-right">Acciones</th>}
                </tr>
              </thead>
              <tbody>
                {choferes?.map((chofer) => (
                  <tr key={chofer.id_chofer}>
                    <td className="font-mono font-medium">{chofer.brevete}</td>
                    <td className="font-medium"><div className="flex items-center gap-3"><RecordImage kind="person" seed={chofer.id_chofer} /><span>{chofer.nombre_completo}</span></div></td>
                    <td>
                      <Badge variant={chofer.activo ? 'success' : 'destructive'}>
                        {chofer.activo ? 'Activo' : 'Inactivo'}
                      </Badge>
                    </td>
                    <td className="text-gray-500">{formatDate(chofer.creado_en)}</td>
                    {(canUpdate || canDelete) && <td className="text-right">
                      <div className="flex items-center justify-end gap-2">
                        {canUpdate && <Button
                          variant="ghost"
                          size="sm"
                          onClick={() => handleEdit(chofer)}
                        >
                          <Edit className="w-4 h-4" />
                        </Button>}
                        {canDelete && <Button
                          variant="ghost"
                          size="sm"
                          onClick={() => handleDelete(chofer.id_chofer)}
                        >
                          <Trash2 className="w-4 h-4 text-red-600" />
                        </Button>}
                      </div>
                    </td>}
                  </tr>
                ))}
              </tbody>
            </Table>
          </Card>

          {choferes?.length === 0 && !isLoading && (
            <div className="text-center py-12 text-gray-500">
              No se encontraron choferes
            </div>
          )}

          {/* Modal */}
          {showModal && (
            <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50">
              <div className="bg-white rounded-xl shadow-xl max-w-md w-full mx-4 max-h-[90vh] overflow-y-auto">
                <div className="p-6 border-b">
                  <h3 className="text-lg font-semibold">
                    {editingChofer ? 'Editar Chofer' : 'Nuevo Chofer'}
                  </h3>
                </div>
                <form onSubmit={form.handleSubmit(onSubmit)} className="p-6 space-y-4">
                  <div className="grid gap-4">
                    <div>
                      <label className="block text-sm font-medium text-gray-700 mb-1">
                        Breveté
                      </label>
                      <Input
                        {...form.register('brevete')}
                        placeholder="Breveté"
                      />
                    </div>
                    <div>
                      <label className="block text-sm font-medium text-gray-700 mb-1">
                        Nombres
                      </label>
                      <Input
                        {...form.register('nombres')}
                        placeholder="Nombres"
                      />
                    </div>
                    <div>
                      <label className="block text-sm font-medium text-gray-700 mb-1">
                        Apellidos
                      </label>
                      <Input
                        {...form.register('apellidos')}
                        placeholder="Apellidos"
                      />
                    </div>
                    <div>
                      <label className="block text-sm font-medium text-gray-700 mb-1">
                        Estado
                      </label>
                      <Select
                        {...form.register('activo')}
                        options={[
                        { value: 'true', label: 'Activo' },
                        { value: 'false', label: 'Inactivo' }
                      ]}
                      onChange={(event) => form.setValue('activo', event.target.value === 'true')}
                      value={form.watch('activo') ? 'true' : 'false'}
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
                        editingChofer ? 'Actualizar' : 'Crear'
                      )}
                    </Button>
                  </div>
                </form>
              </div>
            </div>
        )}
      </div>
      )}
      </div>
    )
}
