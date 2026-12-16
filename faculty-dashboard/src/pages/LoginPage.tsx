import { useState } from 'react'
import type { FormEvent } from 'react'
import { Navigate, useLocation } from 'react-router-dom'
import { Brand } from '../components/Brand'
import { BRAND } from '../branding'
import { useAuth } from '../context/AuthContext'
import { ErrorBanner } from '../components/ErrorBanner'

export function LoginPage() {
  const { user, login } = useAuth()
  const location = useLocation()
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  if (user) {
    const from = (location.state as { from?: string } | null)?.from ?? '/'
    return <Navigate to={from} replace />
  }

  const onSubmit = async (e: FormEvent) => {
    e.preventDefault()
    setBusy(true)
    setError('')
    try {
      await login(username.trim(), password)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Sign-in failed. Check your credentials and server connection.')
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="min-h-screen bg-slate-100 flex items-center justify-center p-4">
      <div className="w-full max-w-lg bg-white border border-slate-200 rounded-2xl shadow-sm p-6 sm:p-8">
        <div className="flex justify-center mb-5">
          <div className="rounded-xl border border-slate-200 bg-white p-3">
            <img src="/kare-logo.png" alt="Kalasalingam Academy of Research and Education logo" className="h-16 w-auto object-contain" />
          </div>
        </div>
        <div className="text-center mb-6">
          <p className="text-xs font-semibold uppercase tracking-widest text-brand-800">{BRAND.institution}</p>
          <p className="text-xs text-slate-500 mt-1">{BRAND.formerName}</p>
          <h1 className="text-xl font-semibold text-slate-900 mt-3">{BRAND.system}</h1>
          <p className="text-sm text-slate-600 mt-2">Sign in with your KARE ULM account to manage laboratory operations.</p>
        </div>

        <ErrorBanner message={error} />

        <form className="mt-4 space-y-4" onSubmit={onSubmit}>
          <label className="block text-sm">
            <span className="text-slate-700">Username</span>
            <input
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2"
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              autoComplete="username"
              required
              placeholder="Enter username"
            />
          </label>
          <label className="block text-sm">
            <span className="text-slate-700">Password</span>
            <input
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2"
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              autoComplete="current-password"
              required
              placeholder="Enter password"
            />
          </label>
          <button disabled={busy} className="w-full rounded-lg bg-brand-900 text-white py-2.5 font-medium disabled:opacity-60">
            {busy ? 'Signing in...' : 'Sign in'}
          </button>
        </form>

        <p className="mt-5 text-xs text-slate-500 text-center">
          Use the account provisioned by your KARE ULM administrator. This system is for authorized laboratory staff only.
        </p>
        <div className="mt-6 pt-4 border-t border-slate-200">
          <Brand variant="page" />
        </div>
      </div>
    </div>
  )
}
