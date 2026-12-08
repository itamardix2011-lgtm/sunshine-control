import { useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { UserCog, UserPlus } from 'lucide-react'
import { toast } from 'sonner'
import { api } from '@/lib/api'
import { RecordImage } from '@/components/ui/RecordImage'
import { Button } from '@/components/ui/Button'
import { Card } from '@/components/ui/Card'
import { Input } from '@/components/ui/Input'
import { Badge } from '@/components/ui/Badge'

type Account = { id: number; username: string; nombre_completo: string; email?: string; roles: string[]; permissions: string[]; activo?: boolean }
export function Usuarios() {
  const qc = useQueryClient()
  const [nombre, setNombre] = useState('')
  const [username, setUsername] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [rol, setRol] = useState<'operador' | 'vigilancia'>('vigilancia')
  const { data = [], isLoading } = useQuery({ queryKey: ['usuarios'], queryFn: () => api.get<Account[]>('/auth/users') })
  const create = useMutation({ mutationFn: () => api.post('/auth/users', { username, email, password, nombre_completo: nombre, rol }), onSuccess: async () => { await qc.invalidateQueries({ queryKey: ['usuarios'] }); setNombre(''); setUsername(''); setEmail(''); setPassword(''); toast.success('Cuenta creada') }, onError: (e) => toast.error(e instanceof Error ? e.message : 'No se pudo crear la cuenta') })
  const toggle = useMutation({ mutationFn: ({ id, activo }: { id: number; activo: boolean }) => api.put(`/auth/users/${id}`, { activo }), onSuccess: async () => { await qc.invalidateQueries({ queryKey: ['usuarios'] }); toast.success('Acceso actualizado') }, onError: (e) => toast.error(e instanceof Error ? e.message : 'No se pudo actualizar el acceso') })
  return <div className="mx-auto max-w-6xl space-y-6"><div><p className="text-xs font-semibold uppercase tracking-[.18em] text-sunshine-700">Sistema · Acceso</p><h1 className="mt-2 text-3xl font-semibold text-gray-950">Usuarios</h1><p className="mt-2 text-sm text-gray-500">Cuentas y permisos del sistema, administrados por separado del catálogo de choferes.</p></div>
    <Card className="p-5 sm:p-6"><h2 className="mb-4 flex items-center gap-2 font-semibold text-gray-900"><UserPlus className="h-4 w-4 text-sunshine-700"/>Crear cuenta de acceso</h2><form className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3" onSubmit={(e) => { e.preventDefault(); create.mutate() }}><label className="text-xs font-semibold text-gray-600">Nombre completo<Input required minLength={2} value={nombre} onChange={(e) => setNombre(e.target.value)} className="mt-1.5"/></label><label className="text-xs font-semibold text-gray-600">Usuario<Input required minLength={3} value={username} onChange={(e) => setUsername(e.target.value.toLowerCase())} className="mt-1.5"/></label><label className="text-xs font-semibold text-gray-600">Correo<Input type="email" required value={email} onChange={(e) => setEmail(e.target.value.toLowerCase())} className="mt-1.5"/></label><label className="text-xs font-semibold text-gray-600">Contraseña<Input type="password" required minLength={8} value={password} onChange={(e) => setPassword(e.target.value)} className="mt-1.5"/></label><label className="text-xs font-semibold text-gray-600">Rol<select className="mt-1.5 h-10 w-full rounded-lg border border-gray-200 bg-white px-3 text-sm" value={rol} onChange={(e) => setRol(e.target.value as typeof rol)}><option value="vigilancia">Vigilancia</option><option value="operador">Operador</option></select></label><Button className="self-end" disabled={create.isPending}>Crear usuario</Button></form></Card>
    <Card className="overflow-hidden"><div className="border-b border-gray-100 p-5"><h2 className="flex items-center gap-2 font-semibold"><UserCog className="h-4 w-4"/>Cuentas existentes</h2></div>{isLoading ? <p className="p-8 text-center text-sm text-gray-500">Cargando usuarios…</p> : <div className="overflow-x-auto"><table className="w-full min-w-[640px] text-left text-sm"><thead className="bg-gray-50 text-xs uppercase text-gray-500"><tr><th className="px-5 py-3">Nombre</th><th className="px-5 py-3">Usuario</th><th className="px-5 py-3">Correo</th><th className="px-5 py-3">Rol</th><th className="px-5 py-3">Estado</th><th className="px-5 py-3 text-right">Acceso</th></tr></thead><tbody className="divide-y divide-gray-100">{data.map((account) => <tr key={account.id}><td className="px-5 py-4 font-medium"><div className="flex items-center gap-3"><RecordImage kind="person" seed={account.id}/>{account.nombre_completo}</div></td><td className="px-5 py-4">{account.username}</td><td className="px-5 py-4 text-gray-500">{account.email}</td><td className="px-5 py-4 capitalize">{account.roles[0]}</td><td className="px-5 py-4"><Badge variant={account.activo === false ? 'destructive' : 'success'}>{account.activo === false ? 'Inactivo' : 'Activo'}</Badge></td><td className="px-5 py-4 text-right"><Button variant="outline" size="sm" disabled={toggle.isPending} onClick={() => toggle.mutate({ id: account.id, activo: account.activo === false })}>{account.activo === false ? 'Activar' : 'Desactivar'}</Button></td></tr>)}</tbody></table></div>}</Card>
  </div>
}
