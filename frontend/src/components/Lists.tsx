import { Link } from 'react-router'
import type { AnomalyOut, AuditEventOut, ExternalEventOut, NetworkNeighbor } from '../api/types'
import { dateOnly, dateTime, personaLabel, titleCase } from '../format'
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
            {dateTime(a.observed_at)} · rule: {a.rule} · severity {(a.severity * 100).toFixed(0)}%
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
          <span className="tag">{e.source === 'fixture' ? 'fixture' : 'live'}</span> {e.is_synthetic && <SyntheticTag />}
          <div className="muted small">
            {titleCase(e.event_type)} · {e.region_name} · {dateOnly(e.event_date)}
            {e.end_date ? ` to ${dateOnly(e.end_date)}` : ''} · {e.source_label}
          </div>
        </li>
      ))}
    </ul>
  )
}

export function NeighborList({ items, empty }: { items: NetworkNeighbor[]; empty: string }) {
  if (items.length === 0) return <p className="muted">{empty}</p>
  return (
    <ul className="item-list">
      {items.map((n) => (
        <li key={n.id}>
          <Link to={`/suppliers/${n.id}`}>{n.name}</Link> <span className="muted small">tier {n.tier}</span>{' '}
          <RiskBadge band={n.band} index={n.risk_index} />{' '}
          <span className="muted small">
            {n.relation_type.replace(/_/g, ' ')}, dependency weight {n.weight.toFixed(2)}
          </span>
        </li>
      ))}
    </ul>
  )
}

function describeChanges(details: Record<string, unknown>): string {
  const changes = details.changes as Record<string, [unknown, unknown]> | undefined
  if (!changes) return ''
  return Object.entries(changes)
    .map(([field, [before, after]]) => `${field}: ${before ?? '—'} → ${after ?? '—'}`)
    .join('; ')
}

export function AuditTimeline({ items }: { items: AuditEventOut[] }) {
  if (items.length === 0) return <p className="muted">No audit events yet.</p>
  return (
    <ol className="timeline">
      {items.map((e) => (
        <li key={e.id}>
          <span className="timeline-action">{e.action}</span> by <strong>{personaLabel(e.actor)}</strong>{' '}
          <span className="muted small">{dateTime(e.occurred_at)}</span>
          {describeChanges(e.details) && <div className="small">{describeChanges(e.details)}</div>}
        </li>
      ))}
    </ol>
  )
}
