import { Component, useEffect, type ErrorInfo, type ReactNode } from 'react'
import { isRouteErrorResponse, Link, useRouteError } from 'react-router'
import { PageTitle } from './RouteAnnouncer'

/** Shown in place of a page whose render threw; the app shell stays usable (NFR-004). */
export function RouteErrorFallback() {
  const error = useRouteError()
  const message = isRouteErrorResponse(error)
    ? `${error.status} ${error.statusText}`
    : error instanceof Error
      ? error.message
      : 'Unexpected error'
  useEffect(() => {
    document.title = 'Something went wrong · Supply Chain Risk'
  }, [])
  return (
    <div className="page" role="alert">
      <PageTitle>Something went wrong on this page</PageTitle>
      <p className="muted">
        The rest of the application still works. Try reloading this page, or go back to the dashboard. No
        data or decisions were changed.
      </p>
      <p>
        <code>{message}</code>
      </p>
      <p>
        <button type="button" className="btn" onClick={() => window.location.reload()}>
          Reload page
        </button>{' '}
        <Link to="/">Go to the dashboard</Link>
      </p>
    </div>
  )
}

type State = { error: Error | null }

/** Last-resort boundary around the whole app, for errors outside any route. */
export class ErrorBoundary extends Component<{ children: ReactNode }, State> {
  state: State = { error: null }

  static getDerivedStateFromError(error: Error): State {
    return { error }
  }

  componentDidCatch(error: Error, info: ErrorInfo) {
    console.error('Unhandled render error', error, info.componentStack)
    document.title = 'Application error · Supply Chain Risk'
  }

  render() {
    if (this.state.error) {
      return (
        <main className="page" role="alert">
          <h1>The application hit an unexpected error</h1>
          <p className="muted">Reload the page to continue. No data or decisions were changed.</p>
          <p>
            <code>{this.state.error.message}</code>
          </p>
          <button type="button" className="btn" onClick={() => window.location.reload()}>
            Reload page
          </button>
        </main>
      )
    }
    return this.props.children
  }
}
