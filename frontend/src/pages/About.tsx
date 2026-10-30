import { Section } from '../components/common'
import { RouteAnnouncer } from '../components/RouteAnnouncer'
import { useApp } from '../context'

export function About() {
  const { meta } = useApp()
  const cut = meta?.band_cutoffs ?? [45, 60, 75]
  return (
    <div className="page">
      <RouteAnnouncer title="About and limitations" />
      <h1>About this demo</h1>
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
        <ul>
          <li>All suppliers, shipments and sensor readings are <strong>synthetic</strong>, generated deterministically (seed 42) by the demo generator. Company names are fictional.</li>
          <li>External events come from a <strong>synthetic fixture file</strong> by default; an optional live weather adapter can be enabled and falls back to fixtures if it fails.</li>
          <li>CSV uploads must be confirmed as synthetic or non-confidential. No personal data is used.</li>
          <li>All "today" calculations use a fixed as-of date ({meta?.as_of_date ?? '2026-09-30'}) so the demo is reproducible.</li>
        </ul>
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
          <li>Factor contributions are approximate (occlusion) and ignore interactions between features.</li>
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
          <li>Model metrics are measured on synthetic data and say nothing about real-world accuracy, savings or warning lead time.</li>
          <li>Results from the reviewed literature (e.g. high accuracies reported in published studies) are not this project's results.</li>
          <li>No drift monitoring; LSTM/Transformer forecasters, NLP of news or social media, and a trained GNN are future work.</li>
          <li>The persona switcher is a demo identity, not authentication. This is not a production system.</li>
        </ul>
      </Section>
    </div>
  )
}
