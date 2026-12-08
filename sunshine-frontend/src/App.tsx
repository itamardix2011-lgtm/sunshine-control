import { Suspense, lazy, useState } from 'react'
import { Routes, Route, Navigate, Link, useLocation } from 'react-router-dom'
import { Toaster } from 'sonner'
import { Container, LayoutDashboard, Menu, Plus, Truck } from 'lucide-react'
import { Sidebar } from '@/components/layout/Sidebar'
import { Header } from '@/components/layout/Header'
import { AssistantWidget } from '@/components/layout/AssistantWidget'
import { useAuth } from '@/providers/AuthProvider'
import { LoadingSpinner } from '@/components/ui/LoadingSpinner'

// Lazy load pages
const Login = lazy(() => import('@/pages/Login').then(m => ({ default: m.Login })))
const Dashboard = lazy(() => import('@/pages/Dashboard').then(m => ({ default: m.Dashboard })))
const Porteria = lazy(() => import('@/pages/Porteria').then(m => ({ default: m.Porteria })))
const Vehiculos = lazy(() => import('@/pages/Vehiculos').then(m => ({ default: m.Vehiculos })))
const Choferes = lazy(() => import('@/pages/Choferes').then(m => ({ default: m.Choferes })))
const Contenedores = lazy(() => import('@/pages/Contenedores').then(m => ({ default: m.Contenedores })))
const MovimientosContenedores = lazy(() => import('@/pages/MovimientosContenedores').then(m => ({ default: m.MovimientosContenedores })))
const MovimientosVehiculos = lazy(() => import('@/pages/MovimientosVehiculos').then(m => ({ default: m.MovimientosVehiculos })))
const Usuarios = lazy(() => import('@/pages/Usuarios').then(m => ({ default: m.Usuarios })))
const Visitantes = lazy(() => import('@/pages/Visitantes').then(m => ({ default: m.Visitantes })))
const Catalogo = lazy(() => import('@/pages/Catalogo').then(m => ({ default: m.Catalogo })))
const Patio = lazy(() => import('@/pages/Patio').then(m => ({ default: m.Patio })))
const Reportes = lazy(() => import('@/pages/Reportes').then(m => ({ default: m.Reportes })))
const Configuracion = lazy(() => import('@/pages/Configuracion').then(m => ({ default: m.Configuracion })))

function ProtectedRoute({ children }: { children: React.ReactNode }) {
  const { isAuthenticated, isLoading } = useAuth()

  if (isLoading) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <LoadingSpinner size="lg" />
      </div>
    )
  }

  if (!isAuthenticated) {
    return <Navigate to="/login" replace />
  }

  return <>{children}</>
}

function Layout({ children }: { children: React.ReactNode }) {
  const { user } = useAuth()
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false)
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false)
  const location = useLocation()

  const quickNavigation = [
    { label: 'Contenedores', href: '/movimientos/contenedores', icon: Container, permission: 'contenedor:read' },
    { label: 'Dashboard', href: '/dashboard', icon: LayoutDashboard, permission: 'reporte:read' },
    { label: 'Registrar', href: '/movimientos/contenedores?new=1', icon: Plus, permission: 'contenedor:create', primary: true },
    { label: 'Vehículos', href: '/vehiculos', icon: Truck, permission: 'vehiculo:read' },
  ].filter((item) => user?.permissions?.includes(item.permission))

  return (
    <div className="app-shell min-h-screen">
      <Sidebar mobileOpen={mobileMenuOpen} onClose={() => setMobileMenuOpen(false)} collapsed={sidebarCollapsed} onCollapsedChange={setSidebarCollapsed} />
      <AssistantWidget />
      <div className={`flex min-h-screen flex-col transition-[padding] duration-300 ${sidebarCollapsed ? 'lg:pl-16' : 'lg:pl-64'}`}>
        <Header user={user} onMenuClick={() => setMobileMenuOpen((open) => !open)} />
        <main className="app-main flex-1 px-4 pb-28 pt-6 md:px-7 md:pb-8 md:pt-8 lg:px-9">
          {children}
        </main>
      </div>
      <nav className="mobile-dock md:hidden" aria-label="Navegación rápida">
        {quickNavigation.slice(0, 4).map(({ label, href, icon: Icon, primary }) => {
          const isActive = label === 'Registrar' ? location.pathname === '/movimientos/contenedores' && location.search.includes('new=1') : location.pathname === href
          return <Link key={label} to={href} className={`mobile-dock-item ${isActive ? 'mobile-dock-active' : ''} ${primary ? 'mobile-dock-primary' : ''}`} aria-current={isActive ? 'page' : undefined}><Icon className="h-5 w-5" strokeWidth={1.8} /><span>{label}</span></Link>
        })}
        <button type="button" onClick={() => setMobileMenuOpen(true)} className="mobile-dock-item"><Menu className="h-5 w-5" strokeWidth={1.8} /><span>Menú</span></button>
      </nav>
    </div>
  )
}

function AppRoutes() {
  const { isLoading } = useAuth()

  if (isLoading) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <LoadingSpinner size="lg" />
      </div>
    )
  }

  return (
    <Routes>
      <Route path="/login" element={<Login />} />
      <Route
        path="/*"
        element={
          <ProtectedRoute>
            <Layout>
              <Routes>
                <Route path="/" element={<Navigate to="/dashboard" replace />} />
                <Route path="/dashboard" element={<Dashboard />} />
                <Route path="/porteria" element={<Porteria />} />
                <Route path="/vehiculos" element={<Vehiculos />} />
                <Route path="/choferes" element={<Choferes />} />
                <Route path="/contenedores" element={<Contenedores />} />
                <Route path="/movimientos/contenedores" element={<MovimientosContenedores />} />
                <Route path="/unidades-planta" element={<Vehiculos plantaOnly />} />
                <Route path="/movimientos/unidades" element={<MovimientosVehiculos />} />
                <Route path="/usuarios" element={<Usuarios />} />
                <Route path="/porteria/contenedores" element={<MovimientosContenedores />} />
                <Route path="/visitantes" element={<Visitantes />} />
                <Route path="/catalogo" element={<Catalogo />} />
                <Route path="/patio" element={<Patio />} />
                <Route path="/patio/contenedores" element={<Patio tipoInicial="contenedor" />} />
                <Route path="/patio/unidades" element={<Patio tipoInicial="vehiculo" />} />
                <Route path="/reportes" element={<Reportes />} />
                <Route path="/configuracion" element={<Configuracion />} />
                <Route path="*" element={<Navigate to="/dashboard" replace />} />
              </Routes>
            </Layout>
          </ProtectedRoute>
        }
      />
      </Routes>
    )
  }

export function App() {
  return (
    <Suspense fallback={
      <div className="min-h-screen flex items-center justify-center">
        <LoadingSpinner size="lg" />
      </div>
    }>
      <AppRoutes />
      <Toaster position="top-right" />
    </Suspense>
  )
}
