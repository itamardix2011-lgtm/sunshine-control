import { createContext, useContext, useState, useEffect, ReactNode } from 'react'
import { useNavigate } from 'react-router-dom'
import { api } from '@/lib/api'
import { getToken, getRefreshToken, getUser, setTokens, removeToken, setUser as persistUser } from '@/lib/auth'
import type { UserInfo, TokenResponse } from '@/types/auth'

interface AuthContextType {
  user: UserInfo | null
  isLoading: boolean
  login: (username: string, password: string) => Promise<void>
  register: (data: {
    username: string
    email: string
    nombre_completo: string
    password: string
  }) => Promise<void>
  logout: () => void
  refreshAccessToken: () => Promise<void>
  isAuthenticated: boolean
}

const AuthContext = createContext<AuthContextType | undefined>(undefined)
const API_URL = import.meta.env.VITE_API_URL || '/api/v1'

function readCachedUser(): UserInfo | null {
  try {
    return getUser() as UserInfo | null
  } catch {
    return null
  }
}

async function readAuthResponse<T>(response: Response, fallbackMessage: string): Promise<T> {
  const raw = await response.text()
  if (!raw.trim()) {
    if (response.status === 500) {
      throw new Error('La API no está respondiendo. Inicia el backend con start_app.bat y confirma que PostgreSQL esté activo.')
    }
    if (!response.ok) {
      throw new Error(`${fallbackMessage} (HTTP ${response.status}; el servidor no envió detalles).`)
    }
    throw new Error('La API respondió sin datos. Verifica que el backend y PostgreSQL estén activos.')
  }

  let data: any
  try {
    data = JSON.parse(raw)
  } catch {
    throw new Error(response.ok
      ? 'La API respondió en un formato no válido. Verifica el servidor backend.'
      : `${fallbackMessage} (HTTP ${response.status}; respuesta no válida).`)
  }

  if (!response.ok) {
    throw new Error(data?.message || data?.detail || fallbackMessage)
  }
  return data as T
}

async function requestAuth<T>(url: string, options: RequestInit, fallbackMessage: string): Promise<T> {
  let response: Response
  const controller = new AbortController()
  const timeoutId = window.setTimeout(() => controller.abort(), 65000)
  try {
    response = await fetch(url, { ...options, signal: controller.signal })
  } catch {
    throw new Error(controller.signal.aborted
      ? 'La API tardó demasiado en iniciar. Espera unos segundos e inténtalo de nuevo.'
      : 'No se pudo conectar con la API. Verifica que el backend y PostgreSQL estén activos.')
  } finally {
    window.clearTimeout(timeoutId)
  }
  return readAuthResponse<T>(response, fallbackMessage)
}

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<UserInfo | null>(() => getToken() ? readCachedUser() : null)
  const [isLoading, setIsLoading] = useState(() => !!getToken() && !readCachedUser())
  const navigate = useNavigate()

  const checkAuth = async () => {
    const token = getToken()
    if (!token) {
      setIsLoading(false)
      return
    }

    try {
      // Use the shared API client so an expired access token is renewed first.
      const userData = await api.get<UserInfo>('/auth/me', { timeout: 65000 })
      setUser(userData)
      persistUser(userData)
    } catch {
      // A temporary network failure must not discard a valid local session.
    } finally {
      setIsLoading(false)
    }
  }

  useEffect(() => {
    checkAuth()
  }, [])

  const login = async (username: string, password: string) => {
    const data = await requestAuth<TokenResponse>(`${API_URL}/auth/login`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ username, password })
    }, 'No se pudo iniciar sesión')
    setTokens(data.access_token, data.refresh_token)
    setUser(data.user)
    persistUser(data.user)
  }

  const register = async (registration: {
    username: string
    email: string
    nombre_completo: string
    password: string
  }) => {
    const data = await requestAuth<TokenResponse>(`${API_URL}/auth/register`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(registration)
    }, 'No se pudo crear la cuenta')
    setTokens(data.access_token, data.refresh_token)
    setUser(data.user)
    persistUser(data.user)
  }

  const logout = () => {
    removeToken()
    setUser(null)
    navigate('/login')
  }

  const refreshAccessToken = async () => {
    const refreshToken = getRefreshToken()
    if (!refreshToken) throw new Error('No refresh token')

    const data = await requestAuth<TokenResponse>(`${API_URL}/auth/refresh`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ refresh_token: refreshToken })
    }, 'No se pudo renovar la sesión').catch((error: unknown) => {
      removeToken()
      setUser(null)
      navigate('/login')
      throw error
    })
    setTokens(data.access_token, data.refresh_token)
    setUser(data.user)
    persistUser(data.user)
  }

  const value = {
    user,
    isLoading,
    login,
    register,
    logout,
    refreshAccessToken,
    isAuthenticated: !!user
  }

  return (
    <AuthContext.Provider value={value}>
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth() {
  const context = useContext(AuthContext)
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider')
  }
  return context
}
