import { BRAND } from '../branding'

type BrandProps = {
  variant?: 'sidebar' | 'header' | 'page'
  className?: string
}

const logoAlt = 'Kalasalingam Academy of Research and Education logo'

export function Brand({ variant = 'header', className = '' }: BrandProps) {
  if (variant === 'sidebar') {
    return (
      <div className={`flex flex-col items-center text-center ${className}`}>
        <div className="w-full rounded-2xl bg-white px-4 py-3 shadow-sm">
          <img
            src="/kare-logo.png"
            alt={logoAlt}
            className="mx-auto block h-auto w-full object-contain"
          />
        </div>
        <p className="mt-3 text-lg font-bold tracking-tight text-white">{BRAND.shortName}</p>
        <p className="mt-1 text-[11px] leading-snug text-blue-100">{BRAND.institution}</p>
        <p className="text-[11px] leading-snug text-blue-200/80">{BRAND.formerName}</p>
        <p className="mt-1 text-[11px] leading-snug text-blue-100">{BRAND.system}</p>
      </div>
    )
  }

  if (variant === 'page') {
    return (
      <div
        className={`flex flex-col sm:flex-row sm:items-center gap-4 rounded-2xl border border-slate-200 bg-white p-4 ${className}`}
      >
        <img
          src="/kare-logo.png"
          alt={logoAlt}
          className="h-14 w-auto max-w-full shrink-0 object-contain"
        />
        <div>
          <p className="text-sm font-semibold text-slate-900">{BRAND.institution}</p>
          <p className="text-xs text-slate-500">{BRAND.formerName}</p>
          <p className="mt-1 text-sm text-slate-600">{BRAND.system}</p>
        </div>
      </div>
    )
  }

  return (
    <div className={`flex items-center gap-2.5 ${className}`}>
      <img src="/kare-logo.png" alt={logoAlt} className="h-10 w-auto max-w-[150px] object-contain" />
      <span className="text-sm font-bold text-slate-900">{BRAND.shortName}</span>
    </div>
  )
}
