import { expect, test, type APIRequestContext } from '@playwright/test'
import { demoIds, horizontalOverflow, openAllDetails, seriousA11yViolations, startAs, STATIC_ROUTES, waitForContent } from './helpers'

// Read-only checks across every route: axe (with every <details> open), phone width, deep-link reloads.

async function allRoutes(request: APIRequestContext): Promise<string[]> {
  const { supplierId, coldShipmentId, alertId } = await demoIds(request)
  return [...STATIC_ROUTES, `/suppliers/${supplierId}`, `/shipments/${coldShipmentId}`, `/alerts/${alertId}`, '/does-not-exist', '/alerts/abc']
}

async function settle(page: import('@playwright/test').Page) {
  await waitForContent(page)
  // The About page shows provenance once /api/meta has answered.
  await expect(page.getByRole('note', { name: 'Disclaimer' })).toContainText('No autonomous actions')
}

// T-E2E-06 / T-A11Y: axe scan of every route, including colour contrast and the expanded tables.
test('no serious or critical accessibility violations on any route (all <details> open)', async ({ page, request }) => {
  test.setTimeout(120_000)
  await startAs(page, 'planner') // shows the review and note forms on the alert page
  for (const route of await allRoutes(request)) {
    await page.goto(route)
    await settle(page)
    await openAllDetails(page)
    expect(await seriousA11yViolations(page), route).toEqual([])
  }
})

// T-E2E-05: disclaimer on every route; <main> is labelled by the page heading.
test('disclaimer, page title and labelled main region on every route', async ({ page, request }) => {
  for (const route of await allRoutes(request)) {
    await page.goto(route)
    await settle(page)
    const note = page.getByRole('note', { name: 'Disclaimer' })
    await expect(note, route).toContainText('Synthetic demo data')
    const h1 = (await page.getByRole('heading', { level: 1 }).textContent())?.trim() ?? ''
    await expect(page.getByRole('main', { name: h1 }), route).toBeVisible()
    await expect(page, route).toHaveTitle(/ · Supply Chain Risk$/)
  }
})

// Responsive: no horizontal page scroll at phone width on any route (tables scroll inside their wrapper).
test('no horizontal page scroll at 375px wide on any route', async ({ page, request }) => {
  await page.setViewportSize({ width: 375, height: 812 })
  await startAs(page, 'planner')
  for (const route of await allRoutes(request)) {
    await page.goto(route)
    await settle(page)
    await openAllDetails(page)
    expect(await horizontalOverflow(page), route).toBeLessThanOrEqual(1)
  }
})

test('deep links survive a hard reload with their filters', async ({ page, request }) => {
  const { coldShipmentId, alertId } = await demoIds(request)
  await page.goto('/shipments?status=delivered&cold_chain=true&sort=expected_date&order=asc&page=2')
  await waitForContent(page)
  await page.reload()
  await waitForContent(page)
  await expect(page.getByLabel('Status')).toHaveValue('delivered')
  await expect(page.getByLabel('Cold chain')).toHaveValue('true')
  await expect(page.getByRole('columnheader', { name: /Expected/ })).toHaveAttribute('aria-sort', 'ascending')
  await expect(page.getByRole('navigation', { name: 'Pagination' })).toContainText('Page 2 of')

  for (const route of [`/shipments/${coldShipmentId}`, `/alerts/${alertId}`, '/suppliers/SUP-007', '/audit?actor=system', '/alerts?tab=all&band=critical']) {
    await page.goto(route)
    await waitForContent(page)
    const heading = await page.getByRole('heading', { level: 1 }).textContent()
    await page.reload()
    await waitForContent(page)
    await expect(page.getByRole('heading', { level: 1 }), route).toHaveText(heading ?? '')
  }
  await expect(page.getByRole('button', { name: 'All', exact: true })).toHaveAttribute('aria-pressed', 'true')
  await expect(page.getByLabel('Risk band')).toHaveValue('critical')
})

test('keyboard: the skip link is the first Tab stop and moves focus to main', async ({ page }) => {
  await page.goto('/suppliers')
  await waitForContent(page)
  await page.keyboard.press('Tab')
  const skip = page.getByRole('link', { name: 'Skip to main content' })
  await expect(skip).toBeFocused()
  await page.keyboard.press('Enter')
  await expect(page).toHaveURL(/#main$/)
  await page.keyboard.press('Tab')
  await expect(page.locator('main :focus')).toHaveCount(1)
})
