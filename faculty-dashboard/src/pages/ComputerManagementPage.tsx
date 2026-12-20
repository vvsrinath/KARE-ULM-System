import { useCallback, useEffect, useRef, useState } from 'react'
import { api, getToken, listItems } from '../services/api'
import type { Computer, Device } from '../types/api'
import { PageHeader } from '../components/PageHeader'
import { formatDateTimeIST } from '../utils/datetime'
import { ErrorBanner } from '../components/ErrorBanner'
import { DataTable } from '../components/DataTable'
import { StatusBadge } from '../components/StatusBadge'

type WsEvent = { type?: string; [key: string]: unknown }

const emptyForm = { name: '', hostname: '', ip_address: '', mac_address: '', lab_id: '', status: 'available', specs: '' }

export function ComputerManagementPage() {
  const [computers, setComputers] = useState<Computer[]>([])
  const [devices, setDevices] = useState<Device[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [wsStatus, setWsStatus] = useState<'connecting' | 'connected' | 'disconnected'>('connecting')
  const [events, setEvents] = useState<WsEvent[]>([])
  const [form, setForm] = useState({ ...emptyForm })
  const wsRef = useRef<WebSocket | null>(null)

  const load = useCallback(async () => {
    setLoading(true)
    setError('')
    try {
      const [c, d] = await Promise.all([
        api.get<unknown>('/api/operations/computers'),
        api.get<unknown>('/api/admin/devices'),
      ])
      setComputers(listItems<Computer>(c))
      setDevices(listItems<Device>(d))
    } catch (e) {
      try {
        const c = await api.get<unknown>('/api/operations/computers')
        setComputers(listItems<Computer>(c))
        setDevices([])
        setError(e instanceof Error ? `Devices: ${e.message}` : 'Failed to load devices')
      } catch (e2) {
        setError(e2 instanceof Error ? e2.message : 'Failed to load computer management data')
      }
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => { void load() }, [load])

  useEffect(() => {
    const t = window.setInterval(() => { void load() }, 15000)
    return () => window.clearInterval(t)
  }, [load])

  useEffect(() => {
    let closed = false
    let retryTimer: number | undefined
    const connect = () => {
      if (closed) return
      const token = getToken()
      if (!token) {
        setWsStatus('disconnected')
        return
      }
      setWsStatus('connecting')
      const proto = window.location.protocol === 'https:' ? 'wss' : 'ws'
      const ws = new WebSocket(`${proto}://${window.location.host}/ws/lab-status?token=${encodeURIComponent(token)}`)
      wsRef.current = ws
      ws.onopen = () => setWsStatus('connected')
      ws.onmessage = (ev) => {
        try {
          const data = JSON.parse(String(ev.data)) as WsEvent
          setEvents((prev) => [data, ...prev].slice(0, 20))
          if (data.type === 'device_update' || data.type === 'computer_status' || data.type === 'lab_status' || data.type === 'monitoring') {
            void load()
          }
        } catch {
          setEvents((prev) => [{ type: 'raw', message: String(ev.data) }, ...prev].slice(0, 20))
        }
      }
      ws.onerror = () => { /* onclose handles retry */ }
      ws.onclose = (ev) => {
        setWsStatus('disconnected')
        if (!closed && ev.code !== 4401) retryTimer = window.setTimeout(connect, 5000)
      }
    }
    connect()
    return () => {
      closed = true
      if (retryTimer) window.clearTimeout(retryTimer)
      wsRef.current?.close()
    }
  }, [load])

  const createComputer = async (e: React.FormEvent) => {
    e.preventDefault()
    setError('')
    try {
      const payload: Record<string, unknown> = { ...form }
      Object.keys(payload).forEach((k) => { if (payload[k] === '') delete payload[k] })
      await api.post('/api/operations/computers', payload)
      setForm({ ...emptyForm })
      await load()
    } catch (err) { setError(err instanceof Error ? err.message : 'Failed to create computer') }
  }

  const setStatus = async (id: number, status: string) => {
    setError('')
    try {
      await api.patch(`/api/operations/computers/${id}`, { status })
      await load()
    } catch (err) { setError(err instanceof Error ? err.message : 'Failed to update computer status') }
  }

  const deviceAction = async (deviceId: string, action: 'approve' | 'revoke') => {
    setError('')
    try {
      await api.post(`/api/admin/devices/${encodeURIComponent(deviceId)}/${action}`)
      await load()
    } catch (err) { setError(err instanceof Error ? err.message : `Failed to ${action} device`) }
  }

  return (
    <div className="space-y-4">
      <PageHeader title="Computer Management" subtitle="Manage lab computers, enrolled student devices, approvals, and live status." actions={<button className="px-3 py-2 rounded-lg border border-slate-300 bg-white text-sm" onClick={() => void load()}>Refresh</button>} />
      <ErrorBanner message={error} />

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div className="bg-white border border-slate-200 rounded-xl p-4">
          <p className="text-sm text-slate-500">Live connection</p>
          <p className="mt-1 font-semibold text-slate-900 flex items-center gap-2">
            <span className={`inline-block h-2.5 w-2.5 rounded-full ${wsStatus === 'connected' ? 'bg-emerald-500' : wsStatus === 'connecting' ? 'bg-amber-500' : 'bg-red-500'}`} />
            {wsStatus}
          </p>
          <p className="text-xs text-slate-500 mt-1">Updates automatically</p>
        </div>
        <div className="bg-white border border-slate-200 rounded-xl p-4">
          <p className="text-sm text-slate-500">Computers</p>
          <p className="mt-1 text-2xl font-semibold text-slate-900">{computers.length}</p>
        </div>
        <div className="bg-white border border-slate-200 rounded-xl p-4">
          <p className="text-sm text-slate-500">Enrolled Devices</p>
          <p className="mt-1 text-2xl font-semibold text-slate-900">{devices.length}</p>
        </div>
      </div>

      <div className="bg-white border border-slate-200 rounded-xl p-4">
        <h3 className="font-semibold text-slate-900 mb-3">Add Computer</h3>
        <form className="grid grid-cols-1 md:grid-cols-3 gap-3" onSubmit={createComputer}>
          <label className="text-sm"><span className="text-slate-700">Name *</span><input required className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} /></label>
          <label className="text-sm"><span className="text-slate-700">Hostname</span><input className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2" value={form.hostname} onChange={(e) => setForm({ ...form, hostname: e.target.value })} /></label>
          <label className="text-sm"><span className="text-slate-700">IP Address</span><input className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2" value={form.ip_address} onChange={(e) => setForm({ ...form, ip_address: e.target.value })} placeholder="192.168.1.21" /></label>
          <label className="text-sm"><span className="text-slate-700">MAC Address (optional)</span><input className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2" value={form.mac_address} onChange={(e) => setForm({ ...form, mac_address: e.target.value })} placeholder="AA:BB:CC:DD:EE:FF" /></label>
          <label className="text-sm"><span className="text-slate-700">Lab ID (blank = local lab)</span><input className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2" value={form.lab_id} onChange={(e) => setForm({ ...form, lab_id: e.target.value })} /></label>
          <label className="text-sm"><span className="text-slate-700">Status</span>
            <select className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 bg-white" value={form.status} onChange={(e) => setForm({ ...form, status: e.target.value })}>
              <option value="available">available</option>
              <option value="offline">offline</option>
              <option value="maintenance">maintenance</option>
            </select>
          </label>
          <label className="text-sm"><span className="text-slate-700">Specs</span><input className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2" value={form.specs} onChange={(e) => setForm({ ...form, specs: e.target.value })} /></label>
          <div className="md:col-span-3"><button className="px-4 py-2 rounded-lg bg-brand-900 text-white text-sm">Create Computer</button></div>
        </form>
      </div>

      <div className="bg-white border border-slate-200 rounded-xl p-4">
        <h3 className="font-semibold text-slate-900 mb-3">Computers</h3>
        {loading ? <p className="text-sm text-slate-500">Loading...</p> : (
          <DataTable<Computer>
            rows={computers}
            rowKey={(r, i) => String(r.id ?? i)}
            columns={[
              { key: 'id', header: 'ID' },
              { key: 'name', header: 'Name' },
              { key: 'hostname', header: 'Hostname' },
              { key: 'ip_address', header: 'IP' },
              { key: 'mac_address', header: 'MAC', render: (r) => String(r.mac_address ?? '—') },
              { key: 'lab_id', header: 'Lab' },
              { key: 'status', header: 'Status', render: (r) => <StatusBadge value={r.status} /> },
              { key: 'actions', header: 'Set Status', render: (r) => (
                <div className="flex gap-1 flex-wrap">
                  {['available', 'offline', 'maintenance'].map((s) => (
                    <button key={s} className="px-2 py-1 rounded border border-slate-300 text-xs" onClick={() => void setStatus(Number(r.id), s)}>{s}</button>
                  ))}
                </div>
              ) },
            ]}
          />
        )}
      </div>

      <div className="bg-white border border-slate-200 rounded-xl p-4">
        <h3 className="font-semibold text-slate-900 mb-3">Student Device Approvals</h3>
        <p className="text-sm text-slate-500 mb-3">Approve or revoke enrolled student-client PCs. Revoked devices are rejected by the backend.</p>
        <DataTable<Device>
          rows={devices}
          rowKey={(r, i) => String(r.id ?? i)}
          columns={[
            { key: 'id', header: 'ID' },
            { key: 'device_id', header: 'Device ID' },
            { key: 'device_name', header: 'Name' },
            { key: 'os_info', header: 'OS' },
            { key: 'app_version', header: 'Version' },
            { key: 'lab_id', header: 'Lab' },
            { key: 'status', header: 'Status', render: (r) => <StatusBadge value={r.status} /> },
            { key: 'last_seen_at', header: 'Last Seen', render: (r) => formatDateTimeIST(r.last_seen_at) },
            { key: 'actions', header: 'Actions', render: (r) => {
              const id = String(r.device_id)
              return (
                <div className="flex gap-2">
                  <button className="px-2 py-1 rounded border border-emerald-200 text-emerald-800 text-xs" onClick={() => void deviceAction(id, 'approve')}>Approve</button>
                  <button className="px-2 py-1 rounded border border-red-200 text-red-700 text-xs" onClick={() => void deviceAction(id, 'revoke')}>Revoke</button>
                </div>
              )
            } },
          ]}
        />
      </div>

      <div className="bg-white border border-slate-200 rounded-xl p-4">
        <h3 className="font-semibold text-slate-900 mb-3">Recent activity</h3>
        {events.length === 0 ? <p className="text-sm text-slate-500">No recent activity yet. This list updates automatically.</p> : (
          <ul className="space-y-1 text-sm text-slate-600">
            {events.map((e, i) => (
              <li key={i} className="rounded-lg bg-slate-50 px-3 py-2">
                {String(e.device_id ?? e.computer_name ?? 'Lab computer')} — {String(e.status ?? e.type ?? 'update')}
                {e.timestamp ? <span className="text-slate-400"> · {formatDateTimeIST(String(e.timestamp))}</span> : null}
              </li>
            ))}
          </ul>
        )}
      </div>
    </div>
  )
}
