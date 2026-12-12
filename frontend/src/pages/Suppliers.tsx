import type { FormEvent } from 'react'
import { Link } from 'react-router'
import { api } from '../api/client'
import { useApi } from '../api/hooks'
import {
  ActionLabel,
  DataState,
  Pagination,
  PastLastPage,
  Refreshing,
  RiskBadge,
  SortableHeader,
  SyntheticTag,
  TableWrap,
} from '../components/common'
import { PageTitle, RouteAnnouncer } from '../components/RouteAnnouncer'
import { SearchBox, useSearchDraft } from '../components/SearchBox'
import { useQueryParams } from '../components/useQueryParams'
import { useProvenance } from '../context'
import { BAND_LABEL, BANDS, ORDERS, SUPPLIER_SORTS, TIERS } from '../domain'
import { pct } from '../format'

const PAGE_SIZE = 20

export function Suppliers() {
  const { isSynthetic, phrase } = useProvenance()
  const [q, setQ] = useQueryParams(
    { search: '', tier: '', band: '', sort: 'risk_index', order: 'desc', page: '1' },
    { tier: TIERS, band: BANDS, sort: SUPPLIER_SORTS, order: ORDERS },
  )
  const [searchDraft, setSearchDraft] = useSearchDraft(q.search)
  const page = Number(q.page)
  const order = q.order as 'asc' | 'desc'
  const { data, error, loading, reload } = useApi(
    (s) => api.suppliers({ search: q.search, tier: q.tier, band: q.band, sort: q.sort, order, page, page_size: PAGE_SIZE })(s),
    [q.search, q.tier, q.band, q.sort, order, page],
  )
  const onSearch = (e: FormEvent) => {
    e.preventDefault()
    setQ({ search: searchDraft.trim() })
  }
  const onSort = (sort: string, o: 'asc' | 'desc') => setQ({ sort, order: o })
  const filtered = q.search || q.tier || q.band
  return (
    <div className="page">
      <RouteAnnouncer title="Suppliers" />
      <PageTitle>Supplier registry</PageTitle>
      <p className="lede">
        Ranked by composite risk index by default.{' '}
        {isSynthetic ? 'All suppliers are fictional and synthetic.' : `Suppliers come from the ${phrase}.`}
      </p>
      <form className="filters" onSubmit={onSearch} role="search" aria-label="Filter suppliers">
        <SearchBox id="sup-search" label="Search name or id" value={searchDraft} onChange={setSearchDraft} />
        <div className="form-row">
          <label htmlFor="sup-tier">Tier</label>
          <select id="sup-tier" value={q.tier} onChange={(e) => setQ({ tier: e.target.value })}>
            <option value="">All tiers</option>
            {TIERS.map((t) => (
              <option key={t} value={t}>
                Tier {t}
              </option>
            ))}
          </select>
        </div>
        <div className="form-row">
          <label htmlFor="sup-band">Risk band</label>
          <select id="sup-band" value={q.band} onChange={(e) => setQ({ band: e.target.value })}>
            <option value="">All bands</option>
            {BANDS.map((b) => (
              <option key={b} value={b}>
                {BAND_LABEL[b]}
              </option>
            ))}
          </select>
        </div>
        <button type="submit" className="btn">
          Apply
        </button>
        {filtered && (
          <button type="button" className="btn btn-ghost" onClick={() => setQ({ search: '', tier: '', band: '' })}>
            Clear filters
          </button>
        )}
      </form>
      <DataState
        loading={loading && !data}
        error={error}
        onRetry={reload}
        label="suppliers"
        empty={!!data && data.total === 0}
        emptyMessage="No suppliers match these filters."
      >
        {data && (
          <Refreshing busy={loading}>
            {data.items.length === 0 ? (
              <PastLastPage page={page} />
            ) : (
              <TableWrap label="Suppliers">
                <table>
                  <caption className="sr-only">Suppliers</caption>
                  <thead>
                    <tr>
                      <SortableHeader label="Supplier" field="name" sort={q.sort} order={order} onSort={onSort} />
                      <SortableHeader label="Tier" field="tier" sort={q.sort} order={order} onSort={onSort} />
                      <th scope="col">Region</th>
                      <th scope="col">Category</th>
                      <SortableHeader label="On-time (90 days)" field="on_time_rate_90d" sort={q.sort} order={order} onSort={onSort} />
                      <th scope="col">Open shipments</th>
                      <SortableHeader label="Risk" field="risk_index" sort={q.sort} order={order} onSort={onSort} />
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
                              <Link to={`/alerts/${s.open_alert_id}`} className="small" aria-label={`Open alert for ${s.name}`}>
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
            )}
            <Pagination page={page} pageSize={PAGE_SIZE} total={data.total} onPage={(p) => setQ({ page: String(p) }, false)} />
          </Refreshing>
        )}
      </DataState>
    </div>
  )
}
