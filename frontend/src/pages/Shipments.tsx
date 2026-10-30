import { useState, type FormEvent } from 'react'
import { api } from '../api/client'
import { useApi } from '../api/hooks'
import { DataState, Pagination } from '../components/common'
import { RouteAnnouncer, useQueryParams } from '../components/RouteAnnouncer'
import { ShipmentTable } from '../components/ShipmentTable'

const PAGE_SIZE = 25

export function Shipments() {
  const [q, setQ] = useQueryParams({
    search: '',
    status: 'in_transit',
    band: '',
    cold_chain: '',
    supplier_id: '',
    sort: 'risk_index',
    order: 'desc',
    page: '1',
  })
  const [draft, setDraft] = useState(q.search)
  const page = Number(q.page) || 1
  const { data, error, loading, reload } = useApi(
    (s) =>
      api.shipments({
        search: q.search,
        status: q.status === 'all' ? '' : q.status,
        band: q.band,
        cold_chain: q.cold_chain,
        supplier_id: q.supplier_id,
        sort: q.sort,
        order: q.order,
        page,
        page_size: PAGE_SIZE,
      })(s),
    [q.search, q.status, q.band, q.cold_chain, q.supplier_id, q.sort, q.order, page],
  )
  const submit = (e: FormEvent) => {
    e.preventDefault()
    setQ({ search: draft.trim() })
  }
  return (
    <div className="page">
      <RouteAnnouncer title="Shipments" />
      <h1>Shipments</h1>
      <p className="lede">Open (in-transit) shipments are risk-scored; delivered shipments show their actual outcome.</p>
      <form className="filters" onSubmit={submit} role="search" aria-label="Filter shipments">
        <div className="form-row">
          <label htmlFor="shp-search">Search id, supplier or destination</label>
          <input id="shp-search" type="search" value={draft} maxLength={60} onChange={(e) => setDraft(e.target.value)} />
        </div>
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
            <option value="critical">Critical</option>
            <option value="high">High</option>
            <option value="medium">Medium</option>
            <option value="low">Low</option>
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
        loading={loading}
        error={error}
        onRetry={reload}
        label="shipments"
        empty={!!data && data.items.length === 0}
        emptyMessage="No shipments match these filters."
      >
        {data && (
          <>
            <ShipmentTable
              items={data.items}
              caption="Shipments"
              sort={{ sort: q.sort, order: q.order as 'asc' | 'desc', onSort: (f, o) => setQ({ sort: f, order: o }) }}
            />
            <Pagination page={page} pageSize={PAGE_SIZE} total={data.total} onPage={(p) => setQ({ page: String(p) }, false)} />
          </>
        )}
      </DataState>
    </div>
  )
}
