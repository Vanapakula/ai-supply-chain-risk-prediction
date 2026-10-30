import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it, vi } from 'vitest'
import { BarChart, LineChart } from '../components/charts/Charts'
import { DataState, Pagination, RiskBadge, SortableHeader } from '../components/common'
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
  it('BarChart offers a data-table alternative', () => {
    render(<BarChart title="Suppliers by band" description="d" items={[{ label: 'Critical', value: 1 }, { label: 'Low', value: 22 }]} />)
    expect(screen.getByText('View data table')).toBeInTheDocument()
    expect(screen.getByRole('table', { hidden: true })).toHaveTextContent('Low22')
    expect(screen.getByRole('img', { name: /Suppliers by band/ })).toBeInTheDocument()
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
})

describe('ExplainPanel (T-FE-EXPLAIN)', () => {
  it('shows probability, index, factors, evidence links and limitations', async () => {
    const { container } = renderWithRouter(<ExplainPanel assessment={assessment} />)
    expect(container.querySelector('.explain-prob')).toHaveTextContent('82%')
    expect(screen.getByText(/an index, not a probability/)).toBeInTheDocument()
    expect(screen.getByText(/External event severity in origin region/)).toBeInTheDocument()
    expect(screen.getByText(/increases estimated risk by 19.0 pts/)).toBeInTheDocument()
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
