import { useCallback, useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import { api, listItems } from '../services/api'
import type { Allocation, Computer, Session, SessionStudent, Student } from '../types/api'
import { PageHeader } from '../components/PageHeader'
import { ErrorBanner } from '../components/ErrorBanner'
import { DataTable } from '../components/DataTable'
import { StatusBadge } from '../components/StatusBadge'
import { ConfirmButton } from '../components/ConfirmButton'
import { formatDateTimeIST, istInputToIso } from '../utils/datetime'

const emptySessionForm = { title: '', lab_id: '', practical_id: '', faculty_id: '', starts_at: '', ends_at: '', notes: '' }
const emptyAllocForm = { student_id: '', computer_id: '' }

export function SessionsPage() {
  const [sessions, setSessions] = useState<Session[]>([])
  const [students, setStudents] = useState<Student[]>([])
  const [computers, setComputers] = useState<Computer[]>([])
  const [selectedId, setSelectedId] = useState<number | null>(null)
  const [sessionStudents, setSessionStudents] = useState<SessionStudent[]>([])
  const [allocations, setAllocations] = useState<Allocation[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [form, setForm] = useState({ ...emptySessionForm })
  const [allocForm, setAllocForm] = useState({ ...emptyAllocForm })
  const [addStudentId, setAddStudentId] = useState('')
  const [busy, setBusy] = useState(false)
  const [genFrom, setGenFrom] = useState('')
  const [genTo, setGenTo] = useState('')
  const [genBusy, setGenBusy] = useState(false)
  const [genMessage, setGenMessage] = useState('')
  const [genClashes, setGenClashes] = useState<string[]>([])

  const loadSessions = useCallback(async () => {
    setError('')
    try {
      const data = await api.get<unknown>('/api/operations/sessions')
      const rows = listItems<Session>(data)
      setSessions(rows)
      setSelectedId((current) => (current && rows.some((s) => s.id === current) ? current : rows[0]?.id ?? null))
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Failed to load sessions')
    } finally {
      setLoading(false)
    }
  }, [])

  const loadReference = useCallback(async () => {
    try {
      const [st, c] = await Promise.all([
        api.get<unknown>('/api/students'),
        api.get<unknown>('/api/operations/computers'),
      ])
      setStudents(listItems<Student>(st))
      setComputers(listItems<Computer>(c))
    } catch {
      // Reference lists are optional; workspace calls will surface real errors.
    }
  }, [])

  useEffect(() => {
    void loadSessions()
    void loadReference()
  }, [loadSessions, loadReference])

  const loadWorkspace = useCallback(async (sessionId: number) => {
    try {
      const [enrolled, allocs] = await Promise.all([
        api.get<unknown>(`/api/operations/sessions/${sessionId}/students`),
        api.get<unknown>(`/api/operations/sessions/${sessionId}/allocations`),
      ])
      setSessionStudents(listItems<SessionStudent>(enrolled))
      setAllocations(listItems<Allocation>(allocs))
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Failed to load session workspace')
    }
  }, [])

  useEffect(() => {
    if (selectedId) {
      setAddStudentId('')
      setAllocForm({ ...emptyAllocForm })
      void loadWorkspace(selectedId)
    } else {
      setSessionStudents([])
      setAllocations([])
    }
  }, [selectedId, loadWorkspace])

  const refreshAll = useCallback(async () => {
    await Promise.all([loadSessions(), loadReference()])
    if (selectedId) await loadWorkspace(selectedId)
  }, [loadSessions, loadReference, loadWorkspace, selectedId])

  const studentName = (id: number) => {
    const student = students.find((s) => s.id === id)
    return student ? `${student.register_no} - ${student.full_name}` : `Student #${id}`
  }
  const computerName = (id: number) => {
    const computer = computers.find((c) => c.id === id)
    return computer ? computer.name : `Computer #${id}`
  }

  const createSession = async (e: FormEvent) => {
    e.preventDefault()
    setBusy(true)
    setError('')
    try {
      const payload: Record<string, unknown> = { title: form.title }
      if (form.lab_id.trim()) payload.lab_id = form.lab_id.trim()
      if (form.practical_id) payload.practical_id = Number(form.practical_id)
      if (form.faculty_id) payload.faculty_id = Number(form.faculty_id)
      if (form.starts_at) payload.starts_at = istInputToIso(form.starts_at)
      if (form.ends_at) payload.ends_at = istInputToIso(form.ends_at)
      if (form.notes.trim()) payload.notes = form.notes.trim()
      await api.post('/api/operations/sessions', payload)
      setForm({ ...emptySessionForm })
      await loadSessions()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to create session')
    } finally {
      setBusy(false)
    }
  }

  const sessionAction = async (sessionId: number, action: 'start' | 'complete') => {
    setError('')
    try {
      await api.post(`/api/operations/sessions/${sessionId}/${action}`)
      await refreshAll()
    } catch (err) {
      setError(err instanceof Error ? err.message : `Failed to ${action} session`)
    }
  }

  const addStudent = async (e: FormEvent) => {
    e.preventDefault()
    if (!selectedId || !addStudentId) return
    setError('')
    try {
      await api.post(`/api/operations/sessions/${selectedId}/students`, { student_id: Number(addStudentId) })
      setAddStudentId('')
      await loadWorkspace(selectedId)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to add student to session')
    }
  }

  const allocate = async (mode: 'auto' | 'manual', e?: FormEvent) => {
    if (e) e.preventDefault()
    if (!selectedId) return
    setError('')
    try {
      const payload: Record<string, unknown> = { mode }
      if (mode === 'manual') {
        if (!allocForm.student_id || !allocForm.computer_id) {
          setError('Select both a student and a computer for manual allocation')
          return
        }
        payload.student_id = Number(allocForm.student_id)
        payload.computer_id = Number(allocForm.computer_id)
      } else if (allocForm.student_id) {
        payload.student_id = Number(allocForm.student_id)
      }
      await api.post(`/api/operations/sessions/${selectedId}/allocate`, payload)
      setAllocForm({ ...emptyAllocForm })
      await Promise.all([loadWorkspace(selectedId), loadReference()])
    } catch (err) {
      setError(err instanceof Error ? err.message : 'PC allocation failed')
    }
  }

  const release = async (allocationId: number) => {
    setError('')
    try {
      await api.post(`/api/operations/allocations/${allocationId}/release`)
      if (selectedId) await Promise.all([loadWorkspace(selectedId), loadReference()])
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to release allocation')
    }
  }

  const selected = sessions.find((s) => s.id === selectedId) ?? null
  const enrolledIds = new Set(sessionStudents.map((s) => s.student_id))
  const availableStudents = students.filter((s) => !enrolledIds.has(s.id))
  const availableComputers = computers.filter((c) => c.is_active && c.status === 'available')

  return (
    <div className="space-y-4">
      <PageHeader title="Sessions" subtitle="Create and manage practical lab sessions, enroll students, and allocate PCs." actions={<button className="px-3 py-2 rounded-lg border border-slate-300 bg-white text-sm" onClick={() => void refreshAll()}>Refresh</button>} />
      <ErrorBanner message={error} />

      <div className="bg-white border border-slate-200 rounded-xl p-4">
        <h3 className="font-semibold text-slate-900 mb-3">Generate sessions from timetable</h3>
        <p className="mb-3 text-sm text-slate-500">Create scheduled sessions for a date range from the weekly timetable (times in IST). Running it again for the same range is safe — duplicates are skipped.</p>
        <div className="grid grid-cols-1 gap-3 md:grid-cols-4">
          <label className="text-sm"><span className="text-slate-700">From</span><input type="date" className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2" value={genFrom} onChange={(e) => setGenFrom(e.target.value)} /></label>
          <label className="text-sm"><span className="text-slate-700">To</span><input type="date" className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2" value={genTo} onChange={(e) => setGenTo(e.target.value)} /></label>
          <div className="flex items-end">
            <button
              disabled={genBusy || !genFrom || !genTo}
              className="rounded-lg bg-brand-900 px-4 py-2 text-white text-sm disabled:opacity-60"
              onClick={() => {
                setGenBusy(true); setGenMessage(''); setGenClashes([]); setError('')
                api.post<{ created: number; skipped: number; errors: unknown[]; clashes?: { message: string }[] }>('/api/operations/sessions/generate', { date_from: genFrom, date_to: genTo })
                  .then((r) => {
                    setGenMessage(`Created ${r.created} session(s), skipped ${r.skipped} duplicate(s)${r.clashes?.length ? `, ${r.clashes.length} clash(es) skipped` : ''}.`)
                    setGenClashes((r.clashes ?? []).map((c) => c.message))
                    return refreshAll()
                  })
                  .catch((e: unknown) => setError(e instanceof Error ? e.message : 'Generation failed'))
                  .finally(() => setGenBusy(false))
              }}
            >
              {genBusy ? 'Generating...' : 'Generate sessions'}
            </button>
          </div>
        </div>
        {genMessage && <p className="mt-2 text-sm text-emerald-700">{genMessage}</p>}
        {genClashes.length > 0 && (
          <ul className="mt-2 list-disc pl-5 text-sm text-amber-800">
            {genClashes.slice(0, 10).map((m, i) => <li key={i}>{m}</li>)}
            {genClashes.length > 10 && <li>…and {genClashes.length - 10} more</li>}
          </ul>
        )}
      </div>

      <div className="bg-white border border-slate-200 rounded-xl p-4">
        <h3 className="font-semibold text-slate-900 mb-3">Create Session</h3>
        <form className="grid grid-cols-1 md:grid-cols-3 gap-3" onSubmit={createSession}>
          <label className="text-sm md:col-span-2"><span className="text-slate-700">Title *</span><input required className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2" value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} placeholder="e.g. DBMS Lab - Batch A" /></label>
          <label className="text-sm"><span className="text-slate-700">Lab ID (blank = local lab)</span><input className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2" value={form.lab_id} onChange={(e) => setForm({ ...form, lab_id: e.target.value })} /></label>
          <label className="text-sm"><span className="text-slate-700">Practical ID</span><input type="number" className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2" value={form.practical_id} onChange={(e) => setForm({ ...form, practical_id: e.target.value })} /></label>
          <label className="text-sm"><span className="text-slate-700">Faculty ID</span><input type="number" className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2" value={form.faculty_id} onChange={(e) => setForm({ ...form, faculty_id: e.target.value })} /></label>
          <label className="text-sm"><span className="text-slate-700">Starts At</span><input type="datetime-local" className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2" value={form.starts_at} onChange={(e) => setForm({ ...form, starts_at: e.target.value })} /></label>
          <label className="text-sm"><span className="text-slate-700">Ends At</span><input type="datetime-local" className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2" value={form.ends_at} onChange={(e) => setForm({ ...form, ends_at: e.target.value })} /></label>
          <label className="text-sm md:col-span-2"><span className="text-slate-700">Notes</span><input className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2" value={form.notes} onChange={(e) => setForm({ ...form, notes: e.target.value })} /></label>
          <div className="flex items-end"><button disabled={busy} className="px-4 py-2 rounded-lg bg-brand-900 text-white text-sm disabled:opacity-60">{busy ? 'Creating...' : 'Create Session'}</button></div>
        </form>
      </div>

      <div className="bg-white border border-slate-200 rounded-xl p-4">
        <h3 className="font-semibold text-slate-900 mb-3">Sessions</h3>
        {loading ? <p className="text-sm text-slate-500">Loading...</p> : (
          <DataTable<Session>
            rows={sessions}
            rowKey={(r, i) => String(r.id ?? i)}
            columns={[
              { key: 'id', header: 'ID' },
              { key: 'title', header: 'Title' },
              { key: 'status', header: 'Status', render: (r) => <StatusBadge value={r.status} /> },
              { key: 'starts_at', header: 'Starts', render: (r) => formatDateTimeIST(r.starts_at) },
              { key: 'ends_at', header: 'Ends', render: (r) => formatDateTimeIST(r.ends_at) },
              { key: 'lab_id', header: 'Lab' },
              { key: 'actions', header: 'Actions', render: (r) => (
                <div className="flex flex-wrap gap-2">
                  <button className={`px-2 py-1 rounded border text-xs ${selectedId === r.id ? 'bg-brand-900 text-white border-brand-900' : 'border-slate-300'}`} onClick={() => setSelectedId(r.id)}>{selectedId === r.id ? 'Selected' : 'Manage'}</button>
                  <button className="px-2 py-1 rounded border border-emerald-200 text-emerald-800 text-xs" onClick={() => void sessionAction(r.id, 'start')}>Start</button>
                  <ConfirmButton message="Complete this session and release all active allocations?" className="px-2 py-1 rounded border border-amber-200 text-amber-800 text-xs" onConfirm={() => void sessionAction(r.id, 'complete')}>Complete</ConfirmButton>
                </div>
              ) },
            ]}
          />
        )}
      </div>

      <div className="bg-white border border-slate-200 rounded-xl p-4">
        <h3 className="font-semibold text-slate-900">Session Workspace</h3>
        {!selected ? (
          <p className="text-sm text-slate-500 mt-2">Create or select a session to manage enrolled students and PC allocations.</p>
        ) : (
          <div className="mt-3 space-y-4">
            <p className="text-sm text-slate-700">Selected session: <span className="font-medium">#{selected.id} {selected.title}</span> ({selected.status})</p>

            <div className="grid grid-cols-1 xl:grid-cols-2 gap-4">
              <div className="border border-slate-200 rounded-lg p-3">
                <h4 className="font-medium text-slate-900">Enroll Student</h4>
                <form className="mt-2 flex gap-2" onSubmit={addStudent}>
                  <select className="flex-1 rounded-lg border border-slate-300 px-3 py-2 bg-white text-sm" value={addStudentId} onChange={(e) => setAddStudentId(e.target.value)} required>
                    <option value="">Select student...</option>
                    {(availableStudents.length ? availableStudents : students).map((st) => (
                      <option key={st.id} value={st.id}>{st.register_no} - {st.full_name}</option>
                    ))}
                  </select>
                  <button className="px-3 py-2 rounded-lg border border-slate-300 text-sm">Add</button>
                </form>
                {availableStudents.length === 0 && students.length > 0 && (
                  <p className="text-xs text-slate-500 mt-2">All known students are enrolled in this session.</p>
                )}
                <div className="mt-3">
                  <h5 className="text-sm font-medium text-slate-800 mb-1">Enrolled Students ({sessionStudents.length})</h5>
                  {sessionStudents.length === 0 ? <p className="text-sm text-slate-500">No students enrolled yet.</p> : (
                    <ul className="max-h-48 overflow-auto text-sm divide-y divide-slate-100">
                      {sessionStudents.map((row) => (
                        <li key={row.id} className="py-1 flex items-center justify-between gap-2">
                          <span>{studentName(row.student_id)}</span>
                          <StatusBadge value={row.status} />
                        </li>
                      ))}
                    </ul>
                  )}
                </div>
              </div>

              <div className="border border-slate-200 rounded-lg p-3">
                <h4 className="font-medium text-slate-900">Allocate PC</h4>
                {selected.status !== 'active' && (
                  <p className="text-xs text-amber-700 bg-amber-50 border border-amber-200 rounded px-2 py-1 mt-2">Start the session before allocating PCs.</p>
                )}
                <form className="mt-2 space-y-2" onSubmit={(e) => void allocate('manual', e)}>
                  <label className="block text-sm"><span className="text-slate-700">Student</span>
                    <select className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 bg-white" value={allocForm.student_id} onChange={(e) => setAllocForm({ ...allocForm, student_id: e.target.value })}>
                      <option value="">Select enrolled student...</option>
                      {sessionStudents.map((row) => <option key={row.id} value={row.student_id}>{studentName(row.student_id)}</option>)}
                    </select>
                  </label>
                  <label className="block text-sm"><span className="text-slate-700">Computer</span>
                    <select className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 bg-white" value={allocForm.computer_id} onChange={(e) => setAllocForm({ ...allocForm, computer_id: e.target.value })}>
                      <option value="">Select available computer...</option>
                      {availableComputers.map((c) => <option key={c.id} value={c.id}>{c.name} {c.hostname ? `(${c.hostname})` : ''}</option>)}
                    </select>
                  </label>
                  <div className="flex gap-2 flex-wrap">
                    <button className="px-3 py-2 rounded-lg bg-brand-900 text-white text-sm" disabled={!allocForm.student_id || !allocForm.computer_id}>Manual Allocate</button>
                    <button type="button" className="px-3 py-2 rounded-lg border border-slate-300 text-sm" onClick={() => void allocate('auto')}>Auto Allocate Next Student</button>
                  </div>
                </form>
                <p className="text-xs text-slate-500 mt-2">Auto allocation assigns the first unallocated enrolled student to the first available computer in this lab.</p>
              </div>
            </div>

            <div>
              <div className="flex items-center justify-between gap-2 mb-2">
                <h4 className="font-medium text-slate-900">Allocations ({allocations.length})</h4>
                <button className="px-3 py-1.5 rounded border border-slate-300 text-xs" onClick={() => void loadWorkspace(selected.id)}>Refresh allocations</button>
              </div>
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
                      <ConfirmButton message="Release this PC allocation?" className="px-2 py-1 rounded border border-red-200 text-xs text-red-700" onConfirm={() => void release(r.id)}>Release</ConfirmButton>
                    ) : <span className="text-xs text-slate-400">—</span>
                  ) },
                ]}
              />
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
