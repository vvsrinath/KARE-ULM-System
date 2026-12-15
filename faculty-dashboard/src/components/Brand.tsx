import { BRAND } from '../branding'

type BrandProps = {
  variant?: 'sidebar' | 'header' | 'page'
  className?: string
}

const logoAlt = 'Kalasalingam Academy of Research and Education logo'

export function Brand({ variant = 'header', className = '' }: BrandProps) {
  if (variant === 'sidebar') {
    return (
      <div className={`flex flex-col items-center gap-3 text-center ${className}`}>
        <div className="w-full rounded-xl bg-white p-2 shadow-lg">
          <img
            src="/kare-logo.png"
            alt={logoAlt}
            className="mx-auto h-12 w-auto max-w-full object-contain"
          />
        </div>
        <div>
          <p className="text-sm font-bold tracking-wide text-white">{BRAND.shortName}</p>
          <p className="mt-1 text-[11px] leading-snug text-blue-100">{BRAND.institution}</p>
          <p className="text-[11px] text-blue-200/80">{BRAND.formerName}</p>
          <p className="mt-1 text-[11px] leading-snug text-blue-100">{BRAND.system}</p>
        </div>
      </div>
    )
  }

  if (variant === 'page') {
    return (
      <div
        className={`flex flex-col sm:flex-row sm:items-center gap-4 rounded-xl border border-slate-200 bg-white p-4 ${className}`}
      >
        <div className="shrink-0 rounded-lg border border-slate-200 bg-white p-2">
          <img src="/kare-logo.png" alt={logoAlt} className="h-12 w-auto max-w-full object-contain" />
        </div>
        <div>
          <p className="text-xs font-semibold uppercase tracking-widest text-brand-800">{BRAND.institution}</p>
          <p className="text-xs text-slate-500">{BRAND.formerName}</p>
          <p className="mt-1 text-sm font-semibold text-slate-900">{BRAND.system}</p>
        </div>
      </div>
    )
  }

  return (
    <div className={`flex items-center gap-3 ${className}`}>
      <div className="shrink-0 rounded-lg border border-slate-200 bg-white p-1.5">
        <img src="/kare-logo.png" alt={logoAlt} className="h-9 w-auto object-contain" />
      </div>
      <div className="text-right">
        <p className="text-xs font-semibold text-slate-900">{BRAND.institution}</p>
        <p className="text-[11px] text-slate-500">{BRAND.formerName}</p>
        <p className="text-xs text-slate-600">{BRAND.system}</p>
      </div>
    </div>
  )
}
