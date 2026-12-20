import { useEffect, useState } from 'react'
import { Navigate, NavLink, Route, Routes, useLocation } from 'react-router-dom'
import type { ReactNode } from 'react'
import { Brand } from './components/Brand'
import { AboutModal } from './components/AboutModal'
import { ConnectionBanner } from './components/ConnectionBanner'
import { SemesterBanner, SemesterLockedScreen, useSemesterStatus } from './components/SemesterStatus'
import { todayISTLong } from './utils/datetime'
import { BRAND } from './branding'
import { useAuth } from './context/AuthContext'
import { DashboardPage } from './pages/DashboardPage'
import { LoginPage } from './pages/LoginPage'
import { HelpPage } from './pages/HelpPage'
import { AdminPage } from './pages/AdminPage'
import { SessionsPage } from './pages/SessionsPage'
import { PCAllocationPage } from './pages/PCAllocationPage'
import { AttendancePage } from './pages/AttendancePage'
import { ExamModePage } from './pages/ExamModePage'
import { MaintenancePage } from './pages/MaintenancePage'
import { ReportsPage } from './pages/ReportsPage'
import { AuditLogsPage } from './pages/AuditLogsPage'
import { SettingsPage } from './pages/SettingsPage'
import { StudentsPage } from './pages/StudentsPage'
import { FacultyPage } from './pages/FacultyPage'
import { ComputerManagementPage } from './pages/ComputerManagementPage'
import {
  AcademicYearsPage,
  ClassSectionsPage,
  DepartmentsPage,
  FacultyAssignmentsPage,
  PracticalsPage,
  SemestersPage,
  SubjectsPage,
  TimetablePage,
} from './pages/AcademicPages'

type NavItem = { label: string; path: string; adminOnly?: boolean }
type NavGroup = { title: string; items: NavItem[] }

const navGroups: NavGroup[] = [
  { title: 'Home', items: [{ label: 'Dashboard', path: '/' }] },
  {
    title: 'Teaching',
    items: [
      { label: 'Sessions', path: '/sessions' },
      { label: 'PC Allocation', path: '/pc-allocation' },
      { label: 'Attendance', path: '/attendance' },
      { label: 'Examination Mode', path: '/examination-mode' },
    ],
  },
  {
    title: 'People & Courses',
    items: [
      { label: 'Students', path: '/students' },
      { label: 'Faculty & Users', path: '/faculty-users', adminOnly: true },
      { label: 'Departments', path: '/departments' },
      { label: 'Academic Years', path: '/academic-years' },
      { label: 'Semesters', path: '/semesters' },
      { label: 'Classes & Sections', path: '/classes-sections' },
      { label: 'Subjects', path: '/subjects' },
      { label: 'Practicals', path: '/practicals' },
      { label: 'Faculty Assignments', path: '/faculty-assignments' },
      { label: 'Timetable', path: '/timetable' },
    ],
  },
  {
    title: 'Lab',
    items: [
      { label: 'Computer Management', path: '/computer-management' },
      { label: 'Maintenance', path: '/maintenance' },
      { label: 'Reports', path: '/reports' },
    ],
  },
  {
    title: 'System',
    items: [
      { label: 'Admin', path: '/admin', adminOnly: true },
      { label: 'Settings & Backups', path: '/settings', adminOnly: true },
      { label: 'Audit Logs', path: '/audit-logs', adminOnly: true },
      { label: 'Help', path: '/help' },
    ],
  },
]

function FullPageMessage({ title, detail }: { title: string; detail: string }) {
  return (
    <div className="min-h-screen flex items-center justify-center bg-slate-100 p-6">
      <div className="bg-white border border-slate-200 rounded-xl p-6 max-w-lg text-center">
        <Brand variant="page" />
        <h1 className="mt-4 text-lg font-semibold text-slate-900">{title}</h1>
        <p className="mt-2 text-sm text-slate-600">{detail}</p>
      </div>
    </div>
  )
}

function AdminOnly({ children }: { children: ReactNode }) {
  const { user } = useAuth()
  if (user?.role !== 'admin') {
    return (
      <div className="rounded-xl border border-amber-200 bg-amber-50 p-6">
        <h2 className="text-lg font-semibold text-slate-900">Administrator only</h2>
        <p className="mt-2 text-sm text-slate-700">
          Only the administrator can open this page. Please sign in with the administrator account,
          or go to the Dashboard.
        </p>
        <a href="/" className="mt-3 inline-block rounded-lg border border-slate-300 bg-white px-4 py-2 text-sm text-slate-700">
          Go to Dashboard
        </a>
      </div>
    )
  }
  return <>{children}</>
}

function ProtectedLayout({ children }: { children: ReactNode }) {
  const { user, loading, logout } = useAuth()
  const location = useLocation()
  const [aboutOpen, setAboutOpen] = useState(false)
  const { status: semesterStatus } = useSemesterStatus()
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  const [installPrompt, setInstallPrompt] = useState<any>(null)

  // Keep the faculty screen awake while the dashboard is open (secure
  // contexts: localhost / HTTPS). Re-acquired when the tab becomes
  // visible again; silently skipped where unsupported (plain LAN HTTP).
  useEffect(() => {
    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    let wakeLock: any = null
    const nav = navigator as unknown as { wakeLock?: { request: (type: string) => Promise<unknown> } }
    const acquire = async () => {
      if (!nav.wakeLock || wakeLock || document.visibilityState !== 'visible') return
      try {
        wakeLock = await nav.wakeLock.request('screen')
      } catch {
        wakeLock = null
      }
    }
    const onVisibility = () => {
      if (document.visibilityState === 'visible') void acquire()
    }
    void acquire()
    document.addEventListener('visibilitychange', onVisibility)
    return () => {
      document.removeEventListener('visibilitychange', onVisibility)
      if (wakeLock) {
        void (wakeLock as { release?: () => Promise<void> }).release?.().catch(() => undefined)
      }
    }
  }, [])

  // PWA install: show an Install button when the browser offers it.
  useEffect(() => {
    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    const onPrompt = (event: Event) => {
      event.preventDefault()
      setInstallPrompt(event as never)
    }
    const onInstalled = () => setInstallPrompt(null)
    window.addEventListener('beforeinstallprompt', onPrompt)
    window.addEventListener('appinstalled', onInstalled)
    return () => {
      window.removeEventListener('beforeinstallprompt', onPrompt)
      window.removeEventListener('appinstalled', onInstalled)
    }
  }, [])

  const installApp = async () => {
    if (!installPrompt) return
    try {
      await installPrompt.prompt()
      await installPrompt.userChoice
    } catch {
      // User dismissed or browser declined; the button simply hides.
    }
    setInstallPrompt(null)
  }

  if (loading) {
    return <FullPageMessage title="Loading KARE ULM" detail="Checking your local session..." />
  }
  if (!user) {
    return <Navigate to="/login" replace state={{ from: location.pathname }} />
  }

  const visibleGroups = navGroups
    .map((group) => ({
      ...group,
      items: group.items.filter((item) => !item.adminOnly || user.role === 'admin'),
    }))
    .filter((group) => group.items.length > 0)

  return (
    <div className="min-h-screen flex flex-col lg:flex-row">
      <aside className="flex w-full shrink-0 flex-col bg-[#0f2f66] p-5 text-white lg:sticky lg:top-0 lg:h-screen lg:w-72">
        <Brand variant="sidebar" className="shrink-0" />
        <nav className="nav-scroll mt-5 min-h-0 flex-1 space-y-4 overflow-y-auto pr-1" aria-label="Main menu">
          {visibleGroups.map((group) => (
            <div key={group.title}>
              <p className="px-3 pb-1 text-[11px] font-semibold text-blue-200/70">{group.title}</p>
              <div className="flex flex-col gap-0.5">
                {group.items.map((item) => (
                  <NavLink
                    key={item.path}
                    to={item.path}
                    end={item.path === '/'}
                    className={({ isActive }) =>
                      `rounded-lg px-3 py-2 text-sm ${isActive ? 'bg-white/15 font-medium text-white' : 'text-blue-100 hover:bg-white/10'}`
                    }
                  >
                    {item.label}
                  </NavLink>
                ))}
              </div>
            </div>
          ))}
        </nav>
        <div className="shrink-0 space-y-2 border-t border-white/10 pt-4">
          {!installPrompt && (
            <p className="px-1 text-[11px] leading-snug text-blue-200/70">
              Desktop app: browser menu → “Install app” (this page stays ready here on this PC).
            </p>
          )}
          {installPrompt && (
            <button
              type="button"
              className="w-full rounded-lg bg-white px-3 py-2 text-left text-xs font-semibold text-brand-900 hover:bg-blue-50"
              onClick={() => void installApp()}
            >
              Install KARE ULM app
            </button>
          )}
          <button
            type="button"
            className="w-full rounded-lg border border-white/20 px-3 py-2 text-left text-xs text-blue-100 hover:bg-white/10"
            onClick={() => setAboutOpen(true)}
          >
            About
          </button>
        </div>
      </aside>

      <div className="flex-1 min-w-0 flex flex-col">
        <main className="flex-1 p-6">
          <div className="mb-4 space-y-3">
            <ConnectionBanner />
            {semesterStatus && !semesterStatus.locked && <SemesterBanner status={semesterStatus} />}
          </div>
          <header className="mb-6 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
            <div>
              <h2 className="text-xl font-semibold tracking-tight text-slate-900">Laboratory Control Panel</h2>
              <p className="mt-0.5 text-sm text-slate-500">{todayISTLong()} · India time</p>
            </div>
            <div className="flex items-center gap-3 self-start rounded-2xl border border-slate-200 bg-white px-4 py-2 shadow-sm sm:self-auto">
              <div className="text-right">
                <p className="text-sm font-medium text-slate-900">{user.full_name || user.username}</p>
                <p className="text-xs capitalize text-slate-500">{user.role === 'admin' ? 'Administrator' : user.role}</p>
              </div>
              <button
                className="rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-medium text-slate-600 hover:bg-slate-50"
                onClick={() => void logout()}
              >
                Sign out
              </button>
            </div>
          </header>

          {semesterStatus?.locked ? (
            <SemesterLockedScreen status={semesterStatus} isAdmin={user.role === 'admin'} />
          ) : (
            children
          )}
        </main>

        <footer className="flex flex-col gap-2 border-t border-slate-200 bg-white px-6 py-3 text-xs text-slate-500 sm:flex-row sm:items-center sm:justify-between">
          <div className="flex items-center gap-2.5">
            <img src="/kare-logo.png" alt="KARE logo" className="h-7 w-auto object-contain" />
            <span>{BRAND.shortName} · {BRAND.institution}</span>
          </div>
          <span className="text-right">
            Created and Developed by {BRAND.footerName} ·{' '}
            <a className="underline" href={`mailto:${BRAND.kluEmail}`}>{BRAND.kluEmail}</a>
            <br />
            Works offline on the lab network
          </span>
        </footer>
      </div>

      <AboutModal open={aboutOpen} onClose={() => setAboutOpen(false)} />
    </div>
  )
}

export function App() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route
        path="/*"
        element={
          <ProtectedLayout>
            <Routes>
              <Route path="/" element={<DashboardPage />} />
              <Route path="/sessions" element={<SessionsPage />} />
              <Route path="/pc-allocation" element={<PCAllocationPage />} />
              <Route path="/attendance" element={<AttendancePage />} />
              <Route path="/examination-mode" element={<ExamModePage />} />
              <Route path="/students" element={<StudentsPage />} />
              <Route path="/faculty-users" element={<AdminOnly><FacultyPage /></AdminOnly>} />
              <Route path="/departments" element={<DepartmentsPage />} />
              <Route path="/academic-years" element={<AcademicYearsPage />} />
              <Route path="/semesters" element={<SemestersPage />} />
              <Route path="/classes-sections" element={<ClassSectionsPage />} />
              <Route path="/subjects" element={<SubjectsPage />} />
              <Route path="/practicals" element={<PracticalsPage />} />
              <Route path="/faculty-assignments" element={<FacultyAssignmentsPage />} />
              <Route path="/timetable" element={<TimetablePage />} />
              <Route path="/computer-management" element={<ComputerManagementPage />} />
              <Route path="/maintenance" element={<MaintenancePage />} />
              <Route path="/reports" element={<ReportsPage />} />
              <Route path="/audit-logs" element={<AdminOnly><AuditLogsPage /></AdminOnly>} />
              <Route path="/settings" element={<AdminOnly><SettingsPage /></AdminOnly>} />
              <Route path="/help" element={<HelpPage />} />
              <Route path="/admin" element={<AdminOnly><AdminPage /></AdminOnly>} />
              <Route path="*" element={<Navigate to="/" replace />} />
            </Routes>
          </ProtectedLayout>
        }
      />
    </Routes>
  )
}
