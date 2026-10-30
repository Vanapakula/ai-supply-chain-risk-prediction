import { NavLink, Outlet } from 'react-router'
import type { PersonaId } from '../api/types'
import { useApp } from '../context'
import { dateOnly } from '../format'

export const FALLBACK_DISCLAIMER =
  'Synthetic demo data · Educational decision support · No autonomous actions — every response is decided by a person.'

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

export function DisclaimerBanner() {
  const { meta } = useApp()
  return (
    <div className="disclaimer" role="note" aria-label="Disclaimer">
      {meta?.disclaimer ?? FALLBACK_DISCLAIMER}
    </div>
  )
}

export function SignalStatusBanner() {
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
    ...(meta?.personas ?? [
      { id: 'planner', label: 'Planner' },
      { id: 'analyst', label: 'Analyst' },
      { id: 'risk_manager', label: 'Risk manager' },
      { id: 'demo_admin', label: 'Demo admin' },
    ]).map((p) => ({ id: p.id as PersonaId, label: p.label })),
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

export function Layout() {
  const { meta, metaError } = useApp()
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
      <main id="main" tabIndex={-1}>
        <Outlet />
      </main>
      <footer className="site-footer">
        <p>
          AI Supply Chain Risk Prediction — CS 687 capstone demo by Shravani Vanapakula. Synthetic data only; outputs
          are advisory and never place orders, switch suppliers or take procurement actions.
        </p>
      </footer>
    </>
  )
}
