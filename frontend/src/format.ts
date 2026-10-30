// Formatting helpers. Dates from the API are ISO strings; we never shift them by time zone.

export const pct = (v: number | null | undefined, digits = 0): string =>
  v === null || v === undefined ? '—' : `${(v * 100).toFixed(digits)}%`

export const num = (v: number | null | undefined, digits = 1): string =>
  v === null || v === undefined ? '—' : v.toFixed(digits)

export const dateOnly = (v: string | null | undefined): string => (v ? v.slice(0, 10) : '—')

export const dateTime = (v: string | null | undefined): string =>
  v ? `${v.slice(0, 10)} ${v.slice(11, 16)} UTC` : '—'

export const titleCase = (v: string | null | undefined): string =>
  v ? v.replace(/_/g, ' ').replace(/\b\w/g, (c) => c.toUpperCase()) : '—'

export const personaLabel = (p: string | null | undefined): string => {
  const labels: Record<string, string> = {
    planner: 'Planner',
    analyst: 'Analyst',
    risk_manager: 'Risk manager',
    demo_admin: 'Demo admin',
    viewer: 'Viewer',
    system: 'System',
    cli: 'CLI',
  }
  return p ? (labels[p] ?? p) : 'Unassigned'
}
