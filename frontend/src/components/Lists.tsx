import { Link } from 'react-router'
import type { AnomalyOut, AuditEventOut, ExternalEventOut, NetworkNeighbor } from '../api/types'
import { dateOnly, dateTime, personaLabel, score, titleCase } from '../format'
import { RiskBadge, SyntheticTag } from './common'

export function AnomalyList({ items, empty = 'No anomalies detected in this window.' }: { items: AnomalyOut[]; empty?: string }) {
  if (items.length === 0) return <p className="muted">{empty}</p>
  return (
    <ul className="item-list">
      {items.map((a) => (
        <li key={a.id}>
          <span className={`tag tag-${a.kind === 'temperature' ? 'temp' : 'lead'}`}>{a.kind === 'temperature' ? 'Temperature' : 'Lead time'}</span>{' '}
          {a.description}{' '}
          <span className="muted small">
            {dateTime(a.observed_at)} · rule: {a.rule} · severity {score(a.severity)} (score 0–1)
          </span>
          {a.shipment_id && (
            <>
              {' '}
              <Link to={`/shipments/${a.shipment_id}`}>{a.shipment_id}</Link>
            </>
          )}
        </li>
      ))}
    </ul>
  )
}

export function EventList({ items, empty = 'No external events in this window.' }: { items: ExternalEventOut[]; empty?: string }) {
  if (items.length === 0) return <p className="muted">{empty}</p>
  return (
    <ul className="item-list">
      {items.map((e) => (
        <li key={e.id}>
          <strong>{e.title}</strong> <span className="tag">severity {e.severity}/5</span>{' '}
          <span className="tag">{e.source === 'fixture' ? 'fixture' : e.source === 'dataset_pack' ? 'dataset' : 'live'}</span>{' '}
          {e.is_synthetic && <SyntheticTag />}
          <div className="muted small">
            {titleCase(e.event_type)} · {e.region_name} · {dateOnly(e.event_date)}
            {e.end_date ? ` to ${dateOnly(e.end_date)}` : ''} · {e.source_label}
          </div>
        </li>
      ))}
    </ul>
  )
}

/**
 * Upstream/downstream neighbours. The contract's NetworkNeighbor has no `is_synthetic` field, so the
 * caller passes the flag of the supplier being viewed (neighbours always come from the same dataset).
 */
export function NeighborList({ items, empty, synthetic }: { items: NetworkNeighbor[]; empty: string; synthetic: boolean }) {
  if (items.length === 0) return <p className="muted">{empty}</p>
  return (
    <ul className="item-list">
      {items.map((n) => (
        <li key={n.id}>
          <Link to={`/suppliers/${n.id}`}>{n.name}</Link> {synthetic && <SyntheticTag />}{' '}
          <span className="muted small">tier {n.tier}</span> <RiskBadge band={n.band} index={n.risk_index} />{' '}
          <span className="muted small">
            {n.relation_type.replace(/_/g, ' ')}, dependency weight {n.weight.toFixed(2)}
          </span>
        </li>
      ))}
    </ul>
  )
}

const show = (v: unknown): string => {
  if (v === null || v === undefined || v === '') return '—'
  return typeof v === 'string' ? v : JSON.stringify(v)
}

/** "status: open → in_review; owner: — → risk_manager" from an audit event's `details.changes`. */
export function describeChanges(details: Record<string, unknown>): string {
  const changes = details.changes
  if (!changes || typeof changes !== 'object') return ''
  return Object.entries(changes as Record<string, unknown>)
    .filter((entry): entry is [string, unknown[]] => Array.isArray(entry[1]) && entry[1].length === 2)
    .map(([field, [before, after]]) => `${field}: ${show(before)} → ${show(after)}`)
    .join('; ')
}

export function AuditTimeline({ items }: { items: AuditEventOut[] }) {
  if (items.length === 0) return <p className="muted">No audit events yet.</p>
  return (
    <ol className="timeline">
      {items.map((e) => {
        const changes = describeChanges(e.details)
        return (
          <li key={e.id}>
            <span className="timeline-action">{e.action}</span> by <strong>{personaLabel(e.actor)}</strong>{' '}
            <span className="muted small">{dateTime(e.occurred_at)}</span>
            {changes && <div className="small">{changes}</div>}
          </li>
        )
      })}
    </ol>
  )
}
