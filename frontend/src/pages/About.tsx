import { Section } from '../components/common'
import { PageTitle, RouteAnnouncer } from '../components/RouteAnnouncer'
import { useApp, useProvenance } from '../context'
import { dateOnly, dateTime, titleCase } from '../format'

function DataProvenance() {
  const { meta } = useApp()
  const { dataset, isSynthetic, phrase } = useProvenance()
  if (!meta) return <p className="muted">Loading data provenance…</p>
  return (
    <>
      {dataset ? (
        <dl className="facts" aria-label="Active dataset">
          <div>
            <dt>Active dataset</dt>
            <dd>{dataset.name}</dd>
          </div>
          <div>
            <dt>Source / attribution</dt>
            <dd>{dataset.source_label}</dd>
          </div>
          <div>
            <dt>Licence</dt>
            <dd>{dataset.license}</dd>
          </div>
          <div>
            <dt>Synthetic</dt>
            <dd>{dataset.is_synthetic ? 'Yes — generated, fictional records' : 'No — public dataset'}</dd>
          </div>
          <div>
            <dt>Data as of</dt>
            <dd>{dateOnly(dataset.as_of_date)}</dd>
          </div>
          <div>
            <dt>Loaded</dt>
            <dd>{dateTime(dataset.loaded_at)}</dd>
          </div>
          {Object.entries(dataset.counts).map(([k, v]) => (
            <div key={k}>
              <dt>{titleCase(k)}</dt>
              <dd>{v.toLocaleString('en-US')}</dd>
            </div>
          ))}
        </dl>
      ) : (
        <p>No dataset provenance is recorded; the app is running on the built-in synthetic seed.</p>
      )}
      <ul>
        {isSynthetic ? (
          <li>
            All suppliers, shipments and sensor readings are <strong>synthetic</strong>, generated deterministically by
            the demo generator. Company names are fictional.
          </li>
        ) : (
          <li>
            Suppliers and shipments come from the <strong>{phrase}</strong>. Results describe that historical data
            only; credit and licence terms are those of the source above.
          </li>
        )}
        <li>
          External events come from {isSynthetic ? 'a synthetic fixture file' : 'the dataset where provided, otherwise a synthetic fixture file'}{' '}
          by default; an optional live weather adapter can be enabled and falls back to fixtures if it fails.
        </li>
        <li>CSV uploads must be confirmed as synthetic or non-confidential. No personal data is used.</li>
        <li>All "today" calculations use a fixed as-of date ({dateOnly(meta.as_of_date)}) so the demo is reproducible.</li>
      </ul>
    </>
  )
}

export function About() {
  const { meta } = useApp()
  const { phrase } = useProvenance()
  const cut = meta?.band_cutoffs ?? [45, 60, 75]
  return (
    <div className="page">
      <RouteAnnouncer title="About and limitations" />
      <PageTitle>About this demo</PageTitle>
      <p className="lede">
        AI Supply Chain Risk Prediction is a CS 687 capstone demonstration of human-in-the-loop decision support for
        early detection of supplier and logistics disruption.
      </p>
      <Section title="What it does">
        <p>
          It estimates how likely a supplier's or shipment's delivery is to be late, explains why, and recommends a
          response — <strong>flag</strong>, <strong>escalate</strong> or <strong>mitigate</strong> — for a person to
          review. It combines internal operations data, external event signals, anomaly detection and supplier-network
          context.
        </p>
      </Section>
      <Section title="Data provenance">
        <DataProvenance />
      </Section>
      <Section title="How to read the numbers">
        <ul>
          <li>
            <strong>Probability of delay</strong>: a calibrated model estimate that a shipment will arrive more than{' '}
            {meta?.delay_threshold_days ?? 2} days late. It is an estimate, not a guarantee.
          </li>
          <li>
            <strong>Composite risk index (0–100)</strong>: a weighted heuristic of four signals (model probability,
            anomalies, external events, upstream network). <strong>It is not a probability.</strong> Bands: low &lt; {cut[0]} ≤
            medium &lt; {cut[1]} ≤ high &lt; {cut[2]} ≤ critical.
          </li>
          <li>The anomaly, external-event and network signals are heuristic scores from 0 to 1, not probabilities.</li>
          <li>Factor contributions are approximate (occlusion), in percentage points of delay probability, and ignore interactions between features.</li>
          <li>The network score is a graph propagation heuristic, <strong>not a graph neural network</strong>.</li>
        </ul>
      </Section>
      <Section title="Response categories">
        <p className="small">
          The identify → assess → respond structure of NIST SP 800-161r1 is used as a process structure for responses,
          not as a source of prediction methods.
        </p>
        <dl className="definitions">
          <dt>Flag</dt>
          <dd>Record elevated risk for monitoring; no escalation yet (default for medium).</dd>
          <dt>Escalate</dt>
          <dd>Route to the risk manager for a decision (default for high).</dd>
          <dt>Mitigate</dt>
          <dd>A person writes a mitigation plan, which is recorded only. The system does not execute it (default for critical).</dd>
        </dl>
      </Section>
      <Section title="Prohibited autonomous actions">
        <p>The system has no capability to, and never will in this demo:</p>
        <ul>
          <li>place, change or cancel orders;</li>
          <li>switch, deactivate or contact suppliers;</li>
          <li>make payments or change contracts;</li>
          <li>take any action without a human decision.</li>
        </ul>
      </Section>
      <Section title="Limitations">
        <ul>
          <li>Model metrics are measured on the {phrase} and say nothing about real-world accuracy, savings or warning lead time.</li>
          <li>Results from the reviewed literature (e.g. high accuracies reported in published studies) are not this project's results.</li>
          <li>No drift monitoring; LSTM/Transformer forecasters, NLP of news or social media, and a trained GNN are future work.</li>
          <li>The persona switcher is a demo identity, not authentication. This is not a production system.</li>
        </ul>
      </Section>
    </div>
  )
}
