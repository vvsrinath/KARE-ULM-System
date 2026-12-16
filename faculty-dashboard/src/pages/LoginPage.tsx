import { useState } from 'react'
import type { FormEvent } from 'react'
import { Navigate, useLocation } from 'react-router-dom'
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
    <div className="flex min-h-screen items-center justify-center bg-[#eef1f6] p-4">
      <div className="w-full max-w-lg rounded-3xl border border-slate-200 bg-white p-6 shadow-sm sm:p-8">
        <div className="mb-6 flex justify-center">
          <img
            src="/kare-logo.png"
            alt="Kalasalingam Academy of Research and Education logo"
            className="block h-auto w-full max-w-[340px] object-contain"
          />
        </div>
        <div className="mb-6 text-center">
          <h1 className="text-lg font-semibold text-slate-900">{BRAND.system}</h1>
          <p className="mt-1 text-sm text-slate-600">{BRAND.institution}</p>
          <p className="text-xs text-slate-500">{BRAND.formerName}</p>
          <p className="mt-3 text-sm text-slate-500">Sign in to manage your laboratory.</p>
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
      </div>
    </div>
  )
}
