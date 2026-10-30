import { useState } from 'react'
import { api, errorMessage } from '../api/client'
import { useApi } from '../api/hooks'
import type { ResetResult } from '../api/types'
import { DataState, Section } from '../components/common'
import { CsvUploadForm } from '../components/CsvUploadForm'
import { EventList } from '../components/Lists'
import { PageTitle, RouteAnnouncer } from '../components/RouteAnnouncer'
import { useApp, useProvenance } from '../context'
import { dateOnly, dateTime } from '../format'

export function DataPage() {
  const { persona, refreshMeta } = useApp()
  const { dataset, isSynthetic } = useProvenance()
  const status = useApi((s) => api.signalStatus()(s), [])
  const events = useApi((s) => api.events({ limit: 10 })(s), [])
  const [busy, setBusy] = useState<string | null>(null)
  const [message, setMessage] = useState<{ kind: 'ok' | 'error'; text: string } | null>(null)
  const [resetResult, setResetResult] = useState<ResetResult | null>(null)
  const isAdmin = persona === 'demo_admin'

  async function run(label: string, fn: () => Promise<string>) {
    setBusy(label)
    setMessage(null)
    try {
      const text = await fn()
      setMessage({ kind: 'ok', text })
      status.reload()
      events.reload()
      refreshMeta()
    } catch (err) {
      setMessage({ kind: 'error', text: errorMessage(err) })
    } finally {
      setBusy(null)
    }
  }

  const s = status.data
  return (
    <div className="page">
      <RouteAnnouncer title="Data and signals" />
      <PageTitle>Data &amp; signals</PageTitle>
      <p className="lede">Manage the demo data, external-signal status and CSV imports.</p>
      {message && (
        <div className={message.kind === 'ok' ? 'form-success' : 'form-error'} role={message.kind === 'ok' ? 'status' : 'alert'}>
          {message.text}
        </div>
      )}
      <div className="grid-2">
        <Section title="External signals">
          <DataState loading={status.loading} error={status.error} onRetry={status.reload} label="signal status">
            {s && (
              <>
                <dl className="facts">
                  <div>
                    <dt>Mode</dt>
                    <dd>{s.mode === 'fixture' ? 'Offline fixture (default)' : 'Live weather (Open-Meteo)'}</dd>
                  </div>
                  <div>
                    <dt>Status</dt>
                    <dd>
                      <span className={`tag ${s.status === 'healthy' ? 'tag-ok' : 'tag-late'}`}>{s.status}</span>
                    </dd>
                  </div>
                  <div>
                    <dt>Fallback active</dt>
                    <dd>{s.fallback_active ? 'Yes — using fixtures' : 'No'}</dd>
                  </div>
                  <div>
                    <dt>Events stored</dt>
                    <dd>{s.event_count}</dd>
                  </div>
                  <div>
                    <dt>Last refresh</dt>
                    <dd>{dateTime(s.last_refresh_at)}</dd>
                  </div>
                </dl>
                {s.last_error && <p className="small">Last error: {s.last_error}</p>}
                <div className="button-row">
                  <button
                    type="button"
                    className="btn"
                    disabled={busy !== null || persona === 'viewer'}
                    onClick={() =>
                      run('refresh', async () => {
                        const r = await api.refreshSignals()
                        return `Signals refreshed: ${r.fetched} events (${r.status.status}${r.status.fallback_active ? ', fallback to fixtures' : ''}).`
                      })
                    }
                  >
                    {busy === 'refresh' ? 'Refreshing…' : 'Refresh signals'}
                  </button>
                  {isAdmin && (
                    <button
                      type="button"
                      className="btn"
                      disabled={busy !== null}
                      onClick={() =>
                        run('outage', async () => {
                          const r = await api.setOutage(!s.simulated_outage)
                          return r.simulated_outage
                            ? 'Simulated outage ON: the app now uses offline fixtures.'
                            : 'Simulated outage OFF: external signals healthy.'
                        })
                      }
                    >
                      {s.simulated_outage ? 'End simulated outage' : 'Simulate external outage'}
                    </button>
                  )}
                </div>
                {persona === 'viewer' && <p className="small muted">Choose a persona to refresh signals.</p>}
                {isAdmin && (
                  <p className="small muted">
                    Simulated outage is {s.simulated_outage ? 'on' : 'off'}. While it is on, refreshes fall back to the
                    offline fixtures.
                  </p>
                )}
              </>
            )}
          </DataState>
        </Section>
        <Section title="Demo data">
          {dataset ? (
            <p>
              Active dataset: <strong>{dataset.name}</strong> ({isSynthetic ? 'synthetic' : `licence ${dataset.license}`}), as of{' '}
              {dateOnly(dataset.as_of_date)}, loaded {dateTime(dataset.loaded_at)}.
            </p>
          ) : null}
          <p>
            Resetting regenerates the deterministic synthetic seed (fixed as-of date), retrains the model, re-scores and
            recreates alerts — all reviews, notes and imports are cleared.
          </p>
          {isAdmin ? (
            <button
              type="button"
              className="btn btn-danger"
              disabled={busy !== null}
              onClick={() => {
                if (!window.confirm('Reset the demo? All reviews, notes and imports will be removed.')) return
                void run('reset', async () => {
                  const r = await api.reset()
                  setResetResult(r)
                  return `Demo reset in ${r.duration_seconds}s: ${r.suppliers} suppliers, ${r.shipments} shipments, ${r.alerts} alerts, model ${r.model_version}.`
                })
              }}
            >
              {busy === 'reset' ? 'Resetting…' : 'Reset demo data'}
            </button>
          ) : (
            <p className="small muted">Only the Demo admin persona can reset data or simulate outages.</p>
          )}
          {resetResult && <p className="small">Assessments: {resetResult.assessments}</p>}
          <h3>Sample files (synthetic)</h3>
          <ul>
            <li>
              <a href="/api/imports/template.csv" download>
                CSV template
              </a>
            </li>
            <li>
              <a href="/api/imports/samples/valid" download>
                Valid sample (5 synthetic rows)
              </a>
            </li>
            <li>
              <a href="/api/imports/samples/malformed" download>
                Malformed sample (shows row-level validation)
              </a>
            </li>
          </ul>
        </Section>
      </div>
      <Section title="Import shipments from CSV">
        <CsvUploadForm canImport={persona === 'analyst' || persona === 'demo_admin'} />
      </Section>
      <Section title="Latest external events">
        <DataState loading={events.loading} error={events.error} onRetry={events.reload} label="events">
          {events.data && <EventList items={events.data} />}
        </DataState>
      </Section>
    </div>
  )
}
