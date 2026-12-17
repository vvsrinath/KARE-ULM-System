import { useEffect, useState } from 'react'
import { api, listItems } from '../services/api'
import type { Session } from '../types/api'
import { PageHeader } from '../components/PageHeader'
import { ErrorBanner } from '../components/ErrorBanner'

type Analytics = {
  sessions: number
  expected_student_sessions: number
  actual_present: number
  actual_absent: number
  actual_late: number
  actual_other: number
  marked: number
  unmarked_missing: number
  by_student: {
    register_no: string
    full_name: string
    expected: number
    present: number
    absent: number
    late: number
    unmarked_missing: number
    attendance_percent: number
  }[]
}

export function ReportsPage() {
  const [sessions, setSessions] = useState<Session[]>([])
  const [sessionId, setSessionId] = useState('')
  const [dateFrom, setDateFrom] = useState('')
  const [dateTo, setDateTo] = useState('')
  const [registerNo, setRegisterNo] = useState('')
  const [analytics, setAnalytics] = useState<Analytics | null>(null)
  const [analyticsBusy, setAnalyticsBusy] = useState(false)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState('')

  const [classSections, setClassSections] = useState<{ id: number; name: string }[]>([])
  const [subjects, setSubjects] = useState<{ id: number; code: string; name: string }[]>([])
  const [classSectionId, setClassSectionId] = useState('')
  const [subjectId, setSubjectId] = useState('')

  useEffect(() => {
    api.get<unknown>('/api/operations/sessions')
      .then((data) => setSessions(listItems<Session>(data)))
      .catch((e: unknown) => setError(e instanceof Error ? e.message : 'Failed to load sessions'))
    api.get<unknown>('/api/academic/class-sections')
      .then((data) => setClassSections(listItems<{ id: number; name: string }>(data)))
      .catch(() => setClassSections([]))
    api.get<unknown>('/api/academic/subjects')
      .then((data) => setSubjects(listItems<{ id: number; code: string; name: string }>(data)))
      .catch(() => setSubjects([]))
  }, [])

  const attendanceParams = () => {
    const params = new URLSearchParams()
    if (sessionId) params.set('session_id', sessionId)
    if (dateFrom) params.set('date_from', dateFrom)
    if (dateTo) params.set('date_to', dateTo)
    if (classSectionId) params.set('class_section_id', classSectionId)
    if (subjectId) params.set('subject_id', subjectId)
    const qs = params.toString()
    return qs ? `?${qs}` : ''
  }

  const download = async (
    kind: 'attendance.csv' | 'attendance.pdf' | 'attendance.xlsx' | 'devices.xlsx' | 'students.xlsx',
    filename: string,
  ) => {
    setBusy(kind)
    setError('')
    try {
      const query = kind.startsWith('attendance') ? attendanceParams() : ''
      await api.download(`/api/reports/${kind}${query}`, filename)
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Report download failed')
    } finally {
      setBusy('')
    }
  }

  const downloadStudentPdf = async () => {
    const reg = registerNo.trim()
    if (!reg) { setError('Enter a registration number for the student report.'); return }
    setBusy('student.pdf')
    setError('')
    try {
      await api.download(`/api/reports/student.pdf?register_no=${encodeURIComponent(reg)}`, `kare-ulm-student-${reg}.pdf`)
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Student report failed')
    } finally {
      setBusy('')
    }
  }

  const loadAnalytics = async () => {
    setAnalyticsBusy(true)
    setError('')
    try {
      setAnalytics(await api.get<Analytics>(`/api/reports/analytics/attendance${attendanceParams()}`))
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Could not load attendance summary')
    } finally {
      setAnalyticsBusy(false)
    }
  }

  return (
    <div className="space-y-4">
      <PageHeader title="Reports" subtitle="Generate attendance and device reports from real local database records." />
      <ErrorBanner message={error} />

      <div className="bg-white border border-slate-200 rounded-xl p-4 space-y-4">
        <div>
          <label className="block text-sm max-w-xl">
            <span className="text-slate-700">Attendance report session filter</span>
            <select className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 bg-white" value={sessionId} onChange={(e) => setSessionId(e.target.value)}>
              <option value="">All sessions</option>
              {sessions.map((s) => <option key={s.id} value={s.id}>#{s.id} {s.title} ({s.status})</option>)}
            </select>
          </label>
        </div>

        <div className="grid grid-cols-1 gap-3 md:grid-cols-4">
          <label className="block text-sm">
            <span className="text-slate-700">Class / section</span>
            <select className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-2" value={classSectionId} onChange={(e) => setClassSectionId(e.target.value)}>
              <option value="">All classes</option>
              {classSections.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
            </select>
          </label>
          <label className="block text-sm">
            <span className="text-slate-700">Subject</span>
            <select className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-2" value={subjectId} onChange={(e) => setSubjectId(e.target.value)}>
              <option value="">All subjects</option>
              {subjects.map((s) => <option key={s.id} value={s.id}>{s.code} — {s.name}</option>)}
            </select>
          </label>
          <label className="block text-sm">
            <span className="text-slate-700">From date (IST)</span>
            <input type="date" className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2" value={dateFrom} onChange={(e) => setDateFrom(e.target.value)} />
          </label>
          <label className="block text-sm">
            <span className="text-slate-700">To date (IST)</span>
            <input type="date" className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2" value={dateTo} onChange={(e) => setDateTo(e.target.value)} />
          </label>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
          <div className="border border-slate-200 rounded-lg p-4">
            <h3 className="font-medium text-slate-900">Attendance CSV</h3>
            <p className="text-xs text-slate-500 mt-1">Spreadsheet-friendly attendance export.</p>
            <button disabled={busy !== ''} className="mt-3 px-3 py-2 rounded-lg bg-brand-900 text-white text-sm disabled:opacity-60" onClick={() => void download('attendance.csv', 'kare-ulm-attendance.csv')}>
              {busy === 'attendance.csv' ? 'Preparing...' : 'Download CSV'}
            </button>
          </div>
          <div className="border border-slate-200 rounded-lg p-4">
            <h3 className="font-medium text-slate-900">Attendance PDF</h3>
            <p className="text-xs text-slate-500 mt-1">Printable attendance report with KARE ULM branding.</p>
            <button disabled={busy !== ''} className="mt-3 px-3 py-2 rounded-lg bg-brand-900 text-white text-sm disabled:opacity-60" onClick={() => void download('attendance.pdf', 'kare-ulm-attendance.pdf')}>
              {busy === 'attendance.pdf' ? 'Preparing...' : 'Download PDF'}
            </button>
          </div>
          <div className="border border-slate-200 rounded-lg p-4">
            <h3 className="font-medium text-slate-900">Devices XLSX</h3>
            <p className="text-xs text-slate-500 mt-1">Enrolled devices and lab computers workbook.</p>
            <button disabled={busy !== ''} className="mt-3 px-3 py-2 rounded-lg bg-brand-900 text-white text-sm disabled:opacity-60" onClick={() => void download('devices.xlsx', 'kare-ulm-devices.xlsx')}>
              {busy === 'devices.xlsx' ? 'Preparing...' : 'Download XLSX'}
            </button>
          </div>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
          <div className="border border-slate-200 rounded-lg p-4">
            <h3 className="font-medium text-slate-900">Attendance XLSX</h3>
            <p className="text-xs text-slate-500 mt-1">Same attendance records as an Excel workbook.</p>
            <button disabled={busy !== ''} className="mt-3 px-3 py-2 rounded-lg bg-brand-900 text-white text-sm disabled:opacity-60" onClick={() => void download('attendance.xlsx', 'kare-ulm-attendance.xlsx')}>
              {busy === 'attendance.xlsx' ? 'Preparing...' : 'Download XLSX'}
            </button>
          </div>
          <div className="border border-slate-200 rounded-lg p-4">
            <h3 className="font-medium text-slate-900">Students XLSX</h3>
            <p className="text-xs text-slate-500 mt-1">All students and their enrollments.</p>
            <button disabled={busy !== ''} className="mt-3 px-3 py-2 rounded-lg bg-brand-900 text-white text-sm disabled:opacity-60" onClick={() => void download('students.xlsx', 'kare-ulm-students.xlsx')}>
              {busy === 'students.xlsx' ? 'Preparing...' : 'Download XLSX'}
            </button>
          </div>
          <div className="border border-slate-200 rounded-lg p-4">
            <h3 className="font-medium text-slate-900">One student PDF</h3>
            <p className="text-xs text-slate-500 mt-1">Printable attendance report for one student.</p>
            <div className="mt-3 flex gap-2">
              <input className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm" placeholder="Registration number" value={registerNo} onChange={(e) => setRegisterNo(e.target.value)} />
              <button disabled={busy !== ''} className="shrink-0 rounded-lg bg-brand-900 px-4 py-2 text-white text-sm disabled:opacity-60" onClick={() => void downloadStudentPdf()}>
                {busy === 'student.pdf' ? 'Preparing...' : 'Download PDF'}
              </button>
            </div>
          </div>
        </div>

        <div className="border-t border-slate-200 pt-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h3 className="font-medium text-slate-900">Attendance summary</h3>
              <p className="text-xs text-slate-500 mt-1">Recorded attendance only. “Not marked” means no attendance was recorded — it is never guessed.</p>
            </div>
            <button disabled={analyticsBusy} className="rounded-lg border border-slate-300 bg-white px-4 py-2 text-sm disabled:opacity-60" onClick={() => void loadAnalytics()}>
              {analyticsBusy ? 'Loading...' : 'Load summary'}
            </button>
          </div>
          {analytics && (
            <div className="mt-3 space-y-3">
              <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
                {[
                  ['Sessions', analytics.sessions],
                  ['Present', analytics.actual_present],
                  ['Absent', analytics.actual_absent],
                  ['Not marked', analytics.unmarked_missing],
                ].map(([label, value]) => (
                  <div key={String(label)} className="rounded-lg bg-slate-50 p-3">
                    <p className="text-xs text-slate-500">{label}</p>
                    <p className="mt-1 text-xl font-semibold text-slate-900">{value}</p>
                  </div>
                ))}
              </div>
              {analytics.by_student.length > 0 ? (
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-sm">
                    <thead>
                      <tr className="border-b border-slate-200 text-slate-500">
                        <th className="py-1 pr-3">Student</th><th className="py-1 pr-3">Expected</th>
                        <th className="py-1 pr-3">Present</th><th className="py-1 pr-3">Absent</th>
                        <th className="py-1 pr-3">Late</th><th className="py-1 pr-3">Not marked</th><th className="py-1">Attendance</th>
                      </tr>
                    </thead>
                    <tbody>
                      {analytics.by_student.slice(0, 50).map((r) => (
                        <tr key={r.register_no} className="border-b border-slate-100">
                          <td className="py-1 pr-3">{r.full_name} ({r.register_no})</td>
                          <td className="py-1 pr-3">{r.expected}</td>
                          <td className="py-1 pr-3">{r.present}</td>
                          <td className="py-1 pr-3">{r.absent}</td>
                          <td className="py-1 pr-3">{r.late}</td>
                          <td className="py-1 pr-3">{r.unmarked_missing}</td>
                          <td className="py-1">{r.attendance_percent}%</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              ) : (
                <p className="text-sm text-slate-500">No enrolled student sessions in this selection.</p>
              )}
            </div>
          )}
        </div>

        <p className="text-xs text-slate-500">Reports are generated on the local faculty server. No data leaves the lab LAN.</p>
      </div>
    </div>
  )
}
