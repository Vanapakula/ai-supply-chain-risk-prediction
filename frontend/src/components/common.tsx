import type { ReactNode } from 'react'
import { errorMessage } from '../api/client'
import type { Band } from '../api/types'

const BAND_SHAPE: Record<Band, string> = { low: '○', medium: '◐', high: '▲', critical: '◆' }
const BAND_LABEL: Record<Band, string> = { low: 'Low', medium: 'Medium', high: 'High', critical: 'Critical' }

/** Risk band shown as text + shape + colour (never colour alone, NFR-002). */
export function RiskBadge({ band, index }: { band: Band | null | undefined; index?: number | null }) {
  if (!band) return <span className="badge badge-none">Not assessed</span>
  const text = index !== undefined && index !== null ? `${BAND_LABEL[band]} ${index.toFixed(1)}` : BAND_LABEL[band]
  const aria = `${BAND_LABEL[band]} risk${index !== undefined && index !== null ? `, index ${index.toFixed(1)} of 100` : ''}`
  return (
    <span className={`badge band-${band}`} role="img" aria-label={aria} title={aria}>
      <span aria-hidden="true" className="badge-shape">
        {BAND_SHAPE[band]}
      </span>
      <span aria-hidden="true">{text}</span>
    </span>
  )
}

export function SyntheticTag() {
  return (
    <span className="tag tag-synthetic" title="Generated demo data — not a real company or record">
      synthetic
    </span>
  )
}

interface DataStateProps {
  loading: boolean
  error: unknown
  empty?: boolean
  emptyMessage?: ReactNode
  onRetry?: () => void
  label?: string
  children: ReactNode
}

/** Single loading / error / empty / success wrapper used by every page (TSD §7). */
export function DataState({ loading, error, empty, emptyMessage, onRetry, label, children }: DataStateProps) {
  if (error) {
    return (
      <div className="state state-error" role="alert">
        <p>
          <strong>Could not load {label ?? 'data'}.</strong> {errorMessage(error)}
        </p>
        {onRetry && (
          <button type="button" className="btn" onClick={onRetry}>
            Retry
          </button>
        )}
      </div>
    )
  }
  if (loading) {
    return (
      <div className="state state-loading" role="status" aria-live="polite">
        <span className="spinner" aria-hidden="true" /> Loading {label ?? 'data'}…
      </div>
    )
  }
  if (empty) {
    return (
      <div className="state state-empty" role="status">
        {emptyMessage ?? 'Nothing to show.'}
      </div>
    )
  }
  return <>{children}</>
}

export function KpiTile({ label, value, hint }: { label: string; value: ReactNode; hint?: ReactNode }) {
  return (
    <div className="kpi">
      <div className="kpi-label">{label}</div>
      <div className="kpi-value">{value}</div>
      {hint && <div className="kpi-hint">{hint}</div>}
    </div>
  )
}

export function Section({ title, children, id, actions }: { title: string; children: ReactNode; id?: string; actions?: ReactNode }) {
  const headingId = `${id ?? title.toLowerCase().replace(/[^a-z0-9]+/g, '-')}-heading`
  return (
    <section className="card" aria-labelledby={headingId}>
      <div className="card-head">
        <h2 id={headingId}>{title}</h2>
        {actions}
      </div>
      {children}
    </section>
  )
}

export function TableWrap({ children, label }: { children: ReactNode; label: string }) {
  return (
    // eslint-disable-next-line jsx-a11y/no-noninteractive-tabindex
    <div className="table-wrap" role="region" aria-label={label} tabIndex={0}>
      {children}
    </div>
  )
}

interface PaginationProps {
  page: number
  pageSize: number
  total: number
  onPage: (p: number) => void
}

export function Pagination({ page, pageSize, total, onPage }: PaginationProps) {
  const pages = Math.max(1, Math.ceil(total / pageSize))
  return (
    <nav className="pagination" aria-label="Pagination">
      <button type="button" className="btn btn-small" onClick={() => onPage(page - 1)} disabled={page <= 1}>
        Previous
      </button>
      <span aria-live="polite">
        Page {page} of {pages} · {total} total
      </span>
      <button type="button" className="btn btn-small" onClick={() => onPage(page + 1)} disabled={page >= pages}>
        Next
      </button>
    </nav>
  )
}

interface SortableHeaderProps {
  label: string
  field: string
  sort: string
  order: 'asc' | 'desc'
  onSort: (field: string, order: 'asc' | 'desc') => void
}

export function SortableHeader({ label, field, sort, order, onSort }: SortableHeaderProps) {
  const active = sort === field
  const ariaSort = active ? (order === 'asc' ? 'ascending' : 'descending') : 'none'
  const next = active && order === 'desc' ? 'asc' : 'desc'
  return (
    <th scope="col" aria-sort={ariaSort}>
      <button type="button" className="sort-btn" onClick={() => onSort(field, next)}>
        {label}
        <span aria-hidden="true">{active ? (order === 'asc' ? ' ▲' : ' ▼') : ' ↕'}</span>
      </button>
    </th>
  )
}

export function ActionLabel({ action }: { action: string | null | undefined }) {
  if (!action) return <span className="muted">—</span>
  return <span className={`action action-${action}`}>{action}</span>
}
