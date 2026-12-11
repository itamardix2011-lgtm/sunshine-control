import { useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Box, Plus, Search, Pencil, Trash2 } from 'lucide-react'
import { toast } from 'sonner'
import { api } from '@/lib/api'
import { Button } from '@/components/ui/Button'
import { Card } from '@/components/ui/Card'
import { Input } from '@/components/ui/Input'
import { LoadingSpinner } from '@/components/ui/LoadingSpinner'
import { useAuth } from '@/providers/AuthProvider'
import { RecordImage } from '@/components/ui/RecordImage'
import { useDebouncedValue } from '@/hooks/useDebouncedValue'

interface Contenedor { id_contenedor_carga: number; codigo: string; creado_en?: string }
export function Contenedores() {
  const client = useQueryClient()
  const { user } = useAuth()
  const [q, setQ] = useState('')
  const debouncedQ = useDebouncedValue(q.trim())
  const [codigo, setCodigo] = useState('')
  const [editing, setEditing] = useState<Contenedor | null>(null)
  const { data = [], isLoading } = useQuery({ queryKey: ['contenedores-carga', debouncedQ], queryFn: () => api.get<Contenedor[]>('/contenedores-carga', { searchParams: { q: debouncedQ || undefined, page_size: '500' } }) })
  const save = useMutation({ mutationFn: () => editing ? api.put(`/contenedores-carga/${editing.id_contenedor_carga}`, { codigo }) : api.post('/contenedores-carga', { codigo }), onSuccess: async () => { await client.invalidateQueries({ queryKey: ['contenedores-carga'] }); setCodigo(''); setEditing(null); toast.success('Contenedor guardado') }, onError: (e) => toast.error(e instanceof Error ? e.message : 'No se pudo guardar') })
  const remove = useMutation({ mutationFn: (id: number) => api.delete(`/contenedores-carga/${id}`), onSuccess: async () => { await client.invalidateQueries({ queryKey: ['contenedores-carga'] }); toast.success('Contenedor eliminado') }, onError: (e) => toast.error(e instanceof Error ? e.message : 'No se pudo eliminar') })
  const canCreate = user?.permissions?.includes('contenedor:create') ?? false
  const canUpdate = user?.permissions?.includes('contenedor:update') ?? false
  const canDelete = user?.permissions?.includes('contenedor:delete') ?? false
  return <div className="mx-auto max-w-6xl space-y-6">
    <div><p className="text-xs font-semibold uppercase tracking-[.18em] text-sunshine-700">Datos · Inventario</p><h1 className="mt-2 text-3xl font-semibold text-gray-950">Contenedores</h1><p className="mt-2 text-sm text-gray-500">Catálogo de códigos para asociarlos a sus movimientos operativos.</p></div>
    <Card className="p-5"><form className="grid gap-3 sm:grid-cols-[1fr_auto]" onSubmit={(e) => { e.preventDefault(); if (codigo.trim()) save.mutate() }}>
      <label className="text-xs font-semibold text-gray-600">Código del contenedor<Input required maxLength={30} value={codigo} onChange={(e) => setCodigo(e.target.value.toUpperCase())} placeholder="Ej. MSKU1234567" className="mt-1.5 font-mono uppercase" /></label>
      {(canCreate || (editing && canUpdate)) && <Button className="self-end" disabled={save.isPending}><Plus className="mr-2 h-4 w-4" />{editing ? 'Guardar cambio' : 'Registrar contenedor'}</Button>}
      {editing && <Button type="button" variant="outline" onClick={() => { setEditing(null); setCodigo('') }}>Cancelar</Button>}
    </form></Card>
    <Card className="overflow-hidden"><div className="border-b border-gray-100 p-4"><div className="relative max-w-md"><Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-gray-400"/><Input value={q} onChange={(e) => setQ(e.target.value)} className="pl-9" placeholder="Buscar por código" /></div></div>
      {isLoading ? <div className="flex justify-center py-12"><LoadingSpinner size="lg" /></div> : <div className="overflow-x-auto"><table className="w-full text-left text-sm"><thead className="bg-gray-50 text-xs uppercase text-gray-500"><tr><th className="px-5 py-3">Código</th><th className="px-5 py-3">Registro</th><th className="px-5 py-3 text-right">Acciones</th></tr></thead><tbody className="divide-y divide-gray-100">{data.map((item) => <tr key={item.id_contenedor_carga}><td className="px-5 py-3"><div className="flex items-center gap-3"><RecordImage kind="container" seed={item.id_contenedor_carga} /><span className="font-mono font-semibold">{item.codigo}</span></div></td><td className="px-5 py-4 text-gray-500">{item.creado_en ? new Date(item.creado_en).toLocaleDateString('es-PE') : '—'}</td><td className="px-5 py-4"><div className="flex justify-end gap-1">{canUpdate && <Button variant="ghost" size="icon" aria-label="Editar" onClick={() => { setEditing(item); setCodigo(item.codigo) }}><Pencil className="h-4 w-4" /></Button>}{canDelete && <Button variant="ghost" size="icon" aria-label="Eliminar" onClick={() => { if (confirm(`¿Eliminar contenedor ${item.codigo}?`)) remove.mutate(item.id_contenedor_carga) }}><Trash2 className="h-4 w-4 text-red-600" /></Button>}</div></td></tr>)}{!data.length && <tr><td colSpan={3} className="px-5 py-12 text-center text-gray-500"><Box className="mx-auto mb-2 h-7 w-7 text-gray-300"/>No hay contenedores registrados</td></tr>}</tbody></table></div>}
    </Card>
  </div>
}
