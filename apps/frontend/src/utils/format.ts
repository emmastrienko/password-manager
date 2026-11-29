const dateTime = new Intl.DateTimeFormat('uk-UA', { dateStyle: 'medium', timeStyle: 'short' })

export function formatDateTime(value: string | null | undefined): string | null {
  return value ? dateTime.format(new Date(value)) : null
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
