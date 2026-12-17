import { useCallback, useEffect, useState } from 'react'
import { api, listItems } from '../services/api'
import type { Department, Student } from '../types/api'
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
  const [departments, setDepartments] = useState<Department[]>([])
  const [editing, setEditing] = useState<Student | null>(null)
  const [editForm, setEditForm] = useState({ full_name: '', email: '', department_id: '', is_active: true })
  const [saving, setSaving] = useState(false)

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

  useEffect(() => {
    api.get<unknown>('/api/academic/departments')
      .then((data) => setDepartments(listItems<Department>(data)))
      .catch(() => setDepartments([]))
  }, [])

  const deptName = (id: number) => departments.find((d) => d.id === id)?.name ?? '—'

  const startEdit = (s: Student) => {
    setEditing(s)
    setEditForm({ full_name: s.full_name, email: s.email ?? '', department_id: String(s.department_id), is_active: Boolean(s.is_active) })
  }

  const saveEdit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!editing) return
    setSaving(true)
    setError('')
    try {
      await api.patch(`/api/students/${editing.id}`, {
        full_name: editForm.full_name.trim(),
        email: editForm.email.trim() || null,
        department_id: Number(editForm.department_id),
        is_active: editForm.is_active,
      })
      setEditing(null)
      await load()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not save student')
    } finally {
      setSaving(false)
    }
  }

  const toggleActive = async (s: Student) => {
    setError('')
    try {
      await api.patch(`/api/students/${s.id}`, { is_active: !s.is_active })
      await load()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not update student')
    }
  }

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

      {editing && (
        <form onSubmit={saveEdit} className="space-y-3 rounded-xl border border-slate-200 bg-white p-4">
          <h3 className="font-semibold text-slate-900">Edit student — {editing.register_no}</h3>
          <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
            <label className="text-sm"><span className="text-slate-700">Full name</span><input required className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2" value={editForm.full_name} onChange={(e) => setEditForm({ ...editForm, full_name: e.target.value })} /></label>
            <label className="text-sm"><span className="text-slate-700">Email</span><input type="email" className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2" value={editForm.email} onChange={(e) => setEditForm({ ...editForm, email: e.target.value })} /></label>
            <label className="text-sm"><span className="text-slate-700">Department</span>
              <select className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-2" value={editForm.department_id} onChange={(e) => setEditForm({ ...editForm, department_id: e.target.value })}>
                {departments.map((d) => <option key={d.id} value={d.id}>{d.name}</option>)}
              </select>
            </label>
            <label className="flex items-center gap-2 pt-6 text-sm text-slate-700">
              <input type="checkbox" checked={editForm.is_active} onChange={(e) => setEditForm({ ...editForm, is_active: e.target.checked })} /> Active (sign-in allowed)
            </label>
          </div>
          <div className="flex gap-2">
            <button disabled={saving} className="rounded-lg bg-brand-900 px-4 py-2 text-sm text-white disabled:opacity-60">{saving ? 'Saving…' : 'Save changes'}</button>
            <button type="button" className="rounded-lg border border-slate-300 px-4 py-2 text-sm" onClick={() => setEditing(null)}>Cancel</button>
          </div>
        </form>
      )}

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
              { key: 'department_id', header: 'Department', render: (r) => deptName(r.department_id) },
              { key: 'is_active', header: 'Status', render: (r) => <StatusBadge value={r.is_active} /> },
              { key: 'actions', header: 'Actions', render: (r) => (
                <div className="flex gap-2">
                  <button className="rounded border border-slate-300 px-2 py-1 text-xs" onClick={() => startEdit(r)}>Edit</button>
                  <button className="rounded border border-slate-300 px-2 py-1 text-xs" onClick={() => void toggleActive(r)}>{r.is_active ? 'Deactivate' : 'Activate'}</button>
                </div>
              ) },
            ]}
          />
        )}
      </div>
    </div>
  )
}
