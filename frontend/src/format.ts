// Formatting helpers. Dates from the API are ISO strings; we never shift them by time zone.
import { PERSONA_LABEL } from './domain'

/** A rate or share as a percentage (exact: 0% and 100% are real values here). */
export const pct = (v: number | null | undefined, digits = 0): string =>
  v === null || v === undefined ? '—' : `${(v * 100).toFixed(digits)}%`

/**
 * A model probability as a percentage. Estimates are never certain, so values that would round to
 * 0% or 100% are shown as "<1%" / ">99%" (or "<0.1%" / ">99.9%" with one decimal).
 */
export const prob = (v: number | null | undefined, digits = 0): string => {
  if (v === null || v === undefined) return '—'
  const step = 1 / 10 ** digits
  const shown = Number((v * 100).toFixed(digits))
  if (shown <= 0) return `<${step}%`
  if (shown >= 100) return `>${(100 - step).toFixed(digits)}%`
  return `${shown.toFixed(digits)}%`
}

/** A heuristic 0–1 score (anomaly severity, network score, signal components) — not a probability. */
export const score = (v: number | null | undefined): string => (v === null || v === undefined ? '—' : v.toFixed(2))

export const num = (v: number | null | undefined, digits = 1): string =>
  v === null || v === undefined ? '—' : v.toFixed(digits)

export const dateOnly = (v: string | null | undefined): string => (v ? v.slice(0, 10) : '—')

export const dateTime = (v: string | null | undefined): string =>
  v ? `${v.slice(0, 10)} ${v.slice(11, 16)} UTC` : '—'

export const titleCase = (v: string | null | undefined): string =>
  v ? v.replace(/_/g, ' ').replace(/\b\w/g, (c) => c.toUpperCase()) : '—'

export const personaLabel = (p: string | null | undefined): string => (p ? (PERSONA_LABEL[p] ?? p) : 'Unassigned')
