import type { ReactNode } from 'react'
import { BRAND } from '../branding'

export function PageHeader({ title, subtitle, actions }: { title: string; subtitle?: string; actions?: ReactNode }) {
  return (
    <div className="flex flex-col sm:flex-row sm:items-start sm:justify-between gap-3">
      <div>
        <p className="text-xs font-semibold uppercase tracking-widest text-brand-800">{BRAND.shortName}</p>
        <h2 className="text-xl font-semibold text-slate-900 mt-1">{title}</h2>
        {subtitle && <p className="text-sm text-slate-600 mt-1">{subtitle}</p>}
      </div>
      {actions && <div className="flex flex-wrap gap-2">{actions}</div>}
    </div>
  )
}
