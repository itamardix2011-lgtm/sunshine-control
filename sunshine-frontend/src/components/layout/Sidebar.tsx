'use client'

import { useEffect, useState } from 'react'
import { Link, useLocation } from 'react-router-dom'
import { cn } from '@/lib/utils'
import {
  LayoutDashboard,
  BadgeCheck,
  Truck,
  Container,
  Users,
  ClipboardList,
  Settings,
  Warehouse,
  FileText,
  ChevronLeft,
  ChevronRight,
  ChevronDown,
  LogOut,
  User
} from 'lucide-react'
import { useAuth } from '@/providers/AuthProvider'

type NavItem = { name: string; href?: string; icon: typeof LayoutDashboard; permission?: string; children?: NavItem[] }
const navigationGroups: { label: string; items: NavItem[] }[] = [
  { label: 'INICIO', items: [
    { name: 'Dashboard', href: '/dashboard', icon: LayoutDashboard, permission: 'reporte:read' },
  ] },
  { label: 'OPERACIÓN DIARIA', items: [
    { name: 'Contenedores', icon: Container, children: [
      { name: 'Movimientos de contenedores', href: '/movimientos/contenedores', icon: Container, permission: 'contenedor:read' },
      { name: 'Catálogo de contenedores', href: '/contenedores', icon: ClipboardList, permission: 'contenedor:read' },
      { name: 'Patio de contenedores', href: '/patio/contenedores', icon: Warehouse, permission: 'patio:read' },
    ] },
    { name: 'Unidades de planta', icon: Truck, children: [
      { name: 'Registro de unidades', href: '/unidades-planta', icon: Truck, permission: 'vehiculo:read' },
      { name: 'Movimientos de unidades', href: '/movimientos/unidades', icon: Truck, permission: 'ingreso_vehiculo:read' },
      { name: 'Patio de unidades', href: '/patio/unidades', icon: Warehouse, permission: 'patio:read' },
    ] },
    { name: 'Visitantes', icon: Users, children: [
      { name: 'Directorio y visitas', href: '/visitantes', icon: Users, permission: 'visitante:read' },
      { name: 'Portería de visitantes', href: '/porteria', icon: BadgeCheck, permission: 'visita:read' },
    ] },
  ] },
  { label: 'GESTIÓN Y REPORTES', items: [
    { name: 'Resumen general de patio', href: '/patio', icon: Warehouse, permission: 'patio:read' },
    { name: 'Vehículos', href: '/vehiculos', icon: Truck, permission: 'vehiculo:read' },
    { name: 'Choferes', href: '/choferes', icon: Users, permission: 'chofer:read' },
    { name: 'Catálogos', href: '/catalogo', icon: ClipboardList, permission: 'catalogo:read' },
    { name: 'Reportes', href: '/reportes', icon: FileText, permission: 'reporte:read' },
    { name: 'Usuarios', href: '/usuarios', icon: Users, permission: 'user:manage' },
    { name: 'Configuración', href: '/configuracion', icon: Settings },
  ] },
]

export function Sidebar({ mobileOpen = false, onClose, collapsed = false, onCollapsedChange }: { mobileOpen?: boolean; onClose?: () => void; collapsed?: boolean; onCollapsedChange?: (collapsed: boolean) => void }) {
  const location = useLocation()
  const pathname = location.pathname
  const { user, logout } = useAuth()
  const [expandedMenus, setExpandedMenus] = useState<Record<string, boolean>>({})

  useEffect(() => {
    for (const item of navigationGroups.flatMap((group) => group.items)) {
      if (item.children?.some((child) => child.href === pathname || pathname.startsWith(`${child.href}/`))) {
        setExpandedMenus((current) => ({ ...current, [item.name]: true }))
      }
    }
  }, [pathname])

  useEffect(() => { onClose?.() }, [pathname])

  const handleLogout = () => {
    logout()
  }

  return (
    <>
    {mobileOpen && <button className="fixed inset-0 z-40 bg-gray-950/40 lg:hidden" aria-label="Cerrar menú" onClick={onClose} />}
    <aside
      className={cn(
        'sidebar-panel fixed left-0 top-0 z-50 h-screen border-r border-white/70 transition-all duration-300',
        collapsed ? 'w-16' : 'w-64',
        mobileOpen ? 'translate-x-0 shadow-2xl' : '-translate-x-full lg:translate-x-0'
      )}
    >
      <div className="flex flex-col h-full">
        {/* Logo */}
        <div
          className={cn(
            'flex items-center justify-between h-[76px] px-4 border-b border-white/10',
            collapsed && 'justify-center px-0'
          )}
        >
          <Link to="/dashboard" aria-label="Sunshine Control, inicio" className={cn('flex items-center gap-2', collapsed && 'justify-center')}>
            <div className="flex h-9 w-9 flex-shrink-0 items-center justify-center overflow-hidden rounded-xl border border-gray-100 bg-white shadow-sm">
              <img src="/images/sunshine-logo.jpg" alt="" className="brand-logo h-full w-full object-contain" />
            </div>
            {!collapsed && <span className="text-lg font-semibold tracking-tight text-white">Sunshine<span className="ml-1 text-sunshine-300">Control</span></span>}
          </Link>
          <button
            onClick={() => onCollapsedChange?.(!collapsed)}
            className="hidden p-2 rounded-lg hover:bg-white/10 text-white/70 transition-colors lg:block"
            aria-label={collapsed ? 'Expandir sidebar' : 'Colapsar sidebar'}
          >
            {collapsed ? <ChevronRight className="w-5 h-5" /> : <ChevronLeft className="w-5 h-5" />}
          </button>
        </div>

        {/* Navigation */}
        <nav className="flex-1 space-y-3 overflow-y-auto px-3 pb-4 pt-4" role="navigation" aria-label="Navegación principal">
          {navigationGroups.map((group) => {
            const items = group.items.map((item) => item.children
              ? { ...item, children: item.children.filter((child) => !child.permission || user?.permissions?.includes(child.permission)) }
              : item
            ).filter((item) => item.children ? item.children.length > 0 : !item.permission || user?.permissions?.includes(item.permission))
            if (items.length === 0) return null
            return <div key={group.label}>
              {!collapsed && <div className="px-3 pb-2 pt-2 text-[10px] font-semibold uppercase tracking-[0.18em] text-sunshine-100/60">{group.label}</div>}
              <div className="space-y-1">{items.map((item) => {
                const isItemActive = (entry: NavItem) => !!entry.href && (pathname === entry.href || pathname.startsWith(`${entry.href}/`))
                const isActive = item.children ? item.children.some(isItemActive) : isItemActive(item)
                const isOpen = expandedMenus[item.name] ?? isActive
                if (item.children) {
                  const destination = item.children.find(isItemActive)?.href || item.children[0]?.href || '/dashboard'
                  return <div key={item.name}>
                    {collapsed ? <Link to={destination} className={cn('nav-link flex items-center justify-center rounded-xl px-0 py-2.5 text-[13px] font-medium transition-all duration-200', isActive ? 'nav-link-active' : 'text-white/75 hover:bg-white/10 hover:text-white')} title={item.name} aria-current={isActive ? 'page' : undefined}><item.icon className="h-5 w-5 flex-shrink-0" aria-hidden="true" /></Link> : <button type="button" onClick={() => setExpandedMenus((current) => ({ ...current, [item.name]: !isOpen }))} className={cn('nav-link flex w-full items-center gap-3 rounded-xl px-3 py-2.5 text-left text-[13px] font-medium transition-all duration-200', isActive ? 'nav-link-active' : 'text-white/75 hover:bg-white/10 hover:text-white')} aria-expanded={isOpen}><item.icon className="h-5 w-5 flex-shrink-0" aria-hidden="true" /><span className="flex-1">{item.name}</span><ChevronDown className={cn('h-4 w-4 transition-transform', isOpen && 'rotate-180')} aria-hidden="true" /></button>}
                    {!collapsed && isOpen && <div className="ml-5 mt-1 space-y-1 border-l border-white/15 pl-2">{item.children.map((child) => {
                      const childActive = isItemActive(child)
                      return <Link key={child.name} to={child.href!} className={cn('flex items-center gap-2 rounded-lg px-2.5 py-2 text-xs font-medium transition-colors', childActive ? 'bg-white/10 text-white' : 'text-white/65 hover:bg-white/10 hover:text-white')} aria-current={childActive ? 'page' : undefined}><child.icon className="h-4 w-4 flex-shrink-0" aria-hidden="true" /><span>{child.name}</span></Link>
                    })}</div>}
                  </div>
                }
                return <Link key={item.name} to={item.href!} className={cn('nav-link flex items-center gap-3 rounded-xl px-3 py-2.5 text-[13px] font-medium transition-all duration-200', isActive ? 'nav-link-active' : 'text-white/75 hover:bg-white/10 hover:text-white', collapsed && 'justify-center px-0')} aria-current={isActive ? 'page' : undefined} title={collapsed ? item.name : undefined}>
                  <item.icon className="h-5 w-5 flex-shrink-0" aria-hidden="true" />
                  {!collapsed && <span>{item.name}</span>}
                </Link>
              })}</div>
            </div>
          })}
        </nav>

        {/* Bottom section */}
        <div
          className={cn(
            'p-3 border-t border-white/10',
            collapsed && 'px-0'
          )}
        >
          {!collapsed && (
            <div className="flex items-center gap-3 p-2.5 rounded-xl">
              <div className="w-9 h-9 bg-sunshine-50 rounded-full flex items-center justify-center">
                <User className="w-4 h-4 text-sunshine-700" />
              </div>
              <div className="flex-1 min-w-0">
                <p className="text-sm font-medium text-white truncate">
                  {user?.nombre_completo || 'Usuario'}
                </p>
                <p className="text-xs text-sunshine-100/65 truncate">
                  {user?.roles?.[0] || 'Usuario'}
                </p>
              </div>
            </div>
          )}
          <button
            onClick={handleLogout}
            className={cn(
              'flex items-center gap-2 w-full px-3 py-2 text-sm font-medium text-white/75 hover:bg-white/10 hover:text-white rounded-lg transition-colors',
              collapsed && 'justify-center px-0'
            )}
          >
            <LogOut className="w-5 h-5 flex-shrink-0" />
            {!collapsed && <span>Cerrar sesión</span>}
          </button>
        </div>
      </div>
    </aside>
    </>
  )
}
