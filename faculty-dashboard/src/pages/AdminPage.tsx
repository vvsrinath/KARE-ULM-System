import { useState } from 'react'
import { api } from '../services/api'
import { PageHeader } from '../components/PageHeader'
import { ErrorBanner } from '../components/ErrorBanner'
import { useAuth } from '../context/AuthContext'

type SheetSummary = {
  faculty: {
    created: number
    updated: number
    unchanged: number
    deactivated: number
    errors: { row: number; username?: string | null; error: string }[]
    new_passwords: { username: string; password: string }[]
  } | null
  students: {
    created: number
    updated: number
    skipped: number
    deactivated: number
    errors: { row: number; register_no?: string | null; error: string }[]
  } | null
}

export function AdminPage() {
  const { user } = useAuth()
  const isAdmin = user?.role === 'admin'
  const [file, setFile] = useState<File | null>(null)
  const [deactivateMissing, setDeactivateMissing] = useState(true)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [result, setResult] = useState<SheetSummary | null>(null)
  const [resetBusy, setResetBusy] = useState(false)
  const [resetMessage, setResetMessage] = useState('')

  const download = async (path: string, filename: string) => {
    setError('')
    try {
      await api.download(path, filename)
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Download failed')
    }
  }

  const upload = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!file) return
    setBusy(true)
    setError('')
    setResult(null)
    try {
      const res = await api.upload<SheetSummary>(
        '/api/v1/admin/sheets/upload',
        file,
        'file',
        { deactivate_missing: String(deactivateMissing) },
      )
      setResult(res)
      setFile(null)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Upload failed')
    } finally {
      setBusy(false)
    }
  }

  const resetPwa = async () => {
    setError('')
    setResetMessage('Resetting this app on this device…')
    try {
      if ('serviceWorker' in navigator) {
        const registrations = await navigator.serviceWorker.getRegistrations()
        await Promise.all(registrations.map((r) => r.unregister()))
      }
      if ('caches' in window) {
        const keys = await caches.keys()
        await Promise.all(keys.map((k) => caches.delete(k)))
      }
    } catch {
      // Cache may already be gone; reload anyway for a fresh start.
    }
    window.location.reload()
  }

  const resetSoftware = async () => {
    if (!window.confirm('Reset the software? The current semester is archived to its local folder first, then the dashboard starts fresh. You will be signed out.')) return
    setResetBusy(true)
    setError('')
    setResetMessage('')
    try {
      const res = await api.post<{ archive_path: string }>('/api/v1/semester/archive-and-reset', {})
      setResetMessage(`Software reset complete. Previous semester saved in ${res.archive_path}. Signing you out…`)
      window.setTimeout(() => window.location.replace('/login'), 1500)
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Software reset failed')
    } finally {
      setResetBusy(false)
    }
  }

  const restartServer = async () => {
    if (!window.confirm('Restart the faculty server now? The dashboard will reconnect automatically in a few seconds.')) return
    setResetBusy(true)
    setError('')
    setResetMessage('')
    try {
      const res = await api.post<{ message: string }>('/api/v1/admin/restart', {})
      setResetMessage(res.message)
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Restart failed')
    } finally {
      setResetBusy(false)
    }
  }

  if (!isAdmin) {
    return (
      <div className="space-y-4">
        <PageHeader title="Admin" subtitle="This page is for the administrator only." />
        <div className="rounded-lg border border-amber-200 bg-amber-50 px-4 py-3 text-sm text-amber-800">
          Only the administrator can do these things. Please sign in with the administrator account.
        </div>
      </div>
    )
  }

  return (
    <div className="space-y-4">
      <PageHeader
        title="Admin"
        subtitle="Send the sheet to faculty and students to fill, then upload it back here in one click. The latest sheet is followed."
      />
      <ErrorBanner message={error} />

      <div className="bg-white border border-slate-200 rounded-xl p-4">
        <h3 className="font-semibold text-slate-900 mb-2">1. Download the sheet</h3>
        <p className="text-sm text-slate-600 mb-3">
          Send this Excel file to faculty and students. Each person fills only their own row and sends it back to you.
        </p>
        <div className="flex flex-wrap gap-2">
          <button
            className="px-4 py-2 rounded-lg bg-brand-900 text-white text-sm"
            onClick={() => void download('/api/v1/admin/sheets/template.xlsx', 'kare-ulm-faculty-students-sheet.xlsx')}
          >
            Download full sheet (faculty + students)
          </button>
          <button
            className="px-4 py-2 rounded-lg border border-slate-300 bg-white text-sm"
            onClick={() => void download('/api/v1/admin/sheets/faculty-template.xlsx', 'kare-ulm-faculty-sheet.xlsx')}
          >
            Faculty sheet only
          </button>
          <button
            className="px-4 py-2 rounded-lg border border-slate-300 bg-white text-sm"
            onClick={() => void download('/api/v1/admin/sheets/students-template.xlsx', 'kare-ulm-students-sheet.xlsx')}
          >
            Students sheet only
          </button>
        </div>
      </div>

      <div className="bg-white border border-slate-200 rounded-xl p-4">
        <h3 className="font-semibold text-slate-900 mb-2">2. Upload the filled sheet (one click)</h3>
        <p className="text-sm text-slate-600 mb-3">
          New people are added, changed details are updated. The administrator account is never changed by a sheet.
          Delete the EXAMPLE row before uploading.
        </p>
        <form className="space-y-3" onSubmit={upload}>
          <label className="block text-sm">
            <span className="text-slate-700">Filled sheet (Excel .xlsx)</span>
            <input
              className="mt-1 block w-full text-sm"
              type="file"
              accept=".xlsx,.csv"
              onChange={(e) => setFile(e.target.files?.[0] ?? null)}
            />
          </label>
          <label className="flex items-center gap-2 text-sm text-slate-700">
            <input
              type="checkbox"
              checked={deactivateMissing}
              onChange={(e) => setDeactivateMissing(e.target.checked)}
            />
            Deactivate faculty/students who are not in this latest sheet
          </label>
          <button
            disabled={!file || busy}
            className="px-4 py-2.5 rounded-lg bg-brand-900 text-white text-sm font-medium disabled:opacity-60"
          >
            {busy ? 'Uploading…' : 'Upload sheet'}
          </button>
        </form>

        {result && (
          <div className="mt-4 space-y-3">
            {result.faculty && (
              <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-sm text-slate-700">
                <p className="font-medium text-slate-900">Faculty</p>
                <p>Added: {result.faculty.created} · Updated: {result.faculty.updated} · Unchanged: {result.faculty.unchanged} · Deactivated: {result.faculty.deactivated}</p>
                {result.faculty.errors.length > 0 && (
                  <ul className="mt-2 list-disc pl-5 text-red-700">
                    {result.faculty.errors.map((e, i) => (
                      <li key={i}>Row {e.row}{e.username ? ` (${e.username})` : ''}: {e.error}</li>
                    ))}
                  </ul>
                )}
                {result.faculty.new_passwords.length > 0 && (
                  <div className="mt-2 rounded-lg border border-amber-200 bg-amber-50 p-3">
                    <p className="font-medium text-amber-900">Give these temporary passwords to the new faculty members once:</p>
                    <ul className="mt-1">
                      {result.faculty.new_passwords.map((n) => (
                        <li key={n.username}><span className="font-medium">{n.username}</span> — {n.password}</li>
                      ))}
                    </ul>
                  </div>
                )}
              </div>
            )}
            {result.students && (
              <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-sm text-slate-700">
                <p className="font-medium text-slate-900">Students</p>
                <p>Added: {result.students.created} · Updated: {result.students.updated} · Deactivated: {result.students.deactivated}</p>
                {result.students.errors.length > 0 && (
                  <ul className="mt-2 list-disc pl-5 text-red-700">
                    {result.students.errors.map((e, i) => (
                      <li key={i}>Row {e.row}{e.register_no ? ` (${e.register_no})` : ''}: {e.error}</li>
                    ))}
                  </ul>
                )}
              </div>
            )}
            {!result.faculty && !result.students && (
              <p className="text-sm text-slate-600">Sheet uploaded.</p>
            )}
          </div>
        )}
      </div>

      <div className="rounded-xl border border-slate-200 bg-white p-4">
        <h3 className="font-semibold text-slate-900 mb-2">3. Reset</h3>
        <p className="text-sm text-slate-600 mb-3">
          Administrator controls to refresh this app, reset the software (previous semester is archived first), or restart the faculty server.
        </p>
        {resetMessage && (
          <div className="mb-3 rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-800">{resetMessage}</div>
        )}
        <div className="flex flex-wrap gap-2">
          <button
            className="rounded-lg border border-slate-300 bg-white px-4 py-2 text-sm text-slate-700"
            onClick={() => void resetPwa()}
          >
            Reset PWA on this device
          </button>
          <button
            disabled={resetBusy}
            className="rounded-lg border border-amber-300 bg-amber-50 px-4 py-2 text-sm text-amber-900 disabled:opacity-60"
            onClick={() => void resetSoftware()}
          >
            {resetBusy ? 'Working…' : 'Reset software (archive first)'}
          </button>
          <button
            disabled={resetBusy}
            className="rounded-lg bg-brand-900 px-4 py-2 text-sm text-white disabled:opacity-60"
            onClick={() => void restartServer()}
          >
            Restart faculty server
          </button>
        </div>
        <p className="mt-2 text-xs text-slate-500">
          “Reset PWA” clears the cached app on this device only and reloads it fresh. “Reset software” archives the semester to its local folder before starting fresh. Restart works on the installed faculty PC (the server restarts itself and this page reconnects).
        </p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <a href="/faculty-users" className="bg-white border border-slate-200 rounded-xl p-4 block">
          <h3 className="font-semibold text-slate-900">Faculty &amp; people</h3>
          <p className="mt-1 text-sm text-slate-600">Add one person manually, or activate/deactivate people.</p>
        </a>
        <a href="/settings" className="bg-white border border-slate-200 rounded-xl p-4 block">
          <h3 className="font-semibold text-slate-900">Semester &amp; backups</h3>
          <p className="mt-1 text-sm text-slate-600">Semester countdown, archive, and backups.</p>
        </a>
        <a href="/help" className="bg-white border border-slate-200 rounded-xl p-4 block">
          <h3 className="font-semibold text-slate-900">Help</h3>
          <p className="mt-1 text-sm text-slate-600">Updates, maintenance, renewal, and support contact.</p>
        </a>
      </div>
    </div>
  )
}
