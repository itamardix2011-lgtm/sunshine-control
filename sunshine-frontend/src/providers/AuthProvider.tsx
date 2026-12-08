import { createContext, useContext, useState, useEffect, ReactNode } from 'react'
import { useNavigate } from 'react-router-dom'
import { api, ApiError } from '@/lib/api'
import { getToken, getRefreshToken, setTokens, removeToken, setUser } from '@/lib/auth'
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
  try {
    response = await fetch(url, options)
  } catch {
    throw new Error('No se pudo conectar con la API. Verifica que el backend y PostgreSQL estén activos.')
  }
  return readAuthResponse<T>(response, fallbackMessage)
}

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<UserInfo | null>(null)
  const [isLoading, setIsLoading] = useState(true)
  const navigate = useNavigate()

  const checkAuth = async () => {
    const token = getToken()
    if (!token) {
      setIsLoading(false)
      return
    }

    try {
      // Verify token by fetching user info
      const response = await fetch(`${API_URL}/auth/me`, {
        headers: { Authorization: `Bearer ${token}` }
      })

      if (response.ok) {
        const userData = await response.json()
        setUser(userData)
      } else {
        removeToken()
      }
    } catch {
      removeToken()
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
