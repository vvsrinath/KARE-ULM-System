import { useMemo, useState } from 'react'
import { api } from './api'

type Pc = { computerId: string; name: string; status: string; lastHeartbeatAt?: string }

export function App() {
  const [identity, setIdentity] = useState('admin@unilab.local')
  const [password, setPassword] = useState('')
  const [user, setUser] = useState<any>(null)
  const [tab, setTab] = useState<'dashboard' | 'admin'>('dashboard')
  const [labId, setLabId] = useState('lab-01')
  const [pcs, setPcs] = useState<Pc[]>([])
  const [requests, setRequests] = useState<any[]>([])
  const [years, setYears] = useState<any[]>([])
  const [sessions, setSessions] = useState<any[]>([])
  const [departments, setDepartments] = useState<any[]>([])
  const [classes, setClasses] = useState<any[]>([])
  const [students, setStudents] = useState<any[]>([])
  const [faculty, setFaculty] = useState<any[]>([])
  const [settings, setSettings] = useState<any[]>([])
  const [selected, setSelected] = useState<string | null>(null)
  const [msg, setMsg] = useState('')
  const [enrollmentCode, setEnrollmentCode] = useState('')
  const [studentId, setStudentId] = useState('')
  const [academicYearId, setAcademicYearId] = useState('')
  const [practicalSessionId, setPracticalSessionId] = useState('')
  const [originalComputerId, setOriginalComputerId] = useState('')
  const [permanentAssignmentId, setPermanentAssignmentId] = useState('')

  // admin form state
  const [dept, setDept] = useState({ departmentId: '', code: '', name: '' })
  const [cls, setCls] = useState({ classId: '', departmentId: '', academicYearId: '', name: '', section: '' })
  const [stu, setStu] = useState({ studentId: '', registrationNumber: '', name: '', departmentId: '', password: '' })
  const [fac, setFac] = useState({ userId: '', identity: '', name: '', password: '', labIds: '' })
  const [yearForm, setYearForm] = useState({ academicYearId: '', name: '', startDate: '', endDate: '', status: 'DRAFT' })
  const [sessForm, setSessForm] = useState({ practicalSessionId: '', subjectCode: '', departmentId: '', facultyId: '', academicYearId: '', classId: '', sessionDate: '', startUtc: '', endUtc: '' })
  const [settingForm, setSettingForm] = useState({ key: '', value: '{}' })

  async function login() {
    try {
      setMsg('')
      const data = await api('/api/auth/login', { method: 'POST', body: JSON.stringify({ identity, password }) })
      setUser(data.user)
      await refresh(data.user.labIds?.[0] || labId, data.user)
    } catch (e: any) { setMsg(e.message) }
  }

  async function refresh(targetLab = labId, u = user) {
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
      if (u?.role === 'SUPER_ADMIN' || identity.includes('admin')) {
        try { const reqData = await api('/api/device-enrollment/requests'); setRequests(reqData.requests || []) } catch {}
        try { const d = await api('/api/departments'); setDepartments(d.departments || []) } catch {}
        try { const c = await api('/api/classes'); setClasses(c.classes || []) } catch {}
        try { const s = await api('/api/students'); setStudents(s.students || []) } catch {}
        try { const f = await api('/api/faculty'); setFaculty(f.faculty || []) } catch {}
        try { const st = await api('/api/settings'); setSettings(st.settings || []) } catch {}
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

  async function createDepartment() {
    try { await api('/api/departments', { method: 'POST', body: JSON.stringify(dept) }); setMsg('Department created'); setDept({ departmentId:'', code:'', name:'' }); await refresh() } catch(e:any){ setMsg(e.message) }
  }
  async function createClass() {
    try { await api('/api/classes', { method: 'POST', body: JSON.stringify(cls) }); setMsg('Class created'); setCls({ classId:'', departmentId:'', academicYearId:'', name:'', section:'' }); await refresh() } catch(e:any){ setMsg(e.message) }
  }
  async function createStudent() {
    try { await api('/api/students', { method: 'POST', body: JSON.stringify({ ...stu, password: stu.password || undefined }) }); setMsg('Student created'); setStu({ studentId:'', registrationNumber:'', name:'', departmentId:'', password:'' }); await refresh() } catch(e:any){ setMsg(e.message) }
  }
  async function createFaculty() {
    try { await api('/api/faculty', { method: 'POST', body: JSON.stringify({ ...fac, labIds: fac.labIds.split(',').map(s=>s.trim()).filter(Boolean) }) }); setMsg('Faculty created'); setFac({ userId:'', identity:'', name:'', password:'', labIds:'' }); await refresh() } catch(e:any){ setMsg(e.message) }
  }
  async function createYear() {
    try { await api('/api/academic-years', { method: 'POST', body: JSON.stringify({ ...yearForm, startDate: new Date(yearForm.startDate).toISOString(), endDate: new Date(yearForm.endDate).toISOString() }) }); setMsg('Academic year created'); await refresh() } catch(e:any){ setMsg(e.message) }
  }
  async function createSession() {
    try {
      const toIso = (v: string) => new Date(v).toISOString().replace('Z', '+00:00')
      await api(`/api/labs/${labId}/practical-sessions`, { method: 'POST', body: JSON.stringify({ ...sessForm, startUtc: toIso(sessForm.startUtc), endUtc: toIso(sessForm.endUtc) }) })
      setMsg('Practical session created'); await refresh()
    } catch(e:any){ setMsg(e.message) }
  }
  async function saveSetting() {
    try { await api(`/api/settings/${encodeURIComponent(settingForm.key)}`, { method: 'PUT', body: JSON.stringify({ value: JSON.parse(settingForm.value), scopeType: 'GLOBAL' }) }); setMsg('Setting saved'); await refresh() } catch(e:any){ setMsg(e.message) }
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
      <button onClick={() => setTab('dashboard')}>Dashboard</button>
      {user.role === 'SUPER_ADMIN' && <button onClick={() => setTab('admin')}>Admin CRUD</button>}
      <button onClick={() => refresh()}>Refresh</button>
      <button onClick={exportPdf}>Export PC Condition PDF</button>
      <button onClick={() => setUser(null)}>Log out</button>
    </div></header>
    {msg && <div className="card" style={{marginBottom:12}}>{msg}</div>}

    {tab === 'dashboard' && <>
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
    </>}

    {tab === 'admin' && user.role === 'SUPER_ADMIN' && <section className="layout" style={{gridTemplateColumns:'1fr 1fr'}}>
      <div className="card details">
        <h2>Departments</h2>
        <label>ID<input value={dept.departmentId} onChange={e=>setDept({...dept,departmentId:e.target.value})} /></label>
        <label>Code<input value={dept.code} onChange={e=>setDept({...dept,code:e.target.value})} /></label>
        <label>Name<input value={dept.name} onChange={e=>setDept({...dept,name:e.target.value})} /></label>
        <button className="primary" onClick={createDepartment}>Create Department</button>
        <ul className="muted small">{departments.map((d:any)=><li key={d.departmentId}>{d.code} - {d.name}</li>)}</ul>

        <h2 style={{marginTop:16}}>Classes</h2>
        <label>Class ID<input value={cls.classId} onChange={e=>setCls({...cls,classId:e.target.value})} /></label>
        <label>Department ID<input value={cls.departmentId} onChange={e=>setCls({...cls,departmentId:e.target.value})} /></label>
        <label>Academic Year ID<input value={cls.academicYearId} onChange={e=>setCls({...cls,academicYearId:e.target.value})} /></label>
        <label>Name<input value={cls.name} onChange={e=>setCls({...cls,name:e.target.value})} /></label>
        <label>Section<input value={cls.section} onChange={e=>setCls({...cls,section:e.target.value})} /></label>
        <button className="primary" onClick={createClass}>Create Class</button>
        <ul className="muted small">{classes.map((c:any)=><li key={c.classId}>{c.name} ({c.classId})</li>)}</ul>

        <h2 style={{marginTop:16}}>Settings</h2>
        <label>Key<input value={settingForm.key} onChange={e=>setSettingForm({...settingForm,key:e.target.value})} placeholder="landing.password" /></label>
        <label>Value (JSON)<input value={settingForm.value} onChange={e=>setSettingForm({...settingForm,value:e.target.value})} /></label>
        <button onClick={saveSetting}>Save Setting</button>
        <ul className="muted small">{settings.map((s:any)=><li key={s.key}>{s.key}</li>)}</ul>
      </div>

      <div className="card details">
        <h2>Students</h2>
        <label>Student ID<input value={stu.studentId} onChange={e=>setStu({...stu,studentId:e.target.value})} /></label>
        <label>Reg No<input value={stu.registrationNumber} onChange={e=>setStu({...stu,registrationNumber:e.target.value})} /></label>
        <label>Name<input value={stu.name} onChange={e=>setStu({...stu,name:e.target.value})} /></label>
        <label>Department ID<input value={stu.departmentId} onChange={e=>setStu({...stu,departmentId:e.target.value})} /></label>
        <label>Password (optional)<input type="password" value={stu.password} onChange={e=>setStu({...stu,password:e.target.value})} /></label>
        <button className="primary" onClick={createStudent}>Create Student</button>
        <ul className="muted small">{students.slice(0,20).map((s:any)=><li key={s.studentId}>{s.registrationNumber} - {s.name}</li>)}</ul>

        <h2 style={{marginTop:16}}>Faculty</h2>
        <label>User ID<input value={fac.userId} onChange={e=>setFac({...fac,userId:e.target.value})} /></label>
        <label>Email/Identity<input value={fac.identity} onChange={e=>setFac({...fac,identity:e.target.value})} /></label>
        <label>Name<input value={fac.name} onChange={e=>setFac({...fac,name:e.target.value})} /></label>
        <label>Password<input type="password" value={fac.password} onChange={e=>setFac({...fac,password:e.target.value})} /></label>
        <label>Lab IDs (comma)<input value={fac.labIds} onChange={e=>setFac({...fac,labIds:e.target.value})} placeholder="lab-01,lab-02" /></label>
        <button className="primary" onClick={createFaculty}>Create Faculty</button>
        <ul className="muted small">{faculty.map((f:any)=><li key={f.userId}>{f.name} ({f.identity})</li>)}</ul>

        <h2 style={{marginTop:16}}>Academic Year</h2>
        <label>ID<input value={yearForm.academicYearId} onChange={e=>setYearForm({...yearForm,academicYearId:e.target.value})} /></label>
        <label>Name<input value={yearForm.name} onChange={e=>setYearForm({...yearForm,name:e.target.value})} placeholder="2025-2026" /></label>
        <label>Start<input type="date" value={yearForm.startDate} onChange={e=>setYearForm({...yearForm,startDate:e.target.value})} /></label>
        <label>End<input type="date" value={yearForm.endDate} onChange={e=>setYearForm({...yearForm,endDate:e.target.value})} /></label>
        <button onClick={createYear}>Create Academic Year</button>

        <h2 style={{marginTop:16}}>Practical Session</h2>
        <label>Session ID<input value={sessForm.practicalSessionId} onChange={e=>setSessForm({...sessForm,practicalSessionId:e.target.value})} /></label>
        <label>Subject Code<input value={sessForm.subjectCode} onChange={e=>setSessForm({...sessForm,subjectCode:e.target.value})} /></label>
        <label>Department ID<input value={sessForm.departmentId} onChange={e=>setSessForm({...sessForm,departmentId:e.target.value})} /></label>
        <label>Faculty ID<input value={sessForm.facultyId} onChange={e=>setSessForm({...sessForm,facultyId:e.target.value})} /></label>
        <label>Academic Year ID<input value={sessForm.academicYearId} onChange={e=>setSessForm({...sessForm,academicYearId:e.target.value})} /></label>
        <label>Class ID<input value={sessForm.classId} onChange={e=>setSessForm({...sessForm,classId:e.target.value})} /></label>
        <label>Date<input type="date" value={sessForm.sessionDate} onChange={e=>setSessForm({...sessForm,sessionDate:e.target.value})} /></label>
        <label>Start (local)<input type="datetime-local" value={sessForm.startUtc} onChange={e=>setSessForm({...sessForm,startUtc:e.target.value})} /></label>
        <label>End (local)<input type="datetime-local" value={sessForm.endUtc} onChange={e=>setSessForm({...sessForm,endUtc:e.target.value})} /></label>
        <button onClick={createSession}>Create Session</button>
      </div>
    </section>}
  </main>
}
