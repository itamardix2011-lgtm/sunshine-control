import { ChevronDown, Download, LogOut, Menu, Moon, RefreshCw, Settings, ShieldCheck, Sun } from 'lucide-react'
import { useEffect, useState } from 'react'
import { Link, useLocation } from 'react-router-dom'
import { useAuth } from '@/providers/AuthProvider'

interface HeaderProps {
  user: {
    id: number
    username: string
    nombre_completo: string
    roles: string[]
    permissions: string[]
  } | null
  onMenuClick?: () => void
}

const pageNames: Record<string, string> = {
  '/dashboard': 'Resumen ejecutivo', '/porteria': 'Portería', '/porteria/contenedores': 'Control de contenedores',
  '/vehiculos': 'Vehículos', '/unidades-planta': 'Unidades de planta', '/movimientos/unidades': 'Movimientos de unidades',
  '/contenedores': 'Contenedores', '/movimientos/contenedores': 'Movimientos de contenedores', '/choferes': 'Choferes', '/usuarios': 'Usuarios',
  '/visitantes': 'Visitantes', '/patio': 'Patio', '/catalogo': 'Catálogos',
  '/reportes': 'Reportes', '/configuracion': 'Configuración'
}
const pageDescriptions: Record<string, string> = {
  '/dashboard': 'Indicadores ejecutivos de operación',
  '/porteria': 'Control de visitas y accesos',
  '/porteria/contenedores': 'Ingresos, salidas y documentación en un solo movimiento',
  '/vehiculos': 'Registro del parque vehicular',
  '/unidades-planta': 'Camionetas propias de planta',
  '/movimientos/unidades': 'Ingresos y salidas con chofer por ciclo',
  '/contenedores': 'Catálogo de códigos de contenedores',
  '/movimientos/contenedores': 'Trazabilidad de viajes, carga y estado',
  '/usuarios': 'Cuentas de acceso y permisos',
  '/choferes': 'Catálogo de conductores',
  '/visitantes': 'Visitantes, visitas y autorizaciones',
  '/patio': 'Estado operativo de recursos',
  '/catalogo': 'Catálogos de operación',
  '/reportes': 'Indicadores y exportación',
  '/configuracion': 'Preferencias y estado del sistema',
}

export function Header({ user, onMenuClick }: HeaderProps) {
  const [userMenuOpen, setUserMenuOpen] = useState(false)
  const [theme, setTheme] = useState<'light' | 'dark'>(() => {
    const saved = window.localStorage.getItem('sunshine_theme')
    if (saved === 'dark' || saved === 'light') return saved
    return window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light'
  })
  const { logout } = useAuth()
  const { pathname } = useLocation()
  const pageName = pageNames[pathname] || 'Operaciones'
  const subtitle = pageDescriptions[pathname] || 'Operaciones logísticas'

  const handleLogout = () => {
    logout()
  }

  useEffect(() => {
    document.documentElement.classList.toggle('dark', theme === 'dark')
    document.documentElement.style.colorScheme = theme
    window.localStorage.setItem('sunshine_theme', theme)
  }, [theme])

  return (
    <header className="app-header sticky top-0 z-30 border-b border-white/75 backdrop-blur-xl">
      <div className="flex h-[68px] items-center justify-between px-4 md:px-7 lg:px-9">
        <div className="flex min-w-0 items-center gap-3">
          <button onClick={onMenuClick} className="rounded-lg p-2 text-gray-500 transition-colors hover:bg-gray-100 lg:hidden" aria-label="Abrir menú">
            <Menu className="h-5 w-5" />
          </button>
          <div className="min-w-0">
            <p className="truncate text-sm font-semibold text-gray-950">{pageName}</p>
            <p className="mt-0.5 hidden truncate text-xs text-gray-500 sm:block">{subtitle}</p>
          </div>
        </div>

        <div className="flex items-center gap-2 sm:gap-3">
          <div className="hidden items-center gap-2 rounded-xl border border-white/80 bg-white/70 px-3 py-2 shadow-sm sm:flex">
            <span className="h-1.5 w-1.5 rounded-full bg-emerald-500" />
            <span className="text-[11px] font-medium text-gray-600">SUNSHINE CONTROL</span>
          </div>
          {pathname === '/movimientos/contenedores' && <button type="button" onClick={() => window.dispatchEvent(new Event('sunshine:export-containers'))} className="toolbar-button" aria-label="Exportar registros" title="Exportar registros"><Download className="h-4 w-4" /></button>}
          <button type="button" onClick={() => window.location.reload()} className="toolbar-button" aria-label="Actualizar página" title="Actualizar página"><RefreshCw className="h-4 w-4" /></button>
          <button type="button" onClick={() => setTheme((current) => current === 'dark' ? 'light' : 'dark')} className="toolbar-button" aria-label={theme === 'dark' ? 'Activar modo diurno' : 'Activar modo nocturno'} title={theme === 'dark' ? 'Activar modo diurno' : 'Activar modo nocturno'}>
            {theme === 'dark' ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
          </button>
          <div className="relative">
            <button onClick={() => setUserMenuOpen(!userMenuOpen)} className="flex items-center gap-2 rounded-xl px-1.5 py-1 transition-colors hover:bg-white/60" aria-expanded={userMenuOpen}>
              <span className="flex h-9 w-9 items-center justify-center rounded-full bg-sunshine-800 text-sm font-semibold text-white shadow-sm">{user?.nombre_completo?.charAt(0) || 'U'}</span>
              <span className="hidden max-w-40 text-left sm:block">
                <span className="block truncate text-xs font-semibold text-gray-800">{user?.nombre_completo || 'Usuario'}</span>
                <span className="mt-0.5 block truncate text-[11px] text-gray-400">{user?.roles?.[0] || 'Cuenta'}</span>
              </span>
              <ChevronDown className="hidden h-4 w-4 text-gray-400 sm:block" />
            </button>
            {userMenuOpen && (
              <div className="absolute right-0 mt-2 w-56 overflow-hidden rounded-xl border border-gray-200 bg-white py-1 shadow-xl">
                <div className="border-b border-gray-100 px-4 py-3">
                  <p className="truncate text-sm font-medium text-gray-900">{user?.nombre_completo || 'Usuario'}</p>
                  <p className="truncate text-xs text-gray-500">{user?.username}</p>
                </div>
                <Link to="/configuracion" onClick={() => setUserMenuOpen(false)} className="flex items-center gap-2 px-4 py-2.5 text-sm text-gray-600 hover:bg-gray-50"><Settings className="h-4 w-4" /> Configuración</Link>
                <div className="mx-4 flex items-center gap-2 border-t border-gray-100 py-2 text-[11px] text-gray-400"><ShieldCheck className="h-3.5 w-3.5" /> Acceso protegido</div>
                <button onClick={handleLogout} className="flex w-full items-center gap-2 px-4 py-2.5 text-left text-sm text-red-600 hover:bg-red-50"><LogOut className="h-4 w-4" /> Cerrar sesión</button>
              </div>
            )}
          </div>
        </div>
      </div>
    </header>
  )
}
