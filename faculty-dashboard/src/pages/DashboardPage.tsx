import { useEffect, useState } from 'react'
import { Brand } from '../components/Brand'
import { BRAND } from '../branding'
import { api } from '../services/api'
import type { Health, MonitoringOverview, SemesterStatus } from '../types/api'
import { ErrorBanner } from '../components/ErrorBanner'
import { useAuth } from '../context/AuthContext'

export function DashboardPage() {
  const { user } = useAuth()
  const [health, setHealth] = useState<Health | null>(null)
  const [healthError, setHealthError] = useState('')
  const [overview, setOverview] = useState<MonitoringOverview | null>(null)
  const [overviewError, setOverviewError] = useState('')
  const [semester, setSemester] = useState<SemesterStatus | null>(null)

  useEffect(() => {
    fetch('/api/v1/health')
      .then(async (r) => {
        if (!r.ok) throw new Error(`Health check failed (${r.status})`)
        return r.json() as Promise<Health>
      })
      .then(setHealth)
      .catch((e: unknown) => setHealthError(e instanceof Error ? e.message : 'Failed to load health status'))
  }, [])

  useEffect(() => {
    if (!user) return
    api.get<MonitoringOverview>('/api/operations/monitoring/overview')
      .then(setOverview)
      .catch((e: unknown) => setOverviewError(e instanceof Error ? e.message : 'Failed to load monitoring overview'))
    api.semesterStatus()
      .then(setSemester)
      .catch(() => setSemester(null))
  }, [user])

  const cards = [
    { label: 'Software', value: BRAND.shortName },
    { label: 'Backend Status', value: health ? health.status.toUpperCase() : healthError ? 'UNAVAILABLE' : 'Loading...' },
    { label: 'Database', value: health ? (health.database.connected ? 'Connected (SQLite)' : 'Disconnected') : '—' },
    { label: 'Lab ID', value: health?.lab_id ?? '—' },
    { label: 'Environment', value: health?.environment ?? '—' },
    ...(semester
      ? [{
          label: 'Semester remaining',
          value: semester.locked ? 'Expired' : `${semester.days_remaining} days (${semester.progress_percent.toFixed(0)}% elapsed)`,
        }]
      : []),
  ]

  const overviewCards: { label: string; value: string | number }[] = overview ? [
    { label: 'Total Computers', value: overview.total_computers ?? '—' },
    { label: 'Online', value: overview.online ?? '—' },
    { label: 'Offline', value: overview.offline ?? '—' },
    { label: 'Active Sessions', value: overview.active_sessions ?? '—' },
    { label: 'Active Allocations', value: overview.active_allocations ?? '—' },
    { label: 'Pending Devices', value: overview.pending_devices ?? '—' },
  ] : []

  return (
    <div className="space-y-6">
      <Brand variant="page" />

      <div>
        <p className="text-xs font-semibold uppercase tracking-widest text-brand-800">{BRAND.shortName}</p>
        <h2 className="text-xl font-semibold text-slate-900 mt-1">Faculty Dashboard</h2>
        <p className="text-xs text-slate-500 mt-1">{BRAND.fullName}</p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-5 gap-4">
        {cards.map((c) => (
          <div key={c.label} className="bg-white border border-slate-200 rounded-xl p-5">
            <p className="text-sm text-slate-500">{c.label}</p>
            <p className="text-xl font-semibold mt-2 text-slate-900">{String(c.value)}</p>
          </div>
        ))}
      </div>

      <div className="bg-white border border-slate-200 rounded-xl p-6">
        <div className="flex items-center justify-between gap-3">
          <h3 className="text-lg font-semibold">Lab Monitoring Overview</h3>
          <span className="text-xs text-slate-500">Source: /api/operations/monitoring/overview</span>
        </div>
        {overviewError && <div className="mt-3"><ErrorBanner message={overviewError} /></div>}
        {!overview && !overviewError && <p className="mt-3 text-sm text-slate-500">Loading monitoring overview...</p>}
        {overview && (
          <div className="mt-4 grid grid-cols-2 md:grid-cols-3 xl:grid-cols-6 gap-3">
            {overviewCards.map((c) => (
              <div key={c.label} className="rounded-lg border border-slate-200 bg-slate-50 p-4">
                <p className="text-xs text-slate-500">{c.label}</p>
                <p className="text-2xl font-semibold text-slate-900 mt-1">{String(c.value)}</p>
              </div>
            ))}
          </div>
        )}
        {overview && overviewCards.length === 0 && (
          <p className="mt-3 text-sm text-slate-500">Overview endpoint returned no known counters. Raw response shown below.</p>
        )}
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-2 gap-4">
        <div className="bg-white border border-slate-200 rounded-xl p-6">
          <h3 className="text-lg font-semibold">System Status</h3>
          {healthError && <div className="mt-3"><ErrorBanner message={healthError} /></div>}
          {health && (
            <pre className="mt-3 text-sm bg-slate-50 border border-slate-200 rounded-lg p-4 overflow-auto">
              {JSON.stringify(health, null, 2)}
            </pre>
          )}
          {!health && !healthError && <p className="mt-3 text-slate-500 text-sm">Loading backend health...</p>}
        </div>
        <div className="bg-white border border-slate-200 rounded-xl p-6">
          <h3 className="text-lg font-semibold">Monitoring Payload</h3>
          {overview && (
            <pre className="mt-3 text-sm bg-slate-50 border border-slate-200 rounded-lg p-4 overflow-auto">
              {JSON.stringify(overview, null, 2)}
            </pre>
          )}
          {!overview && !overviewError && <p className="mt-3 text-slate-500 text-sm">Waiting for monitoring data...</p>}
          {overviewError && <p className="mt-3 text-sm text-slate-500">Monitoring data is unavailable. The health status above is still real.</p>}
        </div>
      </div>
    </div>
  )
}
