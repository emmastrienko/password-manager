const time = { hour: '2-digit', minute: '2-digit' } as const
const thisYear = new Intl.DateTimeFormat('uk-UA', { day: '2-digit', month: '2-digit', ...time })
const otherYear = new Intl.DateTimeFormat('uk-UA', {
  day: '2-digit',
  month: '2-digit',
  year: 'numeric',
  ...time,
})
const full = new Intl.DateTimeFormat('uk-UA', { dateStyle: 'long', timeStyle: 'short' })
const relative = new Intl.RelativeTimeFormat('uk', { numeric: 'auto', style: 'short' })

const MINUTE = 60_000
const HOUR = 60 * MINUTE
const DAY = 24 * HOUR

/** Short and scannable: "29.11, 19:51", with the year only when it is not this year. */
export function formatDateTime(value: string | null | undefined, now = new Date()): string | null {
  if (!value) return null
  const date = new Date(value)
  return (date.getFullYear() === now.getFullYear() ? thisYear : otherYear).format(date)
}

/** The exact moment, for tooltips: "29 листопада 2026 р. о 19:51". */
export function formatFullDateTime(value: string | null | undefined): string | null {
  return value ? full.format(new Date(value)) : null
}

/**
 * "щойно", "5 хв тому", "2 год тому", "вчора" for the last week; older dates fall back
 * to the short date, where "34 дні тому" would be harder to place.
 */
export function formatRelative(value: string | null | undefined, now = new Date()): string | null {
  if (!value) return null
  const elapsed = now.getTime() - new Date(value).getTime()
  if (elapsed < 0 || elapsed >= 7 * DAY) return formatDateTime(value, now)
  if (elapsed < MINUTE) return relative.format(0, 'second')
  if (elapsed < HOUR) return relative.format(-Math.floor(elapsed / MINUTE), 'minute')
  if (elapsed < DAY) return relative.format(-Math.floor(elapsed / HOUR), 'hour')
  return relative.format(-Math.floor(elapsed / DAY), 'day')
}

/** Up to two initials for an avatar placeholder: "Олена Коваль" → "ОК". */
export function initials(fullName: string): string {
  return fullName
    .split(/\s+/)
    .filter(Boolean)
    .slice(0, 2)
    .map((part) => part[0]?.toUpperCase() ?? '')
    .join('')
}

/** "https://www.mail.google.com/inbox" → "mail.google.com", for compact display. */
export function displayHost(url: string | null | undefined): string | null {
  if (!url) return null
  try {
    return new URL(url).host.replace(/^www\./, '')
  } catch {
    return url
  }
}
