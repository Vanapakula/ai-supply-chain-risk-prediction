import { useCallback, useEffect, useRef, useState } from 'react'

interface ApiState<T> {
  data: T | null
  error: unknown
  loading: boolean
  reload: () => void
}

interface Settled<T> {
  key: string
  data: T | null
  error: unknown
}

/**
 * Runs `loader` whenever `deps` change (and on reload). Loading is derived: the request is
 * "loading" until a result for the current key has settled. In-flight requests are aborted on
 * unmount or when deps change, so stale responses never overwrite newer ones.
 *
 * `data` keeps the last successful result while a newer request is in flight, so list pages can
 * keep their table (and the focused sort/pagination control) on screen while they refresh.
 * Detail pages that must not show another entity's data should gate on `loading`.
 */
export function useApi<T>(loader: (signal: AbortSignal) => Promise<T>, deps: unknown[]): ApiState<T> {
  const [tick, setTick] = useState(0)
  const key = JSON.stringify([...deps, tick])
  const [settled, setSettled] = useState<Settled<T>>({ key: '', data: null, error: null })
  const loaderRef = useRef(loader)

  useEffect(() => {
    loaderRef.current = loader
  })

  useEffect(() => {
    const controller = new AbortController()
    loaderRef
      .current(controller.signal)
      .then((data) => {
        if (!controller.signal.aborted) setSettled({ key, data, error: null })
      })
      .catch((error: unknown) => {
        if (controller.signal.aborted) return
        if (error instanceof DOMException && error.name === 'AbortError') return
        setSettled((prev) => ({ key, data: prev.data, error }))
      })
    return () => controller.abort()
  }, [key])

  const reload = useCallback(() => setTick((t) => t + 1), [])
  const loading = settled.key !== key
  return { data: settled.data, error: loading ? null : settled.error, loading, reload }
}
