import { useCallback, useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import { api, listItems } from '../services/api'
import type { Allocation, Computer, Session, SessionStudent, Student } from '../types/api'
import { PageHeader } from '../components/PageHeader'
import { ErrorBanner } from '../components/ErrorBanner'
import { DataTable } from '../components/DataTable'
import { StatusBadge } from '../components/StatusBadge'
import { ConfirmButton } from '../components/ConfirmButton'
import { formatDateTimeIST } from '../utils/datetime'

export function PCAllocationPage() {
  const [sessions, setSessions] = useState<Session[]>([])
  const [students, setStudents] = useState<Student[]>([])
  const [computers, setComputers] = useState<Computer[]>([])
  const [sessionId, setSessionId] = useState<number | ''>('')
  const [enrolled, setEnrolled] = useState<SessionStudent[]>([])
  const [allocations, setAllocations] = useState<Allocation[]>([])
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)
  const [form, setForm] = useState({ mode: 'auto', student_id: '', computer_id: '' })

  const loadReference = useCallback(async () => {
    setError('')
    try {
      const [s, st, c] = await Promise.all([
        api.get<unknown>('/api/operations/sessions'),
        api.get<unknown>('/api/students'),
        api.get<unknown>('/api/operations/computers'),
      ])
      const sessionRows = listItems<Session>(s)
      setSessions(sessionRows)
      setStudents(listItems<Student>(st))
      setComputers(listItems<Computer>(c))
      setSessionId((current) => {
        if (current !== '' && sessionRows.some((x) => x.id === current)) return current
        return sessionRows.find((x) => x.status === 'active')?.id ?? sessionRows[0]?.id ?? ''
      })
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Failed to load allocation data')
    } finally {
      setLoading(false)
    }
  }, [])

  const loadSessionData = useCallback(async (id: number) => {
    setError('')
    try {
      const [enr, allocs] = await Promise.all([
        api.get<unknown>(`/api/operations/sessions/${id}/students`),
        api.get<unknown>(`/api/operations/sessions/${id}/allocations`),
      ])
      setEnrolled(listItems<SessionStudent>(enr))
      setAllocations(listItems<Allocation>(allocs))
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Failed to load session allocations')
    }
  }, [])

  useEffect(() => { void loadReference() }, [loadReference])

  useEffect(() => {
    if (sessionId !== '') void loadSessionData(sessionId)
    else { setEnrolled([]); setAllocations([]) }
  }, [sessionId, loadSessionData])

  const selectedSession = sessions.find((s) => s.id === sessionId) ?? null
  const studentName = (id: number) => {
    const student = students.find((s) => s.id === id)
    return student ? `${student.register_no} - ${student.full_name}` : `Student #${id}`
  }
  const computerName = (id: number) => computers.find((c) => c.id === id)?.name ?? `Computer #${id}`
  const allocatedStudentIds = new Set(allocations.filter((a) => a.status === 'active').map((a) => a.student_id))

  const submit = async (e: FormEvent) => {
    e.preventDefault()
    if (sessionId === '') return
    setError('')
    try {
      const payload: Record<string, unknown> = { mode: form.mode }
      if (form.student_id) payload.student_id = Number(form.student_id)
      if (form.mode === 'manual') {
        if (!form.student_id || !form.computer_id) {
          setError('Manual allocation requires a student and a computer')
          return
        }
        payload.computer_id = Number(form.computer_id)
      }
      await api.post(`/api/operations/sessions/${sessionId}/allocate`, payload)
      setForm({ mode: form.mode, student_id: '', computer_id: '' })
      await Promise.all([loadSessionData(sessionId), loadReference()])
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Allocation failed')
    }
  }

  const release = async (id: number) => {
    setError('')
    try {
      await api.post(`/api/operations/allocations/${id}/release`)
      if (sessionId !== '') await Promise.all([loadSessionData(sessionId), loadReference()])
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Release failed')
    }
  }

  const availableComputers = computers.filter((c) => c.is_active && c.status === 'available')

  return (
    <div className="space-y-4">
      <PageHeader title="PC Allocation" subtitle="Allocate lab computers to students in active sessions and release them when done." actions={<button className="px-3 py-2 rounded-lg border border-slate-300 bg-white text-sm" onClick={() => void loadReference()}>Refresh</button>} />
      <ErrorBanner message={error} />

      <div className="bg-white border border-slate-200 rounded-xl p-4 grid grid-cols-1 md:grid-cols-3 gap-3">
        <label className="text-sm md:col-span-2">
          <span className="text-slate-700">Session</span>
          <select
            className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 bg-white"
            value={sessionId}
            onChange={(e) => setSessionId(e.target.value ? Number(e.target.value) : '')}
          >
            <option value="">Select a session...</option>
            {sessions.map((s) => (
              <option key={s.id} value={s.id}>#{s.id} {s.title} ({s.status})</option>
            ))}
          </select>
        </label>
        <div className="text-sm text-slate-600 md:pt-6">
          {selectedSession ? (
            <span>
              Status: <StatusBadge value={selectedSession.status} /> Enrolled: {enrolled.length}
            </span>
          ) : 'No session selected'}
        </div>
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-2 gap-4">
        <div className="bg-white border border-slate-200 rounded-xl p-4">
          <h3 className="font-semibold text-slate-900 mb-2">Allocate PC</h3>
          {selectedSession?.status !== 'active' && (
            <p className="text-sm text-amber-800 bg-amber-50 border border-amber-200 rounded px-3 py-2 mb-3">
              Allocations require an active session. Start the session from the Sessions page first.
            </p>
          )}
          <form className="space-y-3" onSubmit={submit}>
            <label className="block text-sm">
              <span className="text-slate-700">Mode</span>
              <select className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 bg-white" value={form.mode} onChange={(e) => setForm({ ...form, mode: e.target.value })}>
                <option value="auto">Auto (next unallocated student + first available PC)</option>
                <option value="manual">Manual (choose student and PC)</option>
              </select>
            </label>
            <label className="block text-sm">
              <span className="text-slate-700">Student {form.mode === 'auto' ? '(optional, default next)' : '*'}</span>
              <select className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 bg-white" value={form.student_id} onChange={(e) => setForm({ ...form, student_id: e.target.value })}>
                <option value="">Select student...</option>
                {enrolled.map((row) => (
                  <option key={row.id} value={row.student_id}>
                    {studentName(row.student_id)} {allocatedStudentIds.has(row.student_id) ? '(already allocated)' : ''}
                  </option>
                ))}
              </select>
            </label>
            {form.mode === 'manual' && (
              <label className="block text-sm">
                <span className="text-slate-700">Computer *</span>
                <select className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 bg-white" value={form.computer_id} onChange={(e) => setForm({ ...form, computer_id: e.target.value })}>
                  <option value="">Select available computer...</option>
                  {availableComputers.map((c) => <option key={c.id} value={c.id}>{c.name} {c.hostname ? `(${c.hostname})` : ''}</option>)}
                </select>
              </label>
            )}
            <button className="px-4 py-2 rounded-lg bg-brand-900 text-white text-sm">Allocate</button>
          </form>
        </div>

        <div className="bg-white border border-slate-200 rounded-xl p-4">
          <h3 className="font-semibold text-slate-900 mb-2">Available Computers ({availableComputers.length})</h3>
          {loading ? <p className="text-sm text-slate-500">Loading...</p> : (
            <DataTable<Computer>
              rows={computers}
              rowKey={(r, i) => String(r.id ?? i)}
              columns={[
                { key: 'id', header: 'ID' },
                { key: 'name', header: 'Name' },
                { key: 'hostname', header: 'Hostname' },
                { key: 'status', header: 'Status', render: (r) => <StatusBadge value={r.status} /> },
              ]}
            />
          )}
        </div>
      </div>

      <div className="bg-white border border-slate-200 rounded-xl p-4">
        <h3 className="font-semibold text-slate-900 mb-3">Session Allocations</h3>
        {sessionId === '' ? <p className="text-sm text-slate-500">Select a session to view allocations.</p> : (
          <DataTable<Allocation>
            rows={allocations}
            rowKey={(r, i) => String(r.id ?? i)}
            columns={[
              { key: 'id', header: 'ID' },
              { key: 'student_id', header: 'Student', render: (r) => studentName(r.student_id) },
              { key: 'computer_id', header: 'Computer', render: (r) => computerName(r.computer_id) },
              { key: 'status', header: 'Status', render: (r) => <StatusBadge value={r.status} /> },
              { key: 'allocated_at', header: 'Allocated At', render: (r) => formatDateTimeIST(r.allocated_at) },
              { key: 'released_at', header: 'Released At', render: (r) => formatDateTimeIST(r.released_at) },
              { key: 'actions', header: 'Action', render: (r) => (
                r.status === 'active' ? (
                  <ConfirmButton message="Release this allocation?" className="px-2 py-1 rounded border border-red-200 text-xs text-red-700" onConfirm={() => void release(r.id)}>Release</ConfirmButton>
                ) : '—'
              ) },
            ]}
          />
        )}
      </div>
    </div>
  )
}
