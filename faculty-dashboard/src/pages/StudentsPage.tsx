import { useCallback, useEffect, useState } from 'react'
import { api, listItems } from '../services/api'
import type { Student } from '../types/api'
import { PageHeader } from '../components/PageHeader'
import { ErrorBanner } from '../components/ErrorBanner'
import { DataTable } from '../components/DataTable'
import { StatusBadge } from '../components/StatusBadge'

export function StudentsPage() {
  const [rows, setRows] = useState<Student[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [file, setFile] = useState<File | null>(null)
  const [uploading, setUploading] = useState(false)
  const [importResult, setImportResult] = useState<unknown>(null)

  const load = useCallback(async () => {
    setLoading(true)
    setError('')
    try {
      const data = await api.get<unknown>('/api/students')
      setRows(listItems<Student>(data))
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Failed to load students')
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => { void load() }, [load])

  const upload = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!file) return
    setUploading(true)
    setError('')
    setImportResult(null)
    try {
      const res = await api.upload<unknown>('/api/students/import', file, 'file')
      setImportResult(res)
      setFile(null)
      await load()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Import failed')
    } finally {
      setUploading(false)
    }
  }

  return (
    <div className="space-y-4">
      <PageHeader title="Students" subtitle="View students and import student records from CSV/XLSX." actions={<button className="px-3 py-2 rounded-lg border border-slate-300 bg-white text-sm" onClick={() => void load()}>Refresh</button>} />
      <ErrorBanner message={error} />

      <div className="bg-white border border-slate-200 rounded-xl p-4">
        <h3 className="font-semibold text-slate-900">Import Students</h3>
        <p className="text-sm text-slate-600 mt-1">Upload a CSV or Excel file. Students will be added or updated automatically. Or use the one-click sheet on the Admin page.</p>
        <form className="mt-3 flex flex-col sm:flex-row gap-3 sm:items-end" onSubmit={upload}>
          <label className="block text-sm flex-1">
            <span className="text-slate-700">Student file (CSV/XLSX)</span>
            <input className="mt-1 block w-full text-sm" type="file" accept=".csv,.xlsx,.xls" onChange={(e) => setFile(e.target.files?.[0] ?? null)} />
          </label>
          <button disabled={!file || uploading} className="px-4 py-2 rounded-lg bg-brand-900 text-white text-sm disabled:opacity-60">{uploading ? 'Uploading...' : 'Upload & Import'}</button>
        </form>
        {importResult !== null && (() => {
          const r = importResult as { created?: number; updated?: number; skipped?: number; errors?: { row: number; register_no?: string | null; error: string }[] }
          return (
            <div className="mt-3 rounded-lg border border-slate-200 bg-slate-50 p-3 text-sm text-slate-700">
              <p>Done. Added: {r.created ?? 0} · Updated: {r.updated ?? 0} · Skipped: {r.skipped ?? 0}</p>
              {r.errors && r.errors.length > 0 && (
                <ul className="mt-2 list-disc pl-5 text-red-700">
                  {r.errors.map((e, i) => <li key={i}>Row {e.row}{e.register_no ? ` (${e.register_no})` : ''}: {e.error}</li>)}
                </ul>
              )}
            </div>
          )
        })()}
      </div>

      <div className="bg-white border border-slate-200 rounded-xl p-4">
        <h3 className="font-semibold text-slate-900 mb-3">Student Records</h3>
        {loading ? <p className="text-sm text-slate-500">Loading...</p> : (
          <DataTable<Student>
            rows={rows}
            rowKey={(r, i) => String(r.id ?? i)}
            columns={[
              { key: 'register_no', header: 'Register No' },
              { key: 'full_name', header: 'Full Name' },
              { key: 'email', header: 'Email' },
              { key: 'register_no', header: 'Register No' },
              { key: 'department_id', header: 'Department' },
              { key: 'is_active', header: 'Status', render: (r) => <StatusBadge value={r.is_active} /> },
            ]}
          />
        )}
      </div>
    </div>
  )
}
