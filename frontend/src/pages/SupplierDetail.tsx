import { Link, useParams } from 'react-router'
import { ApiError, api } from '../api/client'
import { useApi } from '../api/hooks'
import type { SupplierTrend } from '../api/types'
import { AlertTable } from '../components/AlertTable'
import { LineChart } from '../components/charts/Charts'
import { DataState, Section, SyntheticTag } from '../components/common'
import { ExplainPanel } from '../components/ExplainPanel'
import { AnomalyList, EventList, NeighborList } from '../components/Lists'
import { PageTitle, RouteAnnouncer } from '../components/RouteAnnouncer'
import { ShipmentTable } from '../components/ShipmentTable'
import { useProvenance } from '../context'
import { dateOnly, pct, titleCase } from '../format'

const pad = (n: number) => Array<null>(Math.max(0, n)).fill(null)

function TrendChart({ trend, dataNote }: { trend: SupplierTrend; dataNote: string }) {
  const nPoints = trend.points.length
  const nForecast = trend.forecast.length
  if (nPoints === 0 && nForecast === 0) {
    return <p className="muted">{trend.message ?? 'No delivered shipments to chart yet.'}</p>
  }
  const labels = [...trend.points.map((p) => dateOnly(p.week_start).slice(5)), ...trend.forecast.map((f) => dateOnly(f.week_start).slice(5))]
  const observed = [...trend.points.map((p) => p.observed_mean_lead_time), ...pad(nForecast)]
  const expected = [...trend.points.map((p) => p.expected_lead_time), ...pad(nForecast)]
  // The forecast line starts at the last observed week so the two lines join up (L13: no Array(-1)).
  const forecastLine =
    nPoints === 0
      ? trend.forecast.map((f) => f.forecast)
      : [...pad(nPoints - 1), trend.points[nPoints - 1].observed_mean_lead_time ?? trend.forecast[0]?.forecast ?? null, ...trend.forecast.map((f) => f.forecast)]
  return (
    <>
      <LineChart
        title="Weekly lead time: observed vs. planned, with 4-week forecast"
        description="Mean days from order to delivery for shipments delivered each week. The planned line is dotted and the simple exponential smoothing forecast is dashed, with an approximate 95% interval."
        labels={labels}
        series={[
          { name: 'Observed lead time (days)', values: observed, className: 'series-a' },
          { name: 'Planned lead time (days)', values: expected, className: 'series-b', dash: 'dotted' },
          ...(nForecast > 0 ? [{ name: 'Forecast (days)', values: forecastLine, className: 'series-c', dash: 'dashed' as const }] : []),
        ]}
        band={
          nForecast > 0
            ? {
                name: 'Forecast interval',
                lower: [...pad(nPoints), ...trend.forecast.map((f) => f.lower)],
                upper: [...pad(nPoints), ...trend.forecast.map((f) => f.upper)],
              }
            : undefined
        }
        yLabel="days"
      />
      {trend.message && <p className="muted">{trend.message}</p>}
      {trend.evaluation && (
        <p className="small">
          Backtest on the last {trend.evaluation.holdout_weeks} weeks: smoothing MAE {trend.evaluation.ses_mae.toFixed(2)} days vs. naive
          last-value MAE {trend.evaluation.naive_mae.toFixed(2)} days (alpha {trend.evaluation.alpha}). {dataNote}
        </p>
      )}
    </>
  )
}

export function SupplierDetailPage() {
  const { id = '' } = useParams()
  const { isSynthetic, phrase } = useProvenance()
  const detail = useApi((s) => api.supplier(id)(s), [id])
  const trend = useApi((s) => api.supplierTrend(id)(s), [id])
  // useApi keeps the previous supplier while the next one loads; never show it under this id.
  const d = detail.loading ? null : detail.data
  const notFound = detail.error instanceof ApiError && detail.error.status === 404
  if (notFound) {
    return (
      <div className="page">
        <RouteAnnouncer title="Supplier not found" />
        <PageTitle>Supplier not found</PageTitle>
        <p>
          No supplier has the id <code>{id}</code>. <Link to="/suppliers">Back to suppliers</Link>
        </p>
      </div>
    )
  }
  return (
    <div className="page">
      <RouteAnnouncer title={d ? d.supplier.name : `Supplier ${id}`} />
      <p className="breadcrumb">
        <Link to="/suppliers">Suppliers</Link> / {id}
      </p>
      <PageTitle>
        {d ? (
          <>
            {d.supplier.name} {d.supplier.is_synthetic && <SyntheticTag />}
          </>
        ) : (
          `Supplier ${id}`
        )}
      </PageTitle>
      <DataState loading={detail.loading} error={detail.error} onRetry={detail.reload} label="supplier">
        {d && (
          <>
            <dl className="facts">
              <div>
                <dt>Id</dt>
                <dd>{d.supplier.id}</dd>
              </div>
              <div>
                <dt>Tier</dt>
                <dd>{d.supplier.tier}</dd>
              </div>
              <div>
                <dt>Region</dt>
                <dd>{d.supplier.region_name}</dd>
              </div>
              <div>
                <dt>Category</dt>
                <dd>{titleCase(d.supplier.category)}</dd>
              </div>
              <div>
                <dt>Criticality</dt>
                <dd>{titleCase(d.supplier.criticality)}</dd>
              </div>
              <div>
                <dt>Usual lead time</dt>
                <dd>{d.supplier.baseline_lead_time_days} days</dd>
              </div>
              <div>
                <dt>On time (90 days)</dt>
                <dd>
                  {pct(d.supplier.on_time_rate_90d)} of {d.supplier.shipments_90d}
                </dd>
              </div>
              <div>
                <dt>Open shipments</dt>
                <dd>
                  <Link to={`/shipments?supplier_id=${encodeURIComponent(d.supplier.id)}`}>{d.supplier.open_shipments}</Link>
                </dd>
              </div>
            </dl>
            <Section title="Risk assessment and explanation">
              {d.assessment ? <ExplainPanel assessment={d.assessment} /> : <p className="muted">Not assessed yet — run a demo reset.</p>}
            </Section>
            <Section title="Lead-time trend and forecast">
              <DataState loading={trend.loading} error={trend.error} onRetry={trend.reload} label="trend">
                {!trend.loading && trend.data && (
                  <TrendChart trend={trend.data} dataNote={isSynthetic ? 'Synthetic data.' : `Measured on the ${phrase}.`} />
                )}
              </DataState>
            </Section>
            <div className="grid-2">
              <Section title="Detected anomalies (90 days)">
                <AnomalyList items={d.anomalies} />
              </Section>
              <Section title="External events in region (last 14 days)">
                <EventList items={d.events} />
              </Section>
            </div>
            <div className="grid-2">
              <Section title="Upstream suppliers">
                <NeighborList items={d.upstream} empty="No upstream suppliers recorded." synthetic={d.supplier.is_synthetic} />
              </Section>
              <Section title="Downstream customers">
                <NeighborList
                  items={d.downstream}
                  empty={d.supplier.tier === 1 ? 'Supplies Our Company directly.' : 'No downstream links.'}
                  synthetic={d.supplier.is_synthetic}
                />
              </Section>
            </div>
            <Section title="Alerts">
              {d.alerts.length === 0 ? <p className="muted">No alerts for this supplier.</p> : <AlertTable items={d.alerts} caption="Alerts for this supplier" />}
            </Section>
            <Section
              title="Recent shipments"
              actions={<Link to={`/shipments?supplier_id=${encodeURIComponent(d.supplier.id)}&status=all`}>All shipments</Link>}
            >
              {d.recent_shipments.length === 0 ? (
                <p className="muted">No shipments.</p>
              ) : (
                <ShipmentTable items={d.recent_shipments} caption="Recent shipments" showSupplier={false} />
              )}
            </Section>
          </>
        )}
      </DataState>
    </div>
  )
}
