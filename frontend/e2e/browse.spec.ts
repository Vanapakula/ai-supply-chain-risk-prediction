import { expect, test } from '@playwright/test'
import { demoIds, getJson, waitForContent } from './helpers'

// Read-only journeys through every page (no state is changed here).

type Meta = { dataset: { name: string; source_label: string; license: string; counts: Record<string, number> } | null }
type Dash = {
  open_alerts: number
  supplier_bands: Record<string, number>
  top_suppliers: { name: string }[]
}

test('dashboard: KPI tiles, chart data tables and top tables match the API', async ({ page, request }) => {
  const dash = await getJson<Dash>(request, '/api/dashboard/summary')
  const meta = await getJson<Meta>(request, '/api/meta')
  await page.goto('/')
  await waitForContent(page)
  await expect(page).toHaveTitle('Dashboard · Supply Chain Risk')
  await expect(page.getByRole('main', { name: 'Risk overview' })).toBeVisible()

  const kpi = (label: string) => page.locator('.kpi').filter({ has: page.getByText(label, { exact: true }) })
  await expect(kpi('Open alerts').locator('.kpi-value')).toHaveText(String(dash.open_alerts))
  const critHigh = (dash.supplier_bands.critical ?? 0) + (dash.supplier_bands.high ?? 0)
  await expect(kpi('Critical or high suppliers').locator('.kpi-value')).toHaveText(String(critHigh))
  await expect(kpi('Critical or high suppliers')).toContainText(`of ${meta.dataset?.counts.suppliers} suppliers`)

  // Every chart has a data-table alternative that expands and is keyboard scrollable.
  const figures = page.getByRole('figure')
  await expect(figures).toHaveCount(3)
  for (const summary of await page.getByText('View data table').all()) await summary.click()
  const bands = page.getByRole('region', { name: 'Suppliers by risk band — data table' })
  await expect(bands).toBeVisible()
  await expect(bands).toHaveAttribute('tabindex', '0')
  for (const [band, label] of [['critical', 'Critical'], ['high', 'High'], ['medium', 'Medium'], ['low', 'Low']]) {
    await expect(bands.getByRole('row', { name: new RegExp(`^${label} `) })).toContainText(String(dash.supplier_bands[band] ?? 0))
  }
  await expect(page.getByRole('region', { name: /Weekly share of deliveries.*data table/ }).getByRole('row')).toHaveCount(13)

  const top = page.getByRole('region', { name: 'Top 5 at-risk suppliers', exact: true }).getByRole('table')
  await expect(top.getByRole('row')).toHaveCount(6)
  await expect(top.getByRole('row').nth(1)).toContainText(dash.top_suppliers[0].name)
  await expect(top.getByText('synthetic').first()).toBeVisible()
  const recent = page.locator('section').filter({ has: page.getByRole('heading', { name: 'Recently updated open alerts' }) })
  await expect(recent.getByRole('link').first()).toBeVisible()
  await expect(page.getByRole('contentinfo')).toContainText(`Data: ${meta.dataset?.name}`)
})

test('suppliers: search, filters, keyboard sort keeps focus, pagination and back button', async ({ page, request }) => {
  await page.goto('/suppliers')
  await waitForContent(page)
  const table = page.getByRole('region', { name: 'Suppliers', exact: true }).getByRole('table')

  // Search, then Clear filters empties the box too (M4).
  const search = page.getByLabel('Search name or id')
  await search.fill('north')
  await search.press('Enter')
  await expect(page).toHaveURL(/search=north/)
  await waitForContent(page)
  await expect(table.getByRole('link', { name: 'Northwind Components', exact: true })).toBeVisible()
  await expect(search).toBeFocused()
  await page.getByRole('button', { name: 'Clear filters' }).click()
  await expect(page).not.toHaveURL(/search=/)
  await expect(search).toHaveValue('')

  // Tier and band filters.
  await page.getByLabel('Tier').selectOption('1')
  await waitForContent(page)
  const tiers = await table.locator('tbody tr td:nth-child(2)').allTextContents()
  expect(tiers.length).toBeGreaterThan(0)
  expect(new Set(tiers)).toEqual(new Set(['1']))
  await page.getByLabel('Risk band').selectOption('critical')
  await waitForContent(page)
  await expect(table.getByRole('img', { name: /^Critical risk/ })).toHaveCount(await table.locator('tbody tr').count())
  await page.getByRole('button', { name: 'Clear filters' }).click()
  await waitForContent(page)

  // Keyboard: Tab to the "Supplier" sort header, Enter twice; focus stays on it throughout (H1).
  await search.focus()
  const sortButton = table.getByRole('button', { name: /^Supplier/ })
  for (let i = 0; i < 12 && !(await sortButton.evaluate((el) => el === document.activeElement)); i++) await page.keyboard.press('Tab')
  await expect(sortButton).toBeFocused()
  await page.keyboard.press('Enter')
  await expect(page).toHaveURL(/sort=name/)
  await waitForContent(page)
  await expect(sortButton).toBeFocused()
  await expect(table.getByRole('columnheader', { name: /Supplier/ })).toHaveAttribute('aria-sort', 'descending')
  await page.keyboard.press('Enter')
  await expect(page).toHaveURL(/sort=name&order=asc/)
  await waitForContent(page)
  await expect(sortButton).toBeFocused()
  const asc = await getJson<{ items: { name: string }[]; total: number }>(request, '/api/suppliers?sort=name&order=asc&page_size=20')
  await expect(table.locator('tbody tr').first()).toContainText(asc.items[0].name)

  // Pagination (pushes history, so Back returns to the previous page) — L1/L2.
  const pager = page.getByRole('navigation', { name: 'Pagination' })
  const pages = Math.ceil(asc.total / 20)
  await expect(pager).toContainText(`Page 1 of ${pages} · ${asc.total} total`)
  await pager.getByRole('button', { name: 'Next' }).click()
  await expect(page).toHaveURL(/page=2/)
  await waitForContent(page)
  await expect(pager).toContainText(`Page 2 of ${pages}`)
  await pager.getByRole('button', { name: 'Previous' }).click()
  await expect(page).not.toHaveURL(/page=/)
  await page.goBack()
  await expect(page).toHaveURL(/page=2/)
  await expect(pager).toContainText(`Page 2 of ${pages}`)

  // Junk in the URL falls back to defaults instead of erroring; a page past the end can go back.
  await page.goto('/suppliers?sort=drop_table&order=sideways&band=purple&page=0')
  await waitForContent(page)
  await expect(table.getByRole('columnheader', { name: /Risk/ })).toHaveAttribute('aria-sort', 'descending')
  await page.goto('/suppliers?page=99')
  await waitForContent(page)
  await expect(page.getByText('Page 99 has no rows — use Previous to go back.')).toBeVisible()
  await pager.getByRole('button', { name: 'Previous' }).click()
  await expect(page).toHaveURL(new RegExp(`page=${pages}$`))
  await expect(page.getByRole('region', { name: 'Suppliers', exact: true }).getByRole('table')).toBeVisible()
})

test('supplier detail: explanation, trend table, anomalies, events, upstream links, alerts and shipments', async ({ page, request }) => {
  const { alertId } = await demoIds(request)
  await page.goto('/suppliers/SUP-007')
  await waitForContent(page)
  await expect(page.getByRole('heading', { level: 1 })).toContainText('Northwind Components')
  await expect(page.getByRole('heading', { level: 1 }).getByText('synthetic')).toBeVisible()
  await expect(page).toHaveTitle('Northwind Components · Supply Chain Risk')

  const explain = page.getByRole('region', { name: 'Risk assessment and explanation' })
  await expect(explain.getByRole('img', { name: /Critical risk/ }).first()).toBeVisible()
  await expect(explain.getByText(/estimated delay probability by ≈\d+\.\d percentage points/).first()).toBeVisible()
  await expect(explain.getByRole('list', { name: 'Signal components and weights' })).toContainText('(score 0–1)')

  const trend = page.getByRole('region', { name: 'Lead-time trend and forecast' })
  await trend.getByText('View data table').click()
  const trendTable = trend.getByRole('table')
  await expect(trendTable.getByRole('columnheader', { name: 'Observed lead time (days)' })).toBeVisible()
  await expect(trendTable.getByRole('columnheader', { name: 'Planned lead time (days)' })).toBeVisible()
  expect(await trendTable.locator('tbody tr').count()).toBeGreaterThan(4)
  await expect(trend.getByRole('list', { name: 'Legend' })).toContainText('Planned lead time (days) (dotted line)')

  const anomalies = page.getByRole('region', { name: 'Detected anomalies (90 days)' })
  await expect(anomalies.getByText(/Reefer reading 11\.4 °C/)).toBeVisible()
  await expect(anomalies.getByText(/severity \d\.\d\d \(score 0–1\)/).first()).toBeVisible()
  await expect(page.getByRole('region', { name: 'External events in region (last 14 days)' })).toContainText('Severe terminal congestion')

  const alerts = page.getByRole('region', { name: 'Alerts', exact: true })
  await expect(alerts.getByRole('link', { name: 'Northwind Components: critical supplier delay risk' })).toHaveAttribute('href', `/alerts/${alertId}`)
  const shipments = page.locator('section').filter({ has: page.getByRole('heading', { name: 'Recent shipments' }) })
  await expect(shipments.getByRole('table')).toBeVisible()

  // Upstream link navigates to the neighbour without flashing the previous supplier.
  await page.getByRole('region', { name: 'Upstream suppliers' }).getByRole('link', { name: 'Harbor Polymer Works' }).click()
  await expect(page).toHaveURL(/\/suppliers\/SUP-021$/)
  await waitForContent(page)
  await expect(page.getByRole('heading', { level: 1 })).toContainText('Harbor Polymer Works')
  await expect(page.getByRole('region', { name: 'Downstream customers' }).getByRole('link', { name: 'Northwind Components' })).toBeVisible()
  await page.goBack()
  await waitForContent(page)
  await shipments.getByRole('link', { name: 'All shipments' }).click()
  await expect(page).toHaveURL(/\/shipments\?supplier_id=SUP-007&status=all/)
  await waitForContent(page)
  await expect(page.getByText('Filtered to supplier SUP-007.')).toBeVisible()
  await expect(page.getByLabel('Status')).toHaveValue('all')
})

test('shipments: status, band and cold-chain filters, search, then a cold-chain detail with its temperature table', async ({ page, request }) => {
  const { coldShipmentId } = await demoIds(request)
  await page.goto('/shipments')
  await waitForContent(page)
  const table = page.getByRole('region', { name: 'Shipments', exact: true }).getByRole('table')
  await expect(page.getByLabel('Status')).toHaveValue('in_transit')

  await page.getByLabel('Cold chain').selectOption('true')
  await expect(page).toHaveURL(/cold_chain=true/)
  await waitForContent(page)
  const cold = await table.locator('tbody tr td:nth-child(7)').allTextContents()
  expect(cold.length).toBeGreaterThan(0)
  expect(new Set(cold)).toEqual(new Set(['Yes']))

  await page.getByLabel('Risk band').selectOption('high')
  await waitForContent(page)
  const rows = await table.locator('tbody tr').count()
  if (rows > 0) await expect(table.getByRole('img', { name: /^High risk/ })).toHaveCount(rows)

  await page.getByLabel('Status').selectOption('delivered')
  await page.getByLabel('Risk band').selectOption('')
  await page.getByLabel('Cold chain').selectOption('')
  await waitForContent(page)
  await expect(table.locator('tbody tr').first()).toContainText('Delivered')

  await page.getByLabel('Status').selectOption('all')
  await page.getByLabel('Search id, supplier or destination').fill(coldShipmentId)
  await page.getByRole('button', { name: 'Apply' }).click()
  await waitForContent(page)
  await expect(table.locator('tbody tr')).toHaveCount(1)
  await table.getByRole('link', { name: coldShipmentId }).click()

  await expect(page).toHaveURL(new RegExp(`/shipments/${coldShipmentId}$`))
  await waitForContent(page)
  await expect(page.getByRole('heading', { level: 1 })).toContainText(`Shipment ${coldShipmentId}`)
  const temp = page.getByRole('region', { name: 'Cold-chain temperature' })
  await expect(temp.getByRole('figure')).toContainText('Reefer temperature readings')
  await temp.getByText('View data table').click()
  const tempTable = temp.getByRole('table')
  await expect(tempTable.getByRole('columnheader', { name: 'Anomaly' })).toBeVisible()
  await expect(tempTable.getByRole('cell', { name: /Reefer reading 11\.4 °C/ })).toBeVisible()
  await expect(page.getByRole('region', { name: 'Anomalies for this shipment' })).toContainText('Reefer reading')
  await expect(page.getByRole('region', { name: 'Risk assessment and explanation' })).toBeVisible()
})

test('alerts: status tabs and band filter', async ({ page, request }) => {
  const active = await getJson<{ total: number }>(request, '/api/alerts?status=open&status=in_review&page_size=1')
  const all = await getJson<{ total: number }>(request, '/api/alerts?page_size=1')
  await page.goto('/alerts')
  await waitForContent(page)
  const pager = page.getByRole('navigation', { name: 'Pagination' })
  await expect(page.getByRole('button', { name: 'Open & in review' })).toHaveAttribute('aria-pressed', 'true')
  await expect(pager).toContainText(`${active.total} total`)
  await page.getByRole('button', { name: 'All', exact: true }).click()
  await expect(page).toHaveURL(/tab=all/)
  await waitForContent(page)
  await expect(page.getByRole('button', { name: 'All', exact: true })).toHaveAttribute('aria-pressed', 'true')
  await expect(pager).toContainText(`${all.total} total`)
  await page.getByLabel('Risk band').selectOption('critical')
  await waitForContent(page)
  const rows = page.getByRole('region', { name: 'All alerts' }).locator('tbody tr')
  await expect(rows.first()).toBeVisible()
  await expect(page.getByRole('region', { name: 'All alerts' }).getByRole('img', { name: /^Critical risk/ })).toHaveCount(await rows.count())
  await page.getByLabel('Entity').selectOption('supplier')
  await waitForContent(page)
  await expect(page.getByRole('link', { name: 'Northwind Components: critical supplier delay risk' })).toBeVisible()
})

test('network: keyboard roving across nodes, details panel and list alternative', async ({ page, request }) => {
  const graph = await getJson<{ nodes: { id: string; label: string; tier: number; risk_index: number | null }[] }>(request, '/api/network')
  const tier1 = graph.nodes
    .filter((n) => n.tier === 1)
    .sort((a, b) => (b.risk_index ?? 0) - (a.risk_index ?? 0) || a.id.localeCompare(b.id))
  await page.goto('/network')
  await waitForContent(page)
  await expect(page.getByText(/decay 0\.\d/)).toBeVisible()
  const panel = page.getByRole('region', { name: 'Selected supplier' })
  await expect(panel.getByRole('link', { name: tier1[0].label })).toBeVisible()

  // One Tab stop in the graph: it lands on the selected (highest-risk) node.
  await expect(page.locator('g.node[tabindex="0"]')).toHaveCount(1)
  await page.locator('main').focus()
  await page.keyboard.press('Tab')
  const first = page.getByRole('button', { name: new RegExp(`^${tier1[0].id} — `) })
  await expect(first).toBeFocused()
  await expect(first).toHaveAttribute('aria-pressed', 'true')
  await page.keyboard.press('ArrowDown')
  const second = page.getByRole('button', { name: new RegExp(`^${tier1[1].id} — `) })
  await expect(second).toBeFocused()
  await page.keyboard.press('Enter')
  await expect(second).toHaveAttribute('aria-pressed', 'true')
  await expect(panel.getByRole('link', { name: tier1[1].label })).toBeVisible()
  await page.keyboard.press('ArrowLeft')
  await expect(page.locator('g.node:focus')).toHaveAttribute('aria-label', /tier 2/)
  await page.keyboard.press('Space')
  await expect(panel.getByRole('heading', { level: 3 })).toBeVisible()
  await expect(panel).toContainText('Network score:')
  await expect(panel).toContainText('Downstream (it supplies)')
  // Tab leaves the graph instead of walking through all nodes.
  await page.keyboard.press('Tab')
  await expect(page.locator('g.node:focus')).toHaveCount(0)

  await page.getByText('View network as a list').click()
  const list = page.getByRole('list', { name: 'Suppliers in the network' })
  await expect(list.getByRole('listitem')).toHaveCount(graph.nodes.filter((n) => n.tier > 0).length)
  await expect(list).toContainText('Harbor Polymer Works')
  await expect(list.getByText(/network score \d\.\d\d \(score 0–1\)/).first()).toBeVisible()
})

test('model page shows exactly the numbers in /api/model/evaluation', async ({ page, request }) => {
  type Metrics = { pr_auc: number | null; recall: number; brier: number }
  const report = await getJson<{
    models: Record<string, Metrics>
    base_rate_test: number
    data_label: string
    seed: number
    split: Record<'train' | 'validation' | 'test', { rows: number; positives: number }>
    forecast: { ses_mae: number | null; naive_mae: number | null }
  }>(request, '/api/model/evaluation')
  await page.goto('/model')
  await waitForContent(page)
  await expect(page.getByText('Measured on synthetic data — not a claim about real suppliers.')).toBeVisible()
  for (const [name, m] of Object.entries(report.models)) {
    const row = page.locator(`tr[data-model="${name}"]`)
    await expect(row.locator('td[data-metric="pr_auc"]'), name).toHaveText(m.pr_auc === null ? '—' : m.pr_auc.toFixed(3))
    await expect(row.locator('td[data-metric="recall"]'), name).toHaveText(m.recall.toFixed(3))
    await expect(row.locator('td[data-metric="brier"]'), name).toHaveText(m.brier.toFixed(3))
  }
  await expect(page.locator('tr[data-model="champion_calibrated"]')).toHaveClass(/row-highlight/)
  await expect(page.locator('dd[data-metric="base_rate_test"]')).toHaveText(`${(report.base_rate_test * 100).toFixed(1)}%`)
  for (const slice of ['train', 'validation', 'test'] as const) {
    const row = page.locator(`tr[data-slice="${slice}"]`)
    await expect(row.locator('td[data-metric="rows"]')).toHaveText(report.split[slice].rows.toLocaleString('en-US'))
    await expect(row.locator('td[data-metric="positives"]')).toHaveText(report.split[slice].positives.toLocaleString('en-US'))
  }
  const setup = page.getByRole('region', { name: 'Setup' })
  await expect(setup).toContainText(`Seed${report.seed}`)
  await expect(setup).toContainText(`Data${report.data_label}`)
  await expect(page.getByRole('region', { name: 'Forecast backtest' })).toContainText(`Smoothing MAE ${report.forecast.ses_mae?.toFixed(2)} days`)
  await page.getByRole('region', { name: 'Global feature importance' }).getByText('View data table').click()
  await expect(page.getByRole('region', { name: /Drop in validation PR-AUC.*data table/ }).locator('tbody tr').first()).toBeVisible()
})

test('audit log filters by actor and action', async ({ page }) => {
  await page.goto('/audit')
  await waitForContent(page)
  await expect(page.getByText('It records that people reviewed the alerts.')).toBeVisible()
  const table = page.getByRole('region', { name: 'Audit events' }).getByRole('table')
  await page.getByLabel('Actor').selectOption('system')
  await expect(page).toHaveURL(/actor=system/)
  await waitForContent(page)
  const actors = await table.locator('tbody tr td:nth-child(2)').allTextContents()
  expect(actors.length).toBeGreaterThan(0)
  expect(new Set(actors)).toEqual(new Set(['System']))
  await page.getByLabel('Actor').selectOption('')
  await page.getByLabel('Action').selectOption('demo.')
  await waitForContent(page)
  const actions = await table.locator('tbody tr td:nth-child(3)').allTextContents()
  expect(actions.length).toBeGreaterThan(0)
  expect(actions.every((a) => a.startsWith('demo.'))).toBe(true)
  await page.getByLabel('Action').selectOption('alert.')
  await page.getByLabel('Entity type').selectOption('alert')
  await waitForContent(page)
  await expect(table.locator('tbody tr').first()).toContainText('alert.')
})

test('about page describes the active dataset from /api/meta', async ({ page, request }) => {
  const meta = await getJson<Meta>(request, '/api/meta')
  await page.goto('/about')
  await waitForContent(page)
  const provenance = page.getByRole('region', { name: 'Data provenance' })
  await expect(provenance).toContainText(meta.dataset?.name ?? 'no dataset')
  await expect(provenance).toContainText(meta.dataset?.source_label ?? '')
  await expect(provenance).toContainText(meta.dataset?.license ?? '')
  await expect(provenance).toContainText(`Suppliers${meta.dataset?.counts.suppliers.toLocaleString('en-US')}`)
})

test('unknown routes, malformed ids and the API error envelope', async ({ page, request }) => {
  await page.goto('/does-not-exist')
  await expect(page.getByRole('heading', { name: 'Page not found' })).toBeVisible()
  await expect(page).toHaveTitle('Page not found · Supply Chain Risk')
  await page.getByRole('link', { name: 'Go to the dashboard' }).click()
  await waitForContent(page)

  await page.goto('/alerts/abc')
  await expect(page.getByRole('heading', { name: 'Alert not found' })).toBeVisible()
  await page.goto('/alerts/999999')
  await expect(page.getByRole('heading', { name: 'Alert not found' })).toBeVisible()
  await page.goto('/suppliers/SUP-NOPE')
  await expect(page.getByRole('heading', { name: 'Supplier not found' })).toBeVisible()
  await page.goto('/shipments/SHP-NOPE')
  await expect(page.getByRole('heading', { name: 'Shipment not found' })).toBeVisible()

  // The server answers with the standard envelope for 422, 404 and 405.
  const bad = await request.get('/api/alerts/abc')
  expect(bad.status()).toBe(422)
  expect(await bad.json()).toMatchObject({ code: 'validation_error', request_id: expect.any(String), errors: [expect.objectContaining({ loc: ['path', 'alert_id'] })] })
  const missing = await request.get('/api/nope')
  expect(missing.status()).toBe(404)
  expect(await missing.json()).toMatchObject({ detail: expect.any(String), code: expect.any(String), request_id: expect.any(String) })
  const wrongMethod = await request.delete('/api/meta')
  expect(wrongMethod.status()).toBe(405)
  expect(await wrongMethod.json()).toMatchObject({ code: expect.any(String), request_id: expect.any(String) })
  expect((await request.get('/api/health')).status()).toBe(200)
  expect((await request.get('/api/ready')).status()).toBe(200)
})
