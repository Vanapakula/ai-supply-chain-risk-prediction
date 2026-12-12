import { expect, test, type Page } from '@playwright/test'
import { demoIds, resetDemo, setPersona, waitForContent } from './helpers'

// Mutating spec: the human review workflow. afterAll restores the deterministic demo state.
test.afterAll(async ({ request }) => {
  await resetDemo(request)
})

const SAVED = 'Saved. Your decision is recorded in the audit history below.'

async function fact(page: Page, label: string) {
  return page.locator('.facts > div').filter({ has: page.getByRole('term').filter({ hasText: new RegExp(`^${label}$`) }) }).getByRole('definition')
}

test('viewer and demo admin see the alert read-only', async ({ page, request }) => {
  const { alertId } = await demoIds(request)
  await page.goto(`/alerts/${alertId}`)
  await waitForContent(page)
  const review = page.getByRole('region', { name: 'Human review' })
  await expect(review.getByText(/Read-only for Viewer/)).toBeVisible()
  await expect(page.getByRole('button', { name: 'Save review' })).toHaveCount(0)
  await expect(page.getByRole('button', { name: 'Add note' })).toHaveCount(0)

  await setPersona(page, 'demo_admin')
  await waitForContent(page)
  await expect(review.getByText(/Read-only for Demo admin/)).toBeVisible()
  await expect(page.getByRole('radio')).toHaveCount(0)
  await expect(page.getByRole('button', { name: 'Add note' })).toHaveCount(0)
})

// T-E2E-01: demo critical path (DEMO_SCRIPT steps 2–8).
test('triage Northwind: explain, escalate as planner, mitigate as risk manager, add a note, audit it', async ({ page }) => {
  await page.goto('/')
  await waitForContent(page)
  await page.getByRole('navigation', { name: 'Main' }).getByRole('link', { name: 'Suppliers' }).click()
  await waitForContent(page)
  await page.getByRole('link', { name: 'Northwind Components' }).first().click()
  await expect(page).toHaveURL(/\/suppliers\/SUP-007$/)
  await waitForContent(page)
  await expect(page.getByRole('heading', { name: 'Top contributing factors' })).toBeVisible()
  await page.getByRole('link', { name: 'Northwind Components: critical supplier delay risk' }).first().click()
  await expect(page).toHaveURL(/\/alerts\/\d+$/)
  await waitForContent(page)
  await expect(page.getByRole('main')).toBeFocused()

  // Planner escalates and hands the alert to the risk manager.
  await setPersona(page, 'planner')
  await waitForContent(page)
  const review = page.getByRole('region', { name: 'Human review' })
  await expect(review.getByRole('radio', { name: /Mitigate/ })).toBeVisible()
  await review.getByRole('radio', { name: /Escalate/ }).check()
  // Escalated alerts are closed by the risk manager only — the form does not offer it.
  await expect(review.getByLabel('Status').locator('option')).toHaveText(['Open (current)', 'In Review'])
  await review.getByLabel('Status').selectOption('in_review')
  await review.getByLabel('Owner').selectOption('risk_manager')
  await review.getByLabel(/Note/).fill('Port congestion plus reefer excursion; escalating to the risk manager.')
  await review.getByRole('button', { name: 'Save review' }).click()
  await expect(page.getByText(SAVED)).toBeVisible()
  await expect(await fact(page, 'Human decision')).toHaveText('escalate')
  await expect(await fact(page, 'Status')).toHaveText('In Review')
  await expect(await fact(page, 'Owner')).toHaveText('Risk manager')
  await expect(await fact(page, 'Version')).toHaveText('2')
  const audit = page.getByRole('region', { name: 'Audit history' })
  await expect(audit.getByText('alert.updated')).toHaveCount(1)
  await expect(audit.getByText('alert.note_added')).toHaveCount(1)
  await expect(audit).toContainText('status: open → in_review')
  // The server now lists no response choices for the planner, and no closing transitions.
  await expect(review.getByRole('radio')).toHaveCount(0)
  await expect(review.getByText(/Only a risk manager can change the response/)).toBeVisible()
  await expect(review.getByLabel('Status').locator('option')).toHaveText(['In Review (current)', 'Open'])

  // Switching persona refetches: no stale "Saved" message for the risk manager (H2).
  await setPersona(page, 'risk_manager')
  await waitForContent(page)
  await expect(review.getByRole('radio', { name: /Mitigate/ })).toBeVisible()
  await expect(page.getByText(SAVED)).toHaveCount(0)
  await review.getByRole('radio', { name: /Mitigate/ }).check()
  await review.getByRole('button', { name: 'Save review' }).click()
  await expect(review.getByRole('alert')).toContainText('Describe the mitigation plan')
  await review.getByLabel(/Note/).fill('Plan: confirm alternate air capacity with the supplier and review buffer stock. Recorded only.')
  await review.getByRole('button', { name: 'Save review' }).click()
  // The real saved state, not just a message: decision, version and audit all changed.
  await expect(page.getByText(SAVED)).toBeVisible()
  await expect(await fact(page, 'Human decision')).toHaveText('mitigate')
  await expect(await fact(page, 'Version')).toHaveText('3')
  await expect(audit.getByText('alert.updated')).toHaveCount(2)
  await expect(audit).toContainText('action: escalate → mitigate')
  const notes = page.getByRole('region', { name: 'Notes' })
  await expect(notes).toContainText('Recorded only.')
  await expect(notes).toContainText('Risk manager ·')

  // A stand-alone note (POST /api/alerts/{id}/notes).
  await notes.getByLabel('Add a note').fill('Supplier confirmed air capacity for next week.')
  await notes.getByRole('button', { name: 'Add note' }).click()
  await expect(page.getByText('Note added. It is recorded in the notes and audit history.')).toBeVisible()
  await expect(page.getByText(SAVED)).toHaveCount(0)
  await expect(notes.getByText('Supplier confirmed air capacity for next week.')).toBeVisible()
  await expect(notes.getByLabel('Add a note')).toHaveValue('')
  await expect(audit.getByText('alert.note_added')).toHaveCount(3)
  await expect(await fact(page, 'Version')).toHaveText('4')

  // The queue and the audit log reflect the human decisions.
  await page.getByRole('navigation', { name: 'Main' }).getByRole('link', { name: 'Alerts' }).click()
  await waitForContent(page)
  const row = page.getByRole('row').filter({ has: page.getByRole('link', { name: 'Northwind Components: critical supplier delay risk' }) })
  await expect(row).toContainText('mitigate')
  await expect(row).toContainText('In Review')
  await expect(row).toContainText('Risk manager')
  await page.getByRole('navigation', { name: 'Main' }).getByRole('link', { name: 'Audit' }).click()
  await waitForContent(page)
  await page.getByLabel('Actor').selectOption('planner')
  await page.getByLabel('Action').selectOption('alert.')
  await waitForContent(page)
  const auditRows = page.getByRole('region', { name: 'Audit events' }).locator('tbody tr')
  await expect(auditRows).toHaveCount(2)
  await expect(auditRows.filter({ hasText: 'alert.updated' })).toHaveCount(1)
  await expect(auditRows.filter({ hasText: 'alert.note_added' })).toHaveCount(1)
})
