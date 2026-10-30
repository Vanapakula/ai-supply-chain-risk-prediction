import path from 'node:path'
import { expect, test } from '@playwright/test'
import { seriousA11yViolations, setPersona, waitForContent } from './helpers'

const ROUTES = ['/', '/suppliers', '/suppliers/SUP-007', '/shipments', '/alerts', '/network', '/model', '/data', '/audit', '/about']

// T-E2E-05: disclaimer on every route.
test('the synthetic-data disclaimer is visible on every route', async ({ page }) => {
  for (const route of [...ROUTES, '/does-not-exist']) {
    await page.goto(route)
    const note = page.getByRole('note', { name: 'Disclaimer' })
    await expect(note, route).toContainText('Synthetic demo data')
    await expect(note, route).toContainText('No autonomous actions')
  }
})

// T-E2E-02: model page shows exactly the numbers in the evaluation report.
test('model evaluation numbers match the generated report', async ({ page, request }) => {
  const report = await (await request.get('/api/model/evaluation')).json()
  await page.goto('/model')
  await waitForContent(page)
  await expect(page.getByText('Measured on synthetic data — not a claim about real suppliers.')).toBeVisible()
  const champ = report.models.champion_calibrated
  await expect(page.locator('tr[data-model="champion_calibrated"] td[data-metric="pr_auc"]')).toHaveText(champ.pr_auc.toFixed(3))
  const base = report.models.baseline_supplier_history
  await expect(page.locator('tr[data-model="baseline_supplier_history"] td[data-metric="pr_auc"]')).toHaveText(base.pr_auc.toFixed(3))
})

// T-E2E-03: malformed CSV → row-level validation.
test('malformed CSV upload shows row-level errors', async ({ page }) => {
  await page.goto('/data')
  await waitForContent(page)
  await setPersona(page, 'analyst')
  const sample = path.resolve(process.cwd(), '../backend/data/samples/shipments_malformed_sample.csv')
  await page.getByLabel('Shipment CSV file').setInputFiles(sample)
  await page.getByLabel(/I confirm this file contains only synthetic/).check()
  await page.getByRole('button', { name: 'Upload and validate' }).click()
  await expect(page.getByText(/1 accepted,\s*6 rejected of 7 rows/)).toBeVisible()
  const errors = page.getByRole('table', { name: 'Row-level validation errors' })
  await expect(errors).toContainText('Unknown supplier_id.')
  await expect(errors).toContainText('Duplicate shipment_id within this file.')
  await expect(page.getByRole('link', { name: /Download error report/ })).toBeVisible()
})

// T-E2E-04: simulated external outage → graceful degradation.
test('simulated external outage shows the degraded banner and the app keeps working', async ({ page }) => {
  await page.goto('/data')
  await waitForContent(page)
  await setPersona(page, 'demo_admin')
  await page.getByRole('button', { name: 'Simulate external outage' }).click()
  await expect(page.getByText('External signals degraded — using offline fixtures.')).toBeVisible()
  await page.getByRole('button', { name: 'Refresh signals' }).click()
  await expect(page.getByText(/fallback to fixtures/)).toBeVisible()
  await page.getByRole('navigation', { name: 'Main' }).getByRole('link', { name: 'Dashboard' }).click()
  await waitForContent(page)
  await expect(page.getByText('Open alerts')).toBeVisible()
  await page.getByRole('navigation', { name: 'Main' }).getByRole('link', { name: 'Data & signals' }).click()
  await waitForContent(page)
  await page.getByRole('button', { name: 'End simulated outage' }).click()
  await expect(page.getByText('External signals degraded — using offline fixtures.')).toHaveCount(0)
})

// T-E2E-06 / T-A11Y: axe scan of every main page (includes colour contrast).
for (const route of ROUTES) {
  test(`no serious or critical accessibility violations on ${route}`, async ({ page }) => {
    await page.goto(route)
    await waitForContent(page)
    expect(await seriousA11yViolations(page)).toEqual([])
  })
}

// Keyboard smoke test: skip link and network node selection.
test('keyboard: skip link works and network nodes are selectable with Enter', async ({ page }) => {
  await page.goto('/network')
  await waitForContent(page)
  await page.keyboard.press('Tab')
  await expect(page.getByRole('link', { name: 'Skip to main content' })).toBeFocused()
  const node = page.getByRole('button', { name: /^SUP-021 — Harbor Polymer Works/ })
  await node.focus()
  await page.keyboard.press('Enter')
  await expect(page.getByRole('region', { name: 'Selected supplier' }).getByRole('link', { name: 'Harbor Polymer Works' })).toBeVisible()
})

// Detail pages with the review form and the temperature chart.
test('alert and cold-chain shipment detail pages have no serious accessibility violations', async ({ page, request }) => {
  const alerts = await (await request.get('/api/alerts?entity_type=supplier&page_size=1')).json()
  const shipments = await (await request.get('/api/shipments?supplier_id=SUP-007&status=in_transit&cold_chain=true&sort=risk_index&page_size=1')).json()
  for (const route of [`/alerts/${alerts.items[0].id}`, `/shipments/${shipments.items[0].id}`]) {
    await page.goto(route)
    await waitForContent(page)
    await setPersona(page, 'planner')
    await waitForContent(page)
    expect(await seriousA11yViolations(page), route).toEqual([])
  }
  await expect(page.getByRole('figure').filter({ hasText: 'Reefer temperature readings' })).toBeVisible()
})

// Responsive: no horizontal page scroll at phone width (tables scroll inside their own wrapper).
test('no horizontal page scroll at 375px wide', async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 812 })
  for (const route of ['/', '/suppliers', '/suppliers/SUP-007', '/alerts', '/model', '/data']) {
    await page.goto(route)
    await waitForContent(page)
    const overflow = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth)
    expect(overflow, route).toBeLessThanOrEqual(1)
  }
})
