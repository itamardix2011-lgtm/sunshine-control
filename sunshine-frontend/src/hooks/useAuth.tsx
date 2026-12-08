import { createContext, useContext, useState, useEffect, ReactNode } from 'react'
import { useNavigate } from 'react-router-dom'
import { getToken, setTokens, removeToken, getUser, setUser, removeToken as removeAuthToken } from '@/lib/auth'
import type { UserInfo, TokenResponse } from '@/types/auth'

interface AuthContextType {
  user: UserInfo | null
  isLoading: boolean
  login: (username: string, password: string) => Promise<void>
  logout: () => void
  refreshAccessToken: () => Promise<void>
  isAuthenticated: boolean
}

const AuthContext = createContext<AuthContextType | undefined>(undefined)

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<UserInfo | null>(null)
  const [isLoading, setIsLoading] = useState(true)
  const navigate = useNavigate()

  const checkAuth = async () => {
    const token = localStorage.getItem('sunshine_access_token')
    if (!token) {
      setIsLoading(false)
      return
    }

    try {
      const response = await fetch('/api/v1/auth/me', {
        headers: { Authorization: `Bearer ${token}` }
      })

      if (response.ok) {
        const user = await response.json()
        setUser(user)
      } else {
        localStorage.removeItem('sunshine_access_token')
        localStorage.removeItem('sunshine_refresh_token')
      }
    } catch {
      localStorage.removeItem('sunshine_access_token')
      localStorage.removeItem('sunshine_refresh_token')
    } finally {
      setIsLoading(false)
    }
  }

  useEffect(() => {
    checkAuth()
  }, [])

  const login = async (username: string, password: string) => {
    const response = await fetch('/api/v1/auth/login', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ username, password })
    })

    if (!response.ok) {
      const error = await response.json()
      throw new Error(error.message || 'Credenciales inválidas')
    }

    const data = await response.json()
    localStorage.setItem('sunshine_access_token', data.access_token)
    localStorage.setItem('sunshine_refresh_token', data.refresh_token)
  }

  const logout = () => {
    localStorage.removeItem('sunshine_access_token')
    localStorage.removeItem('sunshine_refresh_token')
    navigate('/login')
  }

  const refreshAccessToken = async () => {
    const refreshToken = localStorage.getItem('sunshine_refresh_token')
    if (!refreshToken) throw new Error('No refresh token')

    const response = await fetch('/api/v1/auth/refresh', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ refresh_token: refreshToken })
    })

    if (!response.ok) {
      localStorage.removeItem('sunshine_access_token')
      localStorage.removeItem('sunshine_refresh_token')
      navigate('/login')
      return
    }

    const data = await response.json()
    localStorage.setItem('sunshine_access_token', data.access_token)
    localStorage.setItem('sunshine_refresh_token', data.refresh_token)
  }

  const value = {
    user: null,
    isLoading,
    login,
    logout,
    refreshAccessToken: async () => {},
    isAuthenticated: false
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