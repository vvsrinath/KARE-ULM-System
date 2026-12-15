import { useEffect, useState } from 'react'
import { Brand } from '../components/Brand'
import { BRAND } from '../branding'

type Health = {
  status: string
  service: string
  software_name?: string
  short_name?: string
  institution?: string
  former_institution?: string
  system_name?: string
  environment: string
  lab_id: string
  database: { connected: boolean; engine: string }
}

export function DashboardPage() {
  const [health, setHealth] = useState<Health | null>(null)
  const [error, setError] = useState<string>('')

  useEffect(() => {
    fetch('/api/health')
      .then(async (r) => {
        if (!r.ok) throw new Error(`Health check failed (${r.status})`)
        return r.json()
      })
      .then(setHealth)
      .catch((e) => setError(e.message || 'Failed to load health status'))
  }, [])

  const cards = [
    { label: 'Software', value: BRAND.shortName },
    { label: 'Backend Status', value: health ? health.status.toUpperCase() : error ? 'UNAVAILABLE' : 'Loading...' },
    { label: 'Database', value: health ? (health.database.connected ? 'Connected (SQLite)' : 'Disconnected') : '—' },
    { label: 'Lab ID', value: health?.lab_id ?? '—' },
    { label: 'Environment', value: health?.environment ?? '—' },
  ]

  return (
    <div className="space-y-6">
      <Brand variant="page" />

      <div>
        <p className="text-xs font-semibold uppercase tracking-widest text-brand-800">{BRAND.shortName}</p>
        <h2 className="text-xl font-semibold text-slate-900 mt-1">Faculty Dashboard - Live System Health</h2>
        <p className="text-xs text-slate-500 mt-1">{BRAND.fullName}</p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-5 gap-4">
        {cards.map((c) => (
          <div key={c.label} className="bg-white border border-slate-200 rounded-xl p-5">
            <p className="text-sm text-slate-500">{c.label}</p>
            <p className="text-xl font-semibold mt-2 text-slate-900">{c.value}</p>
          </div>
        ))}
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-2 gap-4">
        <div className="bg-white border border-slate-200 rounded-xl p-6">
          <h3 className="text-lg font-semibold">System Status</h3>
          {error && (
            <p className="mt-3 text-red-700 bg-red-50 border border-red-200 rounded-lg p-3 text-sm">{error}</p>
          )}
          {health && (
            <pre className="mt-3 text-sm bg-slate-50 border border-slate-200 rounded-lg p-4 overflow-auto">
              {JSON.stringify(health, null, 2)}
            </pre>
          )}
          {!health && !error && <p className="mt-3 text-slate-500 text-sm">Loading backend health...</p>}
        </div>
        <div className="bg-white border border-slate-200 rounded-xl p-6">
          <h3 className="text-lg font-semibold">Phase 1 Foundation</h3>
          <ul className="mt-3 space-y-2 text-sm text-slate-700 list-disc pl-5">
            <li>FastAPI backend with health endpoint</li>
            <li>SQLite + SQLAlchemy configured (WAL, foreign keys)</li>
            <li>Alembic migrations initialized (initial foundation migration)</li>
            <li>React + TypeScript + Vite + Tailwind dashboard shell</li>
            <li>Official KARE / former KLU / ULM branding in UI, API, and docs</li>
            <li>Installable student client foundation with enrollment/heartbeat API</li>
            <li>Automated backend and student-client tests (pytest)</li>
          </ul>
          <p className="mt-4 text-sm text-amber-800 bg-amber-50 border border-amber-200 rounded-lg p-3">
            Modules like students, sessions, attendance, monitoring, exams are not implemented yet. They will be built in
            later phases.
          </p>
        </div>
      </div>
    </div>
  )
}
