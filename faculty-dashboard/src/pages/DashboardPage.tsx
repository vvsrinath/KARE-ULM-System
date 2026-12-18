import { useEffect, useState } from 'react'
import { BRAND } from '../branding'
import { greetingIST, todayISTLong } from '../utils/datetime'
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
    const loadOverview = () => {
      api.get<MonitoringOverview>('/api/operations/monitoring/overview')
        .then((o) => { setOverview(o); setOverviewError('') })
        .catch((e: unknown) => setOverviewError(e instanceof Error ? e.message : 'Failed to load monitoring overview'))
    }
    loadOverview()
    api.semesterStatus()
      .then(setSemester)
      .catch(() => setSemester(null))
    const timer = window.setInterval(loadOverview, 15000)
    return () => window.clearInterval(timer)
  }, [user])

  const cards = [
    { label: 'Software', value: BRAND.shortName },
    { label: 'Backend Status', value: health ? health.status.toUpperCase() : healthError ? 'UNAVAILABLE' : 'Loading...' },
    { label: 'Database', value: health ? (health.database.connected ? 'Connected (SQLite)' : 'Disconnected') : '—' },
    { label: 'Lab ID', value: health?.lab_id ?? '—' },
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
      <div>
        <h2 className="text-2xl font-semibold tracking-tight text-slate-900">
          {greetingIST()}, {(user?.full_name || user?.username || '').split(' ')[0]}
        </h2>
        <p className="mt-1 text-sm text-slate-500">Here is your laboratory at a glance for {todayISTLong()}.</p>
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
          <span className="text-xs text-slate-500">Updated automatically</span>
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

      <div className="bg-white border border-slate-200 rounded-xl p-6">
        <h3 className="text-lg font-semibold">Server status</h3>
        {healthError && <div className="mt-3"><ErrorBanner message="Server is not responding right now. It will reconnect automatically." /></div>}
        {health && (
          <p className="mt-2 text-sm text-slate-600">
            The faculty server on this PC is {health.database.connected ? 'connected and working' : 'not connected to its database'}.
            Student PCs connect to it automatically over the lab network.
          </p>
        )}
        {!health && !healthError && <p className="mt-3 text-slate-500 text-sm">Connecting…</p>}
        {overviewError && <p className="mt-3 text-sm text-slate-500">Live computer counts are not available right now. Please refresh in a moment.</p>}
      </div>
    </div>
  )
}
