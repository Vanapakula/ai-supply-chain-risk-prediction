import { api } from '../api/client'
import { useApi } from '../api/hooks'
import { DataState, Pagination, PastLastPage, Refreshing, TableWrap } from '../components/common'
import { PageTitle, RouteAnnouncer } from '../components/RouteAnnouncer'
import { useQueryParams } from '../components/useQueryParams'
import { AUDIT_ACTORS } from '../domain'
import { dateTime, personaLabel } from '../format'

const PAGE_SIZE = 25
const ENTITY_OPTIONS = [
  { value: 'alert', label: 'Alert' },
  { value: 'import_batch', label: 'Import batch' },
]
const ACTION_OPTIONS = [
  { value: 'alert.', label: 'Alert changes' },
  { value: 'import.', label: 'Imports' },
  { value: 'signals.', label: 'Signals' },
  { value: 'risk.', label: 'Re-scoring' },
  { value: 'demo.', label: 'Demo reset' },
]

export function AuditLog() {
  const [q, setQ] = useQueryParams(
    { actor: '', entity_type: '', action_prefix: '', page: '1' },
    {
      actor: AUDIT_ACTORS,
      entity_type: ENTITY_OPTIONS.map((o) => o.value),
      action_prefix: ACTION_OPTIONS.map((o) => o.value),
    },
  )
  const page = Number(q.page)
  const { data, error, loading, reload } = useApi(
    (s) => api.audit({ actor: q.actor, entity_type: q.entity_type, action_prefix: q.action_prefix, page, page_size: PAGE_SIZE })(s),
    [q.actor, q.entity_type, q.action_prefix, page],
  )
  return (
    <div className="page">
      <RouteAnnouncer title="Audit log" />
      <PageTitle>Audit log</PageTitle>
      <p className="lede">Append-only record of every change: who did what, when. It records that people reviewed the alerts.</p>
      <div className="filters">
        <div className="form-row">
          <label htmlFor="au-actor">Actor</label>
          <select id="au-actor" value={q.actor} onChange={(e) => setQ({ actor: e.target.value })}>
            <option value="">Anyone</option>
            {AUDIT_ACTORS.map((a) => (
              <option key={a} value={a}>
                {personaLabel(a)}
              </option>
            ))}
          </select>
        </div>
        <div className="form-row">
          <label htmlFor="au-entity">Entity type</label>
          <select id="au-entity" value={q.entity_type} onChange={(e) => setQ({ entity_type: e.target.value })}>
            <option value="">Any</option>
            {ENTITY_OPTIONS.map((o) => (
              <option key={o.value} value={o.value}>
                {o.label}
              </option>
            ))}
          </select>
        </div>
        <div className="form-row">
          <label htmlFor="au-action">Action</label>
          <select id="au-action" value={q.action_prefix} onChange={(e) => setQ({ action_prefix: e.target.value })}>
            <option value="">Any</option>
            {ACTION_OPTIONS.map((o) => (
              <option key={o.value} value={o.value}>
                {o.label}
              </option>
            ))}
          </select>
        </div>
      </div>
      <DataState
        loading={loading && !data}
        error={error}
        onRetry={reload}
        label="audit events"
        empty={!!data && data.total === 0}
        emptyMessage="No audit events match."
      >
        {data && (
          <Refreshing busy={loading}>
            {data.items.length === 0 ? (
              <PastLastPage page={page} />
            ) : (
              <TableWrap label="Audit events">
                <table>
                  <caption className="sr-only">Audit events, newest first</caption>
                  <thead>
                    <tr>
                      <th scope="col">When</th>
                      <th scope="col">Actor</th>
                      <th scope="col">Action</th>
                      <th scope="col">Entity</th>
                      <th scope="col">Details</th>
                    </tr>
                  </thead>
                  <tbody>
                    {data.items.map((e) => (
                      <tr key={e.id}>
                        <td>{dateTime(e.occurred_at)}</td>
                        <td>{personaLabel(e.actor)}</td>
                        <td>
                          <code>{e.action}</code>
                        </td>
                        <td>{e.entity_type ? `${e.entity_type} ${e.entity_id ?? ''}` : '—'}</td>
                        <td className="details-cell">
                          <code>{JSON.stringify(e.details)}</code>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </TableWrap>
            )}
            <Pagination page={page} pageSize={PAGE_SIZE} total={data.total} onPage={(p) => setQ({ page: String(p) }, false)} />
          </Refreshing>
        )}
      </DataState>
    </div>
  )
}
