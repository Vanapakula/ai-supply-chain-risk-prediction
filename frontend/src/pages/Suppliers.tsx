import { useState, type FormEvent } from 'react'
import { Link } from 'react-router'
import { api } from '../api/client'
import { useApi } from '../api/hooks'
import { ActionLabel, DataState, Pagination, RiskBadge, SortableHeader, SyntheticTag, TableWrap } from '../components/common'
import { RouteAnnouncer, useQueryParams } from '../components/RouteAnnouncer'
import { pct } from '../format'

const PAGE_SIZE = 20

export function Suppliers() {
  const [q, setQ] = useQueryParams({ search: '', tier: '', band: '', sort: 'risk_index', order: 'desc', page: '1' })
  const [searchDraft, setSearchDraft] = useState(q.search)
  const page = Number(q.page) || 1
  const { data, error, loading, reload } = useApi(
    (s) =>
      api.suppliers({ search: q.search, tier: q.tier, band: q.band, sort: q.sort, order: q.order, page, page_size: PAGE_SIZE })(s),
    [q.search, q.tier, q.band, q.sort, q.order, page],
  )
  const onSearch = (e: FormEvent) => {
    e.preventDefault()
    setQ({ search: searchDraft.trim() })
  }
  const filtered = q.search || q.tier || q.band
  return (
    <div className="page">
      <RouteAnnouncer title="Suppliers" />
      <h1>Supplier registry</h1>
      <p className="lede">Ranked by composite risk index by default. All suppliers are fictional and synthetic.</p>
      <form className="filters" onSubmit={onSearch} role="search" aria-label="Filter suppliers">
        <div className="form-row">
          <label htmlFor="sup-search">Search name or id</label>
          <input id="sup-search" type="search" value={searchDraft} maxLength={60} onChange={(e) => setSearchDraft(e.target.value)} />
        </div>
        <div className="form-row">
          <label htmlFor="sup-tier">Tier</label>
          <select id="sup-tier" value={q.tier} onChange={(e) => setQ({ tier: e.target.value })}>
            <option value="">All tiers</option>
            <option value="1">Tier 1</option>
            <option value="2">Tier 2</option>
            <option value="3">Tier 3</option>
          </select>
        </div>
        <div className="form-row">
          <label htmlFor="sup-band">Risk band</label>
          <select id="sup-band" value={q.band} onChange={(e) => setQ({ band: e.target.value })}>
            <option value="">All bands</option>
            <option value="critical">Critical</option>
            <option value="high">High</option>
            <option value="medium">Medium</option>
            <option value="low">Low</option>
          </select>
        </div>
        <button type="submit" className="btn">
          Apply
        </button>
        {filtered && (
          <button
            type="button"
            className="btn btn-ghost"
            onClick={() => {
              setSearchDraft('')
              setQ({ search: '', tier: '', band: '' })
            }}
          >
            Clear filters
          </button>
        )}
      </form>
      <DataState
        loading={loading}
        error={error}
        onRetry={reload}
        label="suppliers"
        empty={!!data && data.items.length === 0}
        emptyMessage="No suppliers match these filters."
      >
        {data && (
          <>
            <TableWrap label="Suppliers">
              <table>
                <caption className="sr-only">Suppliers</caption>
                <thead>
                  <tr>
                    <SortableHeader label="Supplier" field="name" sort={q.sort} order={q.order as 'asc' | 'desc'} onSort={(f, o) => setQ({ sort: f, order: o })} />
                    <SortableHeader label="Tier" field="tier" sort={q.sort} order={q.order as 'asc' | 'desc'} onSort={(f, o) => setQ({ sort: f, order: o })} />
                    <th scope="col">Region</th>
                    <th scope="col">Category</th>
                    <SortableHeader label="On-time (90 days)" field="on_time_rate_90d" sort={q.sort} order={q.order as 'asc' | 'desc'} onSort={(f, o) => setQ({ sort: f, order: o })} />
                    <th scope="col">Open shipments</th>
                    <SortableHeader label="Risk" field="risk_index" sort={q.sort} order={q.order as 'asc' | 'desc'} onSort={(f, o) => setQ({ sort: f, order: o })} />
                    <th scope="col">Recommended</th>
                  </tr>
                </thead>
                <tbody>
                  {data.items.map((s) => (
                    <tr key={s.id}>
                      <td>
                        <Link to={`/suppliers/${s.id}`}>{s.name}</Link> <span className="muted small">{s.id}</span>{' '}
                        {s.is_synthetic && <SyntheticTag />}
                      </td>
                      <td>{s.tier}</td>
                      <td>{s.region_name}</td>
                      <td>{s.category.replace(/_/g, ' ')}</td>
                      <td>{pct(s.on_time_rate_90d)}</td>
                      <td>{s.open_shipments}</td>
                      <td>
                        <RiskBadge band={s.band} index={s.risk_index} />
                      </td>
                      <td>
                        <ActionLabel action={s.recommended_action} />
                        {s.open_alert_id ? (
                          <>
                            {' '}
                            <Link to={`/alerts/${s.open_alert_id}`} className="small">
                              alert
                            </Link>
                          </>
                        ) : null}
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
