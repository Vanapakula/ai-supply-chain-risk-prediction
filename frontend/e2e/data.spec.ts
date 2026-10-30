import path from 'node:path'
import { expect, test } from '@playwright/test'
import { resetDemo, setPersona, startAs, waitForContent } from './helpers'

// Mutating spec: signals, outage, CSV import. Ends with the Reset button; afterAll resets again
// through the API so later specs never see this spec's imports or outage state.
test.afterAll(async ({ request }) => {
  await resetDemo(request)
})

const SAMPLES = path.resolve(process.cwd(), '../backend/data/samples')
const DEGRADED = 'External signals degraded — using offline fixtures.'

test('viewer: data controls are read-only', async ({ page }) => {
  await page.goto('/data')
  await waitForContent(page)
  await expect(page.getByRole('button', { name: 'Refresh signals' })).toBeDisabled()
  await expect(page.getByText('Choose a persona to refresh signals.')).toBeVisible()
  await expect(page.getByRole('button', { name: 'Upload and validate' })).toBeDisabled()
  await expect(page.getByRole('button', { name: 'Reset demo data' })).toHaveCount(0)
  await expect(page.getByRole('region', { name: 'Demo data' })).toContainText('Active dataset: Synthetic seed')
})

test('signals: refresh, simulated outage on/off with graceful degradation', async ({ page }) => {
  await startAs(page, 'analyst')
  await page.goto('/data')
  await waitForContent(page)
  await page.getByRole('button', { name: 'Refresh signals' }).click()
  await expect(page.getByRole('status').filter({ hasText: /Signals refreshed: \d+ events \(healthy\)/ })).toBeVisible()
  await expect(page.getByRole('button', { name: 'Simulate external outage' })).toHaveCount(0)

  await setPersona(page, 'demo_admin')
  await page.getByRole('button', { name: 'Simulate external outage' }).click()
  await expect(page.getByText('Simulated outage ON: the app now uses offline fixtures.')).toBeVisible()
  await expect(page.getByText(DEGRADED)).toBeVisible()
  await page.getByRole('button', { name: 'Refresh signals' }).click()
  await expect(page.getByText(/fallback to fixtures/)).toBeVisible()
  const facts = page.getByRole('region', { name: 'External signals' })
  await expect(facts).toContainText('Fallback active')
  await expect(facts).toContainText('degraded')

  // The rest of the app keeps working from the last good data.
  await page.getByRole('navigation', { name: 'Main' }).getByRole('link', { name: 'Dashboard' }).click()
  await waitForContent(page)
  await expect(page.getByText(DEGRADED)).toBeVisible()
  await expect(page.locator('.kpi').first()).toBeVisible()
  await page.getByRole('navigation', { name: 'Main' }).getByRole('link', { name: 'Data & signals' }).click()
  await waitForContent(page)
  await page.getByRole('button', { name: 'End simulated outage' }).click()
  await expect(page.getByText('Simulated outage OFF: external signals healthy.')).toBeVisible()
  await expect(page.getByText(DEGRADED)).toHaveCount(0)
})

test('CSV import: malformed rows are rejected with reasons, valid rows import and re-score, then Reset restores the demo', async ({ page }) => {
  await startAs(page, 'analyst')
  await page.goto('/data')
  await waitForContent(page)
  const upload = page.getByRole('region', { name: 'Import shipments from CSV' })
  const summary = upload.getByRole('status')

  // Confirmation is required before anything is sent.
  await upload.getByLabel('Shipment CSV file').setInputFiles(path.join(SAMPLES, 'shipments_malformed_sample.csv'))
  await upload.getByRole('button', { name: 'Upload and validate' }).click()
  await expect(upload.getByRole('alert')).toContainText('Confirm that the file contains only synthetic')

  await upload.getByLabel(/I confirm this file contains only synthetic/).check()
  await upload.getByRole('button', { name: 'Upload and validate' }).click()
  await expect(summary).toContainText(/1 accepted,\s*6 rejected of 7 rows/)
  const errors = upload.getByRole('table', { name: 'Row-level validation errors' })
  await expect(errors).toContainText('Unknown supplier_id.')
  await expect(errors).toContainText('Duplicate shipment_id within this file.')
  await expect(upload.getByRole('link', { name: /Download error report/ })).toHaveAttribute('href', /\/api\/imports\/.+\/errors\.csv$/)

  // Valid file: a dry run first (nothing saved), then the real import.
  await upload.getByLabel('Shipment CSV file').setInputFiles(path.join(SAMPLES, 'shipments_valid_sample.csv'))
  await upload.getByLabel('Dry run (validate only, do not save)').check()
  await upload.getByRole('button', { name: 'Upload and validate' }).click()
  await expect(summary).toContainText(/Dry run completed:\s*5 accepted, 0 rejected of 5 rows\.$/)
  await upload.getByLabel('Dry run (validate only, do not save)').uncheck()
  await upload.getByRole('button', { name: 'Upload and validate' }).click()
  await expect(summary).toContainText(/Import completed:\s*5 accepted, 0 rejected of 5 rows · risk re-scored\./)
  await expect(upload.getByRole('table', { name: 'Row-level validation errors' })).toHaveCount(0)

  await page.goto('/shipments?status=all&search=IMP-V')
  await waitForContent(page)
  const rows = page.getByRole('region', { name: 'Shipments', exact: true }).locator('tbody tr')
  await expect(rows).toHaveCount(5)
  await expect(rows.first().getByText('imported')).toBeVisible()

  // Reset as demo admin (confirm dialog) removes the imports again.
  await page.goto('/data')
  await waitForContent(page)
  await setPersona(page, 'demo_admin')
  page.once('dialog', (dialog) => void dialog.accept())
  await page.getByRole('button', { name: 'Reset demo data' }).click()
  await expect(page.getByText(/Demo reset in [\d.]+s: \d+ suppliers, \d+ shipments, \d+ alerts, model v/)).toBeVisible({ timeout: 30_000 })
  await page.goto('/shipments?status=all&search=IMP-V')
  await waitForContent(page)
  await expect(page.getByText('No shipments match these filters.')).toBeVisible()
})
