import { NavLink, Outlet } from 'react-router'
import type { PersonaId } from '../api/types'
import { useApp, useProvenance } from '../context'
import { FALLBACK_PERSONAS, isPersonaId } from '../domain'
import { dateOnly } from '../format'
import { PAGE_TITLE_ID } from './RouteAnnouncer'

// Shown until /api/meta answers; the server's disclaimer adapts to the active dataset.
const FALLBACK_DISCLAIMER = 'Educational decision support · No autonomous actions — every response is decided by a person.'

const NAV = [
  { to: '/', label: 'Dashboard', end: true },
  { to: '/suppliers', label: 'Suppliers' },
  { to: '/shipments', label: 'Shipments' },
  { to: '/alerts', label: 'Alerts' },
  { to: '/network', label: 'Network' },
  { to: '/model', label: 'Model' },
  { to: '/data', label: 'Data & signals' },
  { to: '/audit', label: 'Audit' },
  { to: '/about', label: 'About' },
]

function DisclaimerBanner() {
  const { meta } = useApp()
  return (
    <div className="disclaimer" role="note" aria-label="Disclaimer">
      {meta?.disclaimer ?? FALLBACK_DISCLAIMER}
    </div>
  )
}

function SignalStatusBanner() {
  const { meta } = useApp()
  if (!meta || meta.signals.status !== 'degraded') return null
  return (
    <div className="signal-banner" role="status">
      <strong>External signals degraded — using offline fixtures.</strong>{' '}
      {meta.signals.last_error ? <span>({meta.signals.last_error})</span> : null} Risk scores still work from the
      last good data.
    </div>
  )
}

function PersonaSwitcher() {
  const { persona, setPersona, meta } = useApp()
  const options: { id: PersonaId; label: string }[] = [
    { id: 'viewer', label: 'Viewer (read-only)' },
    ...(meta?.personas.filter((p) => isPersonaId(p.id)).map((p) => ({ id: p.id as PersonaId, label: p.label })) ??
      FALLBACK_PERSONAS),
  ]
  return (
    <div className="persona">
      <label htmlFor="persona-select">Acting as</label>
      <select id="persona-select" value={persona} onChange={(e) => setPersona(e.target.value as PersonaId)}>
        {options.map((o) => (
          <option key={o.id} value={o.id}>
            {o.label}
          </option>
        ))}
      </select>
      <span className="small persona-note">Demo identity — not real authentication</span>
    </div>
  )
}

function DataAttribution() {
  const { dataset, isSynthetic } = useProvenance()
  if (!dataset) return null
  return (
    <p className="data-attribution">
      Data: <strong>{dataset.name}</strong>
      {isSynthetic ? ' (synthetic)' : ''} — {dataset.source_label}. Licence: {dataset.license}. As of{' '}
      {dateOnly(dataset.as_of_date)}.
    </p>
  )
}

export function Layout() {
  const { meta, metaError } = useApp()
  const { isSynthetic } = useProvenance()
  return (
    <>
      <a className="skip-link" href="#main">
        Skip to main content
      </a>
      <DisclaimerBanner />
      <header className="site-header">
        <div className="brand">
          <span className="brand-mark" aria-hidden="true" />
          <div>
            <div className="brand-title">Supply Chain Risk</div>
            <div className="brand-sub">
              As of {meta ? dateOnly(meta.as_of_date) : '…'} · model {meta?.model?.version ?? 'not trained'}
              {meta?.dataset ? ` · ${meta.dataset.name}` : ''}
            </div>
          </div>
        </div>
        <PersonaSwitcher />
      </header>
      <nav className="site-nav" aria-label="Main">
        <ul>
          {NAV.map((n) => (
            <li key={n.to}>
              <NavLink to={n.to} end={n.end}>
                {n.label}
              </NavLink>
            </li>
          ))}
        </ul>
      </nav>
      <SignalStatusBanner />
      {metaError ? (
        <div className="signal-banner" role="alert">
          Cannot reach the backend API. Start it with <code>make run</code> (or <code>make dev</code>).
        </div>
      ) : null}
      <main id="main" tabIndex={-1} aria-labelledby={PAGE_TITLE_ID}>
        <Outlet />
      </main>
      <footer className="site-footer">
        <p>
          AI Supply Chain Risk Prediction — CS 687 capstone demo by Shravani Vanapakula.{' '}
          {meta && isSynthetic ? 'Synthetic data only; outputs' : 'Outputs'} are advisory and never place
          orders, switch suppliers or take procurement actions.
        </p>
        <DataAttribution />
      </footer>
    </>
  )
}
