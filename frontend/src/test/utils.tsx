import { render, type RenderResult } from '@testing-library/react'
import axe from 'axe-core'
import type { ReactElement } from 'react'
import { createMemoryRouter, MemoryRouter, RouterProvider } from 'react-router'
import { vi } from 'vitest'
import type { AlertDetail, Assessment, Meta } from '../api/types'
import { routes } from '../App'
import { AppProvider } from '../context'

export function renderWithRouter(ui: ReactElement, route = '/'): RenderResult {
  return render(<MemoryRouter initialEntries={[route]}>{ui}</MemoryRouter>)
}

/** The real route table + shell (persona switcher, disclaimer) at `path`. */
export function renderApp(path: string) {
  const router = createMemoryRouter(routes, { initialEntries: [path] })
  return { router, ...render(<AppProvider><RouterProvider router={router} /></AppProvider>) }
}

/** axe-core in jsdom; colour contrast cannot be computed in jsdom so it is checked in Playwright instead. */
export async function seriousViolations(container: Element): Promise<string[]> {
  const result = await axe.run(container, { rules: { 'color-contrast': { enabled: false } } })
  return result.violations.filter((v) => v.impact === 'serious' || v.impact === 'critical').map((v) => `${v.id}: ${v.help}`)
}

type Reply = { status?: number; body: unknown }
type Handler = (url: string, init?: RequestInit) => Reply | Promise<Reply>

/** Replace global fetch with a router of URL-prefix handlers (sync or async). Returns the spy. */
export function mockFetch(handlers: Record<string, Handler | unknown>) {
  const spy = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = String(input)
    const key = Object.keys(handlers)
      .sort((a, b) => b.length - a.length)
      .find((k) => url.startsWith(k))
    if (!key) return new Response(JSON.stringify({ detail: 'not mocked', code: 'not_found', request_id: 't' }), { status: 404 })
    const h = handlers[key]
    const res = typeof h === 'function' ? await (h as Handler)(url, init) : { status: 200, body: h }
    if (init?.signal?.aborted) throw new DOMException('aborted', 'AbortError')
    return new Response(JSON.stringify(res.body), { status: res.status ?? 200, headers: { 'Content-Type': 'application/json' } })
  })
  vi.stubGlobal('fetch', spy)
  return spy
}

export const meta: Meta = {
  app_name: 'AI Supply Chain Risk Prediction (capstone demo)',
  as_of_date: '2026-09-30',
  data_mode: 'synthetic',
  dataset: {
    name: 'Synthetic seed (seed 42)',
    source_label: 'Deterministic synthetic generator — backend/app/seed/generator.py',
    license: 'Synthetic; no licence restrictions',
    is_synthetic: true,
    as_of_date: '2026-09-30',
    loaded_at: '2026-10-30T03:00:00',
    counts: { suppliers: 32, shipments: 3000 },
    delay_threshold_days: null,
  },
  disclaimer: 'Synthetic demo data · Educational decision support · No autonomous actions — every response is decided by a person.',
  model: null,
  signals: {
    mode: 'fixture',
    provider: 'fixture',
    status: 'healthy',
    fallback_active: false,
    simulated_outage: false,
    last_refresh_at: null,
    last_error: null,
    event_count: 64,
  },
  personas: [
    { id: 'planner', label: 'Priya — Procurement Planner', description: '' },
    { id: 'analyst', label: 'Leo — Logistics Analyst', description: '' },
    { id: 'risk_manager', label: 'Morgan — Risk Manager', description: '' },
    { id: 'demo_admin', label: 'Dana — Demo Administrator', description: '' },
  ],
  weights: { ml: 0.55, anomaly: 0.15, external: 0.15, network: 0.15 },
  band_cutoffs: [45, 60, 75],
  delay_threshold_days: 2,
}

export const assessment: Assessment = {
  id: 1,
  entity_type: 'supplier',
  entity_id: 'SUP-007',
  assessed_at: '2026-10-30T03:00:00',
  as_of_date: '2026-09-30',
  horizon_days: 30,
  horizon_label: 'next order (~30 days)',
  probability: 0.8153,
  probability_note: 'Estimated likelihood of a delay of more than 2 days. It is an estimate, not a guarantee.',
  observed_late: false,
  risk_index: 76.9,
  band: 'critical',
  recommended_action: 'mitigate',
  model_version: 'v20260930-test',
  model_trained_at: '2026-10-30T03:00:00',
  components: { ml: 0.8153, anomaly: 1, external: 0.8, network: 0.3374 },
  weights: { ml: 0.55, anomaly: 0.15, external: 0.15, network: 0.15 },
  factors: [
    { feature: 'region_event_severity_14d', label: 'External event severity in origin region (14 days)', display_value: '4 of 5', contribution: 0.19, direction: 'increases' },
    { feature: 'planned_lead_time_days', label: 'Planned lead time', display_value: '30.0 days', contribution: -0.15, direction: 'decreases' },
  ],
  evidence: [
    { kind: 'event', ref_id: 'EVT-SCN-CNE-PORT', summary: 'Severe terminal congestion at Shanghai-area ports (synthetic fixture)', occurred_at: '2026-09-18' },
    { kind: 'anomaly', ref_id: 'ANM-T-SHP-03331-2026092708', summary: 'Reefer reading 11.4 °C', occurred_at: '2026-09-27T08:00:00' },
    { kind: 'upstream', ref_id: 'SUP-021', summary: 'Upstream supplier Harbor Polymer Works has own risk 61%' },
  ],
  limitations: ['Synthetic demo data.', 'The risk index is a weighted heuristic; it is not a probability.'],
}

export function alertDetail(overrides: Partial<AlertDetail> = {}): AlertDetail {
  return {
    alert: {
      id: 5,
      entity_type: 'supplier',
      entity_id: 'SUP-007',
      supplier_id: 'SUP-007',
      supplier_name: 'Northwind Components',
      title: 'Northwind Components: critical supplier delay risk',
      band: 'critical',
      risk_index: 76.9,
      recommended_action: 'mitigate',
      action: null,
      status: 'open',
      owner: null,
      created_at: '2026-10-30T03:00:00',
      updated_at: '2026-10-30T03:00:00',
      version: 1,
    },
    assessment,
    notes: [],
    audit: [],
    allowed_transitions: ['dismissed', 'in_review', 'resolved'],
    allowed_actions: ['flag', 'escalate', 'mitigate'],
    ...overrides,
  }
}
