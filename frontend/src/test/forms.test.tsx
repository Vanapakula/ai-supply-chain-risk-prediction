import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { setApiPersona } from '../api/client'
import { CsvUploadForm } from '../components/CsvUploadForm'
import { ReviewForm } from '../components/ReviewForm'
import { alertDetail, mockFetch, seriousViolations } from './utils'

afterEach(() => {
  vi.unstubAllGlobals()
  setApiPersona('viewer')
})

describe('ReviewForm (T-FE-REVIEW)', () => {
  it('offers only the actions and transitions the server allows', () => {
    const d = alertDetail({ allowed_actions: ['flag', 'escalate'], allowed_transitions: ['in_review'] })
    render(<ReviewForm detail={d} persona="analyst" onSaved={vi.fn()} onReload={vi.fn()} />)
    expect(screen.getByRole('radio', { name: /Flag/ })).toBeInTheDocument()
    expect(screen.getByRole('radio', { name: /Escalate/ })).toBeInTheDocument()
    expect(screen.queryByRole('radio', { name: /Mitigate/ })).toBeNull()
    const options = Array.from((screen.getByLabelText('Status') as HTMLSelectElement).options).map((o) => o.value)
    expect(options).toEqual(['open', 'in_review'])
  })

  it('is read-only for personas that cannot review', () => {
    const d = alertDetail({ allowed_actions: [], allowed_transitions: [] })
    render(<ReviewForm detail={d} persona="demo_admin" onSaved={vi.fn()} onReload={vi.fn()} />)
    expect(screen.getByRole('note')).toHaveTextContent('Read-only for Demo admin')
    expect(screen.queryByRole('button', { name: 'Save review' })).toBeNull()
  })

  it('requires a note before saving a mitigate decision', async () => {
    const fetchSpy = mockFetch({})
    render(<ReviewForm detail={alertDetail()} persona="planner" onSaved={vi.fn()} onReload={vi.fn()} />)
    await userEvent.click(screen.getByRole('radio', { name: /Mitigate/ }))
    expect(screen.getByText('(required)')).toBeInTheDocument()
    await userEvent.click(screen.getByRole('button', { name: 'Save review' }))
    expect(screen.getByRole('alert')).toHaveTextContent('Describe the mitigation plan')
    expect(fetchSpy).not.toHaveBeenCalled()
  })

  it('sends only changed fields with the version and hands the result to the page', async () => {
    setApiPersona('planner')
    const updated = alertDetail()
    updated.alert = { ...updated.alert, action: 'escalate', version: 2 }
    const fetchSpy = mockFetch({ '/api/alerts/5': updated })
    const onSaved = vi.fn()
    render(<ReviewForm detail={alertDetail()} persona="planner" onSaved={onSaved} onReload={vi.fn()} />)
    await userEvent.click(screen.getByRole('radio', { name: /Escalate/ }))
    await userEvent.selectOptions(screen.getByLabelText('Owner'), 'risk_manager')
    await userEvent.type(screen.getByLabelText(/Note/), 'Escalating to risk manager')
    await userEvent.click(screen.getByRole('button', { name: 'Save review' }))
    await waitFor(() => expect(onSaved).toHaveBeenCalledWith(updated))
    const [, init] = fetchSpy.mock.calls[0]
    expect(init?.method).toBe('PATCH')
    expect(JSON.parse(String(init?.body))).toEqual({ version: 1, action: 'escalate', owner: 'risk_manager', note: 'Escalating to risk manager' })
    expect(new Headers(init?.headers).get('X-Demo-User')).toBe('planner')
    // The success message belongs to the page (it survives the form remount); see pages.test.tsx.
    expect(screen.queryByRole('status')).toBeNull()
  })

  it('never offers resolved/dismissed together with escalate unless the persona is risk manager', async () => {
    render(<ReviewForm detail={alertDetail()} persona="planner" onSaved={vi.fn()} onReload={vi.fn()} />)
    const status = screen.getByLabelText('Status') as HTMLSelectElement
    await userEvent.selectOptions(status, 'resolved')
    await userEvent.click(screen.getByRole('radio', { name: /Escalate/ }))
    expect(Array.from(status.options).map((o) => o.value)).toEqual(['open', 'in_review'])
    expect(status.value).toBe('open')
    expect(screen.getByText('Escalated alerts are resolved or dismissed by the risk manager.')).toBeInTheDocument()
  })

  it('lets the risk manager close an escalated alert', () => {
    const d = alertDetail()
    d.alert = { ...d.alert, action: 'escalate', status: 'in_review' }
    d.allowed_transitions = ['dismissed', 'open', 'resolved']
    render(<ReviewForm detail={d} persona="risk_manager" onSaved={vi.fn()} onReload={vi.fn()} />)
    const options = Array.from((screen.getByLabelText('Status') as HTMLSelectElement).options).map((o) => o.value)
    expect(options).toEqual(['in_review', 'dismissed', 'open', 'resolved'])
  })

  it('shows no response choices when the server lists none (escalated, non-risk-manager)', () => {
    const d = alertDetail({ allowed_actions: [], allowed_transitions: ['open'] })
    d.alert = { ...d.alert, action: 'escalate', status: 'in_review' }
    render(<ReviewForm detail={d} persona="planner" onSaved={vi.fn()} onReload={vi.fn()} />)
    expect(screen.queryByRole('radio')).toBeNull()
    expect(screen.getByText(/Only a risk manager can change the response/)).toBeInTheDocument()
    const options = Array.from((screen.getByLabelText('Status') as HTMLSelectElement).options).map((o) => o.value)
    expect(options).toEqual(['in_review', 'open'])
  })

  it('tells a reviewer when only the risk manager can act on a closed alert', () => {
    const d = alertDetail({ allowed_actions: [], allowed_transitions: [] })
    d.alert = { ...d.alert, status: 'resolved' }
    render(<ReviewForm detail={d} persona="analyst" onSaved={vi.fn()} onReload={vi.fn()} />)
    expect(screen.getByRole('note')).toHaveTextContent('Only a risk manager can change this alert now — it is resolved.')
  })

  it('shows a reload option on a 409 version conflict', async () => {
    mockFetch({
      '/api/alerts/5': () => ({ status: 409, body: { detail: 'changed', code: 'version_conflict', request_id: 'r', current_version: 2 } }),
    })
    const onReload = vi.fn()
    render(<ReviewForm detail={alertDetail()} persona="planner" onSaved={vi.fn()} onReload={onReload} />)
    await userEvent.click(screen.getByRole('radio', { name: /Flag/ }))
    await userEvent.click(screen.getByRole('button', { name: 'Save review' }))
    expect(await screen.findByText(/Someone else changed this alert/)).toBeInTheDocument()
    await userEvent.click(screen.getByRole('button', { name: 'Reload alert' }))
    expect(onReload).toHaveBeenCalled()
  })

  it('shows a 403 message inline', async () => {
    mockFetch({ '/api/alerts/5': () => ({ status: 403, body: { detail: 'Your role cannot set this.', code: 'forbidden', request_id: 'r' } }) })
    render(<ReviewForm detail={alertDetail()} persona="analyst" onSaved={vi.fn()} onReload={vi.fn()} />)
    await userEvent.click(screen.getByRole('radio', { name: /Flag/ }))
    await userEvent.click(screen.getByRole('button', { name: 'Save review' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('Not allowed for your role')
  })

  it('has no serious accessibility violations', async () => {
    const { container } = render(<ReviewForm detail={alertDetail()} persona="planner" onSaved={vi.fn()} onReload={vi.fn()} />)
    expect(await seriousViolations(container)).toEqual([])
  })
})

describe('CsvUploadForm (T-FE-CSV)', () => {
  const file = () => new File(['shipment_id\n'], 'bad.csv', { type: 'text/csv' })

  it('requires the synthetic-data confirmation', async () => {
    const fetchSpy = mockFetch({})
    render(<CsvUploadForm canImport />)
    await userEvent.upload(screen.getByLabelText('Shipment CSV file'), file())
    await userEvent.click(screen.getByRole('button', { name: 'Upload and validate' }))
    expect(screen.getByRole('alert')).toHaveTextContent('Confirm that the file contains only synthetic')
    expect(fetchSpy).not.toHaveBeenCalled()
  })

  it('shows counts, row-level errors and the error-report link', async () => {
    mockFetch({
      '/api/imports/shipments': {
        batch_id: 'abc123',
        filename: 'bad.csv',
        dry_run: false,
        status: 'completed',
        total_rows: 7,
        accepted_rows: 1,
        rejected_rows: 6,
        errors: [{ row: 1, column: 'supplier_id', value: 'SUP-999', message: 'Unknown supplier_id.' }],
        errors_truncated: false,
        rescored: true,
      },
    })
    render(<CsvUploadForm canImport />)
    await userEvent.upload(screen.getByLabelText('Shipment CSV file'), file())
    await userEvent.click(screen.getByLabelText(/I confirm this file contains only synthetic/))
    await userEvent.click(screen.getByRole('button', { name: 'Upload and validate' }))
    expect(await screen.findByText(/1 accepted, 6 rejected of 7 rows/)).toBeInTheDocument()
    expect(screen.getByText('Unknown supplier_id.')).toBeInTheDocument()
    expect(screen.getByRole('link', { name: /Download error report/ })).toHaveAttribute('href', '/api/imports/abc123/errors.csv')
  })

  it('shows server file errors such as 415', async () => {
    mockFetch({ '/api/imports/shipments': () => ({ status: 415, body: { detail: 'Upload a .csv file.', code: 'unsupported_file_type', request_id: 'r' } }) })
    render(<CsvUploadForm canImport />)
    await userEvent.upload(screen.getByLabelText('Shipment CSV file'), file())
    await userEvent.click(screen.getByLabelText(/I confirm/))
    await userEvent.click(screen.getByRole('button', { name: 'Upload and validate' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('Upload a .csv file.')
  })

  it('is disabled for personas that cannot import', () => {
    render(<CsvUploadForm canImport={false} />)
    expect(screen.getByRole('button', { name: 'Upload and validate' })).toBeDisabled()
    expect(screen.getByRole('note')).toHaveTextContent('Analyst and Demo admin')
  })
})
