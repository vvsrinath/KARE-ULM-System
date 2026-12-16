import { useEffect, useState } from 'react'
import { api, listItems } from '../services/api'
import type { Session } from '../types/api'
import { PageHeader } from '../components/PageHeader'
import { ErrorBanner } from '../components/ErrorBanner'

export function ReportsPage() {
  const [sessions, setSessions] = useState<Session[]>([])
  const [sessionId, setSessionId] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState('')

  useEffect(() => {
    api.get<unknown>('/api/operations/sessions')
      .then((data) => setSessions(listItems<Session>(data)))
      .catch((e: unknown) => setError(e instanceof Error ? e.message : 'Failed to load sessions'))
  }, [])

  const download = async (kind: 'attendance.csv' | 'attendance.pdf' | 'devices.xlsx', filename: string) => {
    setBusy(kind)
    setError('')
    try {
      const query = kind.startsWith('attendance') && sessionId ? `?session_id=${sessionId}` : ''
      await api.download(`/api/reports/${kind}${query}`, filename)
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Report download failed')
    } finally {
      setBusy('')
    }
  }

  return (
    <div className="space-y-4">
      <PageHeader title="Reports" subtitle="Generate attendance and device reports from real local database records." />
      <ErrorBanner message={error} />

      <div className="bg-white border border-slate-200 rounded-xl p-4 space-y-4">
        <div>
          <label className="block text-sm max-w-xl">
            <span className="text-slate-700">Attendance report session filter</span>
            <select className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 bg-white" value={sessionId} onChange={(e) => setSessionId(e.target.value)}>
              <option value="">All sessions</option>
              {sessions.map((s) => <option key={s.id} value={s.id}>#{s.id} {s.title} ({s.status})</option>)}
            </select>
          </label>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
          <div className="border border-slate-200 rounded-lg p-4">
            <h3 className="font-medium text-slate-900">Attendance CSV</h3>
            <p className="text-xs text-slate-500 mt-1">Spreadsheet-friendly attendance export.</p>
            <button disabled={busy !== ''} className="mt-3 px-3 py-2 rounded-lg bg-brand-900 text-white text-sm disabled:opacity-60" onClick={() => void download('attendance.csv', 'kare-ulm-attendance.csv')}>
              {busy === 'attendance.csv' ? 'Preparing...' : 'Download CSV'}
            </button>
          </div>
          <div className="border border-slate-200 rounded-lg p-4">
            <h3 className="font-medium text-slate-900">Attendance PDF</h3>
            <p className="text-xs text-slate-500 mt-1">Printable attendance report with KARE ULM branding.</p>
            <button disabled={busy !== ''} className="mt-3 px-3 py-2 rounded-lg bg-brand-900 text-white text-sm disabled:opacity-60" onClick={() => void download('attendance.pdf', 'kare-ulm-attendance.pdf')}>
              {busy === 'attendance.pdf' ? 'Preparing...' : 'Download PDF'}
            </button>
          </div>
          <div className="border border-slate-200 rounded-lg p-4">
            <h3 className="font-medium text-slate-900">Devices XLSX</h3>
            <p className="text-xs text-slate-500 mt-1">Enrolled devices and lab computers workbook.</p>
            <button disabled={busy !== ''} className="mt-3 px-3 py-2 rounded-lg bg-brand-900 text-white text-sm disabled:opacity-60" onClick={() => void download('devices.xlsx', 'kare-ulm-devices.xlsx')}>
              {busy === 'devices.xlsx' ? 'Preparing...' : 'Download XLSX'}
            </button>
          </div>
        </div>
        <p className="text-xs text-slate-500">Reports are generated on the local faculty server. No data leaves the lab LAN.</p>
      </div>
    </div>
  )
}
