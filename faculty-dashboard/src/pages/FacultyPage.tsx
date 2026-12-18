import { useCallback, useEffect, useState } from 'react'
import { api, listItems } from '../services/api'
import type { User } from '../types/api'
import { PageHeader } from '../components/PageHeader'
import { ErrorBanner } from '../components/ErrorBanner'
import { DataTable } from '../components/DataTable'
import { StatusBadge } from '../components/StatusBadge'
import { useAuth } from '../context/AuthContext'

const emptyForm = { username: '', password: '', full_name: '', role: 'faculty', is_active: true }

export function FacultyPage() {
  const { user } = useAuth()
  const isAdmin = user?.role === 'admin'
  const [rows, setRows] = useState<User[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [saving, setSaving] = useState(false)
  const [form, setForm] = useState({ ...emptyForm })

  const load = useCallback(async () => {
    if (!isAdmin) {
      setRows([])
      setLoading(false)
      return
    }
    setLoading(true)
    setError('')
    try {
      const data = await api.get<unknown>('/api/auth/users')
      setRows(listItems<User>(data))
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Failed to load users')
    } finally {
      setLoading(false)
    }
  }, [isAdmin])

  useEffect(() => { void load() }, [load])

  const create = async (e: React.FormEvent) => {
    e.preventDefault()
    setSaving(true)
    setError('')
    try {
      await api.post('/api/auth/users', form)
      setForm({ ...emptyForm })
      await load()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to create user')
    } finally {
      setSaving(false)
    }
  }

  const updateUser = async (id: number | string, patch: Record<string, unknown>) => {
    setError('')
    try {
      await api.patch(`/api/auth/users/${id}`, patch)
      await load()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to update user')
    }
  }

  if (!isAdmin) {
    return (
      <div className="space-y-4">
        <PageHeader title="Faculty & Users" subtitle="User management requires an administrator account." />
        <div className="rounded-lg border border-amber-200 bg-amber-50 px-4 py-3 text-sm text-amber-800">
          Only the administrator can add faculty and students or change people.
        </div>
      </div>
    )
  }

  return (
    <div className="space-y-4">
      <PageHeader title="Faculty & Users" subtitle="Only the administrator can add or change people here." actions={<button className="px-3 py-2 rounded-lg border border-slate-300 bg-white text-sm" onClick={() => void load()}>Refresh</button>} />
      <ErrorBanner message={error} />

      <div className="bg-white border border-slate-200 rounded-xl p-4">
        <h3 className="font-semibold text-slate-900 mb-3">Add a person (administrator only)</h3>
        <form className="grid grid-cols-1 md:grid-cols-2 gap-3" onSubmit={create}>
          <label className="text-sm"><span className="text-slate-700">Username *</span><input className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2" required minLength={3} value={form.username} onChange={(e) => setForm({ ...form, username: e.target.value })} /></label>
          <label className="text-sm"><span className="text-slate-700">Password *</span><input type="password" className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2" required minLength={8} value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} /></label>
          <label className="text-sm"><span className="text-slate-700">Full Name</span><input className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2" value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} /></label>
          <label className="text-sm"><span className="text-slate-700">Role</span>
            <select className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 bg-white" value={form.role} onChange={(e) => setForm({ ...form, role: e.target.value })}>
              <option value="faculty">Faculty</option>
              <option value="student">Student</option>
            </select>
          </label>
          <label className="flex items-center gap-2 text-sm text-slate-700 mt-6"><input type="checkbox" checked={form.is_active} onChange={(e) => setForm({ ...form, is_active: e.target.checked })} />Active</label>
          <div className="md:col-span-2"><button disabled={saving} className="px-4 py-2 rounded-lg bg-brand-900 text-white text-sm disabled:opacity-60">{saving ? 'Creating...' : 'Create User'}</button></div>
        </form>
      </div>

      <div className="bg-white border border-slate-200 rounded-xl p-4">
        <h3 className="font-semibold text-slate-900 mb-3">Users</h3>
        {loading ? <p className="text-sm text-slate-500">Loading...</p> : (
          <DataTable<User>
            rows={rows}
            rowKey={(r, i) => String(r.id ?? i)}
            columns={[
              { key: 'username', header: 'Username' },
              { key: 'full_name', header: 'Full Name' },
              { key: 'role', header: 'Role', render: (r) => (
                String(r.role) === 'admin' ? (
                  <span className="font-medium text-slate-900">Administrator</span>
                ) : (
                  <select className="rounded border border-slate-300 px-2 py-1 text-xs bg-white" value={String(r.role)} onChange={(e) => void updateUser(r.id, { role: e.target.value })}>
                    <option value="faculty">Faculty</option>
                    <option value="student">Student</option>
                  </select>
                )
              ) },
              { key: 'is_active', header: 'Active', render: (r) => <StatusBadge value={Boolean(r.is_active)} /> },
              { key: 'actions', header: 'Action', render: (r) => (
                String(r.role) === 'admin' ? (
                  <span className="text-xs text-slate-500">Administrator account</span>
                ) : (
                  <div className="flex gap-2">
                    <button className="px-2 py-1 rounded border border-slate-300 text-xs hover:bg-slate-50" onClick={() => void updateUser(r.id, { is_active: !r.is_active })}>
                      {r.is_active ? 'Deactivate' : 'Activate'}
                    </button>
                    <button
                      className="px-2 py-1 rounded border border-slate-300 text-xs hover:bg-slate-50"
                      onClick={() => {
                        const pw = window.prompt(`New password for ${String(r.username)} (8+ characters):`)
                        if (!pw) return
                        if (pw.length < 8) { setError('Password must be at least 8 characters.'); return }
                        const again = window.prompt('Enter the new password again to confirm:')
                        if (again !== pw) { setError('Passwords do not match.'); return }
                        void updateUser(r.id, { password: pw })
                      }}
                    >
                      Set password
                    </button>
                  </div>
                )
              ) },
            ]}
          />
        )}
      </div>
    </div>
  )
}
