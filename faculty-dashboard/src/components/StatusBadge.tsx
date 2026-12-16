const styles: Record<string, string> = {
  active: 'bg-emerald-50 text-emerald-800 border-emerald-200',
  online: 'bg-emerald-50 text-emerald-800 border-emerald-200',
  approved: 'bg-emerald-50 text-emerald-800 border-emerald-200',
  completed: 'bg-emerald-50 text-emerald-800 border-emerald-200',
  present: 'bg-emerald-50 text-emerald-800 border-emerald-200',
  open: 'bg-amber-50 text-amber-800 border-amber-200',
  pending: 'bg-amber-50 text-amber-800 border-amber-200',
  maintenance: 'bg-amber-50 text-amber-800 border-amber-200',
  offline: 'bg-slate-100 text-slate-700 border-slate-200',
  inactive: 'bg-slate-100 text-slate-700 border-slate-200',
  revoked: 'bg-red-50 text-red-800 border-red-200',
  rejected: 'bg-red-50 text-red-800 border-red-200',
  absent: 'bg-red-50 text-red-800 border-red-200',
}

export function StatusBadge({ value }: { value: string | boolean | null | undefined }) {
  const raw = typeof value === 'boolean' ? (value ? 'active' : 'inactive') : String(value ?? 'unknown')
  const key = raw.toLowerCase()
  return (
    <span className={`inline-flex rounded-full border px-2.5 py-0.5 text-xs font-medium ${styles[key] ?? 'bg-blue-50 text-blue-800 border-blue-200'}`}>
      {raw}
    </span>
  )
}
