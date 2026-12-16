import { useEffect, useState } from 'react'

type ConnState = 'checking' | 'connected' | 'reconnecting'

/** Polls the local faculty server and auto-recovers when it comes back
 * (for example after the faculty PC restarts and auto-starts KARE ULM). */
export function ConnectionBanner() {
  const [state, setState] = useState<ConnState>('checking')

  useEffect(() => {
    let cancelled = false
    let failures = 0

    const check = async () => {
      try {
        const res = await fetch('/api/v1/health', { cache: 'no-store' })
        if (!res.ok) throw new Error(`HTTP ${res.status}`)
        if (cancelled) return
        failures = 0
        setState('connected')
      } catch {
        if (cancelled) return
        failures += 1
        setState('reconnecting')
      }
    }

    void check()
    const timer = window.setInterval(() => void check(), 5000)
    const onOnline = () => void check()
    const onVisible = () => {
      if (document.visibilityState === 'visible') void check()
    }
    window.addEventListener('online', onOnline)
    document.addEventListener('visibilitychange', onVisible)
    return () => {
      cancelled = true
      window.clearInterval(timer)
      window.removeEventListener('online', onOnline)
      document.removeEventListener('visibilitychange', onVisible)
    }
  }, [])

  if (state === 'connected') {
    return (
      <div className="rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-2 text-xs text-emerald-800 flex items-center gap-2">
        <span className="h-2 w-2 rounded-full bg-emerald-500 inline-block" />
        Connected to the faculty server on this PC. Student PCs connect automatically over the LAN.
      </div>
    )
  }
  return (
    <div className="rounded-lg border border-amber-200 bg-amber-50 px-4 py-2 text-xs text-amber-800 flex items-center gap-2" role="status">
      <span className="h-2 w-2 rounded-full bg-amber-500 inline-block animate-pulse" />
      {state === 'checking'
        ? 'Connecting to the faculty server on this PC…'
        : 'Faculty server unreachable — reconnecting automatically. If the PC just restarted, KARE ULM starts by itself; this page will recover.'}
    </div>
  )
}
