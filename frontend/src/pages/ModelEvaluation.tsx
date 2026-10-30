import { api } from '../api/client'
import { useApi } from '../api/hooks'
import { BarChart } from '../components/charts/Charts'
import { DataState, Section, TableWrap } from '../components/common'
import { RouteAnnouncer } from '../components/RouteAnnouncer'
import { num, pct } from '../format'

interface ModelMetrics {
  role: string
  pr_auc: number | null
  roc_auc: number | null
  brier: number
  precision: number
  recall: number
  f1: number
  accuracy: number
  threshold: number
  val_pr_auc: number
  base_model?: string
  confusion_matrix: { tn: number; fp: number; fn: number; tp: number }
}
interface Slice {
  start: string
  end: string
  rows: number
  positives: number
}
interface Bin {
  bin_low: number
  bin_high: number
  count: number
  mean_predicted: number | null
  observed_rate: number | null
}

const MODEL_NAMES: Record<string, string> = {
  baseline_dummy: 'Base rate (dummy)',
  baseline_supplier_history: 'Supplier history heuristic',
  logistic_regression: 'Logistic regression',
  random_forest: 'Random forest',
  champion_calibrated: 'Champion (calibrated)',
}

const f3 = (v: number | null | undefined) => (v === null || v === undefined ? '—' : v.toFixed(3))

export function ModelEvaluation() {
  const { data, error, loading, reload } = useApi((s) => api.evaluation()(s), [])
  const models = (data?.models ?? {}) as Record<string, ModelMetrics>
  const split = (data?.split ?? {}) as { method?: string; boundaries?: string[]; train?: Slice; validation?: Slice; test?: Slice }
  const calibration = (data?.calibration ?? {}) as { method?: string; before?: Bin[]; after?: Bin[] }
  const forecast = (data?.forecast ?? {}) as { ses_mae?: number | null; naive_mae?: number | null; suppliers_evaluated?: number; holdout_weeks?: number }
  const importance = (data?.global_importance ?? []) as { feature: string; label: string; importance: number }[]
  const champ = models.champion_calibrated
  const extra = data as unknown as { seed?: number; base_rate_test?: number; target?: string; horizon?: string; generated_at?: string } | null
  return (
    <div className="page">
      <RouteAnnouncer title="Model evaluation" />
      <h1>Model evaluation</h1>
      <p className="lede">
        <strong>Measured on synthetic data — not a claim about real suppliers.</strong> Reproducible: same seed and data
        give the same numbers (only the generated time changes).
      </p>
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
                  <dd>{extra?.seed}</dd>
                </div>
                <div>
                  <dt>Test base rate</dt>
                  <dd>{pct(extra?.base_rate_test, 1)}</dd>
                </div>
                <div>
                  <dt>Split boundaries</dt>
                  <dd>{split.boundaries?.join(' · ')}</dd>
                </div>
              </dl>
              <p className="small">
                <strong>Target:</strong> {extra?.target}. <strong>Horizon:</strong> {extra?.horizon}. <strong>Split:</strong> {split.method}.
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
                    {(['train', 'validation', 'test'] as const).map((k) => {
                      const s = split[k]
                      return (
                        <tr key={k}>
                          <th scope="row">{k}</th>
                          <td>{s ? `${s.start} to ${s.end}` : '—'}</td>
                          <td>{s?.rows}</td>
                          <td>{s?.positives}</td>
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
                    {Object.entries(models).map(([name, m]) => (
                      <tr key={name} className={m.role === 'champion' ? 'row-highlight' : undefined} data-model={name}>
                        <th scope="row">{MODEL_NAMES[name] ?? name}</th>
                        <td>{m.role === 'baseline' ? 'Baseline' : m.role === 'champion' ? 'Champion' : 'Candidate'}</td>
                        <td data-metric="pr_auc">{f3(m.pr_auc)}</td>
                        <td>{f3(m.roc_auc)}</td>
                        <td>{f3(m.brier)}</td>
                        <td>{f3(m.precision)}</td>
                        <td>{f3(m.recall)}</td>
                        <td>{f3(m.f1)}</td>
                        <td>{f3(m.accuracy)}</td>
                        <td>{f3(m.val_pr_auc)}</td>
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
            {champ && (
              <div className="grid-2">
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
                <Section title="Forecast backtest">
                  <p>
                    Simple exponential smoothing vs. naive last-value forecast of weekly lead time, last{' '}
                    {forecast.holdout_weeks} weeks, averaged over {forecast.suppliers_evaluated} suppliers:
                  </p>
                  <p>
                    Smoothing MAE <strong>{num(forecast.ses_mae, 2)} days</strong> · naive MAE{' '}
                    <strong>{num(forecast.naive_mae, 2)} days</strong>
                  </p>
                </Section>
              </div>
            )}
            <Section title="Calibration (test slice)">
              <p className="small">{calibration.method}. Each row compares the average predicted probability with how often shipments were actually late.</p>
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
                    {(calibration.before ?? []).map((b, i) => {
                      const a = calibration.after?.[i]
                      return (
                        <tr key={b.bin_low}>
                          <th scope="row">
                            {pct(b.bin_low)}–{pct(b.bin_high)}
                          </th>
                          <td>{b.count}</td>
                          <td>{pct(b.mean_predicted, 1)}</td>
                          <td>{pct(b.observed_rate, 1)}</td>
                          <td>{a?.count}</td>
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
                description="Grouped permutation importance of the calibrated champion. Larger means the model relies on it more."
                items={importance.slice(0, 10).map((g) => ({ label: g.label, value: Math.max(0, g.importance) }))}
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
