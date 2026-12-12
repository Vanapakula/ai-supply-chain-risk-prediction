import { Link } from 'react-router'
import type { Assessment, Evidence } from '../api/types'
import { dateOnly, dateTime, prob, score } from '../format'
import { ActionLabel, RiskBadge } from './common'

type ComponentKey = keyof Assessment['components']

// Only `ml` is a probability; the other three are heuristic 0–1 scores (M3).
const COMPONENTS: { key: ComponentKey; label: string }[] = [
  { key: 'ml', label: 'Model probability' },
  { key: 'anomaly', label: 'Anomalies (temperature / lead time)' },
  { key: 'external', label: 'External events in region' },
  { key: 'network', label: 'Upstream network (heuristic)' },
]

export function anomalyShipmentId(refId: string): string | null {
  const m = /^ANM-[TL]-(.+?)(?:-\d{10})?$/.exec(refId)
  return m ? m[1] : null
}

function EvidenceItem({ e }: { e: Evidence }) {
  let link: string | null = null
  if (e.kind === 'upstream' || e.kind === 'history') link = `/suppliers/${e.ref_id}`
  if (e.kind === 'anomaly') {
    const sid = anomalyShipmentId(e.ref_id)
    if (sid) link = `/shipments/${sid}`
  }
  const kindLabel: Record<Evidence['kind'], string> = {
    event: 'External event',
    anomaly: 'Anomaly',
    upstream: 'Upstream supplier',
    history: 'Delivery history',
  }
  return (
    <li className={`evidence evidence-${e.kind}`}>
      <span className="evidence-kind">{kindLabel[e.kind]}</span>
      <span>
        {e.summary}
        {e.occurred_at ? <span className="muted"> ({dateOnly(e.occurred_at)})</span> : null}
        {link ? (
          <>
            {' '}
            <Link to={link}>View</Link>
          </>
        ) : null}
      </span>
    </li>
  )
}

export function ExplainPanel({ assessment }: { assessment: Assessment }) {
  const a = assessment
  const maxContribution = Math.max(0.0001, ...a.factors.map((f) => Math.abs(f.contribution)))
  return (
    <div className="explain">
      <div className="explain-summary">
        <div>
          <div className="kpi-label">Composite risk index</div>
          <div className="explain-index">
            <RiskBadge band={a.band} index={a.risk_index} />
            <span className="muted"> of 100 · an index, not a probability</span>
          </div>
        </div>
        <div>
          <div className="kpi-label">{a.observed_late ? 'Delivery status' : 'Estimated probability of delay'}</div>
          <div className="explain-prob">{a.observed_late ? 'Already overdue' : prob(a.probability)}</div>
          <p className="small muted">{a.probability_note}</p>
        </div>
        <div>
          <div className="kpi-label">Horizon</div>
          <div>{a.horizon_label}</div>
          <div className="kpi-label">Recommended response</div>
          <div>
            <ActionLabel action={a.recommended_action} /> <span className="muted small">(a person decides)</span>
          </div>
        </div>
      </div>

      <h3>Signal components</h3>
      <ul className="components" aria-label="Signal components and weights">
        {COMPONENTS.map(({ key, label }) => {
          const value = a.components[key] ?? 0
          const weight = a.weights[key] ?? 0
          return (
            <li key={key}>
              <span className="comp-label">
                {label} <span className="muted small">(weight {weight.toFixed(2)})</span>
              </span>
              <span className="meter" aria-hidden="true">
                <span className="meter-fill" style={{ width: `${Math.round(Math.min(1, Math.max(0, value)) * 100)}%` }} />
              </span>
              <span className="comp-value">
                {key === 'ml' ? (
                  prob(value)
                ) : (
                  <>
                    {score(value)} <span className="muted small">(score 0–1)</span>
                  </>
                )}
              </span>
            </li>
          )
        })}
      </ul>

      <h3>Top contributing factors</h3>
      {a.factors.length === 0 ? (
        <p className="muted">
          {a.observed_late
            ? 'No model factors: this shipment is already overdue, so its status is observed rather than predicted.'
            : 'Explanation unavailable.'}
        </p>
      ) : (
        <ol className="factors">
          {a.factors.map((f) => (
            <li key={f.feature}>
              <span className={`dir dir-${f.direction}`} aria-hidden="true">
                {f.direction === 'increases' ? '↑' : '↓'}
              </span>
              <span className="factor-text">
                <strong>{f.label}</strong>: {f.display_value} — {f.direction === 'increases' ? 'raises' : 'lowers'} the
                estimated delay probability by ≈{(Math.abs(f.contribution) * 100).toFixed(1)} percentage points
              </span>
              <span className="meter meter-small" aria-hidden="true">
                <span
                  className={`meter-fill dir-${f.direction}`}
                  style={{ width: `${Math.round((Math.abs(f.contribution) / maxContribution) * 100)}%` }}
                />
              </span>
            </li>
          ))}
        </ol>
      )}

      <h3>Evidence</h3>
      {a.evidence.length === 0 ? (
        <p className="muted">No supporting evidence recorded.</p>
      ) : (
        <ul className="evidence-list">
          {a.evidence.map((e, i) => (
            <EvidenceItem key={`${e.ref_id}-${i}`} e={e} />
          ))}
        </ul>
      )}

      <p className="small muted">
        Model {a.model_version}
        {a.model_trained_at ? `, trained ${dateTime(a.model_trained_at)}` : ''} · assessed as of {dateOnly(a.as_of_date)}
      </p>
      <details className="limitations">
        <summary>Limitations of this estimate</summary>
        <ul>
          {a.limitations.map((l) => (
            <li key={l}>{l}</li>
          ))}
        </ul>
      </details>
    </div>
  )
}
