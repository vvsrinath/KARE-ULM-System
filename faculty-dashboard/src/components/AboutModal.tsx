import { useEffect } from 'react'
import { BRAND } from '../branding'

type AboutModalProps = {
  open: boolean
  onClose: () => void
}

export function AboutModal({ open, onClose }: AboutModalProps) {
  useEffect(() => {
    if (!open) return
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === 'Escape') onClose()
    }
    window.addEventListener('keydown', onKeyDown)
    return () => window.removeEventListener('keydown', onKeyDown)
  }, [open, onClose])

  if (!open) return null

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/50 p-4"
      role="presentation"
      onMouseDown={(event) => {
        if (event.target === event.currentTarget) onClose()
      }}
    >
      <div
        role="dialog"
        aria-modal="true"
        aria-labelledby="about-title"
        className="w-full max-w-xl rounded-2xl border border-slate-200 bg-white p-6 shadow-2xl"
      >
        <div className="flex items-start justify-between gap-4">
          <div className="flex items-center gap-4">
            <div className="rounded-xl border border-slate-200 bg-white p-2">
              <img src="/kare-logo.png" alt="Kalasalingam Academy of Research and Education logo" className="h-14 w-auto object-contain" />
            </div>
            <div>
              <p className="text-xs font-semibold uppercase tracking-widest text-brand-800">{BRAND.shortName}</p>
              <h2 id="about-title" className="text-lg font-semibold text-slate-900">
                About {BRAND.shortName}
              </h2>
              <p className="text-xs text-slate-500">Version {BRAND.version}</p>
            </div>
          </div>
          <button
            type="button"
            className="rounded-md border border-slate-300 px-2.5 py-1 text-xs text-slate-600 hover:bg-slate-50"
            onClick={onClose}
            aria-label="Close About dialog"
          >
            Close
          </button>
        </div>

        <div className="mt-5 space-y-2 border-t border-slate-200 pt-4 text-sm text-slate-600">
          <p>{BRAND.fullName}</p>
          <p>Offline, LAN-only laboratory management and monitoring software.</p>
        </div>

        <div className="mt-5 rounded-xl border border-slate-200 bg-slate-50 p-4 text-sm text-slate-700">
          <p className="font-semibold text-slate-900">
            Copyright © 2026 {BRAND.owner}. All rights reserved.
          </p>
          <p className="mt-2">
            KARE ULM software, source code, interface design and documentation are owned exclusively by{' '}
            {BRAND.owner}.
          </p>
        </div>

        <div className="mt-5 flex justify-end">
          <button
            type="button"
            className="rounded-lg bg-brand-900 px-4 py-2 text-sm font-medium text-white"
            onClick={onClose}
          >
            Close
          </button>
        </div>
      </div>
    </div>
  )
}
