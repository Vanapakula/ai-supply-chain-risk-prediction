import { api } from '../api/client'
import { useApi } from '../api/hooks'
import type { ModelReport } from '../api/types'
import { BarChart } from '../components/charts/Charts'
import { DataState, Section, TableWrap } from '../components/common'
import { PageTitle, RouteAnnouncer } from '../components/RouteAnnouncer'
import { num, pct } from '../format'

const MODEL_NAMES: Record<string, string> = {
  baseline_dummy: 'Base rate (dummy)',
  baseline_supplier_history: 'Supplier history heuristic',
  logistic_regression: 'Logistic regression',
  random_forest: 'Random forest',
  champion_calibrated: 'Champion (calibrated)',
}
const ROLE_LABEL: Record<string, string> = { baseline: 'Baseline', candidate: 'Candidate', champion: 'Champion' }
const SLICES = ['train', 'validation', 'test'] as const

const f3 = (v: number | null | undefined) => (v === null || v === undefined ? '—' : v.toFixed(3))
const count = (v: number | null | undefined) => (v === null || v === undefined ? '—' : v.toLocaleString('en-US'))

function Lede({ report }: { report: ModelReport | null }) {
  const label = report?.data_label
  return (
    <p className="lede">
      <strong>
        {!label || label === 'synthetic'
          ? 'Measured on synthetic data — not a claim about real suppliers.'
          : `Measured on ${label} — a retrospective test, not a guarantee of future performance.`}
      </strong>{' '}
      Reproducible: same seed and data give the same numbers (only the generated time changes).
    </p>
  )
}

export function ModelEvaluation() {
  const { data, error, loading, reload } = useApi((s) => api.evaluation()(s), [])
  const champ = data?.models.champion_calibrated ?? (data ? data.models[data.champion] : undefined)
  return (
    <div className="page">
      <RouteAnnouncer title="Model evaluation" />
      <PageTitle>Model evaluation</PageTitle>
      <Lede report={data} />
      <DataState loading={loading} error={error} onRetry={reload} label="evaluation report">
        {data && (
          <>
            <Section title="Setup">
              <dl className="facts">
                <div>
                  <dt>Model version</dt>
                  <dd>{data.model_version}</dd>
                </div>
                <div>
                  <dt>Champion</dt>
                  <dd>{MODEL_NAMES[data.champion] ?? data.champion} (sigmoid-calibrated)</dd>
                </div>
                <div>
                  <dt>Decision threshold</dt>
                  <dd>{data.threshold}</dd>
                </div>
                <div>
                  <dt>Seed</dt>
                  <dd>{data.seed}</dd>
                </div>
                <div>
                  <dt>Test base rate</dt>
                  <dd data-metric="base_rate_test">{pct(data.base_rate_test, 1)}</dd>
                </div>
                <div>
                  <dt>Data</dt>
                  <dd>{data.data_label}</dd>
                </div>
                <div>
                  <dt>Split boundaries</dt>
                  <dd>{data.split.boundaries.join(' · ') || '—'}</dd>
                </div>
              </dl>
              <p className="small">
                <strong>Target:</strong> {data.target}. <strong>Horizon:</strong> {data.horizon}. <strong>Split:</strong>{' '}
                {data.split.method}.
              </p>
              <TableWrap label="Data split">
                <table>
                  <caption>Time-ordered data split</caption>
                  <thead>
                    <tr>
                      <th scope="col">Slice</th>
                      <th scope="col">Order dates</th>
                      <th scope="col">Rows</th>
                      <th scope="col">Late shipments</th>
                    </tr>
                  </thead>
                  <tbody>
                    {SLICES.map((k) => {
                      const s = data.split[k] as ModelReport['split'][typeof k] | undefined
                      return (
                        <tr key={k} data-slice={k}>
                          <th scope="row">{k}</th>
                          <td>{s ? `${s.start} to ${s.end}` : '—'}</td>
                          <td data-metric="rows">{count(s?.rows)}</td>
                          <td data-metric="positives">{count(s?.positives)}</td>
                        </tr>
                      )
                    })}
                  </tbody>
                </table>
              </TableWrap>
            </Section>
            <Section title="Held-out test results (champion vs. baselines)">
              <TableWrap label="Model metrics">
                <table className="metrics-table">
                  <caption>Test-slice metrics. Higher is better except Brier (lower is better).</caption>
                  <thead>
                    <tr>
                      <th scope="col">Model</th>
                      <th scope="col">Role</th>
                      <th scope="col">PR-AUC</th>
                      <th scope="col">ROC-AUC</th>
                      <th scope="col">Brier</th>
                      <th scope="col">Precision</th>
                      <th scope="col">Recall</th>
                      <th scope="col">F1</th>
                      <th scope="col">Accuracy</th>
                      <th scope="col">Validation PR-AUC</th>
                    </tr>
                  </thead>
                  <tbody>
                    {Object.entries(data.models).map(([name, m]) => (
                      <tr key={name} className={m.role === 'champion' ? 'row-highlight' : undefined} data-model={name}>
                        <th scope="row">{MODEL_NAMES[name] ?? name}</th>
                        <td>{ROLE_LABEL[m.role] ?? m.role}</td>
                        <td data-metric="pr_auc">{f3(m.pr_auc)}</td>
                        <td data-metric="roc_auc">{f3(m.roc_auc)}</td>
                        <td data-metric="brier">{f3(m.brier)}</td>
                        <td data-metric="precision">{f3(m.precision)}</td>
                        <td data-metric="recall">{f3(m.recall)}</td>
                        <td data-metric="f1">{f3(m.f1)}</td>
                        <td data-metric="accuracy">{f3(m.accuracy)}</td>
                        <td data-metric="val_pr_auc">{f3(m.val_pr_auc)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </TableWrap>
              <p className="small muted">
                Accuracy is shown only for completeness; with imbalanced outcomes PR-AUC, recall and F1 are more
                informative. The champion was selected on validation PR-AUC; the test slice was used once.
              </p>
            </Section>
            <div className="grid-2">
              {champ && (
                <Section title="Champion confusion matrix (test)">
                  <TableWrap label="Confusion matrix">
                    <table className="confusion">
                      <caption>Counts at threshold {champ.threshold}</caption>
                      <thead>
                        <tr>
                          <td />
                          <th scope="col">Predicted on time</th>
                          <th scope="col">Predicted late</th>
                        </tr>
                      </thead>
                      <tbody>
                        <tr>
                          <th scope="row">Actually on time</th>
                          <td>{champ.confusion_matrix.tn} (true negative)</td>
                          <td>{champ.confusion_matrix.fp} (false alarm)</td>
                        </tr>
                        <tr>
                          <th scope="row">Actually late</th>
                          <td>{champ.confusion_matrix.fn} (missed)</td>
                          <td>{champ.confusion_matrix.tp} (caught)</td>
                        </tr>
                      </tbody>
                    </table>
                  </TableWrap>
                </Section>
              )}
              <Section title="Forecast backtest">
                <p>
                  Forecast of {data.forecast.target}: {data.forecast.method} vs. {data.forecast.baseline}, last{' '}
                  {data.forecast.holdout_weeks} weeks, averaged over {data.forecast.suppliers_evaluated} suppliers:
                </p>
                <p>
                  Smoothing MAE <strong>{num(data.forecast.ses_mae, 2)} days</strong> · naive MAE{' '}
                  <strong>{num(data.forecast.naive_mae, 2)} days</strong>
                </p>
              </Section>
            </div>
            <Section title="Calibration (test slice)">
              <p className="small">
                {data.calibration.method}. Each row compares the average predicted probability with how often shipments
                were actually late.
              </p>
              <TableWrap label="Calibration bins">
                <table>
                  <caption>Reliability table before and after calibration</caption>
                  <thead>
                    <tr>
                      <th scope="col">Predicted range</th>
                      <th scope="col">Before: count</th>
                      <th scope="col">Before: mean predicted</th>
                      <th scope="col">Before: observed</th>
                      <th scope="col">After: count</th>
                      <th scope="col">After: mean predicted</th>
                      <th scope="col">After: observed</th>
                    </tr>
                  </thead>
                  <tbody>
                    {data.calibration.before.map((b, i) => {
                      const a = data.calibration.after[i] as (typeof data.calibration.after)[number] | undefined
                      return (
                        <tr key={b.bin_low}>
                          <th scope="row">
                            {pct(b.bin_low)}–{pct(b.bin_high)}
                          </th>
                          <td>{b.count}</td>
                          <td>{pct(b.mean_predicted, 1)}</td>
                          <td>{pct(b.observed_rate, 1)}</td>
                          <td>{count(a?.count)}</td>
                          <td>{pct(a?.mean_predicted, 1)}</td>
                          <td>{pct(a?.observed_rate, 1)}</td>
                        </tr>
                      )
                    })}
                  </tbody>
                </table>
              </TableWrap>
            </Section>
            <Section title="Global feature importance">
              <BarChart
                title="Drop in validation PR-AUC when each feature group is shuffled"
                description="Grouped permutation importance of the calibrated champion. Larger means the model relies on it more; values at or below zero mean shuffling did not hurt."
                items={data.global_importance.slice(0, 10).map((g) => ({ label: g.label, value: g.importance }))}
                format={(v) => v.toFixed(3)}
              />
            </Section>
            <Section title="Limitations">
              <ul>
                {data.limitations.map((l) => (
                  <li key={l}>{l}</li>
                ))}
              </ul>
            </Section>
          </>
        )}
      </DataState>
    </div>
  )
}
