import { useSearchParams } from 'react-router'

type Allowed<K extends string> = Partial<Record<K, readonly string[]>>

const PAGE_RE = /^[1-9]\d{0,4}$/

function accept(key: string, raw: string, allowed: readonly string[] | undefined): boolean {
  if (key === 'page') return PAGE_RE.test(raw)
  return allowed ? allowed.includes(raw) : true
}

/**
 * Read/write list filters in the URL so views are shareable and back-button friendly: each change
 * pushes a history entry. Values outside `allowed` (and any `page` that is not a positive integer)
 * fall back to the default, so a hand-edited or stale URL never sends junk to the API.
 */
export function useQueryParams<K extends string>(defaults: Record<K, string>, allowed: Allowed<K> = {}) {
  const [sp, setSp] = useSearchParams()
  const values = { ...defaults }
  for (const key of Object.keys(defaults) as K[]) {
    const raw = sp.get(key)
    if (raw !== null && raw !== '' && accept(key, raw, allowed[key])) values[key] = raw
  }
  const update = (patch: Partial<Record<K, string>>, resetPage = true) => {
    const next = new URLSearchParams(sp)
    for (const [key, value] of Object.entries(patch) as [K, string][]) {
      if (value === '' || value === defaults[key]) next.delete(key)
      else next.set(key, value)
    }
    if (resetPage && !('page' in patch)) next.delete('page')
    setSp(next)
  }
  return [values, update] as const
}
