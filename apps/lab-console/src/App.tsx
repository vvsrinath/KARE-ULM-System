import { useEffect, useMemo, useState } from 'react'
import { api } from './api'

type Pc = { computerId: string; name: string; status: string; lastHeartbeatAt?: string }

export function App() {
  const [identity, setIdentity] = useState('admin@unilab.local')
  const [password, setPassword] = useState('')
  const [user, setUser] = useState<any>(null)
  const [labId, setLabId] = useState('lab-01')
  const [pcs, setPcs] = useState<Pc[]>([])
  const [requests, setRequests] = useState<any[]>([])
  const [years, setYears] = useState<any[]>([])
  const [sessions, setSessions] = useState<any[]>([])
  const [selected, setSelected] = useState<string | null>(null)
  const [msg, setMsg] = useState('')
  const [enrollmentCode, setEnrollmentCode] = useState('')
  const [studentId, setStudentId] = useState('')
  const [academicYearId, setAcademicYearId] = useState('')
  const [practicalSessionId, setPracticalSessionId] = useState('')
  const [originalComputerId, setOriginalComputerId] = useState('')
  const [permanentAssignmentId, setPermanentAssignmentId] = useState('')

  async function login() {
    try {
      setMsg('')
      const data = await api('/api/auth/login', { method: 'POST', body: JSON.stringify({ identity, password }) })
      setUser(data.user)
      await refresh(data.user.labIds?.[0] || labId)
    } catch (e: any) { setMsg(e.message) }
  }

  async function refresh(targetLab = labId) {
    try {
      setMsg('')
      const [pcData, yearData, sessData] = await Promise.all([
        api(`/api/labs/${targetLab}/computers`),
        api('/api/academic-years'),
        api(`/api/labs/${targetLab}/practical-sessions`)
      ])
      setPcs(pcData.computers || [])
      setYears(yearData.academicYears || [])
      setSessions(sessData.practicalSessions || [])
      if ((user?.role === 'SUPER_ADMIN') || identity.includes('admin')) {
        try { const reqData = await api('/api/device-enrollment/requests'); setRequests(reqData.requests || []) } catch {}
      }
    } catch (e: any) { setMsg(e.message) }
  }

  async function createCode() {
    try {
      const data = await api('/api/device-enrollment/codes', { method: 'POST', body: JSON.stringify({ labId, expiresInMinutes: 30 }) })
      setEnrollmentCode(data.enrollmentCode)
      setMsg(`Enrollment code (show once): ${data.enrollmentCode}`)
    } catch (e: any) { setMsg(e.message) }
  }

  async function review(requestId: string, action: 'approve' | 'reject') {
    try {
      await api(`/api/device-enrollment/requests/${requestId}/${action}`, { method: 'POST', body: JSON.stringify({ reason: action === 'approve' ? 'Approved by admin' : 'Rejected by admin' }) })
      await refresh()
    } catch (e: any) { setMsg(e.message) }
  }

  async function assignPermanent() {
    if (!selected) return setMsg('Select a PC first')
    try {
      const payload = { assignmentId: crypto.randomUUID(), studentId, computerId: selected, academicYearId, reason: 'Assigned by faculty/admin' }
      await api(`/api/labs/${labId}/permanent-assignments`, { method: 'POST', body: JSON.stringify(payload) })
      setMsg(`Permanent assignment created for ${studentId} -> ${selected}`)
      await refresh()
    } catch (e: any) { setMsg(e.message) }
  }

  async function assignTemporary() {
    if (!selected) return setMsg('Select a replacement PC first')
    try {
      const payload = { temporaryAssignmentId: crypto.randomUUID(), studentId, permanentAssignmentId, originalComputerId, temporaryComputerId: selected, practicalSessionId, reason: 'Temporary one-session replacement' }
      await api(`/api/labs/${labId}/temporary-assignments`, { method: 'POST', body: JSON.stringify(payload) })
      setMsg(`Temporary replacement created for ${studentId} -> ${selected}`)
      await refresh()
    } catch (e: any) { setMsg(e.message) }
  }

  async function exportPdf() {
    window.open(`${(import.meta as any).env?.VITE_API_URL ?? 'http://127.0.0.1:3001'}/api/labs/${labId}/computers/condition?format=html`, '_blank')
  }

  const selectedPc = pcs.find(p => p.computerId === selected)
  const summary = useMemo(() => ({ total: pcs.length, available: pcs.filter(p => p.status === 'AVAILABLE').length, occupied: pcs.filter(p => p.status === 'OCCUPIED').length, offline: pcs.filter(p => p.status === 'OFFLINE').length }), [pcs])

  if (!user) return <main className="login"><div className="login-card">
    <p className="eyebrow">KALASALINGAM UNIVERSITY</p><h1>KARE ULM Lab Console</h1>
    <p className="muted">Faculty/Admin login (local server)</p>
    <label>User ID / Email<input value={identity} onChange={e => setIdentity(e.target.value)} /></label>
    <label>Password<input type="password" value={password} onChange={e => setPassword(e.target.value)} /></label>
    <button className="primary" onClick={login}>Sign in</button>
    {msg && <p className="muted small">{msg}</p>}
  </div></main>

  return <main className="app">
    <header className="top"><div>
      <p className="eyebrow">KARE ULM SYSTEM</p><h1>Lab PC Console</h1>
      <p className="muted">{user.role}: {user.name || user.userId} · Lab: <input value={labId} onChange={e=>setLabId(e.target.value)} style={{width:120}} /></p>
    </div><div className="actions">
      <button onClick={() => refresh()}>Refresh</button>
      <button onClick={exportPdf}>Export PC Condition PDF</button>
      <button onClick={() => setUser(null)}>Log out</button>
    </div></header>
    {msg && <div className="card" style={{marginBottom:12}}>{msg}</div>}

    <section className="toolbar card">
      <div className="filters">Total {summary.total} · Available {summary.available} · Occupied {summary.occupied} · Offline {summary.offline}</div>
      {user.role === 'SUPER_ADMIN' && <div className="actions"><button className="primary" onClick={createCode}>Create Enrollment Code</button>{enrollmentCode && <span className="muted small">Code: {enrollmentCode}</span>}</div>}
    </section>

    <section className="layout">
      <div className="grid card">
        {pcs.map(pc => (
          <button key={pc.computerId} className={`pc ${String(pc.status).toLowerCase()} ${selected===pc.computerId?'selected':''}`} onClick={() => setSelected(pc.computerId)}>
            <div className="pc-icon">🖥️</div><div className="pc-id">{pc.computerId}</div>
            <div className="pc-status">{pc.status}</div><div className="pc-student">{pc.name || '—'}</div>
          </button>
        ))}
        {pcs.length===0 && <p className="muted">No computers loaded. Check lab ID/server.</p>}
      </div>
      <aside className="card details">
        <h2>PC Details / Assignment</h2>
        {selectedPc ? <p><strong>{selectedPc.computerId}</strong> — {selectedPc.status}</p> : <p className="muted">Select a PC (BookMyShow-style grid).</p>}
        <label>Student ID<input value={studentId} onChange={e=>setStudentId(e.target.value)} placeholder="STU-001" /></label>
        <label>Academic Year
          <select value={academicYearId} onChange={e=>setAcademicYearId(e.target.value)}>
            <option value="">Select academic year</option>
            {years.map((y:any)=><option key={y.academicYearId} value={y.academicYearId}>{y.name} ({y.status})</option>)}
          </select>
        </label>
        <button className="primary" onClick={assignPermanent} disabled={!selected || !studentId || !academicYearId}>Assign Permanent PC</button>

        <h3 style={{marginTop:16}}>Temporary Replacement (one session)</h3>
        <label>Permanent Assignment ID<input value={permanentAssignmentId} onChange={e=>setPermanentAssignmentId(e.target.value)} /></label>
        <label>Original Computer ID<input value={originalComputerId} onChange={e=>setOriginalComputerId(e.target.value)} /></label>
        <label>Practical Session
          <select value={practicalSessionId} onChange={e=>setPracticalSessionId(e.target.value)}>
            <option value="">Select session</option>
            {sessions.map((s:any)=><option key={s.practicalSessionId} value={s.practicalSessionId}>{s.practicalSessionId} ({s.sessionDate})</option>)}
          </select>
        </label>
        <button onClick={assignTemporary} disabled={!selected || !studentId || !permanentAssignmentId || !originalComputerId || !practicalSessionId}>Assign Temporary (1 Session)</button>

        {user.role === 'SUPER_ADMIN' && <>
          <h3 style={{marginTop:20}}>Enrollment Requests</h3>
          {requests.filter(r=>r.status==='PENDING').map(r => (
            <div key={r.requestId} style={{border:'1px solid #dbe5f5',borderRadius:10,padding:10,marginBottom:8}}>
              <div><strong>{r.hostname}</strong> ({r.deviceId})</div>
              <div className="muted small">Lab: {r.requestedLabId} · {r.status}</div>
              <div className="actions" style={{marginTop:8}}>
                <button className="primary" onClick={() => review(r.requestId,'approve')}>Approve</button>
                <button onClick={() => review(r.requestId,'reject')}>Reject</button>
              </div>
            </div>
          ))}
          {requests.filter(r=>r.status==='PENDING').length===0 && <p className="muted small">No pending requests.</p>}
        </>}
      </aside>
    </section>
  </main>
}
