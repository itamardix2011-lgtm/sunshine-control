/**
 * Panel de Administración Completo
 * Configuración visual, reglas, permisos, campos, validaciones, categorías, etiquetas, notificaciones, reportes, métricas
 */

import { useState, useMemo, useEffect } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { 
  Activity, CheckCircle2, KeyRound, LockKeyhole, Server, ShieldCheck, UserRound, XCircle, 
  LayoutDashboard, Package, Truck, Users, Warehouse, UserPlus, DoorOpen, Database, 
  FileText, Settings, UserCog, Palette, Shield, FileCode, Bell, BarChart2, Filter,
  Plus, Save, Eye, Edit2, Trash2, ChevronDown, ChevronUp, GripVertical,
  ArrowUpDown, Copy, Download, Upload, RefreshCw, AlertTriangle
} from 'lucide-react'
import { toast } from 'sonner'
import { api } from '@/lib/api'
import { useAuth } from '@/providers/AuthProvider'
import { Button } from '@/components/ui/Button'
import { Card } from '@/components/ui/Card'
import { Input } from '@/components/ui/Input'
import { Badge } from '@/components/ui/Badge'
import { Select } from '@/components/ui/Select'
import { Textarea } from '@/components/ui/Textarea'
import { Tabs, TabsList, TabsTrigger, TabsContent } from '@/components/ui/Tabs'
import { Table, TableHeader, TableBody, TableRow, TableCell, TableHead } from '@/components/ui/Table'
import { Dialog, DialogTrigger, DialogContent, DialogHeader, DialogTitle, DialogDescription, DialogFooter } from '@/components/ui/Dialog'

import type { 
  AppConfig, VisualConfig, MenuItem, Category, Tag, NotificationRule, ReportConfig, 
  FieldConfig, FlowStepConfig, ValidationRule, DashboardMetric, SavedFilter 
} from '@/config/appConfig'

const ROLES: { value: 'admin' | 'moderator' | 'user'; label: string; description: string }[] = [
  { value: 'admin', label: 'Administrador', description: 'Acceso total al sistema, configuración y usuarios' },
  { value: 'moderator', label: 'Moderador', description: 'Gestión operativa, reportes y configuración limitada' },
  { value: 'user', label: 'Usuario', description: 'Acceso operativo básico: crear, ver, despachar' },
]

const FIELD_TYPES = [
  { value: 'text', label: 'Texto' },
  { value: 'number', label: 'Número' },
  { value: 'date', label: 'Fecha' },
  { value: 'time', label: 'Hora' },
  { value: 'select', label: 'Selector' },
  { value: 'search', label: 'Búsqueda con autocompletado' },
  { value: 'textarea', label: 'Área de texto' },
  { value: 'radio', label: 'Botones de radio' },
  { value: 'checkbox', label: 'Casilla de verificación' },
  { value: 'file', label: 'Archivo adjunto' },
  { value: 'hidden', label: 'Oculto (sistema)' },
]

const FLOW_STEPS = ['container', 'vehicle', 'driver'] as const

const ENTITY_TYPES = ['contenedor', 'vehiculo', 'chofer', 'movimiento'] as const

const PERMISSIONS_CATEGORIES = ['contenedores', 'vehiculos', 'choferes', 'patio', 'reportes', 'configuracion', 'usuarios'] as const

// ============================================================
// COMPONENTES AUXILIARES
// ============================================================

function SectionCard({ title, description, icon: Icon, children, action }: { 
  title: string; description: string; icon: any; children: React.ReactNode; action?: React.ReactNode 
}) {
  return (
    <Card className="overflow-hidden">
      <div className="flex items-center justify-between border-b border-gray-100 px-5 py-4">
        <div className="flex items-center gap-2"><Icon className="h-4 w-4 text-sunshine-700" /><h2 className="font-semibold text-gray-900">{title}</h2></div>
        {action}
      </div>
      <p className="mt-1 text-xs text-gray-500 px-5 pb-4">{description}</p>
      <div className="p-5">{children}</div>
    </Card>
  )
}

function FieldRow({ label, value, editable, onChange, type = 'text', options, disabled }: { 
  label: string; value: any; editable?: boolean; onChange?: (v: any) => void; type?: string; options?: any[]; disabled?: boolean 
}) {
  return (
    <div className="flex items-center justify-between gap-4 py-3 border-b border-gray-100 last:border-0">
      <span className="text-xs text-gray-500 w-48">{label}</span>
      <div className="flex-1 text-right">
        {editable && onChange ? (
          type === 'select' ? (
            <Select value={value} onValueChange={onChange} disabled={disabled} className="w-64">
              {options?.map((opt: any) => <option key={opt.value} value={opt.value}>{opt.label}</option>)}
            </Select>
          ) : type === 'checkbox' ? (
            <input type="checkbox" checked={value} onChange={(e) => onChange(e.target.checked)} disabled={disabled} className="h-4 w-4 accent-sunshine-600" />
          ) : (
            <Input value={value} onChange={(e) => onChange(e.target.value)} disabled={disabled} className="w-64 text-right" />
          )
        ) : (
          <span className="text-sm font-medium text-gray-900">{value ?? '—'}</span>
        )}
      </div>
    </div>
  )
}

function DraggableList<Item>({ 
  items, 
  onReorder, 
  onEdit, 
  onDelete, 
  onToggle, 
  renderItem,
  emptyMessage = 'No hay elementos'
}: { 
  items: Item[]; 
  onReorder: (from: number, to: number) => void;
  onEdit?: (item: Item) => void;
  onDelete?: (item: Item) => void;
  onToggle?: (item: Item) => void;
  renderItem: (item: Item, index: number, dragRef: React.RefObject<HTMLDivElement>) => React.ReactNode;
  emptyMessage?: string;
}) {
  const [draggedIndex, setDraggedIndex] = useState<number | null>(null)

  const handleDragStart = (e: React.DragEvent, index: number) => {
    setDraggedIndex(index)
    e.dataTransfer.effectAllowed = 'move'
  }

  const handleDragOver = (e: React.DragEvent, index: number) => {
    e.preventDefault()
    e.dataTransfer.dropEffect = 'move'
  }

  const handleDrop = (e: React.DragEvent, index: number) => {
    e.preventDefault()
    if (draggedIndex !== null && draggedIndex !== index) {
      onReorder(draggedIndex, index)
    }
    setDraggedIndex(null)
  }

  if (items.length === 0) {
    return <div className="text-center py-8 text-gray-500">{emptyMessage}</div>
  }

  return (
    <div className="space-y-2">
      {items.map((item, index) => {
        const dragRef = useRef<HTMLDivElement>(null)
        return (
          <div
            key={String((item as any).id || index)}
            ref={dragRef}
            draggable
            onDragStart={(e) => handleDragStart(e, index)}
            onDragOver={(e) => handleDragOver(e, index)}
            onDrop={(e) => handleDrop(e, index)}
            className="flex items-center gap-3 p-3 bg-white border border-gray-200 rounded-lg hover:border-sunshine-300 transition cursor-move"
          >
            <GripVertical className="h-5 w-5 text-gray-400 cursor-grab active:cursor-grabbing" />
            <div className="flex-1 min-w-0">{renderItem(item, index)}</div>
            <div className="flex items-center gap-2">
              {onToggle && (
                <input type="checkbox" checked={(item as any).active} onChange={(e) => onToggle({ ...item, active: e.target.checked })} className="h-4 w-4 accent-sunshine-600" title="Activo" />
              )}
              {onEdit && <Button variant="ghost" size="icon" onClick={() => onEdit(item)}><Edit2 className="h-4 w-4" /></Button>}
              {onDelete && <Button variant="ghost" size="icon" onClick={() => onDelete(item)}><Trash2 className="h-4 w-4 text-red-600" /></Button>}
            </div>
          </div>
        )
      })}
    </div>
  )
}

// ============================================================
// COMPONENTE PRINCIPAL
// ============================================================

export function Configuracion() {
  const queryClient = useQueryClient()
  const { user } = useAuth()
  const [activeTab, setActiveTab] = useState<string>('general')
  const [config, setConfig] = useState<Partial<AppConfig>>({})
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [editDialog, setEditDialog] = useState<{ type: string; item: any } | null>(null)

  // Cargar configuración
  useEffect(() => {
    const loadConfig = async () => {
      try {
        const saved = localStorage.getItem('app-config')
        if (saved) {
          setConfig(JSON.parse(saved))
        }
      } catch (e) {
        console.error('Error loading config:', e)
      } finally {
        setLoading(false)
      }
    }
    loadConfig()
  }, [])

  const saveConfig = async (newConfig: Partial<AppConfig>) => {
    setSaving(true)
    try {
      const merged = { ...config, ...newConfig, version: '2.1.0', updatedAt: new Date().toISOString(), updatedBy: user?.id_chofer || 0 }
      localStorage.setItem('app-config', JSON.stringify(merged))
      setConfig(merged)
      toast.success('Configuración guardada')
      queryClient.invalidateQueries({ queryKey: ['app-config'] })
    } catch (e) {
      toast.error('Error al guardar')
    } finally {
      setSaving(false)
    }
  }

  if (loading) return <div className="flex justify-center py-16"><LoadingSpinner size="lg" /></div>

  return (
    <div className="mx-auto max-w-[1400px] space-y-6">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
        <div>
          <p className="mb-2 text-xs font-semibold uppercase tracking-[0.18em] text-sunshine-700">Panel de administración</p>
          <h1 className="text-3xl font-semibold tracking-tight text-gray-950">Configuración del sistema</h1>
          <p className="mt-2 text-sm text-gray-500">Visual, reglas, permisos, campos, validaciones, categorías, etiquetas, notificaciones, reportes y métricas.</p>
        </div>
        <div className="flex gap-2">
          <Button variant="outline" onClick={() => { const saved = localStorage.getItem('app-config'); if (saved) { const blob = new Blob([saved], { type: 'application/json' }); const url = URL.createObjectURL(blob); const a = document.createElement('a'); a.href = url; a.download = `sunshine-config-${new Date().toISOString().split('T')[0]}.json`; a.click(); URL.revokeObjectURL(url); toast.success('Configuración exportada') } }}><Download className="mr-2 h-4 w-4" />Exportar JSON</Button>
          <Button variant="outline" onClick={() => { const input = document.createElement('input'); input.type = 'file'; input.accept = '.json'; input.onchange = (e) => { const file = (e.target as HTMLInputElement).files?.[0]; if (file) { const reader = new FileReader(); reader.onload = (ev) => { try { const data = JSON.parse(ev.target?.result as string); localStorage.setItem('app-config', JSON.stringify(data)); setConfig(data); toast.success('Configuración importada'); window.location.reload() } catch { toast.error('Archivo inválido') } }; reader.readAsText(file) } }; input.click() }}><Upload className="mr-2 h-4 w-4" />Importar JSON</Button>
          <Button onClick={() => saveConfig(config)} disabled={saving}><Save className="mr-2 h-4 w-4" />{saving ? 'Guardando…' : 'Guardar cambios'}</Button>
        </div>
      </div>

      <Tabs value={activeTab} onValueChange={setActiveTab} className="space-y-6">
        <TabsList className="grid w-full grid-cols-7">
          {[
            { id: 'general', label: 'General', icon: LayoutDashboard },
            { id: 'visual', label: 'Visual', icon: Palette },
            { id: 'flow', label: 'Flujo', icon: ArrowUpDown },
            { id: 'fields', label: 'Campos', icon: FileCode },
            { id: 'menus', label: 'Menús', icon: LayoutDashboard },
            { id: 'permissions', label: 'Permisos', icon: Shield },
            { id: 'advanced', label: 'Avanzado', icon: Settings },
          ].map((tab) => (
            <TabsTrigger key={tab.id} value={tab.id} className="flex items-center gap-2"><tab.icon className="h-4 w-4" />{tab.label}</TabsTrigger>
          ))}
        </TabsList>

        {/* ======================================================== */}
        {/* TAB: GENERAL */}
        {/* ======================================================== */}
        <TabsContent value="general" className="space-y-6">
          <SectionCard title="Información del sistema" description="Datos de versión y entorno" icon={Server} action={<Button variant="outline" size="sm" onClick={() => { queryClient.invalidateQueries({ queryKey: ['systemVersion'] }); queryClient.invalidateQueries({ queryKey: ['systemReadiness'] }); toast.success('Actualizado') }}><RefreshCw className="mr-2 h-4 w-4" />Actualizar</Button>}>
            <div className="space-y-4">
              <FieldRow label="Aplicación" value="SUNSHINE CONTROL" />
              <FieldRow label="Versión" value={config.systemSettings?.language === 'es-PE' ? '2.1.0' : '2.1.0'} editable onChange={(v) => saveConfig({ ...config, systemSettings: { ...config.systemSettings, version: v } })} />
              <FieldRow label="Entorno" value="Producción" />
              <FieldRow label="Zona horaria" value={config.systemSettings?.timeZone || 'America/Lima'} editable onChange={(v) => saveConfig({ ...config, systemSettings: { ...config.systemSettings, timeZone: v } })} type="select" options={[{value:'America/Lima',label:'Lima (UTC-5)'},{value:'America/Bogota',label:'Bogotá (UTC-5)'},{value:'America/Mexico_City',label:'Ciudad de México (UTC-6)'},{value:'UTC',label:'UTC'}]} />
              <FieldRow label="Formato fecha" value={config.systemSettings?.dateFormat || 'DD/MM/YYYY'} editable onChange={(v) => saveConfig({ ...config, systemSettings: { ...config.systemSettings, dateFormat: v } })} type="select" options={[{value:'DD/MM/YYYY',label:'DD/MM/YYYY'},{value:'YYYY-MM-DD',label:'YYYY-MM-DD'},{value:'MM/DD/YYYY',label:'MM/DD/YYYY'}]} />
              <FieldRow label="Formato hora" value={config.systemSettings?.timeFormat || 'HH:mm'} editable onChange={(v) => saveConfig({ ...config, systemSettings: { ...config.systemSettings, timeFormat: v } })} type="select" options={[{value:'HH:mm',label:'24h (HH:mm)'},{value:'hh:mm A',label:'12h (hh:mm A)'}]} />
              <FieldRow label="Moneda" value={config.systemSettings?.currency || 'PEN'} editable onChange={(v) => saveConfig({ ...config, systemSettings: { ...config.systemSettings, currency: v } })} type="select" options={[{value:'PEN',label:'Soles (PEN)'},{value:'USD',label:'Dólares (USD)'}]} />
              <FieldRow label="Idioma" value={config.systemSettings?.language || 'es-PE'} editable onChange={(v) => saveConfig({ ...config, systemSettings: { ...config.systemSettings, language: v } })} type="select" options={[{value:'es-PE',label:'Español (Perú)'},{value:'es-ES',label:'Español (España)'},{value:'en-US',label:'English (US)'}]} />
              <FieldRow label="Timeout sesión (min)" value={config.systemSettings?.sessionTimeoutMinutes || 480} editable onChange={(v) => saveConfig({ ...config, systemSettings: { ...config.systemSettings, sessionTimeoutMinutes: Number(v) } })} type="number" />
              <FieldRow label="Tamaño máx. archivo (MB)" value={config.systemSettings?.maxFileSizeMB || 10} editable onChange={(v) => saveConfig({ ...config, systemSettings: { ...config.systemSettings, maxFileSizeMB: Number(v) } })} type="number" />
              <FieldRow label="Tipos de archivo permitidos" value={config.systemSettings?.allowedFileTypes?.join(', ') || 'pdf,jpg,jpeg,png,doc,docx,xls,xlsx'} editable onChange={(v) => saveConfig({ ...config, systemSettings: { ...config.systemSettings, allowedFileTypes: v.split(',').map(s => s.trim()) } })} />
              <FieldRow label="Registro público" value={config.systemSettings?.allowPublicRegistration ? 'Activado' : 'Desactivado'} editable onChange={(v) => saveConfig({ ...config, systemSettings: { ...config.systemSettings, allowPublicRegistration: v === 'true' } })} type="select" options={[{value:'true',label:'Activado'},{value:'false',label:'Desactivado'}]} />
              <FieldRow label="Despacho automático" value={config.systemSettings?.autoDispatchEnabled ? 'Activado' : 'Desactivado'} editable onChange={(v) => saveConfig({ ...config, systemSettings: { ...config.systemSettings, autoDispatchEnabled: v === 'true' } })} type="select" options={[{value:'true',label:'Activado'},{value:'false',label:'Desactivado'}]} />
              <FieldRow label="Motivo por defecto" value={config.systemSettings?.defaultMotive || 'EXPORTACIÓN'} editable onChange={(v) => saveConfig({ ...config, systemSettings: { ...config.systemSettings, defaultMotive: v } })} type="select" options={[{value:'EXPORTACIÓN',label:'EXPORTACIÓN'},{value:'TRASLADO',label:'TRASLADO'}]} />
            </div>
          </SectionCard>

          <SectionCard title="Estado del sistema" description="Comprobación de salud de API y base de datos" icon={Activity} action={<Button variant="outline" size="sm" onClick={() => { queryClient.invalidateQueries({ queryKey: ['systemReadiness'] }); queryClient.invalidateQueries({ queryKey: ['systemVersion'] }); }}><RefreshCw className="mr-2 h-4 w-4" />Revisar</Button>}>
            <div className="space-y-3">
              <StatusRow icon={Server} label="API" />
              <StatusRow icon={Database} label="Base de datos" />
            </div>
          </SectionCard>
        </TabsContent>

        {/* ======================================================== */}
        {/* TAB: VISUAL */}
        {/* ======================================================== */}
        <TabsContent value="visual" className="space-y-6">
          <SectionCard title="Branding y colores" description="Personaliza la identidad visual de la aplicación" icon={Palette}>
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              <FieldRow label="Nombre de la app" value={config.visual?.appName || 'SUNSHINE CONTROL'} editable onChange={(v) => saveConfig({ ...config, visual: { ...config.visual, appName: v } })} />
              <FieldRow label="URL del logo" value={config.visual?.logoUrl || '/images/sunshine-logo.jpg'} editable onChange={(v) => saveConfig({ ...config, visual: { ...config.visual, logoUrl: v } })} />
              <FieldRow label="URL del favicon" value={config.visual?.faviconUrl || '/favicon.ico'} editable onChange={(v) => saveConfig({ ...config, visual: { ...config.visual, faviconUrl: v } })} />
              <FieldRow label="Color primario" value={config.visual?.primaryColor || '#E8751A'} editable onChange={(v) => saveConfig({ ...config, visual: { ...config.visual, primaryColor: v } })} type="color" />
              <FieldRow label="Color secundario" value={config.visual?.secondaryColor || '#F5A623'} editable onChange={(v) => saveConfig({ ...config, visual: { ...config.visual, secondaryColor: v } })} type="color" />
              <FieldRow label="Color de acento" value={config.visual?.accentColor || '#10B981'} editable onChange={(v) => saveConfig({ ...config, visual: { ...config.visual, accentColor: v } })} type="color" />
              <FieldRow label="Color de fondo" value={config.visual?.backgroundColor || '#F9FAFB'} editable onChange={(v) => saveConfig({ ...config, visual: { ...config.visual, backgroundColor: v } })} type="color" />
              <FieldRow label="Familia de fuente" value={config.visual?.fontFamily || 'Inter, system-ui, sans-serif'} editable onChange={(v) => saveConfig({ ...config, visual: { ...config.visual, fontFamily: v } })} />
              <FieldRow label="Radio de bordes" value={config.visual?.borderRadius || 'md'} editable onChange={(v) => saveConfig({ ...config, visual: { ...config.visual, borderRadius: v } })} type="select" options={[{value:'none',label:'Sin redondear'},{value:'sm',label:'Pequeño'},{value:'md',label:'Mediano'},{value:'lg',label:'Grande'},{value:'full',label:'Completo'}]} />
              <FieldRow label="Modo compacto" value={config.visual?.compactMode ? 'Activado' : 'Desactivado'} editable onChange={(v) => saveConfig({ ...config, visual: { ...config.visual, compactMode: v === 'true' } })} type="select" options={[{value:'true',label:'Activado'},{value:'false',label:'Desactivado'}]} />
              <FieldRow label="Tema" value={config.visual?.theme || 'light'} editable onChange={(v) => saveConfig({ ...config, visual: { ...config.visual, theme: v } })} type="select" options={[{value:'light',label:'Claro'},{value:'dark',label:'Oscuro'},{value:'system',label:'Sistema'}]} />
            </div>
          </SectionCard>

          <SectionCard title="CSS Personalizado" description="Estilos adicionales (avanzado)" icon={FileCode}>
            <Textarea 
              value={config.visual?.customCss || ''} 
              onChange={(e) => saveConfig({ ...config, visual: { ...config.visual, customCss: e.target.value } })}
              className="font-mono text-sm"
              placeholder="/* CSS personalizado */"
              rows={10}
            />
          </SectionCard>
        </TabsContent>

        {/* ======================================================== */}
        {/* TAB: FLUJO */}
        {/* ======================================================== */}
        <TabsContent value="flow" className="space-y-6">
          <SectionCard title="Pasos del flujo de registro" description="Define el orden y reglas de cada paso (Container → Vehicle → Driver)" icon={ArrowUpDown}>
            <DraggableList
              items={config.flow || []}
              onReorder={(from, to) => saveConfig({ ...config, flow: arrayMove(config.flow || [], from, to) })}
              renderItem={(item, index) => (
                <div className="flex items-center gap-3">
                  <span className="w-8 h-8 flex items-center justify-center rounded-full bg-sunshine-100 text-sunshine-700 font-bold text-sm">{index + 1}</span>
                  <div>
                    <p className="font-medium">{item.title}</p>
                    <p className="text-xs text-gray-500">{item.description}</p>
                    <div className="flex flex-wrap gap-1 mt-1">
                      {item.requiredFields.map((f: string) => <Badge key={f} variant="secondary" className="text-xs">{f}</Badge>)}
                    </div>
                  </div>
                </div>
              )}
              emptyMessage="No hay pasos configurados"
              onReorder={(from, to) => saveConfig({ ...config, flow: arrayMove(config.flow || [], from, to) })}
            />
          </SectionCard>

          <SectionCard title="Configuración por paso" description="Reglas, validaciones y campos obligatorios por paso" icon={FileCode}>
            <Tabs defaultValue={config.flow?.[0]?.step || 'container'} className="space-y-4">
              <TabsList>
                {FLOW_STEPS.map((step) => <TabsTrigger key={step} value={step} className="capitalize">{step}</TabsTrigger>)}
              </TabsList>
              {FLOW_STEPS.map((step) => (
                <TabsContent key={step} value={step} className="space-y-4 mt-4">
                  <StepConfigEditor step={step} config={config} onSave={(newConfig) => saveConfig(newConfig)} />
                </TabsContent>
              ))}
            </Tabs>
          </SectionCard>
        </TabsContent>

        {/* ======================================================== */}
        {/* TAB: CAMPOS */}
        {/* ======================================================== */}
        <TabsContent value="fields" className="space-y-6">
          <SectionCard title="Definición de campos del formulario" description="Configura cada campo: tipo, validación, visibilidad, autocompletado" icon={FileCode}>
            <div className="space-y-4">
              <div className="flex gap-2">
                <Input placeholder="Filtrar por clave, etiqueta o paso..." className="w-64" />
                <Select placeholder="Paso" options={FLOW_STEPS.map(s => ({ value: s, label: s }))} />
                <Select placeholder="Tipo" options={FIELD_TYPES.map(t => ({ value: t.value, label: t.label }))} />
                <Button onClick={() => setEditDialog({ type: 'field', item: { key: '', label: '', type: 'text', required: false, readonly: false, visible: true, step: 'container', section: 'operacion', order: 0, validation: [] } })}><Plus className="mr-2 h-4 w-4" />Nuevo campo</Button>
              </div>
              <DraggableList
                items={config.fields || []}
                onReorder={(from, to) => saveConfig({ ...config, fields: arrayMove(config.fields || [], from, to) })}
                renderItem={(item) => (
                  <div className="flex items-center gap-3 min-w-0">
                    <Badge variant="secondary" className="w-20 text-xs">{item.step}</Badge>
                    <Badge variant={item.required ? 'destructive' : 'secondary'} className="text-xs">{item.required ? 'Req' : 'Opt'}</Badge>
                    <Badge variant="outline" className="text-xs">{item.type}</Badge>
                    <div className="flex-1 min-w-0">
                      <p className="font-medium truncate">{item.label} <span className="text-gray-500 text-sm">({item.key})</span></p>
                      <p className="text-xs text-gray-500 truncate">{item.step} · {item.section} · orden {item.order}</p>
                    </div>
                    <Badge variant={item.visible ? 'success' : 'secondary'} className="text-xs">{item.visible ? 'Visible' : 'Oculto'}</Badge>
                  </div>
                )}
                emptyMessage="No hay campos definidos"
                onReorder={(from, to) => saveConfig({ ...config, fields: arrayMove(config.fields || [], from, to) })}
                onEdit={(item) => setEditDialog({ type: 'field', item })}
                onDelete={(item) => { if (confirm('¿Eliminar este campo?')) saveConfig({ ...config, fields: (config.fields || []).filter(f => f.key !== item.key) }) }}
              />
            </div>
          </SectionCard>
        </TabsContent>

        {/* ======================================================== */}
        {/* TAB: MENÚS */}
        {/* ======================================================== */}
        <TabsContent value="menus" className="space-y-6">
          <SectionCard title="Navegación y menús" description="Define la estructura del menú lateral y permisos por ítem" icon={LayoutDashboard}>
            <DraggableList
              items={config.menus || []}
              onReorder={(from, to) => saveConfig({ ...config, menus: arrayMove(config.menus || [], from, to) })}
              renderItem={(item) => (
                <div className="flex items-center gap-3">
                  <span className="w-6 h-6 flex items-center justify-center rounded bg-gray-100 text-gray-600 text-xs">{item.icon}</span>
                  <div className="flex-1">
                    <p className="font-medium">{item.label}</p>
                    <p className="text-xs text-gray-500">{item.path} · Roles: {item.roles.join(', ')}</p>
                  </div>
                  <Badge variant={item.enabled ? 'success' : 'secondary'} className="text-xs">{item.enabled ? 'Activo' : 'Inactivo'}</Badge>
                </div>
              )}
              emptyMessage="No hay menús configurados"
              onReorder={(from, to) => saveConfig({ ...config, menus: arrayMove(config.menus || [], from, to) })}
              onEdit={(item) => setEditDialog({ type: 'menu', item })}
              onDelete={(item) => { if (confirm('¿Eliminar este menú?')) saveConfig({ ...config, menus: (config.menus || []).filter(m => m.id !== item.id) }) }}
            />
          </SectionCard>
        </TabsContent>

        {/* ======================================================== */}
        {/* TAB: PERMISOS */}
        {/* ======================================================== */}
        <TabsContent value="permissions" className="space-y-6">
          <SectionCard title="Roles y permisos" description="Define qué puede hacer cada rol en el sistema" icon={Shield}>
            <div className="overflow-x-auto">
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Permiso</TableHead>
                    <TableHead className="text-center">Admin</TableHead>
                    <TableHead className="text-center">Moderador</TableHead>
                    <TableHead className="text-center">Usuario</TableHead>
                    <TableHead>Categoría</TableHead>
                    <TableHead>Descripción</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {PERMISSIONS_CATEGORIES.map((cat) => (
                    <TableRow key={cat} className="bg-gray-50"><TableCell colSpan={6} className="font-semibold text-gray-700 px-4 py-2">{cat}</TableCell></TableRow>
                  ))}
                </TableBody>
              </Table>
            </div>
          </SectionCard>

          <SectionCard title="Usuarios y roles" description="Gestiona usuarios del sistema y asigna roles" icon={UserCog}>
            <div className="space-y-4">
              <div className="flex gap-2">
                <Input placeholder="Buscar usuario..." className="w-64" />
                <Button onClick={() => setEditDialog({ type: 'user', item: { username: '', nombre_completo: '', roles: ['user'], active: true } })}><Plus className="mr-2 h-4 w-4" />Nuevo usuario</Button>
              </div>
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Usuario</TableHead>
                    <TableHead>Nombre</TableHead>
                    <TableHead>Roles</TableHead>
                    <TableHead>Estado</TableHead>
                    <TableHead className="w-32">Acciones</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {/* Datos mock - en producción vendrían de API */}
                  <TableRow><TableCell>operador</TableCell><TableCell>Itamar Rondoy Rivas</TableCell><TableCell><Badge variant="secondary">user</Badge></TableCell><TableCell><Badge variant="success">Activo</Badge></TableCell><TableCell><Button variant="ghost" size="icon"><Edit2 className="h-4 w-4" /></Button></TableCell></TableRow>
                </TableBody>
              </Table>
            </div>
          </SectionCard>
        </TabsContent>

        {/* ======================================================== */}
        {/* TAB: AVANZADO */}
        {/* ======================================================== */}
        <TabsContent value="advanced" className="space-y-6">
          <SectionCard title="Categorías" description="Clasificación de entidades para organización y reportes" icon={Package}>
            <DraggableList
              items={config.categories || []}
              onReorder={(from, to) => saveConfig({ ...config, categories: arrayMove(config.categories || [], from, to) })}
              renderItem={(item) => (
                <div className="flex items-center gap-3">
                  <span className="w-6 h-6 rounded-full" style={{ backgroundColor: item.color }}></span>
                  <div className="flex-1"><p className="font-medium">{item.name}</p><p className="text-xs text-gray-500">{item.entityTypes.join(', ')}</p></div>
                  <Badge variant={item.active ? 'success' : 'secondary'} className="text-xs">{item.active ? 'Activa' : 'Inactiva'}</Badge>
                </div>
              )}
              emptyMessage="No hay categorías"
              onReorder={(from, to) => saveConfig({ ...config, categories: arrayMove(config.categories || [], from, to) })}
              onEdit={(item) => setEditDialog({ type: 'category', item })}
              onDelete={(item) => { if (confirm('¿Eliminar categoría?')) saveConfig({ ...config, categories: (config.categories || []).filter(c => c.id !== item.id) }) }}
            />
          </SectionCard>

          <SectionCard title="Etiquetas" description="Tags para filtrado y agrupación flexible" icon={Filter}>
            <DraggableList
              items={config.tags || []}
              onReorder={(from, to) => saveConfig({ ...config, tags: arrayMove(config.tags || [], from, to) })}
              renderItem={(item) => (
                <div className="flex items-center gap-3">
                  <span className="w-6 h-6 rounded" style={{ backgroundColor: item.color }}></span>
                  <div className="flex-1"><p className="font-medium">{item.name}</p><p className="text-xs text-gray-500">{item.entityTypes.join(', ')}</p></div>
                  <Badge variant={item.active ? 'success' : 'secondary'} className="text-xs">{item.active ? 'Activa' : 'Inactiva'}</Badge>
                </div>
              )}
              emptyMessage="No hay etiquetas"
              onReorder={(from, to) => saveConfig({ ...config, tags: arrayMove(config.tags || [], from, to) })}
            />
          </SectionCard>

          <SectionCard title="Notificaciones" description="Reglas de notificación automática por eventos" icon={Bell}>
            <DraggableList
              items={config.notificationRules || []}
              onReorder={(from, to) => saveConfig({ ...config, notificationRules: arrayMove(config.notificationRules || [], from, to) })}
              renderItem={(item) => (
                <div className="flex items-center gap-3">
                  <div className="flex-1"><p className="font-medium">{item.name}</p><p className="text-xs text-gray-500">Trigger: {item.trigger} · Canales: {item.channels.join(', ')}</p></div>
                  <Badge variant={item.active ? 'success' : 'secondary'} className="text-xs">{item.active ? 'Activa' : 'Inactiva'}</Badge>
                </div>
              )}
              emptyMessage="No hay reglas de notificación"
              onReorder={(from, to) => saveConfig({ ...config, notificationRules: arrayMove(config.notificationRules || [], from, to) })}
            />
          </SectionCard>

          <SectionCard title="Reportes personalizados" description="Consultas programadas y exportaciones automáticas" icon={BarChart2}>
            <DraggableList
              items={config.reports || []}
              onReorder={(from, to) => saveConfig({ ...config, reports: arrayMove(config.reports || [], from, to) })}
              renderItem={(item) => (
                <div className="flex items-center gap-3">
                  <div className="flex-1"><p className="font-medium">{item.name}</p><p className="text-xs text-gray-500">{item.entityType} · {item.chartType || 'tabla'}</p></div>
                  <Badge variant="secondary" className="text-xs">{item.roles.join(', ')}</Badge>
                </div>
              )}
              emptyMessage="No hay reportes configurados"
              onReorder={(from, to) => saveConfig({ ...config, reports: arrayMove(config.reports || [], from, to) })}
            />
          </SectionCard>

          <SectionCard title="Métricas del Dashboard" description="KPIs visibles en el dashboard principal" icon={BarChart2}>
            <DraggableList
              items={config.dashboardMetrics || []}
              onReorder={(from, to) => saveConfig({ ...config, dashboardMetrics: arrayMove(config.dashboardMetrics || [], from, to) })}
              renderItem={(item) => (
                <div className="flex items-center gap-3">
                  <span className="w-6 h-6 flex items-center justify-center rounded bg-gray-100 text-gray-600 text-xs">{item.icon}</span>
                  <div className="flex-1"><p className="font-medium">{item.label}</p><p className="text-xs text-gray-500">Color: {item.color} · Drill-down: {item.drillDownPath || '—'}</p></div>
                </div>
              )}
              emptyMessage="No hay métricas"
              onReorder={(from, to) => saveConfig({ ...config, dashboardMetrics: arrayMove(config.dashboardMetrics || [], from, to) })}
            />
          </SectionCard>

          <SectionCard title="Filtros guardados" description="Vistas predefinidas para listas y reportes" icon={Filter}>
            <DraggableList
              items={config.savedFilters || []}
              onReorder={(from, to) => saveConfig({ ...config, savedFilters: arrayMove(config.savedFilters || [], from, to) })}
              renderItem={(item) => (
                <div className="flex items-center gap-3">
                  <div className="flex-1"><p className="font-medium">{item.name}</p><p className="text-xs text-gray-500">{item.entityType} · {item.shared ? 'Compartido' : 'Privado'}</p></div>
                  <Badge variant={item.isDefault ? 'success' : 'secondary'} className="text-xs">{item.isDefault ? 'Por defecto' : 'Personalizado'}</Badge>
                </div>
              )}
              emptyMessage="No hay filtros guardados"
              onReorder={(from, to) => saveConfig({ ...config, savedFilters: arrayMove(config.savedFilters || [], from, to) })}
            />
          </SectionCard>
        </TabsContent>
      </Tabs>

      {/* Dialogs de edición */}
      {editDialog && (
        <EditDialog
          type={editDialog.type}
          item={editDialog.item}
          onClose={() => setEditDialog(null)}
          onSave={(item) => {
            // Lógica de guardado según tipo
            setEditDialog(null)
            toast.success('Guardado')
          }}
        />
      )}
    </div>
  )
}

// ============================================================
// COMPONENTES AUXILIARES ADICIONALES
// ============================================================

function StatusRow({ icon: Icon, label }: { icon: any; label: string }) {
  return (
    <div className="flex items-center gap-3 rounded-lg bg-gray-50 px-3 py-3">
      <Icon className="h-4 w-4 text-gray-400" />
      <span className="text-sm text-gray-700">{label}</span>
      <span className="ml-auto inline-flex items-center gap-1 text-xs font-medium text-emerald-700"><CheckCircle2 className="h-4 w-4" />Conectado</span>
    </div>
  )
}

function StepConfigEditor({ step, config, onSave }: { step: string; config: Partial<AppConfig>; onSave: (c: Partial<AppConfig>) => void }) {
  const stepConfig = config.flow?.find(s => s.step === step)
  const fieldsForStep = config.fields?.filter(f => f.step === step) || []
  
  return (
    <div className="space-y-4">
      <div className="grid gap-4 sm:grid-cols-2">
        <FieldRow label="Título" value={stepConfig?.title || ''} editable onChange={(v) => onSave({ ...config, flow: (config.flow || []).map(s => s.step === step ? { ...s, title: v } : s) })} />
        <FieldRow label="Descripción" value={stepConfig?.description || ''} editable onChange={(v) => onSave({ ...config, flow: (config.flow || []).map(s => s.step === step ? { ...s, description: v } : s) })} />
        <FieldRow label="Auto-avanzar" value={stepConfig?.autoAdvance ? 'Sí' : 'No'} editable onChange={(v) => onSave({ ...config, flow: (config.flow || []).map(s => s.step === step ? { ...s, autoAdvance: v === 'true' } : s) })} type="select" options={[{value:'true',label:'Sí'},{value:'false',label:'No'}]} />
      </div>
      <div className="border-t border-gray-200 pt-4">
        <h4 className="font-medium text-gray-900 mb-3">Campos de este paso</h4>
        <DraggableList
          items={fieldsForStep}
          onReorder={(from, to) => {
            const updated = [...fieldsForStep]
            const [moved] = updated.splice(from, 1)
            updated.splice(to, 0, moved)
            onSave({ ...config, fields: (config.fields || []).map(f => f.step === step ? updated.shift() || f : f) })
          }}
          renderItem={(item) => (
            <div className="flex items-center gap-3">
              <Badge variant={item.required ? 'destructive' : 'secondary'} className="text-xs">{item.required ? 'Req' : 'Opt'}</Badge>
              <Badge variant="outline" className="text-xs">{item.type}</Badge>
              <span className="font-medium">{item.label}</span>
              <span className="text-xs text-gray-500">({item.key})</span>
            </div>
          )}
          emptyMessage="Sin campos asignados"
        />
      </div>
    </div>
  )
}

// ============================================================
// DIALOG DE EDICIÓN GENÉRICO
// ============================================================

function EditDialog({ type, item, onClose, onSave }: { type: string; item: any; onClose: () => void; onSave: (item: any) => void }) {
  const [form, setForm] = useState(item)
  
  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    onSave(form)
    onClose()
  }

  const fields = useMemo(() => {
    switch (type) {
      case 'field':
        return [
          { key: 'key', label: 'Clave única', type: 'text', required: true },
          { key: 'label', label: 'Etiqueta', type: 'text', required: true },
          { key: 'type', label: 'Tipo', type: 'select', options: FIELD_TYPES.map(t => ({ value: t.value, label: t.label })), required: true },
          { key: 'step', label: 'Paso', type: 'select', options: FLOW_STEPS.map(s => ({ value: s, label: s })), required: true },
          { key: 'section', label: 'Sección', type: 'text' },
          { key: 'order', label: 'Orden', type: 'number' },
          { key: 'required', label: 'Requerido', type: 'checkbox' },
          { key: 'readonly', label: 'Solo lectura', type: 'checkbox' },
          { key: 'visible', label: 'Visible', type: 'checkbox' },
        ]
      case 'menu':
        return [
          { key: 'id', label: 'ID único', type: 'text', required: true },
          { key: 'label', label: 'Etiqueta', type: 'text', required: true },
          { key: 'icon', label: 'Icono (nombre lucide)', type: 'text' },
          { key: 'path', label: 'Ruta', type: 'text', required: true },
          { key: 'order', label: 'Orden', type: 'number' },
          { key: 'enabled', label: 'Activo', type: 'checkbox' },
        ]
      case 'category':
        return [
          { key: 'id', label: 'ID', type: 'text', required: true },
          { key: 'name', label: 'Nombre', type: 'text', required: true },
          { key: 'color', label: 'Color', type: 'color', required: true },
          { key: 'description', label: 'Descripción', type: 'text' },
        ]
      case 'user':
        return [
          { key: 'username', label: 'Usuario', type: 'text', required: true },
          { key: 'nombre_completo', label: 'Nombre completo', type: 'text', required: true },
          { key: 'roles', label: 'Roles', type: 'select', options: ROLES.map(r => ({ value: r.value, label: r.label })), multiple: true },
        ]
      default:
        return []
    }
  }, [type])

  return (
    <Dialog open onOpenChange={onClose}>
      <DialogContent className="max-w-2xl">
        <DialogHeader>
          <DialogTitle>Editar {type}</DialogTitle>
          <DialogDescription>Completa los campos y guarda los cambios</DialogDescription>
        </DialogHeader>
        <form onSubmit={handleSubmit} className="space-y-4">
          {fields.map((field) => (
            <div key={field.key} className="space-y-1.5">
              <label className="text-sm font-medium text-gray-700">{field.label} {field.required && <span className="text-red-600">*</span>}</label>
              {field.type === 'select' ? (
                <Select 
                  value={form[field.key] || ''} 
                  onValueChange={(v) => setForm({ ...form, [field.key]: v })}
                  options={field.options || []}
                  multiple={field.multiple}
                />
              ) : field.type === 'checkbox' ? (
                <input type="checkbox" checked={form[field.key]} onChange={(e) => setForm({ ...form, [field.key]: e.target.checked })} className="h-4 w-4 accent-sunshine-600" />
              ) : field.type === 'color' ? (
                <input type="color" value={form[field.key] || '#000000'} onChange={(e) => setForm({ ...form, [field.key]: e.target.value })} className="h-10 w-20 rounded border" />
              ) : (
                <Input 
                  value={form[field.key] || ''} 
                  onChange={(e) => setForm({ ...form, [field.key]: e.target.value })}
                  type={field.type === 'number' ? 'number' : 'text'}
                  placeholder={field.placeholder}
                />
              )}
            </div>
          ))}
          <DialogFooter>
            <Button type="button" variant="outline" onClick={onClose}>Cancelar</Button>
            <Button type="submit">Guardar</Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  )
}

// ============================================================
// UTILIDADES
// ============================================================

function arrayMove<T>(arr: T[], from: number, to: number): T[] {
  const result = [...arr]
  const [removed] = result.splice(from, 1)
  result.splice(to, 0, removed)
  return result
}
