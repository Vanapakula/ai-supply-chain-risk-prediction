import { createBrowserRouter, Link, RouterProvider, type RouteObject } from 'react-router'
import { ErrorBoundary, RouteErrorFallback } from './components/ErrorBoundary'
import { Layout } from './components/Layout'
import { PageTitle, RouteAnnouncer } from './components/RouteAnnouncer'
import { AppProvider } from './context'
import { About } from './pages/About'
import { AlertDetailPage } from './pages/AlertDetail'
import { Alerts } from './pages/Alerts'
import { AuditLog } from './pages/AuditLog'
import { Dashboard } from './pages/Dashboard'
import { DataPage } from './pages/DataPage'
import { ModelEvaluation } from './pages/ModelEvaluation'
import { Network } from './pages/Network'
import { ShipmentDetailPage } from './pages/ShipmentDetail'
import { Shipments } from './pages/Shipments'
import { SupplierDetailPage } from './pages/SupplierDetail'
import { Suppliers } from './pages/Suppliers'

function NotFound() {
  return (
    <div className="page">
      <RouteAnnouncer title="Page not found" />
      <PageTitle>Page not found</PageTitle>
      <p>
        Nothing lives at this address. <Link to="/">Go to the dashboard</Link>
      </p>
    </div>
  )
}

// Each page gets its own error element so a crash in one page keeps the shell (nav, persona,
// disclaimer) working instead of blanking the whole app.
const pages: RouteObject[] = [
  { index: true, element: <Dashboard /> },
  { path: 'suppliers', element: <Suppliers /> },
  { path: 'suppliers/:id', element: <SupplierDetailPage /> },
  { path: 'shipments', element: <Shipments /> },
  { path: 'shipments/:id', element: <ShipmentDetailPage /> },
  { path: 'alerts', element: <Alerts /> },
  { path: 'alerts/:id', element: <AlertDetailPage /> },
  { path: 'network', element: <Network /> },
  { path: 'model', element: <ModelEvaluation /> },
  { path: 'data', element: <DataPage /> },
  { path: 'audit', element: <AuditLog /> },
  { path: 'about', element: <About /> },
  { path: '*', element: <NotFound /> },
]

export const routes: RouteObject[] = [
  {
    path: '/',
    element: <Layout />,
    errorElement: <RouteErrorFallback />,
    children: pages.map((route) => ({ ...route, errorElement: <RouteErrorFallback /> })),
  },
]

const router = createBrowserRouter(routes)

export default function App() {
  return (
    <ErrorBoundary>
      <AppProvider>
        <RouterProvider router={router} />
      </AppProvider>
    </ErrorBoundary>
  )
}
