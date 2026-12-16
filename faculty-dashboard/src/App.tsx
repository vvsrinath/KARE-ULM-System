import { useState } from 'react'
import { Navigate, NavLink, Route, Routes, useLocation } from 'react-router-dom'
import type { ReactNode } from 'react'
import { Brand } from './components/Brand'
import { AboutModal } from './components/AboutModal'
import { ConnectionBanner } from './components/ConnectionBanner'
import { SemesterBanner, SemesterLockedScreen, useSemesterStatus } from './components/SemesterStatus'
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

const nav: NavItem[] = [
  { label: 'Dashboard', path: '/' },
  { label: 'Sessions', path: '/sessions' },
  { label: 'PC Allocation', path: '/pc-allocation' },
  { label: 'Attendance', path: '/attendance' },
  { label: 'Examination Mode', path: '/examination-mode' },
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
  { label: 'Computer Management', path: '/computer-management' },
  { label: 'Maintenance', path: '/maintenance' },
  { label: 'Reports', path: '/reports' },
  { label: 'Audit Logs', path: '/audit-logs', adminOnly: true },
  { label: 'Settings & Backups', path: '/settings', adminOnly: true },
  { label: 'Admin', path: '/admin', adminOnly: true },
  { label: 'Help', path: '/help' },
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

  if (loading) {
    return <FullPageMessage title="Loading KARE ULM" detail="Checking your local session..." />
  }
  if (!user) {
    return <Navigate to="/login" replace state={{ from: location.pathname }} />
  }

  const visibleNav = nav.filter((item) => !item.adminOnly || user.role === 'admin')

  return (
    <div className="min-h-screen flex flex-col lg:flex-row">
      <aside className="w-full lg:w-72 shrink-0 bg-[#0f2f66] text-white p-5 flex flex-col gap-2">
        <Brand variant="sidebar" className="mb-4" />
        <nav className="flex flex-col gap-1">
          {visibleNav.map((item) => (
            <NavLink
              key={item.path}
              to={item.path}
              end={item.path === '/'}
              className={({ isActive }) =>
                `px-3 py-2 rounded-lg text-sm ${isActive ? 'bg-white/15 text-white' : 'text-blue-100 hover:bg-white/10'}`
              }
            >
              {item.label}
            </NavLink>
          ))}
        </nav>
        <div className="mt-auto pt-6 border-t border-white/10 text-[11px] text-blue-200/80">
          <p>{BRAND.institution}</p>
          <p>{BRAND.formerName}</p>
          <p className="mt-1">{BRAND.system}</p>
          <button
            type="button"
            className="mt-3 w-full rounded-md border border-white/20 px-3 py-1.5 text-left text-xs text-blue-100 hover:bg-white/10"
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
          <header className="mb-6 flex flex-col xl:flex-row xl:items-start xl:justify-between gap-4">
            <div>
              <p className="text-sm text-slate-500">Offline LAN laboratory management</p>
              <h2 className="text-2xl font-semibold text-slate-900">Laboratory Control Panel</h2>
              <p className="mt-1 text-xs text-slate-500">{BRAND.fullName}</p>
            </div>
            <div className="flex flex-col items-start xl:items-end gap-2">
              <Brand variant="header" />
              <div className="flex items-center gap-3 text-sm text-slate-600 bg-white border border-slate-200 rounded-lg px-4 py-2">
                <div className="text-right">
                  <p className="font-medium text-slate-900">{user.full_name || user.username}</p>
                  <p className="text-xs text-slate-500">
                    {user.username} - {user.role}
                  </p>
                </div>
                <button
                  className="px-3 py-1.5 rounded-md border border-slate-300 text-xs hover:bg-slate-50"
                  onClick={() => void logout()}
                >
                  Sign out
                </button>
              </div>
            </div>
          </header>

          {semesterStatus?.locked ? (
            <SemesterLockedScreen status={semesterStatus} isAdmin={user.role === 'admin'} />
          ) : (
            children
          )}
        </main>

        <footer className="border-t border-slate-200 bg-white px-6 py-4 text-xs text-slate-500 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2">
          <div className="flex items-center gap-3">
            <img src="/kare-logo.png" alt="KARE logo" className="h-8 w-auto" />
            <span>{BRAND.fullName}</span>
          </div>
          <span>Offline - LAN only - Local laboratory data</span>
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
