import { useState } from 'react'
import type { FormEvent } from 'react'
import { Navigate, useLocation } from 'react-router-dom'
import { BRAND } from '../branding'
import { useAuth } from '../context/AuthContext'
import { ErrorBanner } from '../components/ErrorBanner'

type LoginRole = 'admin' | 'faculty'

function EyeIcon({ hidden }: { hidden: boolean }) {
  return (
    <svg
      width="20"
      height="20"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.8"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      <path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7-10-7-10-7Z" />
      <circle cx="12" cy="12" r="3" />
      {hidden && <line x1="4" y1="4" x2="20" y2="20" />}
    </svg>
  )
}

export function LoginPage() {
  const { user, login } = useAuth()
  const location = useLocation()
  // Administrator is the default choice on this device.
  const [roleChoice, setRoleChoice] = useState<LoginRole>('admin')
  const [username, setUsername] = useState('admin')
  const [password, setPassword] = useState('')
  const [showPassword, setShowPassword] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  if (user) {
    const from = (location.state as { from?: string } | null)?.from ?? '/'
    return <Navigate to={from} replace />
  }

  const chooseRole = (role: LoginRole) => {
    setRoleChoice(role)
    setError('')
    if (role === 'admin') {
      setUsername('admin')
    } else if (username === 'admin') {
      setUsername('')
    }
  }

  const onSubmit = async (e: FormEvent) => {
    e.preventDefault()
    setBusy(true)
    setError('')
    try {
      await login(username.trim(), password, roleChoice)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Sign-in failed. Check your credentials and server connection.')
    } finally {
      setBusy(false)
    }
  }

  const roleButton = (role: LoginRole, label: string, hint: string) => {
    const active = roleChoice === role
    return (
      <button
        key={role}
        type="button"
        aria-pressed={active}
        onClick={() => chooseRole(role)}
        className={`flex-1 rounded-2xl border px-4 py-3 text-left transition ${
          active
            ? 'border-brand-900 bg-brand-900 text-white shadow-sm'
            : 'border-slate-300 bg-white text-slate-700 hover:border-slate-400 hover:bg-slate-50'
        }`}
      >
        <span className="block text-sm font-semibold">{label}</span>
        <span className={`mt-0.5 block text-xs ${active ? 'text-blue-100' : 'text-slate-500'}`}>{hint}</span>
      </button>
    )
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

        <div className="mb-4 flex gap-2" role="group" aria-label="Who is signing in">
          {roleButton('admin', 'Administrator', 'Full access')}
          {roleButton('faculty', 'Faculty', 'Daily lab work')}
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
              placeholder={roleChoice === 'admin' ? 'Administrator username' : 'Enter your faculty username'}
            />
          </label>
          <label className="block text-sm">
            <span className="text-slate-700">Password</span>
            <span className="relative mt-1 block">
              <input
                className="w-full rounded-lg border border-slate-300 py-2 pl-3 pr-11"
                type={showPassword ? 'text' : 'password'}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                autoComplete="current-password"
                required
                placeholder="Enter password"
              />
              <button
                type="button"
                aria-label={showPassword ? 'Hide password' : 'Show password'}
                aria-pressed={showPassword}
                title={showPassword ? 'Hide password' : 'Show password'}
                onClick={() => setShowPassword((v) => !v)}
                className="absolute inset-y-0 right-0 flex w-11 items-center justify-center rounded-r-lg text-slate-500 hover:text-slate-800"
              >
                <EyeIcon hidden={showPassword} />
              </button>
            </span>
          </label>
          <button disabled={busy} className="w-full rounded-lg bg-brand-900 text-white py-2.5 font-medium disabled:opacity-60">
            {busy ? 'Signing in...' : roleChoice === 'admin' ? 'Sign in as Administrator' : 'Sign in as Faculty'}
          </button>
        </form>

        <p className="mt-5 text-xs text-slate-500 text-center">
          Use the account given by your administrator. This system is for authorized laboratory staff only.
        </p>
      </div>
    </div>
  )
}
