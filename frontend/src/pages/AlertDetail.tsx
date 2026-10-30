import { useState } from 'react'
import { Link, useParams } from 'react-router'
import { ApiError, api } from '../api/client'
import { useApi } from '../api/hooks'
import type { AlertDetail } from '../api/types'
import { ActionLabel, DataState, RiskBadge, Section } from '../components/common'
import { ExplainPanel } from '../components/ExplainPanel'
import { AuditTimeline } from '../components/Lists'
import { ReviewForm } from '../components/ReviewForm'
import { RouteAnnouncer } from '../components/RouteAnnouncer'
import { useApp } from '../context'
import { dateTime, personaLabel, titleCase } from '../format'

export function AlertDetailPage() {
  const { id = '' } = useParams()
  const { persona } = useApp()
  const { data, error, loading, reload } = useApi((s) => api.alert(id)(s), [id, persona])
  // A successful save returns the fresh detail; prefer it until a newer server copy arrives.
  const [saved, setSaved] = useState<{ persona: string; detail: AlertDetail } | null>(null)
  const detail =
    saved && saved.persona === persona && saved.detail.alert.id === data?.alert.id && saved.detail.alert.version >= data.alert.version
      ? saved.detail
      : data
  const flash = saved && detail && saved.detail.alert.version === detail.alert.version ? saved : null

  if (error instanceof ApiError && error.status === 404) {
    return (
      <div className="page">
        <RouteAnnouncer title="Alert not found" />
        <h1>Alert not found</h1>
        <p>
          <Link to="/alerts">Back to the alert queue</Link>
        </p>
      </div>
    )
  }
  const d = detail
  const entityLink = d ? (d.alert.entity_type === 'supplier' ? `/suppliers/${d.alert.entity_id}` : `/shipments/${d.alert.entity_id}`) : '#'
  return (
    <div className="page">
      <RouteAnnouncer title={d ? `Alert ${d.alert.id}` : 'Alert'} />
      <p className="breadcrumb">
        <Link to="/alerts">Alerts</Link> / {id}
      </p>
      <DataState loading={loading && !d} error={error} onRetry={reload} label="alert">
        {d && (
          <>
            <h1>{d.alert.title}</h1>
            <dl className="facts">
              <div>
                <dt>Risk</dt>
                <dd>
                  <RiskBadge band={d.alert.band} index={d.alert.risk_index} />
                </dd>
              </div>
              <div>
                <dt>Recommended</dt>
                <dd>
                  <ActionLabel action={d.alert.recommended_action} />
                </dd>
              </div>
              <div>
                <dt>Human decision</dt>
                <dd>
                  <ActionLabel action={d.alert.action} />
                </dd>
              </div>
              <div>
                <dt>Status</dt>
                <dd>{titleCase(d.alert.status)}</dd>
              </div>
              <div>
                <dt>Owner</dt>
                <dd>{personaLabel(d.alert.owner)}</dd>
              </div>
              <div>
                <dt>Entity</dt>
                <dd>
                  <Link to={entityLink}>
                    {titleCase(d.alert.entity_type)} {d.alert.entity_id}
                  </Link>
                </dd>
              </div>
              <div>
                <dt>Updated</dt>
                <dd>{dateTime(d.alert.updated_at)}</dd>
              </div>
              <div>
                <dt>Version</dt>
                <dd>{d.alert.version}</dd>
              </div>
            </dl>
            <div className="grid-2 grid-wide-left">
              <Section title="Why this alert">
                <ExplainPanel assessment={d.assessment} />
              </Section>
              <div>
                <Section title="Human review">
                  {flash && (
                    <div className="form-success" role="status">
                      Saved. Your decision is recorded in the audit history below.
                    </div>
                  )}
                  <ReviewForm key={`${d.alert.id}-${d.alert.version}-${persona}`} detail={d} persona={persona} onSaved={(updated) => setSaved({ persona, detail: updated })} onReload={reload} />
                </Section>
                <Section title="Notes">
                  {d.notes.length === 0 ? (
                    <p className="muted">No notes yet.</p>
                  ) : (
                    <ul className="item-list">
                      {d.notes.map((n) => (
                        <li key={n.id}>
                          <p className="note-body">{n.body}</p>
                          <span className="muted small">
                            {personaLabel(n.author)} · {dateTime(n.created_at)}
                          </span>
                        </li>
                      ))}
                    </ul>
                  )}
                </Section>
                <Section title="Audit history">
                  <AuditTimeline items={d.audit} />
                </Section>
              </div>
            </div>
          </>
        )}
      </DataState>
    </div>
  )
}
