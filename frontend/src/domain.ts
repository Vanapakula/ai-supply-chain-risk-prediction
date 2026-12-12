// Single source for persona lists, band options and URL whitelists used across pages.
import type { Band, PersonaId } from './api/types'

const PERSONA_IDS: readonly PersonaId[] = ['viewer', 'planner', 'analyst', 'risk_manager', 'demo_admin']

/** Personas that review alerts, own them and write notes (mirrors the server's REVIEWERS). */
export const REVIEWER_IDS = ['planner', 'analyst', 'risk_manager'] as const
type ReviewerId = (typeof REVIEWER_IDS)[number]

/** Everyone who can appear as an actor in the audit log. */
export const AUDIT_ACTORS = ['planner', 'analyst', 'risk_manager', 'demo_admin', 'system', 'cli'] as const

export const PERSONA_LABEL: Record<string, string> = {
  planner: 'Planner',
  analyst: 'Analyst',
  risk_manager: 'Risk manager',
  demo_admin: 'Demo admin',
  viewer: 'Viewer',
  system: 'System',
  cli: 'CLI',
}

/** Persona menu entries used until /api/meta has loaded. */
export const FALLBACK_PERSONAS: readonly { id: PersonaId; label: string }[] = [
  { id: 'planner', label: 'Planner' },
  { id: 'analyst', label: 'Analyst' },
  { id: 'risk_manager', label: 'Risk manager' },
  { id: 'demo_admin', label: 'Demo admin' },
]

export const isPersonaId = (v: string): v is PersonaId => (PERSONA_IDS as readonly string[]).includes(v)
export const isReviewer = (v: string): v is ReviewerId => (REVIEWER_IDS as readonly string[]).includes(v)

/** Bands from most to least severe. */
export const BANDS: readonly Band[] = ['critical', 'high', 'medium', 'low']
/** Alerts are only raised from medium upwards. */
export const ALERT_BANDS: readonly Band[] = ['critical', 'high', 'medium']
export const BAND_LABEL: Record<Band, string> = { low: 'Low', medium: 'Medium', high: 'High', critical: 'Critical' }
export const BAND_SHAPE: Record<Band, string> = { low: '○', medium: '◐', high: '▲', critical: '◆' }

export const CLOSED_STATUSES: readonly string[] = ['resolved', 'dismissed']

// URL query whitelists (L1): anything else falls back to the page default.
export const ORDERS = ['asc', 'desc'] as const
export const TIERS = ['1', '2', '3'] as const
export const SUPPLIER_SORTS = ['risk_index', 'name', 'on_time_rate_90d', 'tier'] as const
export const SHIPMENT_SORTS = ['risk_index', 'order_date', 'expected_date', 'id'] as const
export const SHIPMENT_STATUSES = ['in_transit', 'delivered', 'cancelled', 'all'] as const
export const COLD_CHAIN = ['true', 'false'] as const
export const ENTITY_TYPES = ['supplier', 'shipment'] as const
