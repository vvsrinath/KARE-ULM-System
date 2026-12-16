import { useCallback, useEffect, useState } from 'react'
import { api, listItems } from '../services/api'
import type { AuditLog } from '../types/api'
import { PageHeader } from '../components/PageHeader'
import { ErrorBanner } from '../components/ErrorBanner'
import { DataTable } from '../components/DataTable'
import { formatDateTimeIST } from '../utils/datetime'

export function AuditLogsPage() {
  const [rows, setRows] = useState<AuditLog[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const load = useCallback(async () => {
    setLoading(true)
    setError('')
    try {
      const data = await api.get<unknown>('/api/admin/audit-logs?limit=200')
      setRows(listItems<AuditLog>(data))
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Failed to load audit logs')
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => { void load() }, [load])

  return (
    <div className="space-y-4">
      <PageHeader title="Audit Logs" subtitle="Latest 200 recorded actions. Audit history is append-only and retained locally." actions={<button className="px-3 py-2 rounded-lg border border-slate-300 bg-white text-sm" onClick={() => void load()}>Refresh</button>} />
      <ErrorBanner message={error} />
      <div className="bg-white border border-slate-200 rounded-xl p-4">
        {loading ? <p className="text-sm text-slate-500">Loading...</p> : (
          <DataTable<AuditLog>
            rows={rows}
            rowKey={(r, i) => String(r.id ?? i)}
            columns={[
              { key: 'id', header: 'ID' },
              { key: 'created_at', header: 'Time', render: (r) => formatDateTimeIST(r.created_at) },
              { key: 'actor_id', header: 'Actor', render: (r) => String(r.actor_id ?? '—') },
              { key: 'action', header: 'Action' },
              { key: 'entity_type', header: 'Entity Type' },
              { key: 'entity_id', header: 'Entity ID', render: (r) => String(r.entity_id ?? '—') },
              { key: 'details', header: 'Details', render: (r) => String(r.details ?? '—') },
            ]}
          />
        )}
      </div>
    </div>
  )
}
