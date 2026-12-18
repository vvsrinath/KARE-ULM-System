import { useCallback, useEffect, useState } from 'react'
import { api, listItems, setToken } from '../services/api'
import type { BackupRecord, Health, SemesterArchiveInfo, SemesterStatus } from '../types/api'
import { PageHeader } from '../components/PageHeader'
import { ErrorBanner } from '../components/ErrorBanner'
import { DataTable } from '../components/DataTable'
import { StatusBadge } from '../components/StatusBadge'
import { useAuth } from '../context/AuthContext'
import { BRAND } from '../branding'
import { formatDateTimeIST } from '../utils/datetime'

export function SettingsPage() {
  const { user } = useAuth()
  const isAdmin = user?.role === 'admin'
  const [health, setHealth] = useState<Health | null>(null)
  const [backups, setBackups] = useState<BackupRecord[]>([])
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')
  const [loading, setLoading] = useState(true)
  const [busy, setBusy] = useState(false)
  const [semester, setSemester] = useState<SemesterStatus | null>(null)
  const [archives, setArchives] = useState<SemesterArchiveInfo[]>([])
  const [semesterBusy, setSemesterBusy] = useState(false)
  const [pwCurrent, setPwCurrent] = useState('')
  const [pwNew, setPwNew] = useState('')
  const [pwConfirm, setPwConfirm] = useState('')
  const [pwShow, setPwShow] = useState(false)
  const [pwBusy, setPwBusy] = useState(false)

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
    api.semesterStatus().then(setSemester).catch(() => setSemester(null))
    if (isAdmin) {
      api.get<{ items: SemesterArchiveInfo[] }>('/api/v1/semester/archives')
        .then((d) => setArchives(d.items ?? []))
        .catch(() => setArchives([]))
    }
  }, [loadBackups, isAdmin])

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

  const changeOwnPassword = async (e: React.FormEvent) => {
    e.preventDefault()
    setError(''); setMessage('')
    if (pwNew.length < 8) { setError('New password must be at least 8 characters.'); return }
    if (pwNew !== pwConfirm) { setError('The two new passwords do not match.'); return }
    setPwBusy(true)
    try {
      const res = await api.post<{ access_token: string }>('/api/v1/auth/change-password', {
        current_password: pwCurrent,
        new_password: pwNew,
      })
      setToken(res.access_token)
      setPwCurrent(''); setPwNew(''); setPwConfirm('')
      setMessage('Your password has been changed. Other signed-in sessions were signed out.')
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Password change failed')
    } finally {
      setPwBusy(false)
    }
  }

  const archiveSemester = async () => {
    setSemesterBusy(true)
    setError('')
    setMessage('')
    try {
      const res = await api.post<{ archive_path: string }>('/api/v1/semester/archive', {})
      setMessage(`Semester archived to ${res.archive_path}`)
      setSemester(await api.semesterStatus())
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Semester archive failed')
    } finally {
      setSemesterBusy(false)
    }
  }

  const archiveAndReset = async () => {
    if (!window.confirm('Archive this semester to its local folder and start a fresh semester? Old data stays saved in the archive folder. You will be signed out.')) return
    setSemesterBusy(true)
    setError('')
    setMessage('')
    try {
      const res = await api.post<{ archive_path: string }>('/api/v1/semester/archive-and-reset', {})
      setMessage(`Archived to ${res.archive_path}. New semester started — signing you out…`)
      window.setTimeout(() => window.location.replace('/login'), 1200)
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Archive and reset failed')
    } finally {
      setSemesterBusy(false)
    }
  }

  const applyRestore = async () => {
    if (!window.confirm('Apply the staged restore now? The faculty server will restart, the restored database will be used, and the current database is kept as a safe copy. You will need to sign in again.')) return
    setBusy(true)
    setError('')
    setMessage('')
    try {
      const res = await api.post<{ message: string }>('/api/v1/admin/apply-restore', {})
      setMessage(`${res.message} This page will reconnect automatically.`)
    } catch (e) {
      setError(e instanceof Error ? e.message : 'No staged restore is waiting. Use “Prepare restore” on a backup first.')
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
          </dl>
        </div>

        <div className="bg-white border border-slate-200 rounded-xl p-4">
          <h3 className="font-semibold text-slate-900 mb-3">Local Server</h3>
          <dl className="text-sm space-y-1">
            <div className="flex gap-2"><dt className="text-slate-500 w-28">Software</dt><dd>{BRAND.shortName}</dd></div>
            <div className="flex gap-2"><dt className="text-slate-500 w-28">Lab ID</dt><dd>{health?.lab_id ?? '—'}</dd></div>
            <div className="flex gap-2"><dt className="text-slate-500 w-28">Status</dt><dd>{health?.status ?? '—'}</dd></div>
            <div className="flex gap-2"><dt className="text-slate-500 w-28">Database</dt><dd>{health ? (health.database.connected ? 'SQLite connected' : 'Disconnected') : '—'}</dd></div>
          </dl>
        </div>
      </div>

      <form onSubmit={changeOwnPassword} className="rounded-xl border border-slate-200 bg-white p-4">
        <h3 className="font-semibold text-slate-900 mb-1">Change your password</h3>
        <p className="text-xs text-slate-500 mb-3">For your own account ({user?.username}). Other devices signed in with your account will be signed out.</p>
        <div className="grid grid-cols-1 gap-3 md:grid-cols-3">
          <label className="text-sm"><span className="text-slate-700">Current password</span><input type={pwShow ? 'text' : 'password'} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2" value={pwCurrent} onChange={(e) => setPwCurrent(e.target.value)} required autoComplete="current-password" /></label>
          <label className="text-sm"><span className="text-slate-700">New password</span><input type={pwShow ? 'text' : 'password'} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2" value={pwNew} onChange={(e) => setPwNew(e.target.value)} required minLength={8} autoComplete="new-password" /></label>
          <label className="text-sm"><span className="text-slate-700">Confirm new password</span><input type={pwShow ? 'text' : 'password'} className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2" value={pwConfirm} onChange={(e) => setPwConfirm(e.target.value)} required autoComplete="new-password" /></label>
        </div>
        <div className="mt-3 flex items-center gap-3">
          <button disabled={pwBusy} className="rounded-lg bg-brand-900 px-4 py-2 text-sm text-white disabled:opacity-60">{pwBusy ? 'Changing…' : 'Change password'}</button>
          <label className="flex items-center gap-2 text-sm text-slate-600"><input type="checkbox" checked={pwShow} onChange={(e) => setPwShow(e.target.checked)} /> Show passwords</label>
        </div>
      </form>

      <div className="rounded-xl border border-slate-200 bg-white p-4">
        <div className="flex flex-wrap items-center justify-between gap-2 mb-3">
          <div>
            <h3 className="font-semibold text-slate-900">Semester &amp; Archive</h3>
            <p className="text-xs text-slate-500">
              Each software build runs one 6-month semester. At expiry student work stops, the semester
              auto-archives to its local folder, and the administrator starts the new semester here
              (or installs the new semester software build).
            </p>
          </div>
        </div>
        {semester ? (
          <dl className="text-sm space-y-1 mb-3">
            <div className="flex gap-2"><dt className="text-slate-500 w-40">Build</dt><dd>{semester.build_id} · v{semester.product_version}</dd></div>
            <div className="flex gap-2"><dt className="text-slate-500 w-40">Status</dt><dd>{semester.locked ? 'Locked (semester ended)' : 'Active'}</dd></div>
            <div className="flex gap-2"><dt className="text-slate-500 w-40">Started</dt><dd>{formatDateTimeIST(semester.started_at)}</dd></div>
            <div className="flex gap-2"><dt className="text-slate-500 w-40">Ends</dt><dd>{formatDateTimeIST(semester.expires_at)} ({semester.days_remaining} days remaining)</dd></div>
            <div className="flex gap-2"><dt className="text-slate-500 w-40">Archive folder</dt><dd className="break-all">{semester.archive_path ?? 'Not archived yet'}</dd></div>
          </dl>
        ) : (
          <p className="text-sm text-slate-500 mb-3">Loading semester status…</p>
        )}
        {isAdmin && (
          <div className="flex flex-wrap gap-2 mb-3">
            <button disabled={semesterBusy} className="px-3 py-2 rounded-lg border border-slate-300 text-sm disabled:opacity-60" onClick={() => void archiveSemester()}>
              {semesterBusy ? 'Working…' : 'Archive semester now'}
            </button>
            <button disabled={semesterBusy} className="px-3 py-2 rounded-lg bg-brand-900 text-white text-sm disabled:opacity-60" onClick={() => void archiveAndReset()}>
              Archive &amp; start new semester
            </button>
          </div>
        )}
        {archives.length > 0 && (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead><tr className="text-slate-500 border-b border-slate-200"><th className="py-1 pr-3">Archived semester</th><th className="py-1 pr-3">Files</th><th className="py-1">Folder</th></tr></thead>
              <tbody>
                {archives.map((a) => (
                  <tr key={a.folder} className="border-b border-slate-100">
                    <td className="py-1 pr-3">{a.cycle_id ?? a.folder}<br /><span className="text-xs text-slate-400">{a.archived_at ? formatDateTimeIST(a.archived_at) : ''}</span></td>
                    <td className="py-1 pr-3">{a.files.length}</td>
                    <td className="py-1 break-all text-xs">{a.path}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {isAdmin ? (
        <div className="bg-white border border-slate-200 rounded-xl p-4">
          <div className="flex flex-wrap items-center justify-between gap-2 mb-3">
            <div>
              <h3 className="font-semibold text-slate-900">Backups</h3>
              <p className="text-xs text-slate-500">Backups are saved safely on this faculty PC. Download a backup any time. Preparing a restore does not change the live data.</p>
            </div>
            <div className="flex gap-2">
              <button disabled={busy} className="px-4 py-2 rounded-lg bg-brand-900 text-white text-sm disabled:opacity-60" onClick={() => void createBackup()}>
                {busy ? 'Working...' : 'Create Backup Now'}
              </button>
              <button disabled={busy} className="px-4 py-2 rounded-lg border border-amber-300 bg-amber-50 text-sm text-amber-900 disabled:opacity-60" onClick={() => void applyRestore()}>
                Apply staged restore &amp; restart
              </button>
            </div>
          </div>
          {loading ? <p className="text-sm text-slate-500">Loading backups...</p> : (
            <DataTable<BackupRecord>
              rows={backups}
              rowKey={(r, i) => String(r.id ?? i)}
              columns={[
                { key: 'filename', header: 'Filename' },
                { key: 'size_bytes', header: 'Size (bytes)' },
                { key: 'created_by', header: 'Created By', render: (r) => String(r.created_by ?? '—') },
                { key: 'status', header: 'Status', render: (r) => <StatusBadge value={r.status} /> },
                { key: 'created_at', header: 'Date (IST)', render: (r) => formatDateTimeIST(r.created_at) },
                { key: 'notes', header: 'Notes', render: (r) => String(r.notes ?? '—') },
                { key: 'actions', header: 'Actions', render: (r) => (
                  <div className="flex gap-2">
                    <button className="px-2 py-1 rounded border border-slate-300 text-xs" onClick={() => void download(r)}>Download</button>
                    <button className="px-2 py-1 rounded border border-amber-300 text-amber-800 text-xs" onClick={() => void restore(r)}>Prepare restore</button>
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
