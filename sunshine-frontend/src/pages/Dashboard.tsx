import { Link } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { api } from '@/lib/api'
import { ApiError } from '@/lib/api'
import { Card } from '@/components/ui/Card'
import { Badge } from '@/components/ui/Badge'
import { LoadingSpinner } from '@/components/ui/LoadingSpinner'
import {
  ArrowDownToLine, ArrowUpFromLine, ArrowUpRight, BadgeCheck, BarChart3,
  Boxes, Container, FileBarChart2, RefreshCw, ShieldCheck, Snowflake,
  Truck, Users, Warehouse, Waves
} from 'lucide-react'

interface DashboardStats {
  total_vehiculos: number
  total_contenedores: number
  total_choferes: number
  vehiculos_dentro: number
  contenedores_dentro: number
  ingresos_hoy: number
  salidas_hoy: number
}
interface Rank { label: string; count: number; share: number }
interface Monthly { label: string; count: number }
interface Recent { id: number; fecha: string; placa: string | null; contenedor: string | null; cliente: string | null; producto: string | null; destino: string | null; estado: 'PATIO' | 'DESPACHADO' | 'RETENIDO' }
interface ContainerDashboard {
  total: number; contenedores_unicos: number; tasa_despacho: number
  en_patio: number; despachados: number; retenidos: number; congelados: number; frescos: number
  mensual: Monthly[]; clientes: Rank[]; productos: Rank[]; navieras: Rank[]; destinos: Rank[]; recientes: Recent[]; actualizado_en: string
}

const numberFormat = new Intl.NumberFormat('es-PE')
const emptyStats: DashboardStats = { total_vehiculos: 0, total_contenedores: 0, total_choferes: 0, vehiculos_dentro: 0, contenedores_dentro: 0, ingresos_hoy: 0, salidas_hoy: 0 }
const stateConfig = [
  { key: 'en_patio' as const, label: 'En patio', color: '#e9a535', tone: 'text-amber-700', bg: 'bg-amber-50' },
  { key: 'despachados' as const, label: 'Despachados', color: '#14875f', tone: 'text-emerald-700', bg: 'bg-emerald-50' },
  { key: 'retenidos' as const, label: 'Retenidos', color: '#cb5a54', tone: 'text-rose-700', bg: 'bg-rose-50' },
]

export function Dashboard() {
  const statsQuery = useQuery({ queryKey: ['dashboardStats'], queryFn: () => api.get<DashboardStats>('/reportes/dashboard') })
  const reportQuery = useQuery({ queryKey: ['dashboardContainerStats'], queryFn: () => api.get<ContainerDashboard>('/reportes/dashboard/contenedores') })
  const stats = statsQuery.data ?? emptyStats
  const report = reportQuery.data
  const todayTotal = stats.ingresos_hoy + stats.salidas_hoy
  const maxMonthly = Math.max(1, ...(report?.mensual.map((item) => item.count) || []))
  const stateTotal = report ? report.en_patio + report.despachados + report.retenidos : 0
  const statePercent = (value: number) => stateTotal ? (value / stateTotal) * 100 : 0
  const refresh = () => { statsQuery.refetch(); reportQuery.refetch() }

  return <div className="mx-auto max-w-[1600px] space-y-6 pb-4">
    <section className="flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
      <div><p className="mb-2 text-xs font-semibold uppercase tracking-[.18em] text-sunshine-700">Centro de operaciones</p><h1 className="text-3xl font-semibold tracking-tight text-gray-950">Dashboard</h1><p className="mt-2 text-sm text-gray-500">Indicadores operativos de contenedores, viajes y planta.</p></div>
      <div className="flex flex-wrap items-center gap-2"><span className="inline-flex items-center gap-2 rounded-full border border-orange-100 bg-orange-50 px-3 py-2 text-xs font-semibold text-orange-800"><span className="h-2 w-2 rounded-full bg-sunshine-500"/>Resumen en tiempo real</span><button type="button" onClick={refresh} className="inline-flex h-9 items-center gap-2 rounded-lg border border-gray-200 bg-white px-3 text-xs font-semibold text-gray-600 shadow-sm transition hover:bg-gray-50" aria-label="Actualizar dashboard"><RefreshCw className="h-3.5 w-3.5"/>Actualizar</button></div>
    </section>

    <section className="flex items-center gap-3 rounded-2xl border border-gray-200/80 bg-white/90 p-3.5 shadow-sm" aria-label="Identidad de Sunshine">
      <span className="flex h-12 w-12 shrink-0 items-center justify-center overflow-hidden rounded-xl border border-gray-100 bg-white p-1 shadow-sm"><img src="/images/sunshine-logo.jpg" alt="Sunshine" className="brand-logo h-full w-full object-contain" /></span>
      <div><p className="text-base font-semibold tracking-tight text-gray-900">Sunshine</p><p className="mt-0.5 text-[10px] font-semibold uppercase tracking-[.16em] text-sunshine-700">Control de operaciones</p></div>
      <span className="ml-auto hidden rounded-full bg-gray-50 px-3 py-1.5 text-[10px] font-medium text-gray-500 sm:inline-flex">Contenedores · Unidades · Visitantes</span>
    </section>

    <section className="executive-banner relative isolate overflow-hidden rounded-2xl border border-[#6b2c12] bg-[#52210d] text-white shadow-xl" aria-label="Resumen operativo Sunshine">
      <img src="/images/sunshine-background.jpg" alt="" className="absolute inset-0 -z-20 h-full w-full object-cover object-center opacity-35"/><div className="absolute inset-0 -z-10 bg-gradient-to-r from-[#624032]/95 via-[#624032]/88 to-[#624032]/58"/>
      <div className="grid gap-6 px-6 py-7 sm:px-9 sm:py-8 lg:grid-cols-[1fr_auto] lg:items-end"><div className="max-w-3xl"><p className="flex items-center gap-2 text-xs font-semibold uppercase tracking-[.2em] text-sunshine-300"><ShieldCheck className="h-4 w-4"/>Sunshine Export · Resumen operativo</p><h2 className="mt-3 text-2xl font-semibold tracking-tight text-white sm:text-3xl">Control visual de tu operación</h2><p className="mt-2 max-w-2xl text-sm leading-6 text-sunshine-50/80">Estado de los contenedores, distribución por cliente y evolución mensual, calculados desde los registros de movimientos.</p></div><div className="flex flex-wrap gap-2"><Link to="/movimientos/contenedores?new=1" className="inline-flex h-10 items-center gap-2 rounded-lg bg-sunshine-600 px-4 text-sm font-semibold text-white shadow-sm transition hover:bg-sunshine-700"><Container className="h-4 w-4"/>Registrar movimiento</Link><Link to="/movimientos/contenedores" className="inline-flex h-10 items-center gap-2 rounded-lg border border-white/25 bg-white/10 px-4 text-sm font-semibold text-white transition hover:bg-white/20"><FileBarChart2 className="h-4 w-4"/>Ver registros</Link></div></div>
      {report && <div className="flex flex-wrap gap-x-8 gap-y-2 border-t border-white/15 bg-[#33241e]/65 px-6 py-3 text-xs text-sunshine-50/75 sm:px-9"><span><strong className="text-white">{numberFormat.format(report.total)}</strong> registros</span><span><strong className="text-white">{numberFormat.format(report.contenedores_unicos)}</strong> contenedores únicos</span><span><strong className="text-white">{report.tasa_despacho.toFixed(1)}%</strong> tasa de despacho</span><span className="sm:ml-auto">Actualizado {new Date(report.actualizado_en).toLocaleString('es-PE', { dateStyle: 'medium', timeStyle: 'short' })}</span></div>}
    </section>

    {reportQuery.isLoading ? <div className="flex h-48 items-center justify-center"><LoadingSpinner size="lg"/></div> : reportQuery.isError ? <Card className="relative overflow-hidden border-orange-200 bg-gradient-to-br from-orange-50 to-white p-6"><div className="absolute inset-y-0 left-0 w-1.5 bg-orange-500"/><p className="text-sm font-semibold text-[#783b18]">Indicadores de contenedores no disponibles</p><p className="mt-2 max-w-3xl text-sm leading-6 text-gray-700">{reportErrorMessage(reportQuery.error)}</p><button type="button" onClick={() => reportQuery.refetch()} className="mt-4 inline-flex h-9 items-center gap-2 rounded-lg border border-orange-300 bg-white px-3 text-xs font-semibold text-[#783b18] shadow-sm hover:bg-orange-100"><RefreshCw className="h-3.5 w-3.5"/>Reintentar</button></Card> : <>
      <section aria-label="Indicadores principales" className="grid gap-3 sm:grid-cols-2 xl:grid-cols-6">
        <MetricCard label="Registros" value={report?.total ?? 0} detail="Contenedores / viajes registrados" icon={Boxes} accent="sunshine" href="/movimientos/contenedores"/>
        <MetricCard label="En patio" value={report?.en_patio ?? 0} detail="Pendientes de salida" icon={Warehouse} accent="amber" href="/movimientos/contenedores?estado=PATIO"/>
        <MetricCard label="Despachados" value={report?.despachados ?? 0} detail={`${(report?.tasa_despacho ?? 0).toFixed(1)}% del total`} icon={ArrowUpFromLine} accent="green" href="/movimientos/contenedores?estado=DESPACHADO"/>
        <MetricCard label="Retenidos" value={report?.retenidos ?? 0} detail="Requieren seguimiento" icon={ShieldCheck} accent="red" href="/movimientos/contenedores?estado=RETENIDO"/>
        <MetricCard label="Carga congelada" value={report?.congelados ?? 0} detail={`${share(report?.congelados ?? 0, report?.total ?? 0)}% de registros`} icon={Snowflake} accent="cyan"/>
        <MetricCard label="Carga fresca" value={report?.frescos ?? 0} detail={`${share(report?.frescos ?? 0, report?.total ?? 0)}% de registros`} icon={Waves} accent="blue"/>
      </section>

      <section className="grid gap-5 xl:grid-cols-[.9fr_1.1fr]">
        <Card className="p-5 sm:p-6"><PanelHeading eyebrow="Estado de los contenedores" title="Distribución operativa" detail={`${numberFormat.format(stateTotal)} registros`} icon={Container}/>
          <div className="mt-6 grid gap-6 sm:grid-cols-[190px_1fr] sm:items-center"><div className="mx-auto flex h-44 w-44 items-center justify-center rounded-full" style={{ background: donutGradient(report) }} role="img" aria-label={`Estado: ${report?.en_patio ?? 0} en patio, ${report?.despachados ?? 0} despachados, ${report?.retenidos ?? 0} retenidos`}><div className="flex h-28 w-28 flex-col items-center justify-center rounded-full bg-white text-center shadow-inner"><span className="text-3xl font-semibold text-gray-950">{numberFormat.format(stateTotal)}</span><span className="mt-1 text-[10px] font-semibold uppercase tracking-wide text-gray-400">Registros</span></div></div>
            <div className="space-y-3">{stateConfig.map((state) => { const count = report?.[state.key] ?? 0; return <Link key={state.key} to={`/movimientos/contenedores?estado=${state.key === 'en_patio' ? 'PATIO' : state.key === 'despachados' ? 'DESPACHADO' : 'RETENIDO'}`} className="flex items-center gap-3 rounded-xl px-3 py-2 transition hover:bg-gray-50"><span className="h-2.5 w-2.5 rounded-full" style={{ backgroundColor: state.color }}/><span className="min-w-0 flex-1"><span className="block text-sm font-medium text-gray-700">{state.label}</span><span className="mt-1 block h-1.5 overflow-hidden rounded-full bg-gray-100"><span className="block h-full rounded-full" style={{ width: `${statePercent(count)}%`, backgroundColor: state.color }}/></span></span><span className="w-10 text-right text-sm font-semibold text-gray-900">{numberFormat.format(count)}</span><span className="w-12 text-right text-xs text-gray-400">{statePercent(count).toFixed(1)}%</span></Link>})}</div>
          </div>
        </Card>
        <Card className="p-5 sm:p-6"><PanelHeading eyebrow="Últimos 12 meses" title="Evolución mensual" detail="Registros por mes" icon={BarChart3}/>
          <div className="mt-6 flex h-48 items-end gap-2 border-b border-l border-gray-100 px-2 sm:gap-3">{report?.mensual.map((month, index) => <div key={`${month.label}-${index}`} className="group flex h-full min-w-0 flex-1 flex-col items-center justify-end gap-2"><div className="flex w-full flex-1 items-end"><div className="relative w-full rounded-t-md bg-gradient-to-t from-sunshine-800 to-sunshine-500 transition-opacity group-hover:opacity-80" style={{ height: `${month.count ? Math.max(5, month.count / maxMonthly * 100) : 2}%` }} title={`${month.label}: ${month.count} registros`}><span className="absolute -top-5 left-1/2 hidden -translate-x-1/2 whitespace-nowrap text-[10px] font-semibold text-gray-500 group-hover:block">{month.count}</span></div></div><span className="truncate text-[9px] text-gray-400 sm:text-[10px]">{month.label.split(' ')[0]}</span></div>)}</div>
          <div className="mt-3 flex items-center justify-between text-[10px] text-gray-400"><span>{report?.mensual[0]?.label}</span><span>{report?.mensual[11]?.label}</span></div>
        </Card>
      </section>

      <section className="grid gap-5 xl:grid-cols-2">
        <Card className="p-5 sm:p-6"><div className="mb-4 flex items-start justify-between"><PanelHeading eyebrow="Empresa transportista / cliente" title="Contenedores por cliente" detail="Participación sobre el total" icon={Users}/><Link to="/movimientos/contenedores" className="mt-1 inline-flex items-center gap-1 text-xs font-semibold text-sunshine-700">Ver todos<ArrowUpRight className="h-3.5 w-3.5"/></Link></div>
          {report?.clientes.length ? <div className="space-y-3">{report.clientes.slice(0, 10).map((item, index) => <RankBar key={item.label} item={item} max={report.clientes[0].count} index={index}/>)}</div> : <EmptyInsight/>}
        </Card>
        <Card className="p-5 sm:p-6"><PanelHeading eyebrow="Participación sobre el total" title="Top clientes" detail="Ranking de empresas con más movimientos" icon={Users}/><div className="mt-4">{report?.clientes.length ? <RankList title="Registros por cliente" items={report.clientes} icon={Users} limit={10}/> : <EmptyInsight/>}</div></Card>
        <Card className="p-5 sm:p-6 xl:col-span-2"><PanelHeading eyebrow="Productos y navieras" title="Mezcla de carga" detail="Productos y operadores con mayor volumen" icon={Waves}/>
          <div className="mt-5 grid gap-5 md:grid-cols-2"><RankList title="Productos" items={report?.productos || []} icon={Container}/><RankList title="Naves / operadores" items={report?.navieras || []} icon={Waves}/></div>
          <div className="mt-5 grid grid-cols-2 gap-3"><div className="rounded-xl border border-cyan-100 bg-cyan-50/70 p-3"><p className="text-[10px] font-semibold uppercase tracking-wide text-cyan-800">Carga fresca</p><p className="mt-1 text-xl font-semibold text-cyan-950">{numberFormat.format(report?.frescos ?? 0)}</p></div><div className="rounded-xl border border-indigo-100 bg-indigo-50/70 p-3"><p className="text-[10px] font-semibold uppercase tracking-wide text-indigo-800">Carga congelada</p><p className="mt-1 text-xl font-semibold text-indigo-950">{numberFormat.format(report?.congelados ?? 0)}</p></div></div>
        </Card>
      </section>

      <section className="grid gap-5 xl:grid-cols-[.9fr_1.1fr]">
        <Card className="p-5 sm:p-6"><PanelHeading eyebrow="Lectura rápida" title="Datos clave" detail="Señales principales de la operación" icon={FileBarChart2}/>
          <div className="mt-4 divide-y divide-gray-100">{insight('CLIENTE CON MÁS MOVIMIENTO', report?.clientes[0]?.label, report?.clientes[0] ? `${numberFormat.format(report.clientes[0].count)} registros · ${report.clientes[0].share.toFixed(1)}%` : 'Sin registros')}{insight('PRODUCTO PRINCIPAL', report?.productos[0]?.label, report?.productos[0] ? `${numberFormat.format(report.productos[0].count)} registros` : 'Sin registros')}{insight('NAVIERA PRINCIPAL', report?.navieras[0]?.label, report?.navieras[0] ? `${numberFormat.format(report.navieras[0].count)} registros` : 'Sin registros')}{insight('DESTINO PRINCIPAL', report?.destinos[0]?.label, report?.destinos[0] ? `${numberFormat.format(report.destinos[0].count)} registros` : 'Sin registros')}</div>
        </Card>
        <Card className="p-5 sm:p-6"><div className="mb-4 flex items-start justify-between"><PanelHeading eyebrow="Hoy" title="Actividad de planta" detail="Ingresos y salidas registrados durante el día" icon={BadgeCheck}/><Link to="/reportes" className="mt-1 inline-flex items-center gap-1 text-xs font-semibold text-sunshine-700">Reportes<ArrowUpRight className="h-3.5 w-3.5"/></Link></div>
          {statsQuery.isLoading ? <div className="flex h-28 items-center justify-center"><LoadingSpinner/></div> : <><div className="grid gap-3 sm:grid-cols-3"><Activity value={stats.ingresos_hoy} label="Ingresos" icon={ArrowDownToLine} tone="green"/><Activity value={stats.salidas_hoy} label="Salidas" icon={ArrowUpFromLine} tone="orange"/><Activity value={todayTotal} label="Total hoy" icon={BarChart3} tone="blue"/></div><div className="mt-4 grid grid-cols-3 gap-2 rounded-xl bg-gray-50 p-3 text-center"><PlantCount label="Vehículos dentro" value={stats.vehiculos_dentro} total={stats.total_vehiculos}/><PlantCount label="Contenedores dentro" value={stats.contenedores_dentro} total={stats.total_contenedores}/><PlantCount label="Choferes" value={stats.total_choferes}/></div></>}
        </Card>
      </section>

      <Card className="overflow-hidden"><div className="flex flex-col gap-3 border-b border-gray-100 p-5 sm:flex-row sm:items-end sm:justify-between"><div><PanelHeading eyebrow="Últimos registros" title="Movimientos recientes" detail="Últimos viajes ingresados o actualizados" icon={FileBarChart2}/></div><Link to="/movimientos/contenedores" className="inline-flex items-center gap-1 text-xs font-semibold text-sunshine-700">Ver listado completo<ArrowUpRight className="h-3.5 w-3.5"/></Link></div>
        {report?.recientes.length ? <div className="overflow-x-auto"><table className="w-full min-w-[820px] text-left text-sm"><thead className="bg-gray-50 text-[10px] font-semibold uppercase tracking-wide text-gray-500"><tr>{['Fecha', 'Contenedor / placa', 'Cliente / transportista', 'Producto', 'Destino', 'Estado', ''].map((item) => <th key={item} className="px-5 py-3">{item}</th>)}</tr></thead><tbody className="divide-y divide-gray-100">{report.recientes.map((item) => <tr key={item.id} className="transition hover:bg-gray-50/70"><td className="whitespace-nowrap px-5 py-3.5 text-gray-500">{new Date(`${item.fecha}T00:00:00`).toLocaleDateString('es-PE')}</td><td className="px-5 py-3.5"><span className="block font-mono font-semibold text-gray-900">{item.contenedor || 'Sin dato'}</span><span className="mt-0.5 block font-mono text-xs text-gray-400">{item.placa || '—'}</span></td><td className="max-w-48 truncate px-5 py-3.5 text-gray-700">{item.cliente || '—'}</td><td className="max-w-40 truncate px-5 py-3.5 text-gray-600">{item.producto || '—'}</td><td className="px-5 py-3.5 text-gray-600">{item.destino || '—'}</td><td className="px-5 py-3.5"><Status value={item.estado}/></td><td className="px-5 py-3.5 text-right"><Link to="/movimientos/contenedores" className="text-xs font-semibold text-sunshine-700 hover:text-sunshine-900">Abrir</Link></td></tr>)}</tbody></table></div> : <EmptyInsight/>}
      </Card>
    </>}
  </div>
}

function MetricCard({ label, value, detail, icon: Icon, accent, href }: { label: string; value: number; detail: string; icon: typeof Container; accent: string; href?: string }) {
  const content = <><div className="flex items-start justify-between gap-3"><div className="min-w-0"><p className="truncate text-xs font-medium text-gray-500">{label}</p><p className="mt-2 text-2xl font-semibold tracking-tight text-gray-950">{numberFormat.format(value)}</p></div><span className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-xl metric-icon-${accent}`}><Icon className="h-4 w-4"/></span></div><p className="mt-3 truncate border-t border-gray-100 pt-2.5 text-[10px] text-gray-500">{detail}</p></>
  return <Card className="metric-card p-4">{href ? <Link to={href} className="block rounded-lg outline-none focus-visible:ring-2 focus-visible:ring-sunshine-500">{content}</Link> : content}</Card>
}
function PanelHeading({ eyebrow, title, detail, icon: Icon }: { eyebrow: string; title: string; detail: string; icon: typeof Container }) { return <div className="flex items-start gap-3"><span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-sunshine-50 text-sunshine-800"><Icon className="h-4 w-4"/></span><div><p className="text-[10px] font-semibold uppercase tracking-[.14em] text-gray-400">{eyebrow}</p><h2 className="mt-1 text-base font-semibold text-gray-900">{title}</h2><p className="mt-1 text-xs text-gray-500">{detail}</p></div></div> }
function RankBar({ item, max, index }: { item: Rank; max: number; index: number }) { return <div><div className="mb-1.5 flex items-center gap-2"><span className="flex h-5 w-5 shrink-0 items-center justify-center rounded-md bg-gray-100 text-[10px] font-semibold text-gray-500">{index + 1}</span><span className="min-w-0 flex-1 truncate text-xs font-medium text-gray-700" title={item.label}>{item.label}</span><span className="text-xs font-semibold text-gray-800">{numberFormat.format(item.count)}</span><span className="w-12 text-right text-[10px] text-gray-400">{item.share.toFixed(1)}%</span></div><div className="ml-7 h-1.5 overflow-hidden rounded-full bg-gray-100"><div className="h-full rounded-full bg-sunshine-600" style={{ width: `${Math.max(2, item.count / max * 100)}%` }}/></div></div> }
function RankList({ title, items, icon: Icon, limit = 5 }: { title: string; items: Rank[]; icon: typeof Container; limit?: number }) { return <div><h3 className="mb-3 flex items-center gap-2 text-xs font-semibold text-gray-700"><Icon className="h-3.5 w-3.5 text-sunshine-700"/>{title}</h3>{items.length ? <div className="space-y-2">{items.slice(0, limit).map((item, index) => <div key={item.label} className="flex items-start justify-between gap-2 border-b border-gray-50 pb-1.5 text-xs"><span className="flex min-w-0 flex-1 items-center gap-2 truncate text-gray-600" title={item.label}><span className="flex h-5 w-5 shrink-0 items-center justify-center rounded-md bg-gray-100 text-[10px] font-semibold text-gray-500">{index + 1}</span>{item.label}</span><span className="font-semibold text-gray-800">{numberFormat.format(item.count)}</span></div>)}</div> : <p className="text-xs text-gray-400">Sin datos de carga.</p>}</div> }
function Activity({ value, label, icon: Icon, tone }: { value: number; label: string; icon: typeof Container; tone: 'green' | 'orange' | 'blue' }) { const toneClass = { green: 'bg-emerald-50 text-emerald-700', orange: 'bg-orange-50 text-orange-700', blue: 'bg-sky-50 text-sky-700' }[tone]; return <div className="rounded-xl border border-gray-100 p-3"><div className="flex items-center justify-between"><span className="text-xs text-gray-500">{label}</span><Icon className={`h-4 w-4 ${toneClass.split(' ')[1]}`}/></div><p className="mt-2 text-2xl font-semibold text-gray-900">{numberFormat.format(value)}</p></div> }
function PlantCount({ label, value, total }: { label: string; value: number; total?: number }) { return <div><p className="text-sm font-semibold text-gray-900">{numberFormat.format(value)}{total !== undefined && <span className="font-normal text-gray-400"> / {numberFormat.format(total)}</span>}</p><p className="mt-1 text-[9px] text-gray-500">{label}</p></div> }
function Status({ value }: { value: Recent['estado'] }) { const variant = value === 'DESPACHADO' ? 'success' : value === 'RETENIDO' ? 'warning' : 'info'; const label = value === 'DESPACHADO' ? 'Despachado' : value === 'RETENIDO' ? 'Retenido' : 'En patio'; return <Badge variant={variant}>{label}</Badge> }
function EmptyInsight() { return <div className="rounded-xl border border-dashed border-gray-200 px-5 py-8 text-center text-xs text-gray-400">No hay registros suficientes para mostrar este análisis.</div> }
function insight(label: string, value: string | undefined, detail: string) { return <div key={label} className="flex gap-3 py-3 first:pt-1 last:pb-0"><span className="mt-1 h-2 w-2 shrink-0 rounded-full bg-sunshine-600"/><div className="min-w-0"><p className="text-[9px] font-semibold uppercase tracking-wide text-gray-400">{label}</p><p className="mt-1 truncate text-sm font-semibold text-gray-900">{value || 'Sin datos'}</p><p className="mt-0.5 text-xs text-gray-500">{detail}</p></div></div> }
function share(value: number, total: number) { return total ? ((value / total) * 100).toFixed(1) : '0.0' }
function donutGradient(report?: ContainerDashboard) { const total = report ? report.en_patio + report.despachados + report.retenidos : 0; if (!total) return '#f3f4f6'; const a = report!.en_patio / total * 100; const b = a + report!.despachados / total * 100; return `conic-gradient(#e9a535 0 ${a}%, #14875f ${a}% ${b}%, #cb5a54 ${b}% 100%)` }
function reportErrorMessage(error: unknown) {
  if (error instanceof ApiError) {
    if (error.status === 403) return 'Tu sesión no tiene permiso para consultar este reporte. Cierra sesión y vuelve a ingresar para actualizar tus permisos; si continúa, solicita el acceso reporte:read al administrador.'
    if (error.status === 404) return 'La API activa no incluye este reporte todavía. Reinicia el backend desde la carpeta actualizada y vuelve a intentar.'
    if (error.status >= 500) return `La API respondió con un error interno (${error.status}). Revisa los registros del backend y vuelve a intentar.`
    return `La API rechazó la consulta (HTTP ${error.status}). Revisa tu acceso e inténtalo nuevamente.`
  }
  return 'No se pudo conectar con el reporte de la API. Comprueba que el backend esté activo y vuelve a intentar.'
}
