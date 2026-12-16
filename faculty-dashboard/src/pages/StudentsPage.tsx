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
        <p className="text-sm text-slate-600 mt-1">Upload a CSV or XLSX file. The backend validates and imports records.</p>
        <form className="mt-3 flex flex-col sm:flex-row gap-3 sm:items-end" onSubmit={upload}>
          <label className="block text-sm flex-1">
            <span className="text-slate-700">Student file (CSV/XLSX)</span>
            <input className="mt-1 block w-full text-sm" type="file" accept=".csv,.xlsx,.xls" onChange={(e) => setFile(e.target.files?.[0] ?? null)} />
          </label>
          <button disabled={!file || uploading} className="px-4 py-2 rounded-lg bg-brand-900 text-white text-sm disabled:opacity-60">{uploading ? 'Uploading...' : 'Upload & Import'}</button>
        </form>
        {importResult !== null && (
          <div className="mt-3">
            <p className="text-sm font-medium text-slate-800">Import result (from server)</p>
            <pre className="mt-2 text-xs bg-slate-50 border border-slate-200 rounded-lg p-3 overflow-auto">{JSON.stringify(importResult, null, 2)}</pre>
          </div>
        )}
      </div>

      <div className="bg-white border border-slate-200 rounded-xl p-4">
        <h3 className="font-semibold text-slate-900 mb-3">Student Records</h3>
        {loading ? <p className="text-sm text-slate-500">Loading...</p> : (
          <DataTable<Student>
            rows={rows}
            rowKey={(r, i) => String(r.id ?? i)}
            columns={[
              { key: 'id', header: 'ID' },
              { key: 'register_no', header: 'Register No' },
              { key: 'full_name', header: 'Full Name' },
              { key: 'email', header: 'Email' },
              { key: 'department_id', header: 'Dept ID' },
              { key: 'is_active', header: 'Status', render: (r) => <StatusBadge value={r.is_active} /> },
            ]}
          />
        )}
      </div>
    </div>
  )
}
