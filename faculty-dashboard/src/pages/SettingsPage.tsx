import { useCallback, useEffect, useState } from 'react'
import { api, listItems } from '../services/api'
import type { BackupRecord, Health } from '../types/api'
import { PageHeader } from '../components/PageHeader'
import { ErrorBanner } from '../components/ErrorBanner'
import { DataTable } from '../components/DataTable'
import { StatusBadge } from '../components/StatusBadge'
import { useAuth } from '../context/AuthContext'
import { BRAND } from '../branding'

export function SettingsPage() {
  const { user } = useAuth()
  const isAdmin = user?.role === 'admin'
  const [health, setHealth] = useState<Health | null>(null)
  const [backups, setBackups] = useState<BackupRecord[]>([])
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')
  const [loading, setLoading] = useState(true)
  const [busy, setBusy] = useState(false)

  const loadBackups = useCallback(async () => {
    if (!isAdmin) {
      setLoading(false)
      return
    }
    setError('')
    try {
      const data = await api.get<unknown>('/api/backups')
      setBackups(listItems<BackupRecord>(data))
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Failed to load backups')
    } finally {
      setLoading(false)
    }
  }, [isAdmin])

  useEffect(() => {
    fetch('/api/health')
      .then((r) => r.json() as Promise<Health>)
      .then(setHealth)
      .catch(() => setHealth(null))
    void loadBackups()
  }, [loadBackups])

  const createBackup = async () => {
    setBusy(true)
    setError('')
    setMessage('')
    try {
      const created = await api.post<BackupRecord>('/api/backups')
      setMessage(`Backup created: ${created.filename} (${created.size_bytes} bytes)`)
      await loadBackups()
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Backup failed')
    } finally {
      setBusy(false)
    }
  }

  const download = async (backup: BackupRecord) => {
    setError('')
    try {
      await api.download(`/api/backups/${backup.id}/download`, backup.filename)
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Download failed')
    }
  }

  const restore = async (backup: BackupRecord) => {
    if (!window.confirm('Stage this backup for restore? The live database is NOT overwritten. You must stop the server and replace the database file manually.')) return
    setBusy(true)
    setError('')
    setMessage('')
    try {
      const res = await api.post<{ status: string; message: string; restore_path: string }>(`/api/backups/${backup.id}/restore`)
      setMessage(`${res.status}: ${res.message} Staged file: ${res.restore_path}`)
      await loadBackups()
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Restore staging failed')
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="space-y-4">
      <PageHeader title="Settings & Backups" subtitle="System information, local database backups, and staged restore workflow." />
      <ErrorBanner message={error} />
      {message && <div className="rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-800 whitespace-pre-wrap">{message}</div>}

      <div className="grid grid-cols-1 xl:grid-cols-2 gap-4">
        <div className="bg-white border border-slate-200 rounded-xl p-4">
          <h3 className="font-semibold text-slate-900 mb-3">Signed-in Account</h3>
          <dl className="text-sm space-y-1">
            <div className="flex gap-2"><dt className="text-slate-500 w-28">Name</dt><dd>{user?.full_name}</dd></div>
            <div className="flex gap-2"><dt className="text-slate-500 w-28">Username</dt><dd>{user?.username}</dd></div>
            <div className="flex gap-2"><dt className="text-slate-500 w-28">Role</dt><dd>{user?.role}</dd></div>
            <div className="flex gap-2"><dt className="text-slate-500 w-28">User ID</dt><dd>{user?.user_id}</dd></div>
          </dl>
        </div>

        <div className="bg-white border border-slate-200 rounded-xl p-4">
          <h3 className="font-semibold text-slate-900 mb-3">Local Server</h3>
          <dl className="text-sm space-y-1">
            <div className="flex gap-2"><dt className="text-slate-500 w-28">Software</dt><dd>{BRAND.shortName}</dd></div>
            <div className="flex gap-2"><dt className="text-slate-500 w-28">Lab ID</dt><dd>{health?.lab_id ?? '—'}</dd></div>
            <div className="flex gap-2"><dt className="text-slate-500 w-28">Status</dt><dd>{health?.status ?? '—'}</dd></div>
            <div className="flex gap-2"><dt className="text-slate-500 w-28">Database</dt><dd>{health ? (health.database.connected ? 'SQLite connected' : 'Disconnected') : '—'}</dd></div>
            <div className="flex gap-2"><dt className="text-slate-500 w-28">Environment</dt><dd>{health?.environment ?? '—'}</dd></div>
          </dl>
        </div>
      </div>

      {isAdmin ? (
        <div className="bg-white border border-slate-200 rounded-xl p-4">
          <div className="flex flex-wrap items-center justify-between gap-2 mb-3">
            <div>
              <h3 className="font-semibold text-slate-900">Database Backups</h3>
              <p className="text-xs text-slate-500">SQLite online backups are stored locally in the configured backup directory. Restore only stages a .restore-pending file for manual application while the server is stopped.</p>
            </div>
            <button disabled={busy} className="px-4 py-2 rounded-lg bg-brand-900 text-white text-sm disabled:opacity-60" onClick={() => void createBackup()}>
              {busy ? 'Working...' : 'Create Backup Now'}
            </button>
          </div>
          {loading ? <p className="text-sm text-slate-500">Loading backups...</p> : (
            <DataTable<BackupRecord>
              rows={backups}
              rowKey={(r, i) => String(r.id ?? i)}
              columns={[
                { key: 'id', header: 'ID' },
                { key: 'filename', header: 'Filename' },
                { key: 'size_bytes', header: 'Size (bytes)' },
                { key: 'created_by', header: 'Created By', render: (r) => String(r.created_by ?? '—') },
                { key: 'status', header: 'Status', render: (r) => <StatusBadge value={r.status} /> },
                { key: 'created_at', header: 'Created At', render: (r) => String(r.created_at) },
                { key: 'notes', header: 'Notes', render: (r) => String(r.notes ?? '—') },
                { key: 'actions', header: 'Actions', render: (r) => (
                  <div className="flex gap-2">
                    <button className="px-2 py-1 rounded border border-slate-300 text-xs" onClick={() => void download(r)}>Download</button>
                    <button className="px-2 py-1 rounded border border-amber-300 text-amber-800 text-xs" onClick={() => void restore(r)}>Stage Restore</button>
                  </div>
                ) },
              ]}
            />
          )}
        </div>
      ) : (
        <div className="rounded-lg border border-amber-200 bg-amber-50 px-4 py-3 text-sm text-amber-800">
          Database backup and restore controls require an administrator account.
        </div>
      )}
    </div>
  )
}
