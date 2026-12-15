import { NavLink, Route, Routes } from 'react-router-dom'
import { DashboardPage } from './pages/DashboardPage'

const nav = [
  'Dashboard', 'Sessions', 'Students', 'Faculty', 'Classes & Sections',
  'Subjects & Practicals', 'Semesters', 'Computer Management', 'PC Allocation',
  'Attendance', 'Examination Mode', 'Maintenance', 'Reports', 'Audit Logs', 'Settings'
]

function Placeholder({ title }: { title: string }) {
  return (
    <div className="bg-white border border-slate-200 rounded-xl p-6">
      <h2 className="text-xl font-semibold text-slate-900">{title}</h2>
      <p className="text-slate-600 mt-2">This module is planned and will be implemented in its phase. No mock data is shown.</p>
    </div>
  )
}

export function App() {
  return (
    <div className="min-h-screen flex">
      <aside className="w-72 bg-[#0f2f66] text-white p-5 flex flex-col gap-2">
        <div className="mb-4">
          <p className="text-xs tracking-widest text-blue-200">KALASALINGAM UNIVERSITY</p>
          <h1 className="text-2xl font-bold mt-1">UniLab Access</h1>
          <p className="text-sm text-blue-200 mt-1">Faculty Dashboard</p>
        </div>
        {nav.map((item) => (
          <NavLink key={item} to={item === 'Dashboard' ? '/' : `/${item.toLowerCase().replace(/[^a-z0-9]+/g, '-')}`}
            className={({ isActive }) => `px-3 py-2 rounded-lg text-sm ${isActive ? 'bg-white/15 text-white' : 'text-blue-100 hover:bg-white/10'}`}>
            {item}
          </NavLink>
        ))}
      </aside>
      <main className="flex-1 p-6">
        <header className="mb-6 flex items-center justify-between">
          <div>
            <p className="text-sm text-slate-500">Offline LAN Lab Management</p>
            <h2 className="text-2xl font-semibold text-slate-900">Laboratory Control Panel</h2>
          </div>
          <div className="text-sm text-slate-600 bg-white border border-slate-200 rounded-lg px-4 py-2">Not signed in (Phase 2)</div>
        </header>
        <Routes>
          <Route path="/" element={<DashboardPage />} />
          {nav.filter(n => n !== 'Dashboard').map(n => (
            <Route key={n} path={`/${n.toLowerCase().replace(/[^a-z0-9]+/g, '-')}`} element={<Placeholder title={n} />} />
          ))}
        </Routes>
      </main>
    </div>
  )
}
