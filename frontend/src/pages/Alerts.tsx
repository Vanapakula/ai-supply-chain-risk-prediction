import { api } from '../api/client'
import { useApi } from '../api/hooks'
import { AlertTable } from '../components/AlertTable'
import { DataState, Pagination, PastLastPage, Refreshing } from '../components/common'
import { PageTitle, RouteAnnouncer } from '../components/RouteAnnouncer'
import { useQueryParams } from '../components/useQueryParams'
import { ALERT_BANDS, BAND_LABEL, ENTITY_TYPES } from '../domain'

const TABS = [
  { id: 'active', label: 'Open & in review', statuses: ['open', 'in_review'] },
  { id: 'resolved', label: 'Resolved', statuses: ['resolved'] },
  { id: 'dismissed', label: 'Dismissed', statuses: ['dismissed'] },
  { id: 'all', label: 'All', statuses: [] },
] as const
const TAB_IDS = TABS.map((t) => t.id)
const PAGE_SIZE = 20

export function Alerts() {
  const [q, setQ] = useQueryParams(
    { tab: 'active', band: '', entity_type: '', page: '1' },
    { tab: TAB_IDS, band: ALERT_BANDS, entity_type: ENTITY_TYPES },
  )
  const page = Number(q.page)
  const tab = TABS.find((t) => t.id === q.tab) ?? TABS[0]
  const { data, error, loading, reload } = useApi(
    (s) =>
      api.alerts({ status: [...tab.statuses], band: q.band, entity_type: q.entity_type, sort: 'risk_index', order: 'desc', page, page_size: PAGE_SIZE })(s),
    [tab.id, q.band, q.entity_type, page],
  )
  return (
    <div className="page">
      <RouteAnnouncer title="Alerts" />
      <PageTitle>Alert queue</PageTitle>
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
            {ALERT_BANDS.map((b) => (
              <option key={b} value={b}>
                {BAND_LABEL[b]}
              </option>
            ))}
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
        loading={loading && !data}
        error={error}
        onRetry={reload}
        label="alerts"
        empty={!!data && data.total === 0}
        emptyMessage="No alerts in this view."
      >
        {data && (
          <Refreshing busy={loading}>
            {data.items.length === 0 ? <PastLastPage page={page} /> : <AlertTable items={data.items} caption={`${tab.label} alerts`} />}
            <Pagination page={page} pageSize={PAGE_SIZE} total={data.total} onPage={(p) => setQ({ page: String(p) }, false)} />
          </Refreshing>
        )}
      </DataState>
    </div>
  )
}
