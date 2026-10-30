import { Link } from 'react-router'
import { api } from '../api/client'
import { useApi } from '../api/hooks'
import type { AlertListItem, BandCounts, SupplierListItem } from '../api/types'
import { RouteAnnouncer } from '../components/RouteAnnouncer'
import { BarChart, LineChart } from '../components/charts/Charts'
import { ActionLabel, DataState, KpiTile, RiskBadge, Section, TableWrap } from '../components/common'
import { dateOnly, pct, titleCase } from '../format'

const BANDS = ['critical', 'high', 'medium', 'low'] as const
const SHAPES = { low: '○', medium: '◐', high: '▲', critical: '◆' }

function bandItems(c: BandCounts) {
  return BANDS.map((b) => ({ label: titleCase(b), value: c[b] ?? 0, className: `band-${b}`, marker: SHAPES[b] }))
}

export function SupplierTable({ items, caption }: { items: SupplierListItem[]; caption: string }) {
  return (
    <TableWrap label={caption}>
      <table>
        <caption className="sr-only">{caption}</caption>
        <thead>
          <tr>
            <th scope="col">Supplier</th>
            <th scope="col">Tier</th>
            <th scope="col">Region</th>
            <th scope="col">Risk</th>
            <th scope="col">Delay probability</th>
            <th scope="col">Recommended</th>
          </tr>
        </thead>
        <tbody>
          {items.map((s) => (
            <tr key={s.id}>
              <td>
                <Link to={`/suppliers/${s.id}`}>{s.name}</Link> <span className="muted small">{s.id}</span>
              </td>
              <td>{s.tier}</td>
              <td>{s.region_name}</td>
              <td>
                <RiskBadge band={s.band} index={s.risk_index} />
              </td>
              <td>{pct(s.probability)}</td>
              <td>
                <ActionLabel action={s.recommended_action} />
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </TableWrap>
  )
}

export function AlertTable({ items, caption }: { items: AlertListItem[]; caption: string }) {
  return (
    <TableWrap label={caption}>
      <table>
        <caption className="sr-only">{caption}</caption>
        <thead>
          <tr>
            <th scope="col">Alert</th>
            <th scope="col">Risk</th>
            <th scope="col">Recommended</th>
            <th scope="col">Human decision</th>
            <th scope="col">Status</th>
            <th scope="col">Owner</th>
          </tr>
        </thead>
        <tbody>
          {items.map((a) => (
            <tr key={a.id}>
              <td>
                <Link to={`/alerts/${a.id}`}>{a.title}</Link>
              </td>
              <td>
                <RiskBadge band={a.band} index={a.risk_index} />
              </td>
              <td>
                <ActionLabel action={a.recommended_action} />
              </td>
              <td>
                <ActionLabel action={a.action} />
              </td>
              <td>{titleCase(a.status)}</td>
              <td>{a.owner ? titleCase(a.owner) : <span className="muted">Unassigned</span>}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </TableWrap>
  )
}

export function Dashboard() {
  const { data, error, loading, reload } = useApi((s) => api.dashboard()(s), [])
  const critHigh = data ? (data.supplier_bands.critical ?? 0) + (data.supplier_bands.high ?? 0) : 0
  return (
    <div className="page">
      <RouteAnnouncer title="Dashboard" />
      <h1>Risk overview</h1>
      <p className="lede">
        Which suppliers and open shipments are most likely to be late, and why. Synthetic data — illustrates the method,
        not real-world performance.
      </p>
      <DataState
        loading={loading}
        error={error}
        onRetry={reload}
        label="dashboard"
        empty={!!data && data.top_suppliers.length === 0}
        emptyMessage="No data yet — a Demo admin can reset the demo on the Data & signals page."
      >
        {data && (
          <>
            <div className="kpis">
              <KpiTile label="Open alerts" value={data.open_alerts} hint="Awaiting a human decision" />
              <KpiTile label="Critical or high suppliers" value={critHigh} hint={`of ${Object.values(data.supplier_bands).reduce((a, b) => a + (b ?? 0), 0)} suppliers`} />
              <KpiTile
                label="Open shipments at high/critical"
                value={pct(data.high_exposure_share)}
                hint={`${data.open_shipments} shipments in transit`}
              />
              <KpiTile label="Data as of" value={dateOnly(data.as_of_date)} hint="Fixed demo date (synthetic)" />
            </div>
            <div className="grid-2">
              <Section title="Supplier risk bands">
                <BarChart title="Suppliers by risk band" description="Count of suppliers in each band of the composite risk index." items={bandItems(data.supplier_bands)} />
              </Section>
              <Section title="Open shipment risk bands">
                <BarChart title="Open shipments by risk band" description="Count of in-transit shipments in each band." items={bandItems(data.shipment_bands)} />
              </Section>
            </div>
            <Section title="Observed delay trend (last 12 weeks)">
              <LineChart
                title="Weekly share of deliveries more than the delay threshold late"
                description="Observed outcomes by delivery week — not predictions."
                labels={data.weekly_trend.map((w) => dateOnly(w.week_start).slice(5))}
                series={[{ name: 'Delay rate (%)', values: data.weekly_trend.map((w) => (w.delay_rate === null ? null : w.delay_rate * 100)), className: 'series-a' }]}
                yLabel="% late"
                format={(v) => `${v.toFixed(0)}`}
                tableExtra={[{ name: 'Delivered', values: data.weekly_trend.map((w) => w.delivered) }, { name: 'Late', values: data.weekly_trend.map((w) => w.delayed) }]}
              />
            </Section>
            <Section title="Top 5 at-risk suppliers" actions={<Link to="/suppliers">All suppliers</Link>}>
              <SupplierTable items={data.top_suppliers} caption="Top 5 at-risk suppliers" />
            </Section>
            <Section title="Recently updated alerts" actions={<Link to="/alerts">Alert queue</Link>}>
              {data.recent_alerts.length === 0 ? <p className="muted">No open alerts.</p> : <AlertTable items={data.recent_alerts} caption="Recent alerts" />}
            </Section>
          </>
        )}
      </DataState>
    </div>
  )
}
