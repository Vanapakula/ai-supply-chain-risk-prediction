import { useEffect } from 'react'
import { useLocation, useSearchParams } from 'react-router'

let lastPath: string | null = null

/** Sets the document title and moves focus to <main> on navigation (screen-reader friendly). */
export function RouteAnnouncer({ title }: { title: string }) {
  const location = useLocation()
  useEffect(() => {
    document.title = `${title} · Supply Chain Risk (synthetic demo)`
  }, [title])
  useEffect(() => {
    // Move focus only on client-side navigation, never on the first page load, so the skip
    // link stays the first Tab stop.
    if (lastPath !== null && lastPath !== location.pathname) {
      document.getElementById('main')?.focus({ preventScroll: true })
    }
    lastPath = location.pathname
  }, [location.pathname])
  return null
}

/** Read/write list filters in the URL so views are shareable and back-button friendly. */
export function useQueryParams(defaults: Record<string, string>) {
  const [sp, setSp] = useSearchParams()
  const values: Record<string, string> = {}
  for (const [k, v] of Object.entries(defaults)) values[k] = sp.get(k) ?? v
  const update = (patch: Record<string, string>, resetPage = true) => {
    const next = new URLSearchParams(sp)
    for (const [k, v] of Object.entries(patch)) {
      if (v === '' || v === defaults[k]) next.delete(k)
      else next.set(k, v)
    }
    if (resetPage && !('page' in patch)) next.delete('page')
    setSp(next, { replace: true })
  }
  return [values, update] as const
}
