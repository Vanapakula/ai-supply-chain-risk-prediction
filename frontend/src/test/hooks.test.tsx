import { act, render, renderHook, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter, useLocation } from 'react-router'
import { describe, expect, it, vi } from 'vitest'
import { useApi } from '../api/hooks'
import { useSearchDraft } from '../components/SearchBox'
import { useQueryParams } from '../components/useQueryParams'
import { BANDS, ORDERS, SUPPLIER_SORTS, TIERS } from '../domain'

function deferred<T>() {
  let resolve!: (v: T) => void
  let reject!: (e: unknown) => void
  const promise = new Promise<T>((res, rej) => {
    resolve = res
    reject = rej
  })
  return { promise, resolve, reject }
}

describe('useApi', () => {
  it('loads, then aborts the in-flight request when deps change', async () => {
    const signals: AbortSignal[] = []
    const calls = [deferred<string>(), deferred<string>()]
    const loader = vi.fn((signal: AbortSignal, n: number) => {
      signals.push(signal)
      return calls[n - 1].promise
    })
    const { result, rerender } = renderHook(({ n }) => useApi((s) => loader(s, n), [n]), { initialProps: { n: 1 } })
    expect(result.current.loading).toBe(true)
    rerender({ n: 2 })
    expect(signals[0].aborted).toBe(true)
    expect(signals[1].aborted).toBe(false)
    await act(async () => calls[1].resolve('second'))
    expect(result.current).toMatchObject({ data: 'second', loading: false, error: null })
  })

  it('ignores a stale response that settles after a newer request', async () => {
    const calls = [deferred<string>(), deferred<string>()]
    const { result, rerender } = renderHook(({ n }) => useApi(() => calls[n - 1].promise, [n]), { initialProps: { n: 1 } })
    rerender({ n: 2 })
    await act(async () => calls[1].resolve('new'))
    await act(async () => calls[0].resolve('old'))
    expect(result.current.data).toBe('new')
  })

  it('keeps the previous data while reloading and reports errors', async () => {
    let n = 0
    const loader = vi.fn(async () => {
      n += 1
      if (n === 3) throw new Error('boom')
      return `v${n}`
    })
    const { result } = renderHook(() => useApi(loader, []))
    await waitFor(() => expect(result.current.data).toBe('v1'))
    act(() => result.current.reload())
    expect(result.current.loading).toBe(true)
    expect(result.current.data).toBe('v1')
    await waitFor(() => expect(result.current.data).toBe('v2'))
    act(() => result.current.reload())
    await waitFor(() => expect(result.current.error).toBeInstanceOf(Error))
    expect(result.current).toMatchObject({ loading: false, data: 'v2' })
    expect(loader).toHaveBeenCalledTimes(3)
  })

  it('aborts on unmount', () => {
    let signal: AbortSignal | null = null
    const { unmount } = renderHook(() =>
      useApi((s) => {
        signal = s
        return new Promise(() => {})
      }, []),
    )
    unmount()
    expect(signal!.aborted).toBe(true)
  })
})

function Probe() {
  const [q, setQ] = useQueryParams(
    { search: '', tier: '', band: '', sort: 'risk_index', order: 'desc', page: '1' },
    { tier: TIERS, band: BANDS, sort: SUPPLIER_SORTS, order: ORDERS },
  )
  const location = useLocation()
  return (
    <>
      <output aria-label="values">{JSON.stringify(q)}</output>
      <output aria-label="url">{location.search}</output>
      <button type="button" onClick={() => setQ({ sort: 'name', order: 'asc' })}>
        sort
      </button>
      <button type="button" onClick={() => setQ({ page: '3' }, false)}>
        page
      </button>
      <button type="button" onClick={() => setQ({ band: 'low' })}>
        band
      </button>
    </>
  )
}

const values = () => JSON.parse(screen.getByLabelText('values').textContent ?? '{}') as Record<string, string>

describe('useQueryParams (L1)', () => {
  it('falls back to defaults for values outside the whitelist', () => {
    render(
      <MemoryRouter initialEntries={['/x?sort=drop_table&order=sideways&tier=9&band=critical&page=-2&search=north']}>
        <Probe />
      </MemoryRouter>,
    )
    expect(values()).toEqual({ search: 'north', tier: '', band: 'critical', sort: 'risk_index', order: 'desc', page: '1' })
  })

  it('rejects non-integer and zero pages but keeps valid ones', () => {
    const { unmount } = render(
      <MemoryRouter initialEntries={['/x?page=2.5']}>
        <Probe />
      </MemoryRouter>,
    )
    expect(values().page).toBe('1')
    unmount()
    render(
      <MemoryRouter initialEntries={['/x?page=4&tier=2&order=asc']}>
        <Probe />
      </MemoryRouter>,
    )
    expect(values()).toMatchObject({ page: '4', tier: '2', order: 'asc' })
  })

  it('writes changes to the URL, resetting the page unless paging', async () => {
    render(
      <MemoryRouter initialEntries={['/x?page=2']}>
        <Probe />
      </MemoryRouter>,
    )
    await userEvent.click(screen.getByRole('button', { name: 'page' }))
    expect(screen.getByLabelText('url')).toHaveTextContent('?page=3')
    await userEvent.click(screen.getByRole('button', { name: 'sort' }))
    expect(screen.getByLabelText('url')).toHaveTextContent('?sort=name&order=asc')
    await userEvent.click(screen.getByRole('button', { name: 'band' }))
    expect(values()).toMatchObject({ sort: 'name', order: 'asc', band: 'low', page: '1' })
  })
})

describe('useSearchDraft (M4)', () => {
  it('follows the applied URL value, including back to an earlier value, without losing typing', () => {
    const { result, rerender } = renderHook(({ applied }) => useSearchDraft(applied), { initialProps: { applied: '' } })
    act(() => result.current[1]('north'))
    expect(result.current[0]).toBe('north')
    rerender({ applied: 'north' })
    expect(result.current[0]).toBe('north')
    act(() => result.current[1]('northw'))
    rerender({ applied: 'north' })
    expect(result.current[0]).toBe('northw')
    rerender({ applied: '' })
    expect(result.current[0]).toBe('')
    rerender({ applied: 'sable' })
    expect(result.current[0]).toBe('sable')
  })
})
