import { NavLink, Route, Routes } from 'react-router-dom'
import { Brand } from './components/Brand'
import { BRAND } from './branding'
import { DashboardPage } from './pages/DashboardPage'

const nav = [
  'Dashboard', 'Sessions', 'Students', 'Faculty', 'Classes & Sections',
  'Subjects & Practicals', 'Semesters', 'Computer Management', 'PC Allocation',
  'Attendance', 'Examination Mode', 'Maintenance', 'Reports', 'Audit Logs', 'Settings',
]

function routePath(item: string): string {
  return item === 'Dashboard' ? '/' : `/${item.toLowerCase().replace(/[^a-z0-9]+/g, '-')}`
}

function Placeholder({ title }: { title: string }) {
  return (
    <div className="space-y-4">
      <Brand variant="page" />
      <div className="bg-white border border-slate-200 rounded-xl p-6">
        <div className="flex flex-col sm:flex-row sm:items-start sm:justify-between gap-3">
          <div>
            <p className="text-xs font-semibold uppercase tracking-widest text-brand-800">{BRAND.shortName}</p>
            <h2 className="text-xl font-semibold text-slate-900 mt-1">{title}</h2>
          </div>
          <span className="self-start rounded-full bg-amber-50 border border-amber-200 px-3 py-1 text-xs font-medium text-amber-800">
            Planned
          </span>
        </div>
        <p className="text-slate-600 mt-3">
          This module is planned and will be implemented in its phase. No mock data is shown.
        </p>
        <p className="mt-3 text-xs text-slate-500">{BRAND.fullName}</p>
      </div>
    </div>
  )
}

export function App() {
  return (
    <div className="min-h-screen flex flex-col lg:flex-row">
      <aside className="w-full lg:w-80 shrink-0 bg-[#0f2f66] text-white p-5 flex flex-col gap-2">
        <Brand variant="sidebar" className="mb-5" />
        <nav className="flex flex-col gap-1">
          {nav.map((item) => (
            <NavLink
              key={item}
              to={routePath(item)}
              className={({ isActive }) =>
                `px-3 py-2 rounded-lg text-sm ${isActive ? 'bg-white/15 text-white' : 'text-blue-100 hover:bg-white/10'}`
              }
            >
              {item}
            </NavLink>
          ))}
        </nav>
        <div className="mt-auto pt-6 border-t border-white/10 text-[11px] text-blue-200/80">
          <p>{BRAND.institution}</p>
          <p>{BRAND.formerName}</p>
          <p className="mt-1">{BRAND.system}</p>
        </div>
      </aside>

      <div className="flex-1 min-w-0 flex flex-col">
        <main className="flex-1 p-6">
          <header className="mb-6 flex flex-col xl:flex-row xl:items-start xl:justify-between gap-4">
            <div>
              <p className="text-sm text-slate-500">Offline LAN laboratory management</p>
              <h2 className="text-2xl font-semibold text-slate-900">Laboratory Control Panel</h2>
              <p className="mt-1 text-xs text-slate-500">{BRAND.fullName}</p>
            </div>
            <div className="flex flex-col items-start xl:items-end gap-2">
              <Brand variant="header" />
              <div className="text-sm text-slate-600 bg-white border border-slate-200 rounded-lg px-4 py-2">
                Not signed in (Phase 2)
              </div>
            </div>
          </header>

          <Routes>
            <Route path="/" element={<DashboardPage />} />
            {nav.filter((n) => n !== 'Dashboard').map((n) => (
              <Route key={n} path={routePath(n)} element={<Placeholder title={n} />} />
            ))}
          </Routes>
        </main>

        <footer className="border-t border-slate-200 bg-white px-6 py-4 text-xs text-slate-500 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2">
          <div className="flex items-center gap-3">
            <img src="/kare-logo.png" alt="KARE logo" className="h-8 w-auto" />
            <span>{BRAND.fullName}</span>
          </div>
          <span>Offline - LAN only - Local laboratory data</span>
        </footer>
      </div>
    </div>
  )
}
