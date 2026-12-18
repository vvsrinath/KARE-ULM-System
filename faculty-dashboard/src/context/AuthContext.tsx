import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react'
import type { ReactNode } from 'react'
import type { Role, User } from '../types/api'
import { api, clearToken, getToken, setToken } from '../services/api'

type AuthState = {
  user: User | null
  token: string | null
  loading: boolean
  error: string
  login: (username: string, password: string, expectedRole?: string) => Promise<Role>
  logout: () => Promise<void>
  discardSession: () => Promise<void>
  refresh: (silent?: boolean) => Promise<void>
}

const AuthContext = createContext<AuthState | null>(null)

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null)
  const [token, setTokenState] = useState<string | null>(getToken())
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const refresh = useCallback(async (silent = false) => {
    const t = getToken()
    if (!t) {
      setUser(null)
      setTokenState(null)
      setLoading(false)
      return
    }
    if (!silent) setLoading(true)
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

  // Always-on behaviour: when the faculty PC wakes, the network returns,
  // or the dashboard becomes visible again, silently re-check the session
  // (no loading flicker) so an expired/revoked login is handled at once.
  useEffect(() => {
    const onVisible = () => {
      if (document.visibilityState === 'visible' && getToken()) void refresh(true)
    }
    const onOnline = () => {
      if (getToken()) void refresh(true)
    }
    document.addEventListener('visibilitychange', onVisible)
    window.addEventListener('online', onOnline)
    return () => {
      document.removeEventListener('visibilitychange', onVisible)
      window.removeEventListener('online', onOnline)
    }
  }, [refresh])

  const login = useCallback(async (username: string, password: string, expectedRole?: string): Promise<Role> => {
    setError('')
    const res = await api.login(username, password)
    const u = res.user ?? (await api.me())
    const role = (res.role ?? u.role) as Role
    if (expectedRole && String(role).toLowerCase() !== expectedRole.toLowerCase()) {
      // Wrong side chosen on the login page: revoke this session and fail
      // without entering the dashboard, so the login page can explain.
      try {
        await fetch('/api/v1/auth/logout', {
          method: 'POST',
          headers: { Authorization: `Bearer ${res.access_token}` },
          keepalive: true,
        })
      } catch {
        // Best effort only.
      }
      clearToken()
      setTokenState(null)
      setUser(null)
      setLoading(false)
      throw new Error(
        expectedRole.toLowerCase() === 'admin'
          ? 'This is not the administrator account. Choose “Faculty” above, or sign in with the administrator account.'
          : 'This is the administrator account. Choose “Administrator” above.',
      )
    }
    setToken(res.access_token)
    setTokenState(res.access_token)
    setUser({ ...u, role })
    setError('')
    setLoading(false)
    return role
  }, [])

  /** Revoke and forget the current session without navigating (used when
   * the login role choice does not match the account). */
  const discardSession = useCallback(async () => {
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
      // Best effort only.
    } finally {
      clearToken()
      setTokenState(null)
      setUser(null)
      setError('')
      setLoading(false)
    }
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

  const value = useMemo(() => ({ user, token, loading, error, login, logout, discardSession, refresh }), [user, token, loading, error, login, logout, discardSession, refresh])
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export function useAuth(): AuthState {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth must be used within AuthProvider')
  return ctx
}
