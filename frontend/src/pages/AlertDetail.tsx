import { useState } from 'react'
import { Link, useParams } from 'react-router'
import { ApiError, api } from '../api/client'
import { useApi } from '../api/hooks'
import type { AlertDetail } from '../api/types'
import { AddNoteForm } from '../components/AddNoteForm'
import { ActionLabel, DataState, RiskBadge, Section } from '../components/common'
import { ExplainPanel } from '../components/ExplainPanel'
import { AuditTimeline } from '../components/Lists'
import { ReviewForm } from '../components/ReviewForm'
import { PageTitle, RouteAnnouncer } from '../components/RouteAnnouncer'
import { useApp } from '../context'
import { isReviewer } from '../domain'
import { dateTime, personaLabel, titleCase } from '../format'

const ALERT_ID = /^\d+$/

/** A detail the page fetched or received from a write, tagged with whom and what it was for. */
interface Tagged {
  id: string
  persona: string
  detail: AlertDetail
}

function AlertNotFound({ id }: { id: string }) {
  return (
    <div className="page">
      <RouteAnnouncer title="Alert not found" />
      <PageTitle>Alert not found</PageTitle>
      <p>
        There is no alert with the id <code>{id}</code>. <Link to="/alerts">Back to the alert queue</Link>
      </p>
    </div>
  )
}

export function AlertDetailPage() {
  const { id = '' } = useParams()
  const { persona } = useApp()
  const validId = ALERT_ID.test(id)
  const { data, error, reload } = useApi<Tagged | null>(
    async (s) => (validId ? { id, persona, detail: await api.alert(id)(s) } : null),
    [id, persona, validId],
  )
  // A write returns the fresh detail. It is shown (with its message) only on top of the exact fetch
  // it was based on, so any refetch — persona switch, reload, switching back — drops it.
  const [saved, setSaved] = useState<{ base: Tagged; detail: AlertDetail; message: string } | null>(null)
  const [writeError, setWriteError] = useState<string | null>(null)

  if (!validId || (error instanceof ApiError && error.status === 404)) return <AlertNotFound id={id} />

  // After a persona or id change, useApi still holds the previous answer: never show it (H2).
  const current = data && data.id === id && data.persona === persona ? data.detail : null
  const d = current && saved && saved.base === data ? saved.detail : current
  // Identity, not version: a refetch with an equal version (e.g. after a persona switch) is not "saved".
  const flash = saved !== null && d === saved.detail ? saved.message : null

  const keep = (detail: AlertDetail, message: string) => {
    setWriteError(null)
    if (data) setSaved({ base: data, detail, message })
  }
  const onNoteAdded = async () => {
    try {
      keep(await api.alert(id)(), 'Note added. It is recorded in the notes and audit history.')
    } catch {
      setWriteError('The note was saved, but the alert could not be reloaded.')
      reload()
    }
  }

  const entityLink = d ? (d.alert.entity_type === 'supplier' ? `/suppliers/${d.alert.entity_id}` : `/shipments/${d.alert.entity_id}`) : '#'
  return (
    <div className="page">
      <RouteAnnouncer title={d ? `Alert ${d.alert.id}` : `Alert ${id}`} />
      <p className="breadcrumb">
        <Link to="/alerts">Alerts</Link> / {id}
      </p>
      <PageTitle>{d ? d.alert.title : `Alert ${id}`}</PageTitle>
      <DataState loading={!d && !error} error={error} onRetry={reload} label="alert">
        {d && (
          <>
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
                <div className="flash" role="status">
                  {flash && <p className="form-success">{flash}</p>}
                </div>
                {writeError && (
                  <p className="form-error" role="alert">
                    {writeError}
                  </p>
                )}
                <Section title="Human review">
                  <ReviewForm
                    key={`${d.alert.id}-${d.alert.version}-${persona}`}
                    detail={d}
                    persona={persona}
                    onSaved={(updated) => keep(updated, 'Saved. Your decision is recorded in the audit history below.')}
                    onReload={reload}
                  />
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
                  {isReviewer(persona) ? (
                    <AddNoteForm alertId={d.alert.id} onAdded={onNoteAdded} />
                  ) : (
                    <p className="small muted">Planners, analysts and risk managers can add notes.</p>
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
