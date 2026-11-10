import { act, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { setApiPersona } from '../api/client'
import type { AlertDetail } from '../api/types'
import { alertDetail, meta, mockFetch, renderApp, seriousViolations } from './utils'

beforeEach(() => {
  window.localStorage.clear()
})
afterEach(() => {
  vi.unstubAllGlobals()
  vi.restoreAllMocks()
  setApiPersona('viewer')
  window.localStorage.clear()
})

const asPersona = (p: string) => window.localStorage.setItem('scrisk.persona', p)
const headerOf = (init?: RequestInit) => new Headers(init?.headers).get('X-Demo-User')

function deferred<T>() {
  let resolve!: (v: T) => void
  const promise = new Promise<T>((res) => (resolve = res))
  return { promise, resolve }
}

describe('AlertDetailPage (H2)', () => {
  const SAVED = 'Saved. Your decision is recorded in the audit history below.'

  it('shows the page-level success message after a save and the fresh detail', async () => {
    asPersona('planner')
    const updated = alertDetail()
    updated.alert = { ...updated.alert, action: 'flag', version: 2 }
    const fetchSpy = mockFetch({
      '/api/meta': meta,
      '/api/alerts/5': (_url: string, init?: RequestInit) => ({ body: init?.method === 'PATCH' ? updated : alertDetail() }),
    })
    renderApp('/alerts/5')
    const review = await screen.findByRole('region', { name: 'Human review' })
    await userEvent.click(within(review).getByRole('radio', { name: /Flag/ }))
    await userEvent.click(within(review).getByRole('button', { name: 'Save review' }))
    expect(await screen.findByText(SAVED)).toBeInTheDocument()
    expect(screen.getByText(SAVED).closest('[role="status"]')).not.toBeNull()
    const facts = screen.getByText('Version').parentElement as HTMLElement
    expect(facts).toHaveTextContent('2')
    expect(fetchSpy.mock.calls.filter(([u]) => String(u) === '/api/alerts/5')).toHaveLength(2)
  })

  it('does not claim "Saved" after a persona switch and never shows the old persona\'s form while refetching', async () => {
    asPersona('planner')
    const updated = alertDetail()
    updated.alert = { ...updated.alert, action: 'flag', version: 2 }
    const rmFetch = deferred<{ body: AlertDetail }>()
    const rmDetail: AlertDetail = { ...updated, allowed_actions: ['flag', 'escalate', 'mitigate'], allowed_transitions: ['dismissed', 'in_review', 'resolved'] }
    const fetchSpy = mockFetch({
      '/api/meta': meta,
      '/api/alerts/5': (_url: string, init?: RequestInit) => {
        if (init?.method === 'PATCH') return { body: updated }
        return headerOf(init) === 'risk_manager' ? rmFetch.promise : { body: alertDetail({ allowed_actions: ['flag', 'escalate'] }) }
      },
    })
    renderApp('/alerts/5')
    const review = await screen.findByRole('region', { name: 'Human review' })
    expect(within(review).queryByRole('radio', { name: /Mitigate/ })).toBeNull()
    await userEvent.click(within(review).getByRole('radio', { name: /Flag/ }))
    await userEvent.click(within(review).getByRole('button', { name: 'Save review' }))
    expect(await screen.findByText(SAVED)).toBeInTheDocument()

    await userEvent.selectOptions(screen.getByLabelText('Acting as'), 'risk_manager')
    // While the risk manager's copy loads: a loading state, not the planner's stale form.
    expect(await screen.findByText(/Loading alert/)).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Save review' })).toBeNull()
    expect(screen.queryByText(SAVED)).toBeNull()

    await act(async () => rmFetch.resolve({ body: rmDetail }))
    const rmReview = await screen.findByRole('region', { name: 'Human review' })
    expect(within(rmReview).getByRole('radio', { name: /Mitigate/ })).toBeInTheDocument()
    // Same version as the planner's saved copy, but a different object: no false "Saved".
    expect(screen.queryByText(SAVED)).toBeNull()
    const gets = fetchSpy.mock.calls.filter(([u, i]) => String(u) === '/api/alerts/5' && (i?.method ?? 'GET') === 'GET')
    expect(gets.map(([, i]) => headerOf(i))).toEqual(['planner', 'risk_manager'])

    // Switching back refetches again and still does not resurrect the old message.
    await userEvent.selectOptions(screen.getByLabelText('Acting as'), 'planner')
    await screen.findByRole('radio', { name: /Flag/ })
    expect(screen.queryByText(SAVED)).toBeNull()
  })

  it('adds a stand-alone note, then shows it with a page-level message', async () => {
    asPersona('analyst')
    const withNote = alertDetail({ notes: [{ id: 9, author: 'analyst', body: 'Called the forwarder.', created_at: '2026-10-30T04:00:00' }] })
    withNote.alert = { ...withNote.alert, version: 2 }
    let noteAdded = false
    const fetchSpy = mockFetch({
      '/api/meta': meta,
      '/api/alerts/5/notes': () => {
        noteAdded = true
        return { status: 201, body: withNote.notes[0] }
      },
      '/api/alerts/5': () => ({ body: noteAdded ? withNote : alertDetail() }),
    })
    renderApp('/alerts/5')
    const notes = await screen.findByRole('region', { name: 'Notes' })
    await userEvent.click(within(notes).getByRole('button', { name: 'Add note' }))
    expect(within(notes).getByRole('alert')).toHaveTextContent('Write the note first.')
    await userEvent.type(within(notes).getByLabelText('Add a note'), '  Called the forwarder.  ')
    await userEvent.click(within(notes).getByRole('button', { name: 'Add note' }))
    expect(await screen.findByText(/Note added/)).toBeInTheDocument()
    expect(within(screen.getByRole('region', { name: 'Notes' })).getByText('Called the forwarder.')).toBeInTheDocument()
    const post = fetchSpy.mock.calls.find(([u]) => String(u) === '/api/alerts/5/notes')
    expect(post?.[1]?.method).toBe('POST')
    expect(JSON.parse(String(post?.[1]?.body))).toEqual({ body: 'Called the forwarder.' })
    expect(headerOf(post?.[1])).toBe('analyst')
  })

  it('offers no note form or review to the viewer', async () => {
    mockFetch({ '/api/meta': meta, '/api/alerts/5': alertDetail({ allowed_actions: [], allowed_transitions: [] }) })
    const { container } = renderApp('/alerts/5')
    expect(await screen.findByText(/Read-only for Viewer/)).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Add note' })).toBeNull()
    expect(screen.getByText('Planners, analysts and risk managers can add notes.')).toBeInTheDocument()
    expect(await seriousViolations(container)).toEqual([])
  })

  it('renders not-found without calling the API for a non-numeric id (M1)', async () => {
    const fetchSpy = mockFetch({ '/api/meta': meta })
    renderApp('/alerts/abc')
    expect(await screen.findByRole('heading', { name: 'Alert not found' })).toBeInTheDocument()
    expect(fetchSpy.mock.calls.some(([u]) => String(u).startsWith('/api/alerts'))).toBe(false)
    expect(document.title).toBe('Alert not found · Supply Chain Risk')
  })
})

describe('Detail pages: 404', () => {
  const notFound = { status: 404, body: { detail: 'Not found.', code: 'not_found', request_id: 'r' } }
  it.each([
    ['/suppliers/SUP-404', 'Supplier not found', '/api/suppliers/SUP-404'],
    ['/shipments/SHP-404', 'Shipment not found', '/api/shipments/SHP-404'],
    ['/alerts/999999', 'Alert not found', '/api/alerts/999999'],
  ])('%s shows "%s"', async (path, heading, api) => {
    mockFetch({ '/api/meta': meta, [api]: () => notFound })
    renderApp(path)
    expect(await screen.findByRole('heading', { name: heading })).toBeInTheDocument()
    expect(screen.getByRole('main', { name: heading })).toBeInTheDocument()
  })

  it('shows the request id when a detail request fails for another reason', async () => {
    mockFetch({
      '/api/meta': meta,
      '/api/suppliers/SUP-1': () => ({ status: 500, body: { detail: 'Internal error.', code: 'internal_error', request_id: 'abc-123' } }),
    })
    renderApp('/suppliers/SUP-1')
    const alert = await screen.findByRole('alert')
    expect(alert).toHaveTextContent('Internal error.')
    expect(alert).toHaveTextContent('Request id abc-123')
  })
})

describe('DataPage admin controls', () => {
  const status = {
    mode: 'fixture',
    provider: 'fixture',
    status: 'healthy',
    fallback_active: false,
    simulated_outage: false,
    last_refresh_at: null,
    last_error: null,
    event_count: 64,
  }

  function mockData() {
    let outage = false
    return mockFetch({
      '/api/meta': meta,
      '/api/signals/status': () => ({ body: { ...status, simulated_outage: outage, status: outage ? 'degraded' : 'healthy' } }),
      '/api/signals/events': [],
      '/api/admin/signals/outage': (_url: string, init?: RequestInit) => {
        outage = (JSON.parse(String(init?.body)) as { enabled: boolean }).enabled
        return { body: { ...status, simulated_outage: outage, status: outage ? 'degraded' : 'healthy' } }
      },
      '/api/admin/reset': {
        suppliers: 32,
        shipments: 3000,
        alerts: 12,
        assessments: 400,
        events: 64,
        observations: 900,
        model_version: 'v1',
        duration_seconds: 4.2,
        as_of_date: '2026-09-30',
      },
    })
  }

  it('toggles the simulated outage on and off as demo admin', async () => {
    asPersona('demo_admin')
    const spy = mockData()
    renderApp('/data')
    await userEvent.click(await screen.findByRole('button', { name: 'Simulate external outage' }))
    expect(await screen.findByText('Simulated outage ON: the app now uses offline fixtures.')).toBeInTheDocument()
    await userEvent.click(await screen.findByRole('button', { name: 'End simulated outage' }))
    expect(await screen.findByText('Simulated outage OFF: external signals healthy.')).toBeInTheDocument()
    const posts = spy.mock.calls.filter(([u]) => String(u) === '/api/admin/signals/outage')
    expect(posts.map(([, i]) => JSON.parse(String(i?.body)))).toEqual([{ enabled: true }, { enabled: false }])
    expect(posts.every(([, i]) => headerOf(i) === 'demo_admin')).toBe(true)
  })

  it('asks for confirmation before resetting and does nothing if cancelled', async () => {
    asPersona('demo_admin')
    const spy = mockData()
    const confirm = vi.spyOn(window, 'confirm').mockReturnValueOnce(false).mockReturnValueOnce(true)
    renderApp('/data')
    const reset = await screen.findByRole('button', { name: 'Reset demo data' })
    await userEvent.click(reset)
    expect(confirm).toHaveBeenCalledTimes(1)
    expect(spy.mock.calls.some(([u]) => String(u) === '/api/admin/reset')).toBe(false)
    await userEvent.click(reset)
    expect(await screen.findByText(/Demo reset in 4.2s: 32 suppliers, 3000 shipments, 12 alerts, model v1./)).toBeInTheDocument()
    expect(spy.mock.calls.filter(([u]) => String(u) === '/api/admin/reset')).toHaveLength(1)
  })

  it('hides admin controls from other personas', async () => {
    asPersona('analyst')
    mockData()
    renderApp('/data')
    await screen.findByRole('button', { name: 'Refresh signals' })
    expect(screen.queryByRole('button', { name: 'Simulate external outage' })).toBeNull()
    expect(screen.queryByRole('button', { name: 'Reset demo data' })).toBeNull()
    expect(screen.getByText('Only the Demo admin persona can reset data or simulate outages.')).toBeInTheDocument()
  })
})

describe('List pages keep focus while re-sorting (H1)', () => {
  it('keeps the sort button focused and the table on screen while the next page loads', async () => {
    const page = (name: string) => ({
      items: [
        {
          id: 'SUP-001', name, tier: 1, region: 'CN-E', region_name: 'China East', country: 'CN', category: 'packaging', criticality: 'high',
          on_time_rate_90d: 0.9, open_shipments: 2, shipments_90d: 10, risk_index: 50, band: 'medium', probability: 0.4,
          recommended_action: 'flag', open_alert_id: null, is_synthetic: true,
        },
      ],
      page: 1,
      page_size: 20,
      total: 1,
    })
    const second = deferred<{ body: unknown }>()
    mockFetch({
      '/api/meta': meta,
      '/api/suppliers': (url: string) => (url.includes('sort=name') ? second.promise : { body: page('Alpha') }),
    })
    const { router } = renderApp('/suppliers')
    const sortButton = await screen.findByRole('button', { name: /^Supplier/ })
    sortButton.focus()
    await userEvent.keyboard('{Enter}')
    await waitFor(() => expect(router.state.location.search).toBe('?sort=name'))
    expect(screen.getByText('Updating…')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /^Supplier/ })).toBe(sortButton)
    expect(sortButton).toHaveFocus()
    await act(async () => second.resolve({ body: page('Beta') }))
    expect(await screen.findByRole('link', { name: 'Beta' })).toBeInTheDocument()
    expect(sortButton).toHaveFocus()
    expect(screen.queryByText('Updating…')).toBeNull()
    expect(screen.getByRole('columnheader', { name: /Supplier/ })).toHaveAttribute('aria-sort', 'descending')
  })
})
