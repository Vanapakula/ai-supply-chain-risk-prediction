import { api } from '../api/client'
import { useApi } from '../api/hooks'
import { DataState, Pagination, TableWrap } from '../components/common'
import { RouteAnnouncer, useQueryParams } from '../components/RouteAnnouncer'
import { dateTime, personaLabel } from '../format'

const PAGE_SIZE = 25

export function AuditLog() {
  const [q, setQ] = useQueryParams({ actor: '', entity_type: '', action_prefix: '', page: '1' })
  const page = Number(q.page) || 1
  const { data, error, loading, reload } = useApi(
    (s) => api.audit({ actor: q.actor, entity_type: q.entity_type, action_prefix: q.action_prefix, page, page_size: PAGE_SIZE })(s),
    [q.actor, q.entity_type, q.action_prefix, page],
  )
  return (
    <div className="page">
      <RouteAnnouncer title="Audit log" />
      <h1>Audit log</h1>
      <p className="lede">Append-only record of every change: who did what, when. It proves that people reviewed the alerts.</p>
      <div className="filters">
        <div className="form-row">
          <label htmlFor="au-actor">Actor</label>
          <select id="au-actor" value={q.actor} onChange={(e) => setQ({ actor: e.target.value })}>
            <option value="">Anyone</option>
            {['planner', 'analyst', 'risk_manager', 'demo_admin', 'system', 'cli'].map((a) => (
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
            <option value="alert">Alert</option>
            <option value="import_batch">Import batch</option>
          </select>
        </div>
        <div className="form-row">
          <label htmlFor="au-action">Action</label>
          <select id="au-action" value={q.action_prefix} onChange={(e) => setQ({ action_prefix: e.target.value })}>
            <option value="">Any</option>
            <option value="alert.">Alert changes</option>
            <option value="import.">Imports</option>
            <option value="signals.">Signals</option>
            <option value="risk.">Re-scoring</option>
            <option value="demo.">Demo reset</option>
          </select>
        </div>
      </div>
      <DataState loading={loading} error={error} onRetry={reload} label="audit events" empty={!!data && data.items.length === 0} emptyMessage="No audit events match.">
        {data && (
          <>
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
            <Pagination page={page} pageSize={PAGE_SIZE} total={data.total} onPage={(p) => setQ({ page: String(p) }, false)} />
          </>
        )}
      </DataState>
    </div>
  )
}
