import type { FormEvent } from 'react'
import { api } from '../api/client'
import { useApi } from '../api/hooks'
import { DataState, Pagination, PastLastPage, Refreshing } from '../components/common'
import { PageTitle, RouteAnnouncer } from '../components/RouteAnnouncer'
import { SearchBox, useSearchDraft } from '../components/SearchBox'
import { ShipmentTable } from '../components/ShipmentTable'
import { useQueryParams } from '../components/useQueryParams'
import { BAND_LABEL, BANDS, COLD_CHAIN, ORDERS, SHIPMENT_SORTS, SHIPMENT_STATUSES } from '../domain'

const PAGE_SIZE = 25

export function Shipments() {
  const [q, setQ] = useQueryParams(
    {
      search: '',
      status: 'in_transit',
      band: '',
      cold_chain: '',
      supplier_id: '',
      sort: 'risk_index',
      order: 'desc',
      page: '1',
    },
    { status: SHIPMENT_STATUSES, band: BANDS, cold_chain: COLD_CHAIN, sort: SHIPMENT_SORTS, order: ORDERS },
  )
  const [draft, setDraft] = useSearchDraft(q.search)
  const page = Number(q.page)
  const order = q.order as 'asc' | 'desc'
  const { data, error, loading, reload } = useApi(
    (s) =>
      api.shipments({
        search: q.search,
        status: q.status === 'all' ? '' : q.status,
        band: q.band,
        cold_chain: q.cold_chain,
        supplier_id: q.supplier_id,
        sort: q.sort,
        order,
        page,
        page_size: PAGE_SIZE,
      })(s),
    [q.search, q.status, q.band, q.cold_chain, q.supplier_id, q.sort, order, page],
  )
  const submit = (e: FormEvent) => {
    e.preventDefault()
    setQ({ search: draft.trim() })
  }
  return (
    <div className="page">
      <RouteAnnouncer title="Shipments" />
      <PageTitle>Shipments</PageTitle>
      <p className="lede">Open (in-transit) shipments are risk-scored; delivered shipments show their actual outcome.</p>
      <form className="filters" onSubmit={submit} role="search" aria-label="Filter shipments">
        <SearchBox id="shp-search" label="Search id, supplier or destination" value={draft} onChange={setDraft} />
        <div className="form-row">
          <label htmlFor="shp-status">Status</label>
          <select id="shp-status" value={q.status} onChange={(e) => setQ({ status: e.target.value })}>
            <option value="in_transit">In transit</option>
            <option value="delivered">Delivered</option>
            <option value="cancelled">Cancelled</option>
            <option value="all">All</option>
          </select>
        </div>
        <div className="form-row">
          <label htmlFor="shp-band">Risk band</label>
          <select id="shp-band" value={q.band} onChange={(e) => setQ({ band: e.target.value })}>
            <option value="">All bands</option>
            {BANDS.map((b) => (
              <option key={b} value={b}>
                {BAND_LABEL[b]}
              </option>
            ))}
          </select>
        </div>
        <div className="form-row">
          <label htmlFor="shp-cold">Cold chain</label>
          <select id="shp-cold" value={q.cold_chain} onChange={(e) => setQ({ cold_chain: e.target.value })}>
            <option value="">Any</option>
            <option value="true">Cold chain only</option>
            <option value="false">Not cold chain</option>
          </select>
        </div>
        <button type="submit" className="btn">
          Apply
        </button>
      </form>
      {q.supplier_id && (
        <p>
          Filtered to supplier <strong>{q.supplier_id}</strong>.{' '}
          <button type="button" className="btn btn-small btn-ghost" onClick={() => setQ({ supplier_id: '' })}>
            Remove supplier filter
          </button>
        </p>
      )}
      <DataState
        loading={loading && !data}
        error={error}
        onRetry={reload}
        label="shipments"
        empty={!!data && data.total === 0}
        emptyMessage="No shipments match these filters."
      >
        {data && (
          <Refreshing busy={loading}>
            {data.items.length === 0 ? (
              <PastLastPage page={page} />
            ) : (
              <ShipmentTable items={data.items} caption="Shipments" sort={{ sort: q.sort, order, onSort: (f, o) => setQ({ sort: f, order: o }) }} />
            )}
            <Pagination page={page} pageSize={PAGE_SIZE} total={data.total} onPage={(p) => setQ({ page: String(p) }, false)} />
          </Refreshing>
        )}
      </DataState>
    </div>
  )
}
