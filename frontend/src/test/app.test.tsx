import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { createMemoryRouter, RouterProvider, type RouteObject } from 'react-router'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { ApiError, apiFetch, buildQuery, errorMessage, setApiPersona } from '../api/client'
import { routes } from '../App'
import { RouteErrorFallback } from '../components/ErrorBoundary'
import { AppProvider } from '../context'
import { meta, mockFetch, renderApp, seriousViolations } from './utils'

afterEach(() => {
  vi.unstubAllGlobals()
  setApiPersona('viewer')
  window.localStorage.clear()
})

describe('App shell (T-FE-SHELL)', () => {
  it('shows the disclaimer and persona note on every route', async () => {
    mockFetch({ '/api/meta': meta })
    for (const path of ['/about', '/no-such-page']) {
      const { unmount } = renderApp(path)
      const note = await screen.findByRole('note', { name: 'Disclaimer' })
      expect(note).toHaveTextContent('Synthetic demo data')
      expect(note).toHaveTextContent('No autonomous actions')
      expect(screen.getByText('Demo identity — not real authentication')).toBeInTheDocument()
      unmount()
    }
  })

  it('renders the 404 page for unknown routes, titled and labelling <main>', async () => {
    mockFetch({ '/api/meta': meta })
    renderApp('/nope')
    expect(await screen.findByRole('heading', { name: 'Page not found' })).toBeInTheDocument()
    expect(document.title).toBe('Page not found · Supply Chain Risk')
    expect(screen.getByRole('main', { name: 'Page not found' })).toBeInTheDocument()
  })

  it('shows the active dataset name, source and licence in the footer and on About', async () => {
    mockFetch({ '/api/meta': meta })
    renderApp('/about')
    const footer = await screen.findByRole('contentinfo')
    expect(await within(footer).findByText(/Synthetic seed \(seed 42\)/)).toBeInTheDocument()
    expect(footer).toHaveTextContent('Licence: Synthetic; no licence restrictions')
    const provenance = screen.getByRole('region', { name: 'Data provenance' })
    expect(provenance).toHaveTextContent('Synthetic seed (seed 42)')
    expect(provenance).toHaveTextContent('Deterministic synthetic generator')
    expect(provenance).toHaveTextContent(/are synthetic/)
  })

  it('describes a public dataset pack instead of claiming synthetic data', async () => {
    const pack = {
      ...meta,
      data_mode: 'dataset_pack' as const,
      disclaimer: 'Public dataset: DataCo Supply Chain (CC BY 4.0) · Educational decision support · No autonomous actions — every response is decided by a person.',
      dataset: { ...meta.dataset!, name: 'DataCo Supply Chain', license: 'CC BY 4.0', source_label: 'Kaggle — DataCo', is_synthetic: false },
    }
    mockFetch({ '/api/meta': pack })
    renderApp('/about')
    const provenance = await screen.findByRole('region', { name: 'Data provenance' })
    expect(await within(provenance).findByText(/public dataset DataCo Supply Chain \(licence CC BY 4.0\)/)).toBeInTheDocument()
    expect(provenance).not.toHaveTextContent(/are synthetic/)
    expect(screen.getByRole('contentinfo')).not.toHaveTextContent('Synthetic data only')
    expect(screen.getByRole('note', { name: 'Disclaimer' })).toHaveTextContent('Public dataset: DataCo Supply Chain')
  })

  it('shows the degraded-signals banner when external signals fail', async () => {
    mockFetch({ '/api/meta': { ...meta, signals: { ...meta.signals, status: 'degraded', fallback_active: true, last_error: 'simulated outage' } } })
    renderApp('/about')
    expect(await screen.findByText(/External signals degraded — using offline fixtures/)).toBeInTheDocument()
  })

  it('persists the chosen persona and sends it as X-Demo-User', async () => {
    const spy = mockFetch({ '/api/meta': meta })
    renderApp('/about')
    const select = await screen.findByLabelText('Acting as')
    await within(select).findByRole('option', { name: 'Morgan — Risk Manager' })
    await userEvent.selectOptions(select, 'risk_manager')
    expect(window.localStorage.getItem('scrisk.persona')).toBe('risk_manager')
    await apiFetch('/api/meta')
    const lastInit = spy.mock.calls.at(-1)?.[1]
    expect(new Headers(lastInit?.headers).get('X-Demo-User')).toBe('risk_manager')
  })

  it('About page has no serious accessibility violations', async () => {
    mockFetch({ '/api/meta': meta })
    const { container } = renderApp('/about')
    await screen.findByRole('heading', { name: 'About this demo' })
    expect(await seriousViolations(container)).toEqual([])
  })
})

describe('API client (T-FE-API)', () => {
  it('parses the error envelope into ApiError', async () => {
    mockFetch({ '/api/x': () => ({ status: 409, body: { detail: 'stale', code: 'version_conflict', request_id: 'rid', current_version: 3 } }) })
    const err = await apiFetch('/api/x').catch((e: unknown) => e)
    expect(err).toBeInstanceOf(ApiError)
    expect(err).toMatchObject({ status: 409, code: 'version_conflict', requestId: 'rid', currentVersion: 3 })
  })
  it('does not send a persona header for the viewer', async () => {
    const spy = mockFetch({ '/api/x': {} })
    await apiFetch('/api/x')
    expect(new Headers(spy.mock.calls[0][1]?.headers).has('X-Demo-User')).toBe(false)
  })
  it('builds query strings, skipping empty values and repeating arrays', () => {
    expect(buildQuery({ a: '', b: null, c: 1, status: ['open', 'in_review'] })).toBe('?c=1&status=open&status=in_review')
  })
  it('appends up to three 422 field errors to the message', () => {
    const errors = ['a', 'b', 'c', 'd'].map((f) => ({ loc: ['query', f], msg: `bad ${f}`, type: 'value_error' }))
    const err = new ApiError(422, 'Request validation failed.', 'validation_error', 'rid', errors)
    expect(errorMessage(err)).toBe('Request validation failed. a: bad a; b: bad b; c: bad c (+1 more).')
    expect(errorMessage(new ApiError(403, 'Admins only.', 'forbidden'))).toBe('Not allowed for your role: Admins only.')
    expect(errorMessage(new ApiError(401, 'x', 'unknown_persona'))).toMatch(/Unknown demo persona/)
  })
})

describe('Error boundary (T-FE-SHELL)', () => {
  it('keeps the app shell and shows a recovery message when a page throws', async () => {
    mockFetch({ '/api/meta': meta })
    const Boom = () => {
      throw new Error('render exploded')
    }
    const broken: RouteObject[] = [
      {
        path: '/',
        element: routes[0].element,
        errorElement: routes[0].errorElement,
        children: [{ path: 'boom', element: <Boom />, errorElement: <RouteErrorFallback /> }],
      },
    ]
    const spy = vi.spyOn(console, 'error').mockImplementation(() => {})
    const router = createMemoryRouter(broken, { initialEntries: ['/boom'] })
    render(
      <AppProvider>
        <RouterProvider router={router} />
      </AppProvider>,
    )
    expect(await screen.findByRole('heading', { name: 'Something went wrong on this page' })).toBeInTheDocument()
    expect(screen.getByText('render exploded')).toBeInTheDocument()
    expect(await screen.findByRole('note', { name: 'Disclaimer' })).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Go to the dashboard' })).toHaveAttribute('href', '/')
    spy.mockRestore()
  })
})
