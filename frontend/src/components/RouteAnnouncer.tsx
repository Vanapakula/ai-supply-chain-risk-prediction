import { useEffect, type ReactNode } from 'react'
import { useLocation } from 'react-router'

let lastPath: string | null = null

/** Element id every page gives its <h1>; <main> is labelled by it (L3). */
export const PAGE_TITLE_ID = 'page-title'

/** The page's single <h1>; <main aria-labelledby> points at it. */
export function PageTitle({ children }: { children: ReactNode }) {
  return <h1 id={PAGE_TITLE_ID}>{children}</h1>
}

/** Sets the document title and moves focus to <main> on navigation (screen-reader friendly). */
export function RouteAnnouncer({ title }: { title: string }) {
  const location = useLocation()
  useEffect(() => {
    document.title = `${title} · Supply Chain Risk`
  }, [title])
  useEffect(() => {
    // Move focus only on client-side navigation to another path, never on the first page load
    // (so the skip link stays the first Tab stop) and never for filter/sort/page changes.
    if (lastPath !== null && lastPath !== location.pathname) {
      document.getElementById('main')?.focus({ preventScroll: true })
    }
    lastPath = location.pathname
  }, [location.pathname])
  return null
}
