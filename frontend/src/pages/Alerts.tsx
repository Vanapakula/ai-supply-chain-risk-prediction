import { api } from '../api/client'
import { useApi } from '../api/hooks'
import { DataState, Pagination } from '../components/common'
import { RouteAnnouncer, useQueryParams } from '../components/RouteAnnouncer'
import { AlertTable } from './Dashboard'

const TABS: { id: string; label: string; statuses: string[] }[] = [
  { id: 'active', label: 'Open & in review', statuses: ['open', 'in_review'] },
  { id: 'resolved', label: 'Resolved', statuses: ['resolved'] },
  { id: 'dismissed', label: 'Dismissed', statuses: ['dismissed'] },
  { id: 'all', label: 'All', statuses: [] },
]
const PAGE_SIZE = 20

export function Alerts() {
  const [q, setQ] = useQueryParams({ tab: 'active', band: '', entity_type: '', page: '1' })
  const page = Number(q.page) || 1
  const tab = TABS.find((t) => t.id === q.tab) ?? TABS[0]
  const { data, error, loading, reload } = useApi(
    (s) =>
      api.alerts({ status: tab.statuses, band: q.band, entity_type: q.entity_type, sort: 'risk_index', order: 'desc', page, page_size: PAGE_SIZE })(s),
    [tab.id, q.band, q.entity_type, page],
  )
  return (
    <div className="page">
      <RouteAnnouncer title="Alerts" />
      <h1>Alert queue</h1>
      <p className="lede">
        Each alert carries a recommended response. A person chooses flag, escalate or mitigate — the system never acts on
        its own and never closes alerts automatically.
      </p>
      <div className="tabs" role="group" aria-label="Alert status">
        {TABS.map((t) => (
          <button
            key={t.id}
            type="button"
            className={`tab${t.id === tab.id ? ' active' : ''}`}
            aria-pressed={t.id === tab.id}
            onClick={() => setQ({ tab: t.id })}
          >
            {t.label}
          </button>
        ))}
      </div>
      <div className="filters">
        <div className="form-row">
          <label htmlFor="al-band">Risk band</label>
          <select id="al-band" value={q.band} onChange={(e) => setQ({ band: e.target.value })}>
            <option value="">All bands</option>
            <option value="critical">Critical</option>
            <option value="high">High</option>
            <option value="medium">Medium</option>
          </select>
        </div>
        <div className="form-row">
          <label htmlFor="al-entity">Entity</label>
          <select id="al-entity" value={q.entity_type} onChange={(e) => setQ({ entity_type: e.target.value })}>
            <option value="">Suppliers and shipments</option>
            <option value="supplier">Suppliers</option>
            <option value="shipment">Shipments</option>
          </select>
        </div>
      </div>
      <DataState
        loading={loading}
        error={error}
        onRetry={reload}
        label="alerts"
        empty={!!data && data.items.length === 0}
        emptyMessage="No alerts in this view."
      >
        {data && (
          <>
            <AlertTable items={data.items} caption={`${tab.label} alerts`} />
            <Pagination page={page} pageSize={PAGE_SIZE} total={data.total} onPage={(p) => setQ({ page: String(p) }, false)} />
          </>
        )}
      </DataState>
    </div>
  )
}
