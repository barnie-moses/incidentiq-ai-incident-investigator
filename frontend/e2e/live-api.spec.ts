import { test, expect } from '@playwright/test'

// Opt-in read-only checks against the actual backend through Vite's proxy.
test.skip(process.env.LIVE_API !== '1', 'Requires a running backend and ingested datasets')
test('live datasets and configuration load through the frontend origin', async ({ page, request }) => {
  const response = await request.get('/api/v1/datasets')
  expect(response.ok()).toBeTruthy()
  const { datasets } = await response.json() as { datasets: string[] }
  expect(datasets.length).toBeGreaterThan(0)
  await page.goto('/')
  await expect(page.getByLabel('Select dataset')).toBeEnabled()
  await expect(page.getByLabel('Select dataset').locator('option')).toHaveCount(datasets.length + 1)
  await page.getByLabel('Select dataset').selectOption(datasets[0])
  await expect(page.getByLabel('Select dataset')).toHaveValue(datasets[0])
  await page.goto('/investigate')
  const configuration = await (await request.get('/api/v1/configuration')).json() as { model: string }
  await expect(page.getByText(configuration.model, { exact: true })).toBeVisible()
})
