import { expect, test } from '@playwright/test'
import { setPersona, waitForContent } from './helpers'

// T-E2E-01: demo critical path (DEMO_SCRIPT steps 2–8).
test('triage Northwind: explain the risk, escalate, then record a mitigation plan', async ({ page }) => {
  await page.goto('/')
  await expect(page.getByRole('heading', { name: 'Risk overview' })).toBeVisible()
  await waitForContent(page)

  await page.getByRole('navigation', { name: 'Main' }).getByRole('link', { name: 'Suppliers' }).click()
  await waitForContent(page)
  await page.getByRole('link', { name: 'Northwind Components' }).first().click()
  await expect(page).toHaveURL(/\/suppliers\/SUP-007$/)
  await waitForContent(page)

  await expect(page.getByRole('heading', { level: 1 })).toContainText('Northwind Components')
  await expect(page.getByRole('img', { name: /Critical risk/ }).first()).toBeVisible()
  await expect(page.getByRole('heading', { name: 'Top contributing factors' })).toBeVisible()
  await expect(page.getByText(/Severe terminal congestion at Shanghai-area ports/).first()).toBeVisible()
  await expect(page.getByText(/Reefer reading 11\.4 °C/).first()).toBeVisible()
  await expect(page.getByRole('region', { name: 'Upstream suppliers' }).getByRole('link', { name: 'Harbor Polymer Works' })).toBeVisible()

  await page.getByRole('link', { name: 'Northwind Components: critical supplier delay risk' }).first().click()
  await expect(page).toHaveURL(/\/alerts\/\d+$/)
  await waitForContent(page)
  await expect(page.getByText(/Read-only for Viewer/)).toBeVisible()

  await setPersona(page, 'planner')
  const review = page.getByRole('region', { name: 'Human review' })
  await review.getByRole('radio', { name: /Escalate/ }).check()
  await review.getByLabel('Status').selectOption('in_review')
  await review.getByLabel('Owner').selectOption('risk_manager')
  await review.getByLabel(/Note/).fill('Port congestion plus reefer excursion; escalating to the risk manager.')
  await review.getByRole('button', { name: 'Save review' }).click()
  await expect(page.getByText('Saved. Your decision is recorded in the audit history below.')).toBeVisible()
  const audit = page.getByRole('region', { name: 'Audit history' })
  await expect(audit.getByText('alert.updated')).toBeVisible()
  await expect(audit.getByText('alert.note_added')).toBeVisible()

  await setPersona(page, 'risk_manager')
  await waitForContent(page)
  await review.getByRole('radio', { name: /Mitigate/ }).check()
  await review.getByRole('button', { name: 'Save review' }).click()
  await expect(review.getByRole('alert')).toContainText('Describe the mitigation plan')
  await review.getByLabel(/Note/).fill('Plan: confirm alternate air capacity with the supplier and review buffer stock. Recorded only.')
  await review.getByRole('button', { name: 'Save review' }).click()
  await expect(page.getByText('Saved. Your decision is recorded in the audit history below.')).toBeVisible()
  await expect(audit.getByText('alert.updated')).toHaveCount(2)
  await expect(page.getByRole('region', { name: 'Notes' })).toContainText('Recorded only.')
})
