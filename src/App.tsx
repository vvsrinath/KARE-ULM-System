import { useMemo, useState } from 'react'
import {
  Activity, Monitor, Users, Clock3, ShieldCheck, Search, Bell,
  LayoutDashboard, Computer, CalendarDays, ClipboardList, Settings,
  Power, LockKeyhole, UnlockKeyhole, ChevronDown, CircleHelp, LogOut,
  Laptop, CheckCircle2, AlertTriangle, ArrowUpRight, UserRound
} from 'lucide-react'

type PcStatus = 'Available' | 'Occupied' | 'Locked' | 'Offline'
type ComputerItem = { id: string; room: string; student: string; status: PcStatus; remaining: string }

const initialComputers: ComputerItem[] = [
  { id: 'PC-01', room: 'Central Lab', student: 'A. Kumar', status: 'Occupied', remaining: '42 min left' },
  { id: 'PC-02', room: 'Central Lab', student: '—', status: 'Available', remaining: 'Ready' },
  { id: 'PC-03', room: 'Central Lab', student: 'S. Priya', status: 'Occupied', remaining: '18 min left' },
  { id: 'PC-04', room: 'Central Lab', student: '—', status: 'Locked', remaining: 'Needs approval' },
  { id: 'PC-05', room: 'Central Lab', student: '—', status: 'Offline', remaining: 'Last seen 8 min ago' }
]

export default function App() {
  const [page, setPage] = useState('Overview')
  const [role, setRole] = useState<'Admin' | 'Faculty' | 'Student'>('Student')
  const [forceMode, setForceMode] = useState(false)
  const [query, setQuery] = useState('')
  const [computers, setComputers] = useState(initialComputers)
  const [studentSignedIn, setStudentSignedIn] = useState(false)
  const [notice, setNotice] = useState('Demo workspace · No lab server is connected')

  const filtered = useMemo(
    () => computers.filter(pc => `${pc.id} ${pc.student} ${pc.status}`.toLowerCase().includes(query.toLowerCase())),
    [computers, query]
  )

  function toggleForceMode() {
    const next = !forceMode
    setForceMode(next)
  }

  function setPcStatus(id: string, status: PcStatus) {
    setComputers(items => items.map(pc => pc.id === id
      ? { ...pc, status, student: status === 'Available' ? '—' : pc.student }
      : pc))
  }

  if (role === 'Student') {
    return <StudentExperience
      signedIn={studentSignedIn}
      onSignIn={() => setStudentSignedIn(true)}
      onSignOut={() => setStudentSignedIn(false)}
      onAdministration={() => setRole('Admin')}
    />
  }

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <img className="admin-university-logo" src="/kare-university-logo.png" alt="Kalasalingam University" />
        </div>

        <button className="lab-selector">
          <span className="lab-selector-dot" />
          <span><small>Working lab</small><strong>Central Lab 01</strong></span>
          <ChevronDown size={16} />
        </button>

        <p className="nav-heading">MAIN</p>
        <nav className="navigation" aria-label="Main navigation">
          {[
            ['Overview', LayoutDashboard], ['Computers', Monitor], ['Sessions', Clock3],
            ['Attendance', ClipboardList], ['Students', Users],
            ...(role === 'Admin' ? [['Schedule', CalendarDays], ['Faculty', Users]] : [])
          ].map(([name, Icon]: any) => (
            <button key={name} className={`nav-item ${page === name ? 'active' : ''}`} onClick={() => setPage(name)}>
              <Icon size={18} strokeWidth={1.8} /><span>{name}</span>
            </button>
          ))}
        </nav>

        {role === 'Admin' && <><p className="nav-heading system-heading">SYSTEM</p>
        <button className={`nav-item ${page === 'Settings' ? 'active' : ''}`} onClick={() => setPage('Settings')}>
          <Settings size={18} strokeWidth={1.8} /><span>Settings</span>
        </button></>}

        <div className="sidebar-footer">
          <button className="help-link"><CircleHelp size={18} /><span><strong>Need a hand?</strong><small>Open lab guide</small></span></button>
          <button className="profile" onClick={() => { setStudentSignedIn(false); setRole('Student') }}>
            <div className="avatar">{role === 'Faculty' ? 'F' : 'SA'}</div>
            <div className="profile-copy"><strong>{role === 'Faculty' ? 'Faculty Member' : 'System Administrator'}</strong><span>{role === 'Faculty' ? 'Faculty' : 'Super Admin'}</span></div>
            <LogOut size={17} />
          </button>
        </div>
      </aside>

      <main className="main">
        <header className="topbar">
          <div><span className="workspace-name">Laboratory workspace</span><b>{page}</b></div>
          <div className="top-actions">
            <span className="connection-state"><i />Demo workspace</span>
            <button className="icon-button" aria-label="Notifications"><Bell size={18} /><span className="notification-dot" /></button>
            <select className="role-select" value={role} onChange={e => { setRole(e.target.value as any); setPage('Overview') }} aria-label="Preview role">
              <option>Admin</option><option>Faculty</option><option>Student</option>
            </select>
          </div>
        </header>

        <div className="content">
          {page !== 'Overview' ? <ManagementPage page={page === 'Schedule' ? 'Schedules' : page} /> : <>
            <section className="page-heading">
              <div><p className="date-line">MONDAY, 14 DECEMBER</p><h1>Good morning</h1><p>Here is what is happening across the laboratory today.</p></div>
              <button className="primary-button" onClick={() => { setStudentSignedIn(false); setRole('Student') }}>Open student view</button>
            </section>

            <div className="notice" role="status"><AlertTriangle size={16} /><span>{notice}</span></div>

            <section className="stats-grid" aria-label="Laboratory summary">
              <Stat icon={<Monitor />} label="Registered computers" value="24" foot="18 ready for use" />
              <Stat icon={<Users />} label="Students today" value="120" foot="12 sessions pending" />
              <Stat icon={<Activity />} label="Active sessions" value="18" foot="Most finish after 3 PM" />
              <Stat icon={<CheckCircle2 />} label="Attendance" value="98%" foot="Compared with last Monday" />
            </section>

            <section className="policy-panel">
              <div className="policy-mark"><Power size={20} /></div>
              <div className="policy-copy">
                <div className="policy-title"><h2>Force Mode</h2><span className={`policy-state ${forceMode ? 'requested' : ''}`}>{forceMode ? 'REQUEST PENDING' : 'NOT REQUESTED'}</span></div>
                <p>{forceMode ? 'A Windows policy change is requested in this preview.' : 'No Windows restriction is currently requested.'}</p>
                <small>Requested policy and confirmed Windows enforcement are always shown separately.</small>
              </div>
              <button className={`toggle ${forceMode ? 'enabled' : ''}`} role="switch" aria-checked={forceMode} aria-label="Force Mode" onClick={toggleForceMode}><span /></button>
            </section>

            <section className="computer-section">
              <div className="section-heading">
                <div><h2>Computer room</h2><p>Central Lab 01 · 24 systems</p></div>
                <div className="search-box"><Search size={16} /><input value={query} onChange={e => setQuery(e.target.value)} placeholder="Find a computer"/><button aria-label="Clear search" onClick={() => setQuery('')} className={query ? 'clear visible' : 'clear'}>×</button></div>
              </div>

              <div className="computer-grid">
                {filtered.map(pc => <article className="pc-card" key={pc.id}>
                  <div className="pc-card-head"><div className="pc-icon"><Laptop size={19} /></div><span className={`status ${pc.status.toLowerCase()}`}><i />{pc.status}</span></div>
                  <div className="pc-name"><h3>{pc.id}</h3><button aria-label={`Open ${pc.id} details`}><ArrowUpRight size={16} /></button></div>
                  <p className="pc-room">{pc.room}</p>
                  <dl><div><dt>Student</dt><dd>{pc.student}</dd></div><div><dt>Session</dt><dd>{pc.remaining}</dd></div></dl>
                  <div className="pc-actions">
                    <button onClick={() => setPcStatus(pc.id, 'Locked')} disabled={pc.status === 'Offline'}><LockKeyhole size={15} />Lock</button>
                    <button onClick={() => setPcStatus(pc.id, 'Available')} disabled={pc.status === 'Offline'}><UnlockKeyhole size={15} />Release</button>
                  </div>
                </article>)}
              </div>
            </section>

          </>
          }
          <footer className="footer"><span>UniLab Access · Kalasalingam University</span><span><ShieldCheck size={14} />Local-first preview</span></footer>
        </div>
      </main>
    </div>
  )
}

function Stat({ icon, label, value, foot }: { icon: React.ReactNode; label: string; value: string; foot: string }) {
  return <article className="stat-card"><div className="stat-label"><span>{label}</span><i>{icon}</i></div><strong>{value}</strong><small>{foot}</small></article>
}

function StudentExperience({ signedIn, onSignIn, onSignOut, onAdministration }: { signedIn: boolean; onSignIn: () => void; onSignOut: () => void; onAdministration: () => void }) {
  const [identity, setIdentity] = useState('')
  const [password, setPassword] = useState('')

  if (!signedIn) {
    return <main className="student-shell">
      <header className="student-header">
        <img className="student-university-logo" src="/kare-university-logo.png" alt="Kalasalingam Academy of Research and Higher Education" />
        <button className="student-admin-link" onClick={onAdministration}>Administration</button>
      </header>
      <section className="student-login-layout">
        <div className="student-login-copy">
          <p className="student-kicker">UNIVERSITY COMPUTER LABORATORY</p>
          <h1>Welcome to<br /><span>UniLab Access</span></h1>
          <p>Sign in to view your assigned computer, laboratory session and remaining time.</p>
          <div className="student-lab-status"><i /> Central Lab 01 is accepting sessions</div>
        </div>
        <div className="student-login-card">
          <div className="student-card-heading"><div className="student-avatar"><UserRound size={20} /></div><div><p>Student access</p><h2>Sign in</h2></div></div>
          <label>Registration number<input value={identity} onChange={e => setIdentity(e.target.value)} placeholder="Enter registration number" /></label>
          <label>Password<input value={password} onChange={e => setPassword(e.target.value)} type="password" placeholder="Enter password" /></label>
          <button className="student-primary" onClick={onSignIn} disabled={!identity.trim() || !password.trim()}>Continue</button>
          <p className="student-security-note"><ShieldCheck size={14} /> Demo access · Server authentication is not connected</p>
        </div>
      </section>
      <footer className="student-footer"><span>UniLab Access</span><span>Kalasalingam University</span></footer>
    </main>
  }

  return <main className="student-session-shell">
    <header className="session-header">
      <img className="session-logo" src="/kare-university-logo.png" alt="Kalasalingam University" />
      <div className="session-header-actions"><span><i /> Server connected</span><button onClick={onSignOut}><LogOut size={16} /> Sign out</button></div>
    </header>
    <section className="student-session-content">
      <p className="session-date">MONDAY, 14 DECEMBER</p>
      <h1>Good morning, Srinath</h1>
      <section className="active-session-card">
        <div className="session-card-top"><div><span className="session-status"><i /> Session active</span><h2>Central Laboratory 01</h2><p>Programming Lab · Computer PC-03</p></div><div className="session-time"><Clock3 size={18} /><div><span>Remaining</span><strong>18:42</strong></div></div></div>
        <div className="session-progress"><span /></div>
        <div className="session-details"><div><span>Session ends</span><strong>11:30 AM</strong></div><div><span>Registration</span><strong>9924000123</strong></div><div><span>Computer</span><strong>PC-03</strong></div></div>
      </section>
      <section className="session-grid"><article><div className="session-grid-icon"><ClipboardList size={19} /></div><div><span>Today's attendance</span><strong>Recorded</strong></div><CheckCircle2 size={18} className="green-check" /></article><article><div className="session-grid-icon"><Monitor size={19} /></div><div><span>Computer status</span><strong>Occupied</strong></div><i className="live-dot" /></article></section>
    </section>
  </main>
}

function ManagementPage({ page }: { page: string }) {
  const data: Record<string, { subtitle: string; columns: string[]; rows: string[][] }> = {
    Computers: { subtitle: 'Central Lab 01 · 24 systems', columns: ['Computer', 'Student', 'Status', 'Session'], rows: [['PC-01', 'A. Kumar', 'Occupied', '42 min'], ['PC-02', '—', 'Available', 'Ready'], ['PC-03', 'S. Priya', 'Occupied', '18 min'], ['PC-04', '—', 'Locked', 'Approval'], ['PC-05', '—', 'Offline', '8 min ago']] },
    Sessions: { subtitle: 'Today · Central Lab 01', columns: ['Student', 'Computer', 'Time', 'Status'], rows: [['A. Kumar', 'PC-01', '09:15 – 11:15', 'Active'], ['S. Priya', 'PC-03', '09:15 – 11:15', 'Active'], ['R. Devi', 'PC-07', '11:30 – 01:30', 'Upcoming']] },
    Attendance: { subtitle: 'Monday, 14 December', columns: ['Student', 'Registration', 'Session', 'Status'], rows: [['A. Kumar', '9924000121', '09:15 AM', 'Present'], ['S. Priya', '9924000142', '09:18 AM', 'Present'], ['R. Devi', '9924000118', '—', 'Pending']] },
    Students: { subtitle: 'Central Lab 01 assignments', columns: ['Name', 'Registration', 'Department', 'Status'], rows: [['A. Kumar', '9924000121', 'CSE', 'Active'], ['S. Priya', '9924000142', 'ECE', 'Active'], ['R. Devi', '9924000118', 'MECH', 'Inactive']] },
    Schedules: { subtitle: 'Weekly schedule · Central Lab 01', columns: ['Day', 'Session', 'Class', 'Faculty'], rows: [['Monday', '09:15 – 11:15', 'CSE III A', 'Dr. Raman'], ['Monday', '11:30 – 01:30', 'ECE II B', 'Prof. Iyer'], ['Tuesday', '09:15 – 11:15', 'MECH III C', 'Dr. Rao']] },
    Settings: { subtitle: 'Local laboratory configuration', columns: ['Setting', 'Value', 'Status'], rows: [['Lab identity', 'Central Lab 01', 'Configured'], ['Database', 'Local MongoDB', 'Not connected'], ['Windows policy', 'Not connected', 'Needs setup']] }
  }
  const table = data[page] ?? data.Computers

  return <><section className="page-heading"><div><p className="date-line">KALASALINGAM UNIVERSITY</p><h1>{page}</h1><p>{table.subtitle}</p></div><button className="primary-button">Export</button></section><section className="data-table"><div className="data-table-head">{table.columns.map(column => <strong key={column}>{column}</strong>)}</div>{table.rows.map((row, index) => <div className="data-table-row" key={index}>{row.map((value, cell) => <span key={cell}>{value}</span>)}</div>)}</section></>
}
