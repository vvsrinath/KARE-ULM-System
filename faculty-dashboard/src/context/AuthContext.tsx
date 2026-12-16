import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react'
import type { ReactNode } from 'react'
import type { User } from '../types/api'
import { api, clearToken, getToken, setToken } from '../services/api'

type AuthState = {
  user: User | null
  token: string | null
  loading: boolean
  error: string
  login: (username: string, password: string) => Promise<void>
  logout: () => Promise<void>
  refresh: () => Promise<void>
}

const AuthContext = createContext<AuthState | null>(null)

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null)
  const [token, setTokenState] = useState<string | null>(getToken())
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const refresh = useCallback(async () => {
    const t = getToken()
    if (!t) {
      setUser(null)
      setTokenState(null)
      setLoading(false)
      return
    }
    setLoading(true)
    try {
      const me = await api.me()
      setUser(me)
      setTokenState(t)
      setError('')
    } catch (e) {
      clearToken()
      setUser(null)
      setTokenState(null)
      setError(e instanceof Error ? e.message : 'Authentication check failed')
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    void refresh()
  }, [refresh])

  const login = useCallback(async (username: string, password: string) => {
    setError('')
    const res = await api.login(username, password)
    setToken(res.access_token)
    setTokenState(res.access_token)
    const u = res.user ?? (await api.me())
    setUser({ ...u, role: res.role ?? u.role })
    setError('')
    setLoading(false)
  }, [])

  const logout = useCallback(async () => {
    // Tell the server first (best effort), then clear local state and go
    // to the login page with replace() so Back never lands on a blank
    // protected page. The login page is always the faculty default view
    // when signed out.
    const token = getToken()
    try {
      if (token) {
        await fetch('/api/v1/auth/logout', {
          method: 'POST',
          headers: { Authorization: `Bearer ${token}` },
          keepalive: true,
        })
      }
    } catch {
      // Session may already have expired; continue local sign-out.
    } finally {
      clearToken()
      setTokenState(null)
      setUser(null)
      setError('')
      window.location.replace('/login')
    }
  }, [])

  const value = useMemo(() => ({ user, token, loading, error, login, logout, refresh }), [user, token, loading, error, login, logout, refresh])
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export function useAuth(): AuthState {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth must be used within AuthProvider')
  return ctx
}
