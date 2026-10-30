import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it, vi } from 'vitest'
import { BarChart, LineChart } from '../components/charts/Charts'
import { DataState, Pagination, Refreshing, RiskBadge, SortableHeader } from '../components/common'
import { anomalyShipmentId, ExplainPanel } from '../components/ExplainPanel'
import { ApiError } from '../api/client'
import { assessment, renderWithRouter, seriousViolations } from './utils'

describe('RiskBadge (T-FE-BADGE)', () => {
  it('shows text and a distinct shape, not colour alone', () => {
    render(<RiskBadge band="critical" index={76.9} />)
    const badge = screen.getByLabelText('Critical risk, index 76.9 of 100')
    expect(badge).toHaveTextContent('◆')
    expect(badge).toHaveTextContent('Critical 76.9')
  })
  it('uses different shapes per band', () => {
    const { container } = render(
      <>
        <RiskBadge band="low" />
        <RiskBadge band="medium" />
        <RiskBadge band="high" />
      </>,
    )
    expect(container.textContent).toContain('○')
    expect(container.textContent).toContain('◐')
    expect(container.textContent).toContain('▲')
  })
  it('says "Not assessed" without a band', () => {
    render(<RiskBadge band={null} />)
    expect(screen.getByText('Not assessed')).toBeInTheDocument()
  })
})

describe('DataState (T-FE-STATE)', () => {
  it('renders loading', () => {
    render(<DataState loading error={null} label="suppliers">x</DataState>)
    expect(screen.getByRole('status')).toHaveTextContent('Loading suppliers')
  })
  it('renders error with a working Retry', async () => {
    const retry = vi.fn()
    render(
      <DataState loading={false} error={new ApiError(500, 'boom', 'internal_error')} onRetry={retry}>
        x
      </DataState>,
    )
    expect(screen.getByRole('alert')).toHaveTextContent('boom')
    await userEvent.click(screen.getByRole('button', { name: 'Retry' }))
    expect(retry).toHaveBeenCalledOnce()
  })
  it('renders empty message', () => {
    render(<DataState loading={false} error={null} empty emptyMessage="No suppliers match">x</DataState>)
    expect(screen.getByText('No suppliers match')).toBeInTheDocument()
  })
  it('renders children on success', () => {
    render(<DataState loading={false} error={null}>content</DataState>)
    expect(screen.getByText('content')).toBeInTheDocument()
  })
  it('shows the request id and 422 field details of a failed request', () => {
    const err = new ApiError(422, 'Request validation failed.', 'validation_error', 'req-123', [{ loc: ['query', 'page'], msg: 'Input should be greater than or equal to 1', type: 'x' }])
    render(<DataState loading={false} error={err}>x</DataState>)
    expect(screen.getByRole('alert')).toHaveTextContent('page: Input should be greater than or equal to 1')
    expect(screen.getByRole('alert')).toHaveTextContent('Request id req-123')
  })
})

describe('Refreshing (H1)', () => {
  it('keeps children mounted, marks them busy and announces the update', () => {
    const { rerender } = render(
      <Refreshing busy={false}>
        <button type="button">Sort</button>
      </Refreshing>,
    )
    const button = screen.getByRole('button', { name: 'Sort' })
    button.focus()
    rerender(
      <Refreshing busy>
        <button type="button">Sort</button>
      </Refreshing>,
    )
    expect(screen.getByRole('status')).toHaveTextContent('Updating…')
    expect(button.closest('[aria-busy]')).toHaveAttribute('aria-busy', 'true')
    expect(screen.getByRole('button', { name: 'Sort' })).toBe(button)
    expect(button).toHaveFocus()
  })
})

describe('Pagination and SortableHeader', () => {
  it('disables Previous on the first page and moves forward', async () => {
    const onPage = vi.fn()
    render(<Pagination page={1} pageSize={10} total={35} onPage={onPage} />)
    expect(screen.getByRole('button', { name: 'Previous' })).toBeDisabled()
    expect(screen.getByText(/Page 1 of 4/)).toBeInTheDocument()
    await userEvent.click(screen.getByRole('button', { name: 'Next' }))
    expect(onPage).toHaveBeenCalledWith(2)
  })
  it('from a page past the end, Previous goes back to the last real page', async () => {
    const onPage = vi.fn()
    render(<Pagination page={9} pageSize={10} total={35} onPage={onPage} />)
    expect(screen.getByRole('button', { name: 'Next' })).toBeDisabled()
    await userEvent.click(screen.getByRole('button', { name: 'Previous' }))
    expect(onPage).toHaveBeenCalledWith(4)
  })
  it('exposes aria-sort and toggles order', async () => {
    const onSort = vi.fn()
    render(
      <table>
        <thead>
          <tr>
            <SortableHeader label="Risk" field="risk_index" sort="risk_index" order="desc" onSort={onSort} />
          </tr>
        </thead>
      </table>,
    )
    expect(screen.getByRole('columnheader')).toHaveAttribute('aria-sort', 'descending')
    await userEvent.click(screen.getByRole('button', { name: /Risk/ }))
    expect(onSort).toHaveBeenCalledWith('risk_index', 'asc')
  })
})

describe('Charts (T-FE-CHART)', () => {
  it('BarChart offers a keyboard-scrollable data-table alternative', () => {
    render(<BarChart title="Suppliers by band" description="d" items={[{ label: 'Critical', value: 1 }, { label: 'Low', value: 22 }]} />)
    expect(screen.getByText('View data table')).toBeInTheDocument()
    expect(screen.getByRole('table', { hidden: true })).toHaveTextContent('Low22')
    expect(screen.getByRole('img', { name: /Suppliers by band/ })).toBeInTheDocument()
    const wrap = screen.getByRole('region', { name: 'Suppliers by band — data table', hidden: true })
    expect(wrap).toHaveAttribute('tabindex', '0')
  })
  it('BarChart draws negative values left of a zero line instead of clamping them', () => {
    const { container } = render(
      <BarChart title="Importance" description="d" items={[{ label: 'Mode', value: 0.3 }, { label: 'Lead time', value: -0.1 }]} format={(v) => v.toFixed(3)} />,
    )
    expect(container.querySelector('.zero-line')).not.toBeNull()
    const negative = container.querySelector('rect.bar-negative')
    expect(negative).not.toBeNull()
    expect(Number(negative?.getAttribute('width'))).toBeGreaterThan(0)
    expect(screen.getByRole('table', { hidden: true })).toHaveTextContent('Lead time-0.100')
  })
  it('LineChart lists series, band and reference band in the legend and table', () => {
    render(
      <LineChart
        title="Temp"
        description="d"
        labels={['a', 'b', 'c']}
        series={[{ name: 'Temperature', values: [5, 11.4, null], className: 'series-a' }]}
        refBand={{ name: 'Allowed 2–8', low: 2, high: 8 }}
        band={{ name: 'Interval', lower: [null, 4, 4], upper: [null, 9, 9] }}
        markers={[{ index: 1, label: 'anomaly' }]}
        yLabel="°C"
      />,
    )
    const legend = screen.getByRole('list', { name: 'Legend' })
    expect(legend).toHaveTextContent('Temperature')
    expect(legend).toHaveTextContent('Allowed 2–8')
    expect(legend).toHaveTextContent('Detected anomaly')
    expect(screen.getByRole('table', { hidden: true })).toHaveTextContent('11.4')
  })
  it('LineChart keeps the y-axis label on the canvas and marks dashed series in the legend', () => {
    const { container } = render(
      <LineChart
        title="Lead time"
        description="d"
        labels={['a', 'b']}
        series={[
          { name: 'Observed', values: [1, 2], className: 'series-a' },
          { name: 'Planned', values: [2, 2], className: 'series-b', dash: 'dotted' },
        ]}
        yLabel="days"
        tableExtra={[{ name: 'Anomaly', values: ['—', 'Reefer 11 °C'] }]}
      />,
    )
    const yLabel = Array.from(container.querySelectorAll('text')).find((t) => t.textContent === 'days')
    expect(yLabel?.getAttribute('y')).toBe('130')
    expect(yLabel?.getAttribute('transform')).toBe('rotate(-90 12 130)')
    expect(yLabel?.hasAttribute('dx')).toBe(false)
    expect(container.querySelector('path.series-b')?.getAttribute('stroke-dasharray')).toBe('2 4')
    expect(screen.getByRole('list', { name: 'Legend' })).toHaveTextContent('Planned (dotted line)')
    const headers = screen.getAllByRole('columnheader', { hidden: true }).map((h) => h.textContent)
    expect(headers).toEqual(['Label', 'Observed', 'Planned', 'Anomaly'])
  })
})

describe('ExplainPanel (T-FE-EXPLAIN)', () => {
  it('shows probability, index, factors, evidence links and limitations', async () => {
    const { container } = renderWithRouter(<ExplainPanel assessment={assessment} />)
    expect(container.querySelector('.explain-prob')).toHaveTextContent('82%')
    expect(screen.getByText(/an index, not a probability/)).toBeInTheDocument()
    expect(screen.getByText(/External event severity in origin region/)).toBeInTheDocument()
    expect(screen.getByText(/raises the estimated delay probability by ≈19.0 percentage points/)).toBeInTheDocument()
    expect(screen.getByText(/lowers the estimated delay probability by ≈15.0 percentage points/)).toBeInTheDocument()
    // Only the model component is a probability; the heuristic signals are 0–1 scores (M3).
    const components = screen.getByRole('list', { name: 'Signal components and weights' })
    expect(components).toHaveTextContent('Model probability (weight 0.55)82%')
    expect(components).toHaveTextContent('External events in region (weight 0.15)0.80 (score 0–1)')
    expect(components).toHaveTextContent('Upstream network (heuristic) (weight 0.15)0.34 (score 0–1)')
    const links = screen.getAllByRole('link', { name: 'View' }).map((a) => a.getAttribute('href'))
    expect(links).toContain('/shipments/SHP-03331')
    expect(links).toContain('/suppliers/SUP-021')
    expect(screen.getByText(/Limitations of this estimate/)).toBeInTheDocument()
    expect(await seriousViolations(container)).toEqual([])
  })
  it('explains an already-overdue shipment instead of showing a probability', () => {
    renderWithRouter(<ExplainPanel assessment={{ ...assessment, observed_late: true, factors: [], probability: 1, probability_note: 'Already 9 days past its expected date — observed, not predicted.' }} />)
    expect(screen.getByText('Already overdue')).toBeInTheDocument()
    expect(screen.getByText(/observed rather than predicted/)).toBeInTheDocument()
  })
  it('parses shipment ids from anomaly ids', () => {
    expect(anomalyShipmentId('ANM-T-SHP-03331-2026092708')).toBe('SHP-03331')
    expect(anomalyShipmentId('ANM-L-IMP-V-0001')).toBe('IMP-V-0001')
    expect(anomalyShipmentId('EVT-1')).toBeNull()
  })
})
