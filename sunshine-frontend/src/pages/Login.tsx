'use client'

import { FormEvent, useState } from 'react'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { Eye, EyeOff, Loader2 } from 'lucide-react'
import { useAuth } from '@/providers/AuthProvider'
import { api } from '@/lib/api'
import { Button } from '@/components/ui/Button'
import { Card } from '@/components/ui/Card'
import { toast } from 'sonner'
import { useNavigate, useSearchParams } from 'react-router-dom'

const loginSchema = z.object({
  username: z.string().min(1, 'Usuario o correo es requerido'),
  password: z.string().min(1, 'Contraseña es requerida')
})

type LoginForm = z.infer<typeof loginSchema>
type Screen = 'login' | 'register' | 'forgot' | 'reset'

export function Login() {
  const [showPassword, setShowPassword] = useState(false)
  const [isLoading, setIsLoading] = useState(false)
  const [searchParams] = useSearchParams()
  const resetToken = searchParams.get('reset_token') || ''
  const [screen, setScreen] = useState<Screen>(resetToken ? 'reset' : 'login')
  const { login, register: registerAccount } = useAuth()
  const navigate = useNavigate()
  const {
    register,
    handleSubmit,
    formState: { errors }
  } = useForm<LoginForm>({ resolver: zodResolver(loginSchema) })

  const onSubmit = async (data: LoginForm) => {
    setIsLoading(true)
    try {
      await login(data.username, data.password)
      toast.success('Bienvenido')
      navigate('/dashboard', { replace: true })
    } catch (error: unknown) {
      toast.error(error instanceof Error ? error.message : 'Error al iniciar sesión')
    } finally {
      setIsLoading(false)
    }
  }

  const onRegister = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    const form = new FormData(event.currentTarget)
    const password = String(form.get('password') || '')
    if (password.length < 8) {
      toast.error('La contraseña debe tener al menos 8 caracteres')
      return
    }
    if (password !== form.get('confirm_password')) {
      toast.error('Las contraseñas no coinciden')
      return
    }

    setIsLoading(true)
    try {
      await registerAccount({
        username: String(form.get('username') || ''),
        email: String(form.get('email') || ''),
        nombre_completo: String(form.get('nombre_completo') || ''),
        password
      })
      toast.success('Cuenta creada. Bienvenido a SUNSHINE CONTROL')
      navigate('/dashboard', { replace: true })
    } catch (error: unknown) {
      toast.error(error instanceof Error ? error.message : 'Error al crear la cuenta')
    } finally {
      setIsLoading(false)
    }
  }

  const onForgot = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    const email = String(new FormData(event.currentTarget).get('email') || '')
    setIsLoading(true)
    try {
      const result = await api.post<{ message: string }>('/auth/password/forgot', { email })
      toast.success(result.message)
      setScreen('login')
    } catch (error: unknown) {
      toast.error(error instanceof Error ? error.message : 'No se pudo solicitar la recuperación')
    } finally {
      setIsLoading(false)
    }
  }

  const onReset = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    const form = new FormData(event.currentTarget)
    const password = String(form.get('password') || '')
    if (password.length < 8) {
      toast.error('La contraseña debe tener al menos 8 caracteres')
      return
    }
    if (password !== form.get('confirm_password')) {
      toast.error('Las contraseñas no coinciden')
      return
    }

    setIsLoading(true)
    try {
      const result = await api.post<{ message: string }>('/auth/password/reset', {
        token: resetToken,
        new_password: password
      })
      toast.success(result.message)
      setScreen('login')
    } catch (error: unknown) {
      toast.error(error instanceof Error ? error.message : 'El enlace no es válido o expiró')
    } finally {
      setIsLoading(false)
    }
  }

  const title = screen === 'register'
    ? 'Crear cuenta de acceso'
    : screen === 'forgot'
      ? 'Recuperar contraseña'
      : screen === 'reset'
        ? 'Elegir nueva contraseña'
        : 'Iniciar sesión'

  return (
    <div className="relative flex min-h-screen items-center justify-center overflow-hidden bg-sunshine-950 px-4 py-10">
      <img src="/images/sunshine-background.jpg" alt="" className="absolute inset-0 h-full w-full object-cover" />
      <div className="absolute inset-0 bg-gradient-to-br from-white/78 via-white/72 to-orange-50/55" />
      <div className="relative z-10 w-full max-w-md">
        <Card className="border-white/60 bg-white/95 shadow-2xl backdrop-blur-md">
          <div className="p-8">
            <div className="text-center mb-7">
              <div className="mx-auto mb-5 flex h-20 w-20 items-center justify-center rounded-2xl bg-white p-2 shadow-lg ring-1 ring-gray-100">
                <img src="/images/sunshine-logo.jpg" alt="Logo Sunshine" className="brand-logo h-full w-full rounded-xl object-contain" />
              </div>
              <h1 className="text-2xl font-bold text-gray-900">SUNSHINE CONTROL</h1>
              <p className="text-gray-500 mt-2">Sistema de control de accesos y operaciones logísticas</p>
            </div>

            {screen === 'login' && (
              <>
                <h2 className="text-lg font-semibold text-gray-900 mb-4">{title}</h2>
                <form onSubmit={handleSubmit(onSubmit)} className="space-y-5">
                  <div>
                    <label htmlFor="username" className="block text-sm font-medium text-gray-700 mb-1.5">Usuario o correo electrónico</label>
                    <input
                      {...register('username')}
                      id="username"
                      autoComplete="username"
                      className="w-full px-4 py-3 bg-gray-50 border border-gray-200 rounded-lg text-gray-900 focus:outline-none focus:ring-2 focus:ring-sunshine-500"
                      placeholder="Usuario o correo"
                    />
                    {errors.username && <p className="mt-1 text-sm text-red-600">{errors.username.message}</p>}
                  </div>
                  <div>
                    <label htmlFor="password" className="block text-sm font-medium text-gray-700 mb-1.5">Contraseña</label>
                    <div className="relative">
                      <input
                        {...register('password')}
                        id="password"
                        type={showPassword ? 'text' : 'password'}
                        autoComplete="current-password"
                        className="w-full px-4 py-3 pr-11 bg-gray-50 border border-gray-200 rounded-lg text-gray-900 focus:outline-none focus:ring-2 focus:ring-sunshine-500"
                        placeholder="Ingrese su contraseña"
                      />
                      <button
                        type="button"
                        onClick={() => setShowPassword(!showPassword)}
                        className="absolute right-3 top-1/2 -translate-y-1/2 text-gray-400 hover:text-gray-600"
                        aria-label={showPassword ? 'Ocultar contraseña' : 'Mostrar contraseña'}
                      >
                        {showPassword ? <EyeOff className="w-5 h-5" /> : <Eye className="w-5 h-5" />}
                      </button>
                    </div>
                    {errors.password && <p className="mt-1 text-sm text-red-600">{errors.password.message}</p>}
                  </div>
                  <Button type="submit" className="w-full py-3" disabled={isLoading} size="lg">
                    {isLoading ? <><Loader2 className="w-5 h-5 mr-2 animate-spin" />Ingresando...</> : 'Iniciar sesión'}
                  </Button>
                </form>
                <div className="mt-5 flex justify-between text-sm">
                  <button type="button" onClick={() => setScreen('forgot')} className="font-medium text-sunshine-700 hover:underline">
                    Olvidé mi contraseña
                  </button>
                  <button type="button" onClick={() => setScreen('register')} className="font-medium text-sunshine-700 hover:underline">
                    Crear cuenta
                  </button>
                </div>
              </>
            )}

            {screen === 'register' && (
              <>
                <h2 className="text-lg font-semibold text-gray-900 mb-4">{title}</h2>
                <form onSubmit={onRegister} className="space-y-4">
                  <label className="block text-sm font-medium text-gray-700">
                    Nombre completo
                    <input name="nombre_completo" required maxLength={160} className="mt-1 w-full rounded-lg border border-gray-200 bg-gray-50 px-3 py-2.5 font-normal" autoComplete="name" />
                  </label>
                  <label className="block text-sm font-medium text-gray-700">
                    Usuario
                    <input name="username" required minLength={3} maxLength={50} className="mt-1 w-full rounded-lg border border-gray-200 bg-gray-50 px-3 py-2.5 font-normal" autoComplete="username" />
                  </label>
                  <label className="block text-sm font-medium text-gray-700">
                    Correo electrónico
                    <input name="email" type="email" required maxLength={255} className="mt-1 w-full rounded-lg border border-gray-200 bg-gray-50 px-3 py-2.5 font-normal" autoComplete="email" />
                  </label>
                  <label className="block text-sm font-medium text-gray-700">
                    Contraseña (mínimo 8 caracteres)
                    <input name="password" type="password" required minLength={8} maxLength={100} className="mt-1 w-full rounded-lg border border-gray-200 bg-gray-50 px-3 py-2.5 font-normal" autoComplete="new-password" />
                  </label>
                  <label className="block text-sm font-medium text-gray-700">
                    Confirmar contraseña
                    <input name="confirm_password" type="password" required minLength={8} className="mt-1 w-full rounded-lg border border-gray-200 bg-gray-50 px-3 py-2.5 font-normal" autoComplete="new-password" />
                  </label>
                  <Button type="submit" className="w-full" disabled={isLoading}>
                    {isLoading ? 'Creando cuenta...' : 'Crear cuenta'}
                  </Button>
                </form>
                <button type="button" onClick={() => setScreen('login')} className="mt-4 w-full text-center text-sm font-medium text-sunshine-700 hover:underline">
                  Volver a iniciar sesión
                </button>
              </>
            )}

            {screen === 'forgot' && (
              <>
                <h2 className="text-lg font-semibold text-gray-900 mb-2">{title}</h2>
                <p className="mb-4 text-sm text-gray-500">Enviaremos un enlace de recuperación al correo asociado a la cuenta.</p>
                <form onSubmit={onForgot} className="space-y-4">
                  <label className="block text-sm font-medium text-gray-700">
                    Correo electrónico
                    <input name="email" type="email" required className="mt-1 w-full rounded-lg border border-gray-200 bg-gray-50 px-3 py-2.5 font-normal" autoComplete="email" />
                  </label>
                  <Button type="submit" className="w-full" disabled={isLoading}>
                    {isLoading ? 'Enviando...' : 'Enviar enlace'}
                  </Button>
                </form>
                <button type="button" onClick={() => setScreen('login')} className="mt-4 w-full text-center text-sm font-medium text-sunshine-700 hover:underline">
                  Volver a iniciar sesión
                </button>
              </>
            )}

            {screen === 'reset' && (
              <>
                <h2 className="text-lg font-semibold text-gray-900 mb-2">{title}</h2>
                {!resetToken ? (
                  <p className="text-sm text-red-600">El enlace no contiene un token de recuperación válido.</p>
                ) : (
                  <form onSubmit={onReset} className="space-y-4">
                    <label className="block text-sm font-medium text-gray-700">
                      Nueva contraseña (mínimo 8 caracteres)
                      <input name="password" type="password" required minLength={8} maxLength={100} className="mt-1 w-full rounded-lg border border-gray-200 bg-gray-50 px-3 py-2.5 font-normal" autoComplete="new-password" />
                    </label>
                    <label className="block text-sm font-medium text-gray-700">
                      Confirmar contraseña
                      <input name="confirm_password" type="password" required minLength={8} className="mt-1 w-full rounded-lg border border-gray-200 bg-gray-50 px-3 py-2.5 font-normal" autoComplete="new-password" />
                    </label>
                    <Button type="submit" className="w-full" disabled={isLoading}>
                      {isLoading ? 'Actualizando...' : 'Cambiar contraseña'}
                    </Button>
                  </form>
                )}
              </>
            )}

            <div className="mt-6 pt-5 border-t border-gray-200">
              <p className="text-xs text-gray-500 text-center">SUNSHINE CONTROL v2.0.0 - SUNSHINE EXPORT S.A.C.</p>
            </div>
          </div>
        </Card>
      </div>
    </div>
  )
}
