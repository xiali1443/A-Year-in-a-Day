const HOUR_MS = 3_600_000
export const DAY_MS = HOUR_MS * 24
export { HOUR_MS }

export function validYear(year: number): boolean {
  return Number.isInteger(year) && year >= 1 && year <= 9998
}

export function validOffset(offsetMinutes: number): boolean {
  return Number.isInteger(offsetMinutes) && Math.abs(offsetMinutes) <= 14 * 60
}

/** Report timezone is a *fixed UTC offset*, not an inferred timezone or DST schedule. */
export function assertReportClock(year: number, offsetMinutes: number): void {
  if (!validYear(year)) throw new RangeError('报告年份必须是 1 至 9998 之间的整数')
  if (!validOffset(offsetMinutes)) throw new RangeError('UTC 偏移量必须是 -840 至 840 之间的整数分钟')
}

function utcDate(year: number, month: number, day: number, hour = 0, minute = 0, second = 0, ms = 0): Date {
  // Date.UTC special-cases years 0–99. setUTCFullYear avoids that.
  const result = new Date(0)
  result.setUTCFullYear(year, month - 1, day)
  result.setUTCHours(hour, minute, second, ms)
  return result
}

export function yearBoundary(year: number, offsetMinutes: number): number {
  return utcDate(year, 1, 1).getTime() - offsetMinutes * 60_000
}

/**
 * Strict ISO 8601 local timestamp with an explicit Z or numeric offset.
 * Reject invalid calendar dates, leap seconds, 24:00, and timezones without offsets;
 * JS Date.parse alone can silently roll e.g. April 31 into May 1.
 */
export function parseTimestamp(value: unknown): number | null {
  if (typeof value !== 'string') return null
  const text = value.trim()
  const m = /^(\d{4})-(\d{2})-(\d{2})[Tt](\d{2}):(\d{2})(?::(\d{2})(?:\.(\d{1,3}))?)?([Zz]|[+-]\d{2}:?\d{2})$/.exec(text)
  if (!m) return null
  const year = Number(m[1]), month = Number(m[2]), day = Number(m[3])
  const hour = Number(m[4]), minute = Number(m[5]), second = Number(m[6] ?? 0)
  const ms = Number((m[7] ?? '').padEnd(3, '0'))
  if (year < 1 || month < 1 || month > 12 || day < 1 || day > 31 ||
      hour > 23 || minute > 59 || second > 59) return null
  const date = utcDate(year, month, day, hour, minute, second, ms)
  if (date.getUTCFullYear() !== year || date.getUTCMonth() !== month - 1 || date.getUTCDate() !== day) return null
  const zone = m[8]
  let offset = 0
  if (zone.toUpperCase() !== 'Z') {
    const magnitude = zone.slice(1).replace(':', '')
    const hh = Number(magnitude.slice(0, 2)), mm = Number(magnitude.slice(2))
    if (hh > 14 || mm > 59 || (hh === 14 && mm !== 0)) return null
    offset = (zone[0] === '-' ? -1 : 1) * (hh * 60 + mm)
  }
  return date.getTime() - offset * 60_000
}

export function dateLabel(localMs: number): string {
  const d = new Date(localMs)
  return [String(d.getUTCFullYear()).padStart(4, '0'), String(d.getUTCMonth() + 1).padStart(2, '0'), String(d.getUTCDate()).padStart(2, '0')].join('-')
}

export function offsetLabel(offsetMinutes: number): string {
  if (!validOffset(offsetMinutes)) throw new RangeError('无效 UTC 偏移量')
  const n = Math.abs(offsetMinutes)
  return (offsetMinutes < 0 ? '-' : '+') + String(Math.floor(n / 60)).padStart(2, '0') + ':' + String(n % 60).padStart(2, '0')
}
