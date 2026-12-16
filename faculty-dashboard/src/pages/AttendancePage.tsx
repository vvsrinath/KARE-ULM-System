import { useCallback, useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import { api, listItems } from '../services/api'
import type { AttendanceRecord, Session, SessionStudent, Student } from '../types/api'
import { PageHeader } from '../components/PageHeader'
import { ErrorBanner } from '../components/ErrorBanner'
import { DataTable } from '../components/DataTable'
import { StatusBadge } from '../components/StatusBadge'
import { formatDateTimeIST } from '../utils/datetime'

export function AttendancePage() {
  const [sessions, setSessions] = useState<Session[]>([])
  const [students, setStudents] = useState<Student[]>([])
  const [sessionId, setSessionId] = useState<number | ''>('')
  const [enrolled, setEnrolled] = useState<SessionStudent[]>([])
  const [records, setRecords] = useState<AttendanceRecord[]>([])
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')
  const [form, setForm] = useState({ student_id: '', status: 'present', notes: '' })

  const loadReference = useCallback(async () => {
    setError('')
    try {
      const [s, st] = await Promise.all([
        api.get<unknown>('/api/operations/sessions'),
        api.get<unknown>('/api/students'),
      ])
      const sessionRows = listItems<Session>(s)
      setSessions(sessionRows)
      setStudents(listItems<Student>(st))
      setSessionId((current) => {
        if (current !== '' && sessionRows.some((x) => x.id === current)) return current
        return sessionRows.find((x) => x.status === 'active')?.id ?? sessionRows[0]?.id ?? ''
      })
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Failed to load sessions/students')
    }
  }, [])

  const loadSession = useCallback(async (id: number) => {
    setError('')
    try {
      const [enr, att] = await Promise.all([
        api.get<unknown>(`/api/operations/sessions/${id}/students`),
        api.get<unknown>(`/api/operations/sessions/${id}/attendance`),
      ])
      setEnrolled(listItems<SessionStudent>(enr))
      setRecords(listItems<AttendanceRecord>(att))
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Failed to load attendance')
    }
  }, [])

  useEffect(() => { void loadReference() }, [loadReference])

  useEffect(() => {
    if (sessionId !== '') void loadSession(sessionId)
    else { setEnrolled([]); setRecords([]) }
  }, [sessionId, loadSession])

  const selectedSession = sessions.find((s) => s.id === sessionId) ?? null
  const studentName = (id: number) => {
    const student = students.find((s) => s.id === id)
    return student ? `${student.register_no} - ${student.full_name}` : `Student #${id}`
  }

  const submit = async (e: FormEvent) => {
    e.preventDefault()
    if (sessionId === '') return
    setError('')
    setMessage('')
    try {
      const res = await api.post<AttendanceRecord>('/api/operations/attendance', {
        session_id: sessionId,
        student_id: Number(form.student_id),
        status: form.status,
        source: 'manual',
        notes: form.notes.trim() || null,
      })
      setMessage(`Attendance recorded for ${studentName(res.student_id)} (${res.status}).`)
      setForm({ student_id: '', status: 'present', notes: '' })
      await loadSession(sessionId)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to mark attendance')
    }
  }

  return (
    <div className="space-y-4">
      <PageHeader title="Attendance" subtitle="Mark and review student attendance for active lab sessions." actions={<button className="px-3 py-2 rounded-lg border border-slate-300 bg-white text-sm" onClick={() => void loadReference()}>Refresh</button>} />
      <ErrorBanner message={error} />
      {message && <div className="rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-800">{message}</div>}

      <div className="bg-white border border-slate-200 rounded-xl p-4 grid grid-cols-1 md:grid-cols-2 gap-3">
        <label className="text-sm">
          <span className="text-slate-700">Session</span>
          <select className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 bg-white" value={sessionId} onChange={(e) => setSessionId(e.target.value ? Number(e.target.value) : '')}>
            <option value="">Select a session...</option>
            {sessions.map((s) => <option key={s.id} value={s.id}>#{s.id} {s.title} ({s.status})</option>)}
          </select>
        </label>
        <div className="text-sm text-slate-600 md:pt-6">
          {selectedSession ? <span>Status: <StatusBadge value={selectedSession.status} /> Enrolled: {enrolled.length}</span> : 'No session selected'}
        </div>
      </div>

      <div className="bg-white border border-slate-200 rounded-xl p-4">
        <h3 className="font-semibold text-slate-900 mb-2">Mark Attendance</h3>
        <p className="text-xs text-slate-500 mb-3">Marking a student present requires an active PC allocation for that student in this session. The backend enforces this.</p>
        <form className="grid grid-cols-1 md:grid-cols-4 gap-3" onSubmit={submit}>
          <label className="text-sm md:col-span-2">
            <span className="text-slate-700">Student *</span>
            <select required className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 bg-white" value={form.student_id} onChange={(e) => setForm({ ...form, student_id: e.target.value })}>
              <option value="">Select enrolled student...</option>
              {enrolled.map((row) => <option key={row.id} value={row.student_id}>{studentName(row.student_id)}</option>)}
            </select>
          </label>
          <label className="text-sm">
            <span className="text-slate-700">Status</span>
            <select className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 bg-white" value={form.status} onChange={(e) => setForm({ ...form, status: e.target.value })}>
              <option value="present">present</option>
              <option value="absent">absent</option>
              <option value="late">late</option>
              <option value="excused">excused</option>
            </select>
          </label>
          <label className="text-sm">
            <span className="text-slate-700">Notes</span>
            <input className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2" value={form.notes} onChange={(e) => setForm({ ...form, notes: e.target.value })} />
          </label>
          <div className="md:col-span-4 flex gap-2">
            <button className="px-4 py-2 rounded-lg bg-brand-900 text-white text-sm" disabled={sessionId === ''}>Record Attendance</button>
            {selectedSession && <button type="button" className="px-4 py-2 rounded-lg border border-slate-300 text-sm" onClick={() => void loadSession(selectedSession.id)}>Refresh attendance</button>}
          </div>
        </form>
      </div>

      <div className="bg-white border border-slate-200 rounded-xl p-4">
        <h3 className="font-semibold text-slate-900 mb-3">Attendance Records ({records.length})</h3>
        {sessionId === '' ? <p className="text-sm text-slate-500">Select a session to view attendance.</p> : (
          <DataTable<AttendanceRecord>
            rows={records}
            rowKey={(r, i) => String(r.id ?? i)}
            columns={[
              { key: 'id', header: 'ID' },
              { key: 'student_id', header: 'Student', render: (r) => studentName(r.student_id) },
              { key: 'computer_id', header: 'Computer ID', render: (r) => String(r.computer_id ?? '—') },
              { key: 'device_id', header: 'Device', render: (r) => String(r.device_id ?? '—') },
              { key: 'status', header: 'Status', render: (r) => <StatusBadge value={r.status} /> },
              { key: 'source', header: 'Source' },
              { key: 'marked_at', header: 'Marked At', render: (r) => formatDateTimeIST(r.marked_at) },
              { key: 'notes', header: 'Notes', render: (r) => String(r.notes ?? '—') },
            ]}
          />
        )}
      </div>
    </div>
  )
}
