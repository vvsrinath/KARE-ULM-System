import { useEffect, useMemo, useState } from 'react'
import {
  Activity, ArrowUpRight, Bell, CalendarDays, CheckCircle2, CircleHelp,
  ClipboardList, Clock3, Download, LayoutDashboard, LockKeyhole, LogOut,
  Monitor, Plus, Search, Settings, ShieldCheck, Laptop, Power, UserRound,
  UnlockKeyhole, Users, X
} from 'lucide-react'

type Role = 'Admin' | 'Faculty' | 'Student'
type ComputerStatus = 'Available' | 'Occupied' | 'Locked' | 'Offline'
type Computer = { id: string; student: string; status: ComputerStatus; remaining: string }
type Person = { id: string; name: string; department: string; status: 'Active' | 'Inactive' }

const initialComputers: Computer[] = [
  { id: 'PC-01', student: 'A. Kumar', status: 'Occupied', remaining: '42 min' },
  { id: 'PC-02', student: '—', status: 'Available', remaining: 'Ready' },
  { id: 'PC-03', student: 'S. Priya', status: 'Occupied', remaining: '18 min' },
  { id: 'PC-04', student: '—', status: 'Locked', remaining: 'Approval' },
  { id: 'PC-05', student: '—', status: 'Offline', remaining: '8 min ago' }
]

export default function WorkingApp() {
  const [role, setRole] = useState<Role>('Student')
  const [page, setPage] = useState('Overview')
  const [studentSignedIn, setStudentSignedIn] = useState(false)

  if (role === 'Student') {
    return <StudentView
      signedIn={studentSignedIn}
      onSignIn={() => setStudentSignedIn(true)}
      onSignOut={() => setStudentSignedIn(false)}
      onAdministration={() => setRole('Admin')}
    />
  }

  return <ManagementView role={role} setRole={setRole} page={page} setPage={setPage} onStudent={() => { setStudentSignedIn(false); setRole('Student') }} />
}

function StudentView({ signedIn, onSignIn, onSignOut, onAdministration }: { signedIn: boolean; onSignIn: () => void; onSignOut: () => void; onAdministration: () => void }) {
  const [identity, setIdentity] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [seconds, setSeconds] = useState(1122)

  useEffect(() => {
    if (!signedIn) return
    const timer = window.setInterval(() => setSeconds(value => Math.max(0, value - 1)), 1000)
    return () => window.clearInterval(timer)
  }, [signedIn])

  const time = `${String(Math.floor(seconds / 60)).padStart(2, '0')}:${String(seconds % 60).padStart(2, '0')}`

  function submit() {
    if (identity.trim().length < 3 || password.length < 6) {
      setError('Enter a valid registration number and at least 6 password characters.')
      return
    }
    setError('')
    onSignIn()
  }

  if (!signedIn) return (
    <main className="student-shell">
      <header className="student-header">
        <img className="student-university-logo" src="/kare-university-logo.png" alt="Kalasalingam University" />
        <button className="student-admin-link" onClick={onAdministration}>Administration</button>
      </header>
      <section className="student-login-layout">
        <div className="student-login-copy">
          <p className="student-kicker">UNIVERSITY COMPUTER LABORATORY</p>
          <h1>Welcome to<br /><span>KARE ULM System</span></h1>
          <p>Sign in to view your assigned computer and laboratory session.</p>
          <div className="student-lab-status"><i /> Central Lab 01 is accepting sessions</div>
        </div>
        <form className="student-login-card" onSubmit={event => { event.preventDefault(); submit() }}>
          <div className="student-card-heading"><div className="student-avatar"><UserRound size={20} /></div><div><p>Student access</p><h2>Sign in</h2></div></div>
          <label>Registration number<input value={identity} onChange={e => setIdentity(e.target.value)} placeholder="Enter registration number" /></label>
          <label>Password<input value={password} onChange={e => setPassword(e.target.value)} type="password" placeholder="Enter password" /></label>
          {error && <p className="form-error">{error}</p>}
          <button className="student-primary" type="submit">Continue</button>
          <p className="student-security-note"><ShieldCheck size={14} /> Demo sign-in · no credentials are sent</p>
        </form>
      </section>
      <footer className="student-footer"><span>KARE ULM System</span><span>Kalasalingam University</span></footer>
    </main>
  )

  return (
    <main className="student-session-shell">
      <header className="session-header">
        <img className="session-logo" src="/kare-university-logo.png" alt="Kalasalingam University" />
        <div className="session-header-actions"><span><i /> Server connected</span><button onClick={onSignOut}><LogOut size={16} /> Sign out</button></div>
      </header>
      <section className="student-session-content">
        <p className="session-date">MONDAY, 14 DECEMBER</p>
        <h1>Good morning, {identity || 'Student'}</h1>
        <section className="active-session-card">
          <div className="session-card-top"><div><span className="session-status"><i /> Session active</span><h2>Central Laboratory 01</h2><p>Programming Lab · Computer PC-03</p></div><div className="session-time"><Clock3 size={18} /><div><span>Remaining</span><strong>{time}</strong></div></div></div>
          <div className="session-progress"><span style={{ width: `${Math.max(5, seconds / 1122 * 100)}%` }} /></div>
          <div className="session-details"><div><span>Session ends</span><strong>11:30 AM</strong></div><div><span>Registration</span><strong>{identity || '9924000123'}</strong></div><div><span>Computer</span><strong>PC-03</strong></div></div>
        </section>
        <section className="session-grid"><article><div className="session-grid-icon"><ClipboardList size={19} /></div><div><span>Today's attendance</span><strong>Recorded</strong></div><CheckCircle2 size={18} className="green-check" /></article><article><div className="session-grid-icon"><Monitor size={19} /></div><div><span>Computer status</span><strong>Occupied</strong></div><i className="live-dot" /></article></section>
      </section>
    </main>
  )
}

function ManagementView({ role, setRole, page, setPage, onStudent }: { role: Role; setRole: (role: Role) => void; page: string; setPage: (page: string) => void; onStudent: () => void }) {
  const [computers, setComputers] = useState(initialComputers)
  const [forceMode, setForceMode] = useState(false)
  const [query, setQuery] = useState('')
  const [toast, setToast] = useState('')
  const [modal, setModal] = useState<'computer' | 'student' | 'faculty' | 'lab' | 'schedule' | 'help' | null>(null)
  const [students, setStudents] = useState<Person[]>([
    { id: '9924000121', name: 'A. Kumar', department: 'CSE', status: 'Active' },
    { id: '9924000142', name: 'S. Priya', department: 'ECE', status: 'Active' },
    { id: '9924000118', name: 'R. Devi', department: 'MECH', status: 'Inactive' }
  ])
  const [faculty, setFaculty] = useState<Person[]>([
    { id: 'FAC-001', name: 'Dr. M. Raman', department: 'CSE', status: 'Active' },
    { id: 'FAC-002', name: 'Prof. S. Iyer', department: 'ECE', status: 'Active' }
  ])
  const [labs, setLabs] = useState<string[][]>([
    ['Central Lab 01', 'LAB-01', '24', 'Active'],
    ['Programming Lab 02', 'LAB-02', '18', 'Active']
  ])

  useEffect(() => {
    if (!toast) return
    const timer = window.setTimeout(() => setToast(''), 2800)
    return () => window.clearTimeout(timer)
  }, [toast])

  const nav = role === 'Admin'
    ? [['Overview', LayoutDashboard], ['Labs', Monitor], ['Computers', Monitor], ['Sessions', Clock3], ['Attendance', ClipboardList], ['Students', Users], ['Faculty', UserRound], ['Schedule', CalendarDays]]
    : [['Overview', LayoutDashboard], ['Computers', Monitor], ['Sessions', Clock3], ['Attendance', ClipboardList], ['Students', Users]]

  function changeComputer(id: string, status: ComputerStatus) {
    setComputers(items => items.map(pc => pc.id === id ? { ...pc, status, student: status === 'Available' ? '—' : pc.student, remaining: status === 'Available' ? 'Ready' : status === 'Locked' ? 'Approval' : pc.remaining } : pc))
    setToast(`${id} changed to ${status.toLowerCase()}`)
  }

  function exportCsv() {
    const rows = [['Section', page], ['Lab', 'Central Lab 01'], ['Generated', new Date().toISOString()]]
    const csv = rows.map(row => row.map(value => `"${value}"`).join(',')).join('\n')
    const link = document.createElement('a')
    link.href = URL.createObjectURL(new Blob([csv], { type: 'text/csv' }))
    link.download = `unilab-${page.toLowerCase()}-${new Date().toISOString().slice(0, 10)}.csv`
    link.click()
    URL.revokeObjectURL(link.href)
    setToast('Report exported')
  }

  const filtered = useMemo(() => computers.filter(pc => `${pc.id} ${pc.student} ${pc.status}`.toLowerCase().includes(query.toLowerCase())), [computers, query])

  return <div className="app-shell">
    <aside className="sidebar">
      <div className="brand"><img className="admin-university-logo" src="/kare-university-logo.png" alt="Kalasalingam University" /></div>
      <button className="lab-selector"><span className="lab-selector-dot" /><span><small>Working lab</small><strong>Central Lab 01</strong></span></button>
      <p className="nav-heading">WORKSPACE</p>
      <nav>{nav.map(([name, Icon]: any) => <button key={name} className={`nav-item ${page === name ? 'active' : ''}`} onClick={() => setPage(name)}><Icon size={18} /><span>{name}</span></button>)}</nav>
      {role === 'Admin' && <><p className="nav-heading system-heading">SYSTEM</p><button className={`nav-item ${page === 'Settings' ? 'active' : ''}`} onClick={() => setPage('Settings')}><Settings size={18} /><span>Settings</span></button></>}
      <div className="sidebar-footer"><button className="help-link" onClick={() => setModal('help')}><CircleHelp size={18} /><span><strong>Need help?</strong><small>Open lab guide</small></span></button><button className="profile" onClick={onStudent}><div className="avatar">{role === 'Faculty' ? 'F' : 'SA'}</div><div className="profile-copy"><strong>{role === 'Faculty' ? 'Faculty Member' : 'System Administrator'}</strong><span>{role}</span></div><LogOut size={17} /></button></div>
    </aside>

    <main className="main">
      <header className="topbar"><div><span className="workspace-name">Laboratory workspace</span><b>{page}</b></div><div className="top-actions"><span className="connection-state"><i />Demo workspace</span><button className="icon-button" onClick={() => setToast('No unread notifications')}><Bell size={18} /></button><select className="role-select" value={role} onChange={e => { setRole(e.target.value as Role); setPage('Overview') }}><option>Admin</option><option>Faculty</option><option>Student</option></select></div></header>
      <div className="content">
        {page === 'Overview' && <Overview forceMode={forceMode} setForceMode={setForceMode} computers={filtered} query={query} setQuery={setQuery} changeComputer={changeComputer} exportCsv={exportCsv} />}
        {page !== 'Overview' && <ManagementPage
          canManage={role === 'Admin'}
          page={page}
          rows={page === 'Students'
            ? students.map(s => [s.name, s.id, s.department, s.status])
            : page === 'Faculty'
              ? faculty.map(f => [f.name, f.department, 'Central Lab 01', f.status])
              : page === 'Labs' ? labs : page === 'Computers'
                ? computers.map(computer => [computer.id, computer.student, computer.status, computer.remaining])
                : undefined}
          exportCsv={exportCsv}
          onAdd={() => setModal(page === 'Students' ? 'student' : page === 'Faculty' ? 'faculty' : page === 'Labs' ? 'lab' : page === 'Computers' ? 'computer' : page === 'Schedule' ? 'schedule' : null)}
        />}
        <footer className="footer"><span>KARE ULM System · Kalasalingam University</span><span><ShieldCheck size={14} />Local-first preview</span></footer>
      </div>
    </main>

    {toast && <div className="toast"><CheckCircle2 size={16} />{toast}</div>}
    {modal && <ActionModal
      type={modal}
      students={students}
      setStudents={setStudents}
      faculty={faculty}
      setFaculty={setFaculty}
      labs={labs}
      setLabs={setLabs}
      computers={computers}
      setComputers={setComputers}
      onClose={() => setModal(null)}
      onToast={setToast}
    />}
  </div>
}

function Overview({ forceMode, setForceMode, computers, query, setQuery, changeComputer, exportCsv }: { forceMode: boolean; setForceMode: (value: boolean) => void; computers: Computer[]; query: string; setQuery: (value: string) => void; changeComputer: (id: string, status: ComputerStatus) => void; exportCsv: () => void }) {
  return <><section className="page-heading"><div><p className="date-line">MONDAY, 14 DECEMBER</p><h1>Laboratory overview</h1><p>Central Lab 01 · Operational summary</p></div><button className="primary-button" onClick={exportCsv}><Download size={15} /> Export report</button></section><section className="stats-grid"><Stat icon={<Monitor />} label="Computers" value="24" foot="18 available" /><Stat icon={<Users />} label="Students today" value="120" foot="18 active now" /><Stat icon={<Activity />} label="Active sessions" value="18" foot="Ends after 3 PM" /><Stat icon={<CheckCircle2 />} label="Attendance" value="98%" foot="146 recorded" /></section><section className="policy-panel"><div className="policy-mark"><Power size={20} /></div><div className="policy-copy"><div className="policy-title"><h2>Force Mode</h2><span className="policy-state">{forceMode ? 'REQUEST PENDING' : 'NOT REQUESTED'}</span></div><p>{forceMode ? 'Windows confirmation is pending.' : 'No Windows restriction is currently requested.'}</p><small>Requested policy and confirmed enforcement remain separate.</small></div><button className={`toggle ${forceMode ? 'enabled' : ''}`} role="switch" aria-checked={forceMode} onClick={() => setForceMode(!forceMode)}><span /></button></section><ComputerGrid computers={computers} query={query} setQuery={setQuery} changeComputer={changeComputer} /></>
}

function ComputerGrid({ computers, query, setQuery, changeComputer }: { computers: Computer[]; query: string; setQuery: (value: string) => void; changeComputer: (id: string, status: ComputerStatus) => void }) {
  return <section className="computer-section"><div className="section-heading"><div><h2>Computer room</h2><p>Central Lab · 24 systems</p></div><div className="search-box"><Search size={16} /><input value={query} onChange={e => setQuery(e.target.value)} placeholder="Find a computer" /></div></div><div className="computer-grid">{computers.map(pc => <article className="pc-card" key={pc.id}><div className="pc-card-head"><div className="pc-icon"><Laptop size={19} /></div><span className={`status ${pc.status.toLowerCase()}`}><i />{pc.status}</span></div><div className="pc-name"><h3>{pc.id}</h3><button><ArrowUpRight size={16} /></button></div><p className="pc-room">Central Lab</p><dl><div><dt>Student</dt><dd>{pc.student}</dd></div><div><dt>Session</dt><dd>{pc.remaining}</dd></div></dl><div className="pc-actions"><button onClick={() => changeComputer(pc.id, 'Locked')} disabled={pc.status === 'Offline'}><LockKeyhole size={15} />Lock</button><button onClick={() => changeComputer(pc.id, 'Available')} disabled={pc.status === 'Offline'}><UnlockKeyhole size={15} />Release</button></div></article>)}</div></section>
}

function ManagementPage({ page, rows, exportCsv, onAdd, canManage }: { page: string; rows?: string[][]; exportCsv: () => void; onAdd: () => void; canManage: boolean }) {
  const tables: Record<string, { subtitle: string; columns: string[]; rows: string[][] }> = {
    Computers: { subtitle: 'Central Lab 01 · 24 systems', columns: ['Computer', 'Student', 'Status', 'Session'], rows: rows ?? [['PC-01', 'A. Kumar', 'Occupied', '42 min']] },
    Sessions: { subtitle: 'Today · Central Lab 01', columns: ['Student', 'Computer', 'Time', 'Status'], rows: [['A. Kumar', 'PC-01', '09:15 – 11:15', 'Active'], ['S. Priya', 'PC-03', '09:15 – 11:15', 'Active'], ['R. Devi', 'PC-07', '11:30 – 01:30', 'Upcoming']] },
    Attendance: { subtitle: 'Monday, 14 December', columns: ['Student', 'Registration', 'Session', 'Status'], rows: [['A. Kumar', '9924000121', '09:15 AM', 'Present'], ['S. Priya', '9924000142', '09:18 AM', 'Present'], ['R. Devi', '9924000118', '—', 'Pending']] },
    Students: { subtitle: 'Central Lab 01 assignments', columns: ['Name', 'Registration', 'Department', 'Status'], rows: rows ?? [['A. Kumar', '9924000121', 'CSE', 'Active']] },
    Faculty: { subtitle: 'Assigned laboratory staff', columns: ['Name', 'Department', 'Laboratories', 'Status'], rows: rows ?? [['Dr. M. Raman', 'CSE', 'Lab 01, Lab 02', 'Active']] },
    Labs: { subtitle: 'University laboratory registry', columns: ['Lab name', 'Lab ID', 'Computers', 'Status'], rows: rows ?? [['Central Lab 01', 'LAB-01', '24', 'Active']] },
    Schedule: { subtitle: 'Weekly schedule · Central Lab 01', columns: ['Day', 'Session', 'Class', 'Faculty'], rows: [['Monday', '09:15 – 11:15', 'CSE III A', 'Dr. Raman'], ['Monday', '11:30 – 01:30', 'ECE II B', 'Prof. Iyer'], ['Tuesday', '09:15 – 11:15', 'MECH III C', 'Dr. Rao']] },
    Settings: { subtitle: 'Local laboratory configuration', columns: ['Setting', 'Value', 'Status'], rows: [['Lab identity', 'Central Lab 01', 'Configured'], ['Database', 'Local MongoDB', 'Not connected'], ['Windows policy', 'Not connected', 'Needs setup']] }
  }
  const table = tables[page] ?? tables.Computers
  const canAdd = canManage && ['Students', 'Faculty', 'Labs', 'Computers', 'Schedule'].includes(page)
  return <><section className="page-heading"><div><p className="date-line">KALASALINGAM UNIVERSITY</p><h1>{page}</h1><p>{table.subtitle}</p></div><div className="page-actions">{canAdd && <button className="secondary-button" onClick={onAdd}><Plus size={15} />Add new</button>}<button className="primary-button" onClick={exportCsv}><Download size={15} />Export</button></div></section><section className="data-table"><div className="data-table-head" style={{ gridTemplateColumns: `repeat(${table.columns.length}, 1fr)` }}>{table.columns.map(column => <strong key={column}>{column}</strong>)}</div>{table.rows.map((row, index) => <div className="data-table-row" style={{ gridTemplateColumns: `repeat(${table.columns.length}, 1fr)` }} key={index}>{row.map((value, cell) => <span key={cell}>{value}</span>)}</div>)}</section></>
}

function ActionModal({ type, students, setStudents, faculty, setFaculty, labs, setLabs, computers, setComputers, onClose, onToast }: { type: 'computer' | 'student' | 'faculty' | 'lab' | 'schedule' | 'help'; students: Person[]; setStudents: (students: Person[]) => void; faculty: Person[]; setFaculty: (faculty: Person[]) => void; labs: string[][]; setLabs: (labs: string[][]) => void; computers: Computer[]; setComputers: (computers: Computer[]) => void; onClose: () => void; onToast: (message: string) => void }) {
  const [name, setName] = useState('')
  const [id, setId] = useState('')
  const [department, setDepartment] = useState('CSE')

  function submit() {
    if (type === 'student') {
      if (!name.trim() || !id.trim()) return
      setStudents([...students, { id: id.trim(), name: name.trim(), department, status: 'Active' }])
      onToast('Student added')
    } else if (type === 'faculty') {
      if (!name.trim() || !id.trim()) return
      setFaculty([...faculty, { id: id.trim(), name: name.trim(), department, status: 'Active' }])
      onToast('Faculty member added')
    } else if (type === 'lab') {
      if (!name.trim() || !id.trim()) return
      setLabs([...labs, [name.trim(), id.trim().toUpperCase(), '0', 'Active']])
      onToast('Laboratory created')
    } else if (type === 'computer') {
      if (!id.trim()) return
      const computerId = id.trim().toUpperCase()
      if (!computers.some(computer => computer.id === computerId)) {
        setComputers([...computers, { id: computerId, student: '—', status: 'Available', remaining: 'Ready' }])
      }
      onToast(computerId ? 'Computer registration saved' : 'Computer ID is required')
    } else {
      onToast(type === 'schedule' ? 'Schedule saved' : 'Lab guide opened')
    }
    onClose()
  }

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div className="action-modal" onClick={event => event.stopPropagation()}>
        <button className="modal-close" onClick={onClose}><X size={16} /></button>
        <p className="date-line">KALASALINGAM UNIVERSITY</p>
        <h2>{type === 'help' ? 'Lab guide' : type === 'student' ? 'Add student' : type === 'faculty' ? 'Add faculty member' : type === 'lab' ? 'Create laboratory' : type === 'computer' ? 'Register computer' : 'Add schedule'}</h2>
        {type === 'help' ? (
          <p className="action-copy">Use Labs to manage laboratory records, Computers to lock or release systems, Students and Faculty to maintain assigned users, and Schedule for recurring sessions.</p>
        ) : (
          <>
            {(type === 'student' || type === 'faculty' || type === 'lab') && (
              <label>{type === 'lab' ? 'Lab name' : type === 'faculty' ? 'Faculty name' : 'Student name'}
                <input value={name} onChange={e => setName(e.target.value)} placeholder={type === 'lab' ? 'Central Lab 03' : 'Full name'} />
              </label>
            )}
            {(type === 'student' || type === 'faculty') && (
              <><label>{type === 'faculty' ? 'Faculty ID' : 'Registration number'}
                <input value={id} onChange={e => setId(e.target.value)} placeholder={type === 'faculty' ? 'FAC-003' : '9924000123'} />
              </label><label>Department
                <select value={department} onChange={e => setDepartment(e.target.value)}><option>CSE</option><option>ECE</option><option>MECH</option><option>EEE</option></select>
              </label></>
            )}
            {type === 'lab' && <label>Lab ID<input value={id} onChange={e => setId(e.target.value)} placeholder="LAB-03" /></label>}
            {type === 'computer' && <label>Computer ID<input value={id} onChange={e => setId(e.target.value)} placeholder="PC-06" /></label>}
            {type === 'schedule' && <><label>Class<input value={name} onChange={e => setName(e.target.value)} placeholder="CSE III A" /></label><label>Session ID<input value={id} onChange={e => setId(e.target.value)} placeholder="09:15 – 11:15" /></label></>}
            <button className="primary-button full" onClick={submit}>Save</button>
          </>
        )}
      </div>
    </div>
  )
}

function Stat({ icon, label, value, foot }: { icon: React.ReactNode; label: string; value: string; foot: string }) {
  return <article className="stat-card"><div className="stat-label"><span>{label}</span><i>{icon}</i></div><strong>{value}</strong><small>{foot}</small></article>
}
