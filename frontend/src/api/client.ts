import type {
  AlertDetail,
  AlertPage,
  AlertUpdate,
  AuditPage,
  DashboardSummary,
  ExternalEventOut,
  ImportResult,
  Meta,
  ModelReport,
  NetworkGraph,
  NoteOut,
  ResetResult,
  ShipmentDetail,
  ShipmentPage,
  SignalRefreshResult,
  SignalStatus,
  SupplierDetail,
  SupplierPage,
  SupplierTrend,
  AnomalyOut,
} from './types'

/** Persona used for the X-Demo-User header. Set by PersonaProvider. */
let currentPersona = 'viewer'
export function setApiPersona(persona: string): void {
  currentPersona = persona
}

export interface ApiErrorItem {
  loc: (string | number)[]
  msg: string
  type: string
}

export class ApiError extends Error {
  status: number
  code: string
  requestId: string | null
  errors: ApiErrorItem[]
  currentVersion: number | null

  constructor(
    status: number,
    message: string,
    code: string,
    requestId: string | null = null,
    errors: ApiErrorItem[] = [],
    currentVersion: number | null = null,
  ) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.code = code
    this.requestId = requestId
    this.errors = errors
    this.currentVersion = currentVersion
  }
}

type Query = Record<string, string | number | boolean | null | undefined | (string | number)[]>

export function buildQuery(params: Query = {}): string {
  const sp = new URLSearchParams()
  for (const [key, value] of Object.entries(params)) {
    if (value === undefined || value === null || value === '') continue
    if (Array.isArray(value)) value.forEach((v) => sp.append(key, String(v)))
    else sp.append(key, String(value))
  }
  const s = sp.toString()
  return s ? `?${s}` : ''
}

export async function apiFetch<T>(path: string, init: RequestInit = {}, signal?: AbortSignal): Promise<T> {
  const headers = new Headers(init.headers)
  if (currentPersona && currentPersona !== 'viewer') headers.set('X-Demo-User', currentPersona)
  if (init.body && typeof init.body === 'string' && !headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json')
  }
  let response: Response
  try {
    response = await fetch(path, { ...init, headers, signal: signal ?? init.signal })
  } catch (err) {
    if (err instanceof DOMException && err.name === 'AbortError') throw err
    throw new ApiError(0, 'Cannot reach the server. Is the backend running?', 'network_error')
  }
  if (!response.ok) {
    let body: Record<string, unknown> = {}
    try {
      body = (await response.json()) as Record<string, unknown>
    } catch {
      /* non-JSON error body */
    }
    throw new ApiError(
      response.status,
      typeof body.detail === 'string' ? body.detail : `Request failed (${response.status}).`,
      typeof body.code === 'string' ? body.code : 'error',
      typeof body.request_id === 'string' ? body.request_id : null,
      Array.isArray(body.errors) ? (body.errors as ApiErrorItem[]) : [],
      typeof body.current_version === 'number' ? body.current_version : null,
    )
  }
  if (response.status === 204) return undefined as T
  return (await response.json()) as T
}

const get = <T>(path: string, q?: Query) => (signal?: AbortSignal) => apiFetch<T>(path + buildQuery(q), {}, signal)

export const api = {
  meta: () => get<Meta>('/api/meta'),
  dashboard: () => get<DashboardSummary>('/api/dashboard/summary'),
  suppliers: (q: Query) => get<SupplierPage>('/api/suppliers', q),
  supplier: (id: string) => get<SupplierDetail>(`/api/suppliers/${encodeURIComponent(id)}`),
  supplierTrend: (id: string, weeks = 26) =>
    get<SupplierTrend>(`/api/suppliers/${encodeURIComponent(id)}/trend`, { weeks }),
  shipments: (q: Query) => get<ShipmentPage>('/api/shipments', q),
  shipment: (id: string) => get<ShipmentDetail>(`/api/shipments/${encodeURIComponent(id)}`),
  alerts: (q: Query) => get<AlertPage>('/api/alerts', q),
  alert: (id: string | number) => get<AlertDetail>(`/api/alerts/${encodeURIComponent(String(id))}`),
  audit: (q: Query) => get<AuditPage>('/api/audit', q),
  network: () => get<NetworkGraph>('/api/network'),
  anomalies: (q: Query) => get<AnomalyOut[]>('/api/anomalies', q),
  events: (q: Query) => get<ExternalEventOut[]>('/api/signals/events', q),
  signalStatus: () => get<SignalStatus>('/api/signals/status'),
  evaluation: () => get<ModelReport>('/api/model/evaluation'),

  reviewAlert: (id: number, body: AlertUpdate) =>
    apiFetch<AlertDetail>(`/api/alerts/${id}`, { method: 'PATCH', body: JSON.stringify(body) }),
  addNote: (id: number, text: string) =>
    apiFetch<NoteOut>(`/api/alerts/${id}/notes`, { method: 'POST', body: JSON.stringify({ body: text }) }),
  refreshSignals: () => apiFetch<SignalRefreshResult>('/api/signals/refresh', { method: 'POST' }),
  setOutage: (enabled: boolean) =>
    apiFetch<SignalStatus>('/api/admin/signals/outage', { method: 'POST', body: JSON.stringify({ enabled }) }),
  reset: () => apiFetch<ResetResult>('/api/admin/reset', { method: 'POST' }),
  importShipments: (file: File, confirmSynthetic: boolean, dryRun: boolean) => {
    const form = new FormData()
    form.append('file', file)
    form.append('confirm_synthetic', confirmSynthetic ? 'true' : 'false')
    return apiFetch<ImportResult>(`/api/imports/shipments${buildQuery({ dry_run: dryRun })}`, {
      method: 'POST',
      body: form,
    })
  },
}

export function errorMessage(err: unknown): string {
  if (err instanceof ApiError) {
    if (err.status === 401) return 'Unknown demo persona. Choose a persona from the menu.'
    if (err.status === 403) return `Not allowed for your role: ${err.message}`
    return err.message
  }
  if (err instanceof Error) return err.message
  return 'Something went wrong.'
}
