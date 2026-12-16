/** All dashboard dates/times are shown strictly in IST (Asia/Kolkata),
 * regardless of the faculty PC system timezone. */
export const IST_TIME_ZONE = 'Asia/Kolkata'

const dateTimeFormatter = new Intl.DateTimeFormat('en-IN', {
  timeZone: IST_TIME_ZONE,
  day: '2-digit',
  month: 'short',
  year: 'numeric',
  hour: '2-digit',
  minute: '2-digit',
  hour12: true,
})

const dateFormatter = new Intl.DateTimeFormat('en-IN', {
  timeZone: IST_TIME_ZONE,
  day: '2-digit',
  month: 'short',
  year: 'numeric',
})

function parseValue(value?: string | null): Date | null {
  if (!value) return null
  const d = new Date(value)
  return Number.isNaN(d.getTime()) ? null : d
}

export function formatDateTimeIST(value?: string | null): string {
  const d = parseValue(value)
  return d ? `${dateTimeFormatter.format(d)} IST` : '—'
}

export function formatDateIST(value?: string | null): string {
  const d = parseValue(value)
  return d ? dateFormatter.format(d) : '—'
}

const longDateFormatter = new Intl.DateTimeFormat('en-IN', {
  timeZone: IST_TIME_ZONE,
  weekday: 'long',
  day: 'numeric',
  month: 'long',
  year: 'numeric',
})

export function todayISTLong(): string {
  return longDateFormatter.format(new Date())
}

/** Friendly IST greeting: Good morning / afternoon / evening. */
export function greetingIST(): string {
  const hour = Number(
    new Intl.DateTimeFormat('en-IN', { timeZone: IST_TIME_ZONE, hour: '2-digit', hourCycle: 'h23' }).format(new Date()),
  )
  if (hour < 12) return 'Good morning'
  if (hour < 17) return 'Good afternoon'
  return 'Good evening'
}

/** A datetime-local input has no timezone; lab staff enter IST times, so
 * interpret the entered wall-clock time strictly as IST (+05:30). */
export function istInputToIso(localValue: string): string {
  const value = localValue.trim()
  if (!value) return value
  const withSeconds = /T\d{2}:\d{2}(:\d{2})?$/.test(value) ? value : `${value}:00`
  const normalized = withSeconds.length === 16 ? `${withSeconds}:00` : withSeconds
  const d = new Date(`${normalized}+05:30`)
  return Number.isNaN(d.getTime()) ? value : d.toISOString()
}
