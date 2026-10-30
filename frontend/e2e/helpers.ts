import AxeBuilder from '@axe-core/playwright'
import { expect, type APIRequestContext, type Page } from '@playwright/test'

/** Every top-level route in the app (detail routes are looked up from the API per test). */
export const STATIC_ROUTES = ['/', '/suppliers', '/shipments', '/alerts', '/network', '/model', '/data', '/audit', '/about']

export async function setPersona(page: Page, persona: string): Promise<void> {
  await page.getByLabel('Acting as').selectOption(persona)
}

/** Start the next navigation already acting as `persona` (what the persona switcher persists). */
export async function startAs(page: Page, persona: string): Promise<void> {
  await page.addInitScript((p) => window.localStorage.setItem('scrisk.persona', p), persona)
}

export async function waitForContent(page: Page): Promise<void> {
  await expect(page.getByRole('heading', { level: 1 })).toBeVisible()
  await expect(page.getByText(/^Loading /)).toHaveCount(0)
  await expect(page.getByText('Updating…')).toHaveCount(0)
}

export async function openAllDetails(page: Page): Promise<void> {
  await page.locator('details').evaluateAll((els) => els.forEach((el) => ((el as HTMLDetailsElement).open = true)))
}

export async function seriousA11yViolations(page: Page): Promise<string[]> {
  const results = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa']).analyze()
  return results.violations
    .filter((v) => v.impact === 'serious' || v.impact === 'critical')
    .map((v) => `${v.id} (${v.nodes.length}): ${v.help} — ${v.nodes[0]?.target.join(' ')}`)
}

export async function horizontalOverflow(page: Page): Promise<number> {
  return page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth)
}

export async function getJson<T = Record<string, unknown>>(request: APIRequestContext, path: string): Promise<T> {
  const res = await request.get(path)
  expect(res.ok(), `${path} → ${res.status()}`).toBeTruthy()
  return (await res.json()) as T
}

/** Restore the deterministic demo state so specs do not depend on run order. */
export async function resetDemo(request: APIRequestContext): Promise<void> {
  const res = await request.post('/api/admin/reset', { headers: { 'X-Demo-User': 'demo_admin' } })
  expect(res.ok(), `reset → ${res.status()}`).toBeTruthy()
}

interface Named {
  id: string | number
  title?: string
}

/** Ids used by several specs, read from the live API rather than hard-coded. */
export async function demoIds(request: APIRequestContext) {
  const supplier = await getJson<{ anomalies: { kind: string; shipment_id: string | null }[]; alerts: (Named & { entity_type: string })[] }>(
    request,
    '/api/suppliers/SUP-007',
  )
  const coldShipment = supplier.anomalies.find((a) => a.kind === 'temperature' && a.shipment_id)?.shipment_id
  const supplierAlert = supplier.alerts.find((a) => a.entity_type === 'supplier')
  expect(coldShipment, 'SUP-007 has a temperature anomaly').toBeTruthy()
  expect(supplierAlert, 'SUP-007 has a supplier alert').toBeTruthy()
  return { supplierId: 'SUP-007', coldShipmentId: coldShipment as string, alertId: Number(supplierAlert?.id) }
}
