import { useCallback, useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import { api, listItems } from '../services/api'
import type { Computer, MaintenanceRecord } from '../types/api'
import { PageHeader } from '../components/PageHeader'
import { ErrorBanner } from '../components/ErrorBanner'
import { DataTable } from '../components/DataTable'
import { StatusBadge } from '../components/StatusBadge'
import { formatDateTimeIST } from '../utils/datetime'

export function MaintenancePage() {
  const [records, setRecords] = useState<MaintenanceRecord[]>([])
  const [computers, setComputers] = useState<Computer[]>([])
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)
  const [form, setForm] = useState({ computer_id: '', issue: '', reported_by: '' })

  const load = useCallback(async () => {
    setError('')
    try {
      const [m, c] = await Promise.all([
        api.get<unknown>('/api/operations/maintenance'),
        api.get<unknown>('/api/operations/computers'),
      ])
      setRecords(listItems<MaintenanceRecord>(m))
      setComputers(listItems<Computer>(c))
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Failed to load maintenance records')
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => { void load() }, [load])

  const computerName = (id: number) => {
    const c = computers.find((x) => x.id === id)
    return c ? `${c.name} (#${c.id})` : `Computer #${id}`
  }

  const create = async (e: FormEvent) => {
    e.preventDefault()
    setError('')
    try {
      await api.post('/api/operations/maintenance', {
        computer_id: Number(form.computer_id),
        issue: form.issue.trim(),
        reported_by: form.reported_by.trim() || null,
      })
      setForm({ computer_id: '', issue: '', reported_by: '' })
      await load()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to create maintenance record')
    }
  }

  const resolve = async (id: number) => {
    const notes = window.prompt('Resolution notes (optional):', '')
    if (notes === null) return
    setError('')
    try {
      await api.post(`/api/operations/maintenance/${id}/resolve`, { resolution_notes: notes.trim() || null })
      await load()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to resolve maintenance record')
    }
  }

  return (
    <div className="space-y-4">
      <PageHeader title="Maintenance" subtitle="Log computer issues and track maintenance resolution. Computers under maintenance cannot be allocated." actions={<button className="px-3 py-2 rounded-lg border border-slate-300 bg-white text-sm" onClick={() => void load()}>Refresh</button>} />
      <ErrorBanner message={error} />

      <div className="bg-white border border-slate-200 rounded-xl p-4">
        <h3 className="font-semibold text-slate-900 mb-3">Report Maintenance Issue</h3>
        <form className="grid grid-cols-1 md:grid-cols-4 gap-3" onSubmit={create}>
          <label className="text-sm">
            <span className="text-slate-700">Computer *</span>
            <select required className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 bg-white" value={form.computer_id} onChange={(e) => setForm({ ...form, computer_id: e.target.value })}>
              <option value="">Select computer...</option>
              {computers.map((c) => <option key={c.id} value={c.id}>{c.name} ({c.status})</option>)}
            </select>
          </label>
          <label className="text-sm md:col-span-2">
            <span className="text-slate-700">Issue *</span>
            <input required className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2" value={form.issue} onChange={(e) => setForm({ ...form, issue: e.target.value })} placeholder="Describe the problem" />
          </label>
          <label className="text-sm">
            <span className="text-slate-700">Reported By</span>
            <input className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2" value={form.reported_by} onChange={(e) => setForm({ ...form, reported_by: e.target.value })} />
          </label>
          <div className="md:col-span-4"><button className="px-4 py-2 rounded-lg bg-brand-900 text-white text-sm">Open Maintenance</button></div>
        </form>
      </div>

      <div className="bg-white border border-slate-200 rounded-xl p-4">
        <h3 className="font-semibold text-slate-900 mb-3">Maintenance Records</h3>
        {loading ? <p className="text-sm text-slate-500">Loading...</p> : (
          <DataTable<MaintenanceRecord>
            rows={records}
            rowKey={(r, i) => String(r.id ?? i)}
            columns={[
              { key: 'id', header: 'ID' },
              { key: 'computer_id', header: 'Computer', render: (r) => computerName(r.computer_id) },
              { key: 'issue', header: 'Issue' },
              { key: 'reported_by', header: 'Reported By', render: (r) => String(r.reported_by ?? '—') },
              { key: 'status', header: 'Status', render: (r) => <StatusBadge value={r.status} /> },
              { key: 'reported_at', header: 'Reported At', render: (r) => formatDateTimeIST(r.reported_at) },
              { key: 'resolved_at', header: 'Resolved At', render: (r) => formatDateTimeIST(r.resolved_at) },
              { key: 'resolution_notes', header: 'Resolution', render: (r) => String(r.resolution_notes ?? '—') },
              { key: 'actions', header: 'Action', render: (r) => (
                r.status === 'open' ? (
                  <button className="px-2 py-1 rounded border border-emerald-200 text-emerald-800 text-xs" onClick={() => void resolve(r.id)}>Resolve</button>
                ) : '—'
              ) },
            ]}
          />
        )}
      </div>
    </div>
  )
}
