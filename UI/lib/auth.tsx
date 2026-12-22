'use client'

import { createContext, useCallback, useContext, useEffect, useState } from 'react'
import { authApi, getStoredToken, setStoredToken, UNAUTHORIZED_EVENT, type ApiUser } from './api'

interface AuthContextValue {
  user: ApiUser | null
  token: string | null
  loading: boolean
  login: (email: string, password: string) => Promise<ApiUser>
  register: (payload: {
    email: string
    password: string
    full_name: string
    role: 'distributor' | 'warehouse_manager'
    distributor_name?: string
    locality?: string
    distributor_id?: number
  }) => Promise<ApiUser>
  logout: () => Promise<void>
  refreshUser: () => Promise<void>
}

const AuthContext = createContext<AuthContextValue | null>(null)

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<ApiUser | null>(null)
  const [token, setToken] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)

  const refreshUser = useCallback(async () => {
    const stored = getStoredToken()
    if (!stored) {
      setToken(null)
      setUser(null)
      setLoading(false)
      return
    }
    setToken(stored)
    try {
      const me = await authApi.me()
      setUser(me)
    } catch {
      setStoredToken(null)
      setToken(null)
      setUser(null)
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    void refreshUser()
    const onUnauthorized = () => {
      setToken(null)
      setUser(null)
    }
    window.addEventListener(UNAUTHORIZED_EVENT, onUnauthorized)
    return () => window.removeEventListener(UNAUTHORIZED_EVENT, onUnauthorized)
  }, [refreshUser])

  const login = useCallback(async (email: string, password: string) => {
    const res = await authApi.login(email, password)
    setStoredToken(res.access_token)
    setToken(res.access_token)
    setUser(res.user)
    return res.user
  }, [])

  const register = useCallback(
    async (payload: {
      email: string
      password: string
      full_name: string
      role: 'distributor' | 'warehouse_manager'
      distributor_name?: string
      locality?: string
      distributor_id?: number
    }) => {
      const res = await authApi.register(payload)
      setStoredToken(res.access_token)
      setToken(res.access_token)
      setUser(res.user)
      return res.user
    },
    [],
  )

  const logout = useCallback(async () => {
    try {
      if (getStoredToken()) {
        await authApi.logout()
      }
    } catch {
      // ignore network failure on logout
    } finally {
      setStoredToken(null)
      setToken(null)
      setUser(null)
    }
  }, [])

  return (
    <AuthContext.Provider value={{ user, token, loading, login, register, logout, refreshUser }}>
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth() {
  const ctx = useContext(AuthContext)
  if (!ctx) {
    throw new Error('useAuth must be used inside AuthProvider')
  }
  return ctx
}
