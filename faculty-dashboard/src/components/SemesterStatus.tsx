import { useCallback, useEffect, useState } from 'react'
import { api } from '../services/api'
import type { SemesterStatus } from '../types/api'
import { ErrorBanner } from './ErrorBanner'

function formatDate(iso: string | undefined): string {
  if (!iso) return '—'
  const d = new Date(iso)
  return Number.isNaN(d.getTime()) ? iso : d.toLocaleString()
}

export function useSemesterStatus(pollMs = 30000) {
  const [status, setStatus] = useState<SemesterStatus | null>(null)
  const [error, setError] = useState('')

  const refresh = useCallback(async () => {
    try {
      const next = await api.semesterStatus()
      setStatus(next)
      setError('')
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Could not load semester status')
    }
  }, [])

  useEffect(() => {
    void refresh()
    const timer = window.setInterval(() => void refresh(), pollMs)
    return () => window.clearInterval(timer)
  }, [refresh, pollMs])

  return { status, error, refresh }
}

export function SemesterBanner({ status }: { status: SemesterStatus | null }) {
  if (!status) return null
  const urgent = status.days_remaining <= 30
  const color = status.locked ? 'bg-red-600' : urgent ? 'bg-amber-500' : 'bg-brand-900'
  return (
    <div className="bg-white border border-slate-200 rounded-xl p-4">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2">
        <p className="text-sm text-slate-700">
          <span className="font-semibold text-slate-900">Semester build {status.build_id}</span>
          {' · '}Ends {formatDate(status.expires_at)}
        </p>
        <p className={`text-sm font-semibold ${status.locked ? 'text-red-700' : urgent ? 'text-amber-700' : 'text-slate-900'}`}>
          {status.locked
            ? 'Semester expired — software locked'
            : `${status.days_remaining} day${status.days_remaining === 1 ? '' : 's'} remaining of 6 months`}
        </p>
      </div>
      <div className="mt-3 h-2.5 rounded-full bg-slate-200 overflow-hidden" aria-label="Semester progress">
        <div className={`h-full ${color}`} style={{ width: `${Math.min(100, Math.max(0, status.progress_percent))}%` }} />
      </div>
      <p className="mt-1 text-xs text-slate-500">
        {status.progress_percent.toFixed(1)}% of the 6-month semester elapsed. At expiry this build stops,
        the semester is archived to its local folder, and the new semester software takes over.
      </p>
    </div>
  )
}

export function SemesterLockedScreen({ status, isAdmin }: { status: SemesterStatus; isAdmin: boolean }) {
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')

  const archiveAndReset = async () => {
    if (!window.confirm('Archive this semester to its local folder and start a fresh semester? The old data stays saved in the archive folder. You will be signed out and can sign in again.')) return
    setBusy(true)
    setError('')
    setMessage('')
    try {
      const res = await api.post<{ archive_path: string; new_cycle_id: string }>(
        '/api/v1/semester/archive-and-reset',
        {},
      )
      setMessage(`Semester archived to ${res.archive_path}. New semester ${res.new_cycle_id} started. Signing you out…`)
      window.setTimeout(() => window.location.assign('/login'), 1200)
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Archive and reset failed')
    } finally {
      setBusy(false)
    }
  }

  const downloadAttendance = async () => {
    setError('')
    try {
      await api.download('/api/reports/attendance.csv', 'kare-ulm-attendance-archive.csv')
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Download failed')
    }
  }

  return (
    <div className="space-y-4">
      <div className="rounded-xl border border-red-200 bg-red-50 p-6">
        <p className="text-xs font-semibold uppercase tracking-widest text-red-700">Semester ended</p>
        <h2 className="mt-1 text-xl font-semibold text-slate-900">This semester software build has stopped</h2>
        <p className="mt-2 text-sm text-slate-700">
          Build <span className="font-medium">{status.build_id}</span> ended on {formatDate(status.expires_at)}.
          Student PCs can no longer log in or mark attendance. This old build is finished — please install the
          new semester KARE ULM software, or an administrator can archive the semester here and start fresh.
        </p>
        {status.archived_at && (
          <p className="mt-2 text-sm text-emerald-800">
            Automatic archive completed on {formatDate(status.archived_at)}. The old semester is saved in its
            local archive folder (see Settings &amp; Backups).
          </p>
        )}
      </div>

      <ErrorBanner message={error} />
      {message && (
        <div className="rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-800">{message}</div>
      )}

      <div className="flex flex-wrap gap-2">
        {isAdmin && (
          <button
            disabled={busy}
            className="px-4 py-2.5 rounded-lg bg-brand-900 text-white text-sm font-medium disabled:opacity-60"
            onClick={() => void archiveAndReset()}
          >
            {busy ? 'Archiving…' : 'Archive semester & start new semester'}
          </button>
        )}
        <button
          className="px-4 py-2.5 rounded-lg border border-slate-300 bg-white text-sm text-slate-700"
          onClick={() => void downloadAttendance()}
        >
          Download attendance export
        </button>
        <a
          href="/settings"
          className="px-4 py-2.5 rounded-lg border border-slate-300 bg-white text-sm text-slate-700"
        >
          Settings &amp; Backups
        </a>
        <a href="/help" className="px-4 py-2.5 rounded-lg border border-slate-300 bg-white text-sm text-slate-700">
          Help
        </a>
      </div>

      {!isAdmin && (
        <p className="text-sm text-slate-600">
          Only an administrator can start the new semester. Please contact the lab administrator
          (Support Contact in Help).
        </p>
      )}
    </div>
  )
}
