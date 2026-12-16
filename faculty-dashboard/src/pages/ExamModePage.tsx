import { useCallback, useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import { api, listItems } from '../services/api'
import type { Computer, Exam, ExamAllocation, ExamAttendance, ExamRoster, Student } from '../types/api'
import { PageHeader } from '../components/PageHeader'
import { ErrorBanner } from '../components/ErrorBanner'
import { DataTable } from '../components/DataTable'
import { StatusBadge } from '../components/StatusBadge'
import { ConfirmButton } from '../components/ConfirmButton'
import { formatDateTimeIST, istInputToIso } from '../utils/datetime'

const emptyExamForm = { title: '', course_code: '', starts_at: '', ends_at: '', notes: '' }

export function ExamModePage() {
  const [exams, setExams] = useState<Exam[]>([])
  const [students, setStudents] = useState<Student[]>([])
  const [computers, setComputers] = useState<Computer[]>([])
  const [selectedId, setSelectedId] = useState<number | null>(null)
  const [roster, setRoster] = useState<ExamRoster[]>([])
  const [allocations, setAllocations] = useState<ExamAllocation[]>([])
  const [attendance, setAttendance] = useState<ExamAttendance[]>([])
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)
  const [form, setForm] = useState({ ...emptyExamForm })
  const [rosterForm, setRosterForm] = useState({ student_id: '', seat_label: '' })
  const [allocForm, setAllocForm] = useState({ mode: 'auto', student_id: '', computer_id: '' })
  const [attForm, setAttForm] = useState({ student_id: '', status: 'present' })

  const loadExams = useCallback(async () => {
    setError('')
    try {
      const data = await api.get<unknown>('/api/operations/exams')
      const rows = listItems<Exam>(data)
      setExams(rows)
      setSelectedId((current) => (current && rows.some((e) => e.id === current) ? current : rows[0]?.id ?? null))
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Failed to load exams')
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
      // handled by workspace errors
    }
  }, [])

  useEffect(() => {
    void loadExams()
    void loadReference()
  }, [loadExams, loadReference])

  const loadWorkspace = useCallback(async (id: number) => {
    try {
      const [r, a, at] = await Promise.all([
        api.get<unknown>(`/api/operations/exams/${id}/roster`),
        api.get<unknown>(`/api/operations/exams/${id}/allocations`),
        api.get<unknown>(`/api/operations/exams/${id}/attendance`),
      ])
      setRoster(listItems<ExamRoster>(r))
      setAllocations(listItems<ExamAllocation>(a))
      setAttendance(listItems<ExamAttendance>(at))
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Failed to load exam workspace')
    }
  }, [])

  useEffect(() => {
    if (selectedId) {
      setRosterForm({ student_id: '', seat_label: '' })
      setAllocForm({ mode: 'auto', student_id: '', computer_id: '' })
      setAttForm({ student_id: '', status: 'present' })
      void loadWorkspace(selectedId)
    } else {
      setRoster([]); setAllocations([]); setAttendance([])
    }
  }, [selectedId, loadWorkspace])

  const studentName = (id: number) => {
    const student = students.find((s) => s.id === id)
    return student ? `${student.register_no} - ${student.full_name}` : `Student #${id}`
  }
  const computerName = (id: number) => computers.find((c) => c.id === id)?.name ?? `Computer #${id}`

  const createExam = async (e: FormEvent) => {
    e.preventDefault()
    setError('')
    try {
      const payload: Record<string, unknown> = { title: form.title }
      if (form.course_code.trim()) payload.course_code = form.course_code.trim()
      if (form.starts_at) payload.starts_at = istInputToIso(form.starts_at)
      if (form.ends_at) payload.ends_at = istInputToIso(form.ends_at)
      if (form.notes.trim()) payload.notes = form.notes.trim()
      const created = await api.post<Exam>('/api/operations/exams', payload)
      setForm({ ...emptyExamForm })
      setSelectedId(created.id)
      await loadExams()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to create exam')
    }
  }

  const examAction = async (id: number, action: 'start' | 'end') => {
    setError('')
    try {
      await api.post(`/api/operations/exams/${id}/${action}`)
      await Promise.all([loadExams(), loadWorkspace(id)])
    } catch (err) {
      setError(err instanceof Error ? err.message : `Failed to ${action} exam`)
    }
  }

  const addRoster = async (e: FormEvent) => {
    e.preventDefault()
    if (!selectedId) return
    setError('')
    try {
      await api.post(`/api/operations/exams/${selectedId}/roster`, {
        student_id: Number(rosterForm.student_id),
        seat_label: rosterForm.seat_label.trim() || null,
      })
      setRosterForm({ student_id: '', seat_label: '' })
      await loadWorkspace(selectedId)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to add roster entry')
    }
  }

  const allocate = async (e: FormEvent) => {
    e.preventDefault()
    if (!selectedId) return
    setError('')
    try {
      const payload: Record<string, unknown> = { mode: allocForm.mode }
      if (allocForm.student_id) payload.student_id = Number(allocForm.student_id)
      if (allocForm.mode === 'manual') {
        if (!allocForm.student_id || !allocForm.computer_id) {
          setError('Manual exam allocation requires a student and a computer')
          return
        }
        payload.computer_id = Number(allocForm.computer_id)
      }
      await api.post(`/api/operations/exams/${selectedId}/allocate`, payload)
      setAllocForm({ mode: allocForm.mode, student_id: '', computer_id: '' })
      await Promise.all([loadWorkspace(selectedId), loadReference()])
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Exam allocation failed')
    }
  }

  const markAttendance = async (e: FormEvent) => {
    e.preventDefault()
    if (!selectedId) return
    setError('')
    try {
      await api.post(`/api/operations/exams/${selectedId}/attendance`, {
        student_id: Number(attForm.student_id),
        status: attForm.status,
        source: 'manual',
      })
      setAttForm({ student_id: '', status: attForm.status })
      await loadWorkspace(selectedId)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to mark exam attendance')
    }
  }

  const selected = exams.find((x) => x.id === selectedId) ?? null
  const availableComputers = computers.filter((c) => c.is_active && c.status === 'available')
  const rosterIds = new Set(roster.map((r) => r.student_id))

  return (
    <div className="space-y-4">
      <PageHeader title="Examination Mode" subtitle="Run lab examinations with separate rosters, seat allocation, and exam attendance. Normal practical sessions are not modified." actions={<button className="px-3 py-2 rounded-lg border border-slate-300 bg-white text-sm" onClick={() => void loadExams()}>Refresh</button>} />
      <ErrorBanner message={error} />

      <div className="bg-white border border-slate-200 rounded-xl p-4">
        <h3 className="font-semibold text-slate-900 mb-3">Create Exam Session</h3>
        <form className="grid grid-cols-1 md:grid-cols-3 gap-3" onSubmit={createExam}>
          <label className="text-sm md:col-span-2"><span className="text-slate-700">Title *</span><input required className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2" value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} /></label>
          <label className="text-sm"><span className="text-slate-700">Course Code</span><input className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2" value={form.course_code} onChange={(e) => setForm({ ...form, course_code: e.target.value })} /></label>
          <label className="text-sm"><span className="text-slate-700">Starts At</span><input type="datetime-local" className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2" value={form.starts_at} onChange={(e) => setForm({ ...form, starts_at: e.target.value })} /></label>
          <label className="text-sm"><span className="text-slate-700">Ends At</span><input type="datetime-local" className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2" value={form.ends_at} onChange={(e) => setForm({ ...form, ends_at: e.target.value })} /></label>
          <label className="text-sm"><span className="text-slate-700">Notes</span><input className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2" value={form.notes} onChange={(e) => setForm({ ...form, notes: e.target.value })} /></label>
          <div className="md:col-span-3"><button className="px-4 py-2 rounded-lg bg-brand-900 text-white text-sm">Create Exam Session</button></div>
        </form>
      </div>

      <div className="bg-white border border-slate-200 rounded-xl p-4">
        <h3 className="font-semibold text-slate-900 mb-3">Exam Sessions</h3>
        {loading ? <p className="text-sm text-slate-500">Loading...</p> : (
          <DataTable<Exam>
            rows={exams}
            rowKey={(r, i) => String(r.id ?? i)}
            columns={[
              { key: 'id', header: 'ID' },
              { key: 'title', header: 'Title' },
              { key: 'course_code', header: 'Course' },
              { key: 'status', header: 'Status', render: (r) => <StatusBadge value={r.status} /> },
              { key: 'starts_at', header: 'Starts', render: (r) => formatDateTimeIST(r.starts_at) },
              { key: 'ends_at', header: 'Ends', render: (r) => formatDateTimeIST(r.ends_at) },
              { key: 'actions', header: 'Actions', render: (r) => (
                <div className="flex gap-2 flex-wrap">
                  <button className={`px-2 py-1 rounded border text-xs ${selectedId === r.id ? 'bg-brand-900 text-white border-brand-900' : 'border-slate-300'}`} onClick={() => setSelectedId(r.id)}>{selectedId === r.id ? 'Selected' : 'Manage'}</button>
                  <button className="px-2 py-1 rounded border border-emerald-200 text-emerald-800 text-xs" onClick={() => void examAction(r.id, 'start')}>Start</button>
                  <ConfirmButton message="End this exam and release all exam allocations?" className="px-2 py-1 rounded border border-amber-200 text-amber-800 text-xs" onConfirm={() => void examAction(r.id, 'end')}>End</ConfirmButton>
                </div>
              ) },
            ]}
          />
        )}
      </div>

      <div className="bg-white border border-slate-200 rounded-xl p-4">
        <h3 className="font-semibold text-slate-900">Exam Workspace</h3>
        {!selected ? <p className="text-sm text-slate-500 mt-2">Create or select an exam session.</p> : (
          <div className="mt-3 space-y-4">
            <p className="text-sm text-slate-700">Selected exam: <span className="font-medium">#{selected.id} {selected.title}</span> ({selected.status})</p>
            {selected.status !== 'active' && (
              <p className="text-sm text-amber-800 bg-amber-50 border border-amber-200 rounded px-3 py-2">Exam allocation and attendance require the exam to be active. Start the exam first.</p>
            )}

            <div className="grid grid-cols-1 xl:grid-cols-3 gap-4">
              <div className="border border-slate-200 rounded-lg p-3">
                <h4 className="font-medium text-slate-900 mb-2">Roster ({roster.length})</h4>
                <form className="space-y-2" onSubmit={addRoster}>
                  <select required className="w-full rounded-lg border border-slate-300 px-3 py-2 bg-white text-sm" value={rosterForm.student_id} onChange={(e) => setRosterForm({ ...rosterForm, student_id: e.target.value })}>
                    <option value="">Select student...</option>
                    {students.filter((s) => !rosterIds.has(s.id)).map((s) => <option key={s.id} value={s.id}>{s.register_no} - {s.full_name}</option>)}
                  </select>
                  <input className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" placeholder="Seat label (optional)" value={rosterForm.seat_label} onChange={(e) => setRosterForm({ ...rosterForm, seat_label: e.target.value })} />
                  <button className="px-3 py-2 rounded-lg border border-slate-300 text-sm">Add to Roster</button>
                </form>
                <ul className="mt-3 max-h-48 overflow-auto text-sm divide-y divide-slate-100">
                  {roster.map((row) => <li key={row.id} className="py-1 flex justify-between gap-2"><span>{studentName(row.student_id)}</span><span className="text-slate-500">{row.seat_label ?? '—'}</span></li>)}
                </ul>
              </div>

              <div className="border border-slate-200 rounded-lg p-3">
                <h4 className="font-medium text-slate-900 mb-2">Exam PC Allocation ({allocations.length})</h4>
                <form className="space-y-2" onSubmit={allocate}>
                  <select className="w-full rounded-lg border border-slate-300 px-3 py-2 bg-white text-sm" value={allocForm.mode} onChange={(e) => setAllocForm({ ...allocForm, mode: e.target.value })}>
                    <option value="auto">Auto</option>
                    <option value="manual">Manual</option>
                  </select>
                  <select className="w-full rounded-lg border border-slate-300 px-3 py-2 bg-white text-sm" value={allocForm.student_id} onChange={(e) => setAllocForm({ ...allocForm, student_id: e.target.value })}>
                    <option value="">{allocForm.mode === 'auto' ? 'Next unallocated roster student' : 'Select roster student...'}</option>
                    {roster.map((row) => <option key={row.id} value={row.student_id}>{studentName(row.student_id)}</option>)}
                  </select>
                  {allocForm.mode === 'manual' && (
                    <select className="w-full rounded-lg border border-slate-300 px-3 py-2 bg-white text-sm" value={allocForm.computer_id} onChange={(e) => setAllocForm({ ...allocForm, computer_id: e.target.value })}>
                      <option value="">Select available computer...</option>
                      {availableComputers.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
                    </select>
                  )}
                  <button className="px-3 py-2 rounded-lg bg-brand-900 text-white text-sm">Allocate</button>
                </form>
                <ul className="mt-3 max-h-40 overflow-auto text-sm divide-y divide-slate-100">
                  {allocations.map((a) => <li key={a.id} className="py-1 flex justify-between gap-2"><span>{studentName(a.student_id)}</span><span className="text-slate-500">{computerName(a.computer_id)} • {a.status}</span></li>)}
                </ul>
              </div>

              <div className="border border-slate-200 rounded-lg p-3">
                <h4 className="font-medium text-slate-900 mb-2">Exam Attendance ({attendance.length})</h4>
                <form className="space-y-2" onSubmit={markAttendance}>
                  <select required className="w-full rounded-lg border border-slate-300 px-3 py-2 bg-white text-sm" value={attForm.student_id} onChange={(e) => setAttForm({ ...attForm, student_id: e.target.value })}>
                    <option value="">Select roster student...</option>
                    {roster.map((row) => <option key={row.id} value={row.student_id}>{studentName(row.student_id)}</option>)}
                  </select>
                  <select className="w-full rounded-lg border border-slate-300 px-3 py-2 bg-white text-sm" value={attForm.status} onChange={(e) => setAttForm({ ...attForm, status: e.target.value })}>
                    <option value="present">present</option>
                    <option value="absent">absent</option>
                  </select>
                  <button className="px-3 py-2 rounded-lg bg-brand-900 text-white text-sm">Mark Attendance</button>
                </form>
                <ul className="mt-3 max-h-40 overflow-auto text-sm divide-y divide-slate-100">
                  {attendance.map((a) => <li key={a.id} className="py-1 flex justify-between gap-2"><span>{studentName(a.student_id)}</span><span>{a.status}</span></li>)}
                </ul>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
