import { useMemo, useState } from 'react'
import { useMutation, useQueries, useQueryClient } from '@tanstack/react-query'
import { Anchor, CarFront, Edit2, Layers3, Plus, Ship, Trash2 } from 'lucide-react'
import { toast } from 'sonner'
import { api } from '@/lib/api'
import { RecordImage } from '@/components/ui/RecordImage'
import { Button } from '@/components/ui/Button'
import { Card } from '@/components/ui/Card'
import { LoadingSpinner } from '@/components/ui/LoadingSpinner'
import { Input } from '@/components/ui/Input'
import { useAuth } from '@/providers/AuthProvider'

interface CatalogItem { [key: string]: string | number | null | undefined }
interface Resource {
  key: string; title: string; description: string; endpoint: string; idField: string
  values?: string[]; label: string; Icon: typeof Anchor
}

const resources: Resource[] = [
  { key: 'tipos-vehiculo', title: 'Tipos de vehículo', description: 'Clasificación de unidades terrestres', endpoint: '/catalogos/tipos-vehiculo', idField: 'id_tipo_vehiculo', label: 'Tipo de vehículo', values: ['CAMIONETA', 'CAMION', 'TRACTOR', 'REMOLQUE', 'AUTOMOVIL', 'MOTOCICLETA', 'OTRO'], Icon: CarFront },
  { key: 'categorias-vehiculo', title: 'Categorías de vehículo', description: 'Procedencia y ámbito operativo', endpoint: '/catalogos/categorias-vehiculo', idField: 'id_categoria', label: 'Categoría', values: ['PLANTA', 'INTERNO', 'EXTERNO'], Icon: Layers3 },
  { key: 'navieras', title: 'Navieras', description: 'Empresas de transporte marítimo', endpoint: '/catalogos/navieras', idField: 'id_naviera', label: 'Nombre', Icon: Anchor },
  { key: 'tipos-nave', title: 'Tipos de nave', description: 'Tipo de servicio marítimo', endpoint: '/catalogos/tipos-nave', idField: 'id_tipo_nave', label: 'Tipo de nave', values: ['CONTENEDOR', 'GRANELERO', 'TANQUE', 'RO-RO', 'MULTIPROPOSITO', 'OTRO', 'Pack en frescos', 'Nave de congelados'], Icon: Ship }
]

export function Catalogo() {
  const queryClient = useQueryClient()
  const { user } = useAuth()
  const [activeKey, setActiveKey] = useState(resources[0].key)
  const [editing, setEditing] = useState<CatalogItem | null>(null)
  const [value, setValue] = useState('')
  const [modalOpen, setModalOpen] = useState(false)
  const queries = useQueries({ queries: resources.map((resource) => ({ queryKey: ['catalogo', resource.key], queryFn: () => api.get<CatalogItem[]>(resource.endpoint) })) })
  const currentIndex = resources.findIndex((resource) => resource.key === activeKey)
  const resource = resources[currentIndex]
  const query = queries[currentIndex]
  const items = query.data ?? []
  const canManage = user?.permissions?.includes('catalogo:manage') ?? false

  const mutation = useMutation({
    mutationFn: async () => {
      const payload = { nombre: resource.values ? value : value.trim() }
      const id = editing?.[resource.idField]
      return typeof id === 'number' ? api.put(`${resource.endpoint}/${id}`, payload) : api.post(resource.endpoint, payload)
    },
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ['catalogo', resource.key] })
      await queryClient.invalidateQueries({ queryKey: ['catalogos'] })
      toast.success(editing ? 'Registro actualizado' : 'Registro creado')
      setModalOpen(false)
    },
    onError: (error) => toast.error(error instanceof Error ? error.message : 'No se pudo guardar el catálogo')
  })
  const remove = useMutation({
    mutationFn: (id: number) => api.delete(`${resource.endpoint}/${id}`),
    onSuccess: async () => { await queryClient.invalidateQueries({ queryKey: ['catalogo', resource.key] }); toast.success('Registro eliminado') },
    onError: (error) => toast.error(error instanceof Error ? error.message : 'No se pudo eliminar; el registro puede estar en uso')
  })

  const openCreate = () => { setEditing(null); setValue(resource.values?.[0] ?? ''); setModalOpen(true) }
  const openEdit = (item: CatalogItem) => { setEditing(item); setValue(String(item.nombre ?? '')); setModalOpen(true) }
  const heading = useMemo(() => resource.title, [resource])

  return (
    <div className="mx-auto max-w-[1500px] space-y-6">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-end"><div><p className="mb-2 text-xs font-semibold uppercase tracking-[0.18em] text-sunshine-700">Administración</p><h1 className="text-3xl font-semibold tracking-tight text-gray-950">Catálogos</h1><p className="mt-2 text-sm text-gray-500">Valores maestros compartidos por los módulos operativos.</p></div>{canManage && <Button onClick={openCreate}><Plus className="mr-2 h-4 w-4" />Agregar registro</Button>}</div>
      <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">{resources.map((item, index) => { const Icon = item.Icon; return <button key={item.key} onClick={() => setActiveKey(item.key)} className={`rounded-xl border p-4 text-left transition-all ${activeKey === item.key ? 'border-sunshine-300 bg-white shadow-sm ring-2 ring-sunshine-100' : 'border-gray-200 bg-white/70 hover:border-gray-300 hover:bg-white'}`}><span className="flex items-center justify-between"><span className="flex h-9 w-9 items-center justify-center rounded-lg bg-gray-50 text-sunshine-700"><Icon className="h-4 w-4" /></span><span className="text-xs font-medium text-gray-400">{queries[index].data?.length ?? '—'} registros</span></span><span className="mt-3 block text-sm font-semibold text-gray-900">{item.title}</span><span className="mt-1 block text-xs text-gray-500">{item.description}</span></button> })}</div>
      <Card className="overflow-hidden"><div className="flex flex-col justify-between gap-3 border-b border-gray-100 p-5 sm:flex-row sm:items-center"><div><h2 className="text-lg font-semibold text-gray-900">{heading}</h2><p className="mt-1 text-sm text-gray-500">{resource.description}</p></div><span className="rounded-full bg-gray-50 px-3 py-1.5 text-xs font-medium text-gray-500">{items.length} registros</span></div>
        {query.isLoading ? <div className="flex justify-center py-16"><LoadingSpinner size="lg" /></div> : query.isError ? <div className="p-12 text-center"><p className="font-medium text-gray-800">No se pudo consultar el catálogo</p><Button variant="outline" className="mt-4" onClick={() => query.refetch()}>Reintentar</Button></div> : <div className="overflow-x-auto"><table className="w-full text-left text-sm"><thead className="bg-gray-50 text-xs uppercase tracking-wide text-gray-500"><tr><th className="px-5 py-3 font-semibold">{resource.label}</th><th className="px-5 py-3 font-semibold">Código</th>{canManage && <th className="px-5 py-3 text-right font-semibold">Acciones</th>}</tr></thead><tbody className="divide-y divide-gray-100">{items.map((item) => { const id = item[resource.idField]; return <tr key={String(id)} className="hover:bg-gray-50/70"><td className="px-5 py-4 font-medium text-gray-900"><div className="flex items-center gap-3"><RecordImage kind="document" seed={`${resource.key}-${String(id)}`} />{String(item.nombre ?? '—')}</div></td><td className="px-5 py-4 font-mono text-xs text-gray-500">#{id}</td>{canManage && <td className="px-5 py-4"><div className="flex justify-end gap-1"><Button variant="ghost" size="icon" aria-label="Editar" onClick={() => openEdit(item)}><Edit2 className="h-4 w-4" /></Button><Button variant="ghost" size="icon" aria-label="Eliminar" onClick={() => { if (typeof id === 'number' && window.confirm(`¿Eliminar ${String(item.nombre)}? Esta acción solo procede si el valor no tiene registros asociados.`)) remove.mutate(id) }}><Trash2 className="h-4 w-4 text-red-600" /></Button></div></td>}</tr> })}{items.length === 0 && <tr><td colSpan={canManage ? 3 : 2} className="px-5 py-12 text-center text-sm text-gray-500">Este catálogo todavía no tiene registros.</td></tr>}</tbody></table></div>}
      </Card>
      {modalOpen && canManage && <div className="fixed inset-0 z-[60] flex items-center justify-center bg-gray-950/45 p-4"><section role="dialog" aria-modal="true" aria-labelledby="catalog-form-title" className="w-full max-w-md rounded-2xl bg-white shadow-2xl"><form onSubmit={(event) => { event.preventDefault(); if (value.trim()) mutation.mutate() }}><div className="border-b border-gray-100 px-6 py-5"><h2 id="catalog-form-title" className="text-lg font-semibold text-gray-900">{editing ? 'Editar registro' : 'Nuevo registro'}</h2><p className="mt-1 text-sm text-gray-500">Los cambios se reflejan en los formularios operativos.</p></div><div className="px-6 py-5"><label className="block space-y-1.5 text-sm font-medium text-gray-700">{resource.label}{resource.values ? <select required value={value} onChange={(event) => setValue(event.target.value)} className="h-10 w-full rounded-lg border border-gray-200 bg-white px-3">{resource.values.map((option) => <option key={option} value={option}>{option}</option>)}</select> : <Input required maxLength={120} value={value} onChange={(event) => setValue(event.target.value)} autoFocus />}</label></div><div className="flex justify-end gap-2 border-t border-gray-100 px-6 py-4"><Button type="button" variant="outline" onClick={() => setModalOpen(false)}>Cancelar</Button><Button type="submit" disabled={mutation.isPending}>{mutation.isPending ? 'Guardando…' : 'Guardar'}</Button></div></form></section></div>}
    </div>
  )
}
