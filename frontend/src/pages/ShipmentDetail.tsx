import { Link, useParams } from 'react-router'
import { ApiError, api } from '../api/client'
import { useApi } from '../api/hooks'
import type { ShipmentDetail } from '../api/types'
import { LineChart } from '../components/charts/Charts'
import { AlertTable } from '../components/AlertTable'
import { DataState, Section, SyntheticTag } from '../components/common'
import { ExplainPanel } from '../components/ExplainPanel'
import { AnomalyList, EventList } from '../components/Lists'
import { PageTitle, RouteAnnouncer } from '../components/RouteAnnouncer'
import { ShipmentStatus } from '../components/ShipmentTable'
import { dateOnly, dateTime, titleCase } from '../format'

function TemperatureChart({ detail }: { detail: ShipmentDetail }) {
  const temps = detail.observations.filter((o) => o.metric === 'temperature_c')
  if (temps.length === 0) return <p className="muted">No sensor readings for this shipment.</p>
  const times = temps.map((o) => o.observed_at)
  const anomalyAt = new Map(detail.anomalies.filter((a) => a.kind === 'temperature').map((a) => [a.observed_at, a.description]))
  const markers = [...anomalyAt].map(([at, label]) => ({ index: times.indexOf(at), label })).filter((m) => m.index >= 0)
  return (
    <LineChart
      title="Reefer temperature readings (°C)"
      description="Readings every 12 hours. The shaded band is the 2–8 °C cold-chain range; circled points are detected anomalies."
      labels={times.map((t) => `${t.slice(5, 10)} ${t.slice(11, 13)}h`)}
      series={[{ name: 'Temperature (°C)', values: temps.map((o) => o.value), className: 'series-a' }]}
      refBand={{ name: 'Allowed range 2–8 °C', low: 2, high: 8 }}
      markers={markers}
      yLabel="°C"
      tableExtra={[{ name: 'Anomaly', values: times.map((t) => anomalyAt.get(t) ?? '—') }]}
    />
  )
}

export function ShipmentDetailPage() {
  const { id = '' } = useParams()
  const { data, error, loading, reload } = useApi((s) => api.shipment(id)(s), [id])
  const d = loading ? null : data
  if (error instanceof ApiError && error.status === 404) {
    return (
      <div className="page">
        <RouteAnnouncer title="Shipment not found" />
        <PageTitle>Shipment not found</PageTitle>
        <p>
          No shipment has the id <code>{id}</code>. <Link to="/shipments">Back to shipments</Link>
        </p>
      </div>
    )
  }
  return (
    <div className="page">
      <RouteAnnouncer title={`Shipment ${id}`} />
      <p className="breadcrumb">
        <Link to="/shipments">Shipments</Link> / {id}
      </p>
      <PageTitle>
        Shipment {d ? d.shipment.id : id} {d?.shipment.is_synthetic && <SyntheticTag />}
      </PageTitle>
      <DataState loading={loading} error={error} onRetry={reload} label="shipment">
        {d && (
          <>
            <dl className="facts">
              <div>
                <dt>Supplier</dt>
                <dd>
                  <Link to={`/suppliers/${d.shipment.supplier_id}`}>{d.shipment.supplier_name}</Link>
                </dd>
              </div>
              <div>
                <dt>Route</dt>
                <dd>
                  {d.shipment.origin_region} → {d.shipment.destination}
                </dd>
              </div>
              <div>
                <dt>Mode</dt>
                <dd>{d.shipment.transport_mode}</dd>
              </div>
              <div>
                <dt>Product</dt>
                <dd>{titleCase(d.shipment.product_category)}</dd>
              </div>
              <div>
                <dt>Ordered</dt>
                <dd>{dateOnly(d.shipment.order_date)}</dd>
              </div>
              <div>
                <dt>Expected</dt>
                <dd>{dateOnly(d.shipment.expected_date)}</dd>
              </div>
              <div>
                <dt>Delivered</dt>
                <dd>{dateOnly(d.shipment.actual_date)}</dd>
              </div>
              <div>
                <dt>Status</dt>
                <dd>
                  <ShipmentStatus s={d.shipment} />
                </dd>
              </div>
              <div>
                <dt>Cold chain</dt>
                <dd>{d.shipment.is_cold_chain ? 'Yes (2–8 °C)' : 'No'}</dd>
              </div>
              <div>
                <dt>Quantity</dt>
                <dd>{d.shipment.quantity.toLocaleString('en-US')}</dd>
              </div>
              <div>
                <dt>Source</dt>
                <dd>{d.shipment.source.replace(/_/g, ' ')}</dd>
              </div>
            </dl>
            <Section title="Risk assessment and explanation">
              {d.assessment ? <ExplainPanel assessment={d.assessment} /> : <p className="state state-empty">{d.assessment_note}</p>}
            </Section>
            {d.shipment.is_cold_chain && (
              <Section title="Cold-chain temperature">
                <TemperatureChart detail={d} />
              </Section>
            )}
            <div className="grid-2">
              <Section title="Anomalies for this shipment">
                <AnomalyList items={d.anomalies} empty="No anomalies detected for this shipment." />
              </Section>
              <Section title="External events in origin region during the shipment">
                <EventList items={d.events} />
              </Section>
            </div>
            <Section title="Alerts">
              {d.alerts.length === 0 ? <p className="muted">No alerts for this shipment.</p> : <AlertTable items={d.alerts} caption="Alerts" />}
            </Section>
            <p className="small muted">Latest reading: {dateTime(d.observations.at(-1)?.observed_at)}</p>
          </>
        )}
      </DataState>
    </div>
  )
}
