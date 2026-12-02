import { test, expect, type Page } from '@playwright/test'
import AxeBuilder from '@axe-core/playwright'
import architecture from './fixtures/architecture.json' with { type: 'json' }

const report = {
  question: 'Why did the session close?', dataset: 'Zookeeper', final_report: 'Acceptance fixture: session timeout evidence.',
  grounding_verdict: 'grounded', is_grounded: true, verification_reason: 'Supported by fixture evidence.',
  revision_count: 0, relevant_log_count: 2, context_log_count: 1, unsupported_claims: [], missing_evidence: [],
  investigation_id: 7, cache_hit: false, cache_type: 'miss',
}

async function fixtures(page: Page) {
  await page.route('**/health', route => route.fulfill({ json: { status: 'ok' } }))
  await page.route('**/api/v1/**', async route => {
    const path = new URL(route.request().url()).pathname
    const json = path.endsWith('/configuration') ? { model: 'test-model', retrieval_method: 'Hybrid (Dense + BM25 + RRF)', top_k: 5, candidate_k: 100, context_window: 5 }
      : path.endsWith('/evidence') ? { investigation_id: 7, status: 'available', relevant_logs: [{ log_id: 1, message: '<script>literal evidence</script>', timestamp: '2026-11-12T12:00:00Z', level: 'ERROR', component: 'test', source_file: 'fixture.log', line_number: 8, raw_log: 'raw fixture' }], context_logs: [] }
      : path.endsWith('/datasets') ? { datasets: ['Apache', 'Zookeeper'] }
      : path.endsWith('/architecture/decisions') ? architecture
      : path.endsWith('/investigations/7') || route.request().method() === 'POST' ? report
      : { records: [{ ...report, created_at: '2026-11-12T12:00:00Z' }], total: 1, page: 1, page_size: 20 }
    if (path.endsWith('.svg')) return route.fulfill({ contentType: 'image/svg+xml', body: '<svg xmlns="http://www.w3.org/2000/svg" width="600" height="100"><text x="10" y="40">Acceptance workflow fixture</text></svg>' })
    await route.fulfill({ json })
  })
}

async function fillInvestigation(page: Page) {
  await page.goto('/investigate')
  await page.getByLabel('Select dataset').selectOption('Zookeeper')
  await page.getByLabel('Describe the incident').fill(report.question)
}

test.beforeEach(async ({ page }) => { await fixtures(page) })

test('all routes: responsive layout, attribution, accessibility and clean console', async ({ page }, testInfo) => {
  test.setTimeout(90_000)
  const errors: string[] = []
  page.on('pageerror', error => errors.push(error.message))
  page.on('console', message => { if (['error', 'warning'].includes(message.type())) errors.push(message.text()) })
  for (const path of ['/', '/investigate', '/investigations/7', '/datasets', '/history', '/architecture', '/missing']) {
    await page.goto(path)
    await expect(page.locator('h1')).toBeVisible()
    await expect(page.getByRole('status').filter({ hasText: /^Loading/ })).toHaveCount(0)
    await expect(page.locator('footer a', { hasText: 'Loghub' })).toHaveAttribute('href', 'https://github.com/logpai/loghub')
    await expect(page.getByRole('link', { name: 'Settings', exact: true })).toHaveCount(0)
    expect(await page.locator('main').evaluate(el => el.scrollWidth <= el.clientWidth)).toBe(true)
    const results = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21aa']).analyze()
    expect(results.violations).toEqual([])
    await page.screenshot({ path: testInfo.outputPath(`${path.replaceAll('/', '_') || 'overview'}.png`), fullPage: true })
  }
  expect(errors).toEqual([])
})

test('dashboard to submission, pending guard, persisted detail and refresh', async ({ page }) => {
  let posts = 0
  let release!: () => void
  const gate = new Promise<void>(resolve => { release = resolve })
  await page.route('**/api/v1/investigations', async route => {
    if (route.request().method() !== 'POST') return route.fallback()
    posts++
    expect(route.request().postDataJSON()).toEqual({ question: report.question, dataset: report.dataset })
    await gate
    await route.fulfill({ json: report })
  })
  await page.goto('/')
  await page.getByLabel('Select dataset').selectOption('Zookeeper')
  await page.getByLabel('Describe the incident').fill(report.question)
  await page.getByRole('button', { name: 'Investigate', exact: true }).click()
  await page.getByRole('button', { name: 'Run investigation' }).click()
  await expect(page.getByRole('button', { name: 'Investigation in progress' })).toBeDisabled()
  await page.locator('form').dispatchEvent('submit')
  expect(posts).toBe(1)
  release()
  await expect(page).toHaveURL(/\/investigations\/7$/)
  await expect(page.getByText(report.final_report)).toBeVisible()
  await page.reload()
  await expect(page.getByText(report.final_report)).toBeVisible()
})

test('validation and API failures never retry expensive POST automatically', async ({ page }) => {
  await fillInvestigation(page)
  await page.getByLabel('Describe the incident').fill('bad')
  await expect(page.getByRole('button', { name: 'Run investigation' })).toBeDisabled()
  for (const status of [422, 503, 0]) {
    let calls = 0
    await page.route('**/api/v1/investigations', async route => {
      calls++
      if (!status) return route.abort('failed')
      await route.fulfill({ status, json: { error: { code: 'TEST', message: 'Fixture failure', details: null } } })
    })
    await page.getByLabel('Describe the incident').fill(report.question)
    await page.getByRole('button', { name: 'Run investigation' }).click()
    await expect(page.getByRole('alert')).toContainText(status === 422 ? 'five characters' : status === 503 ? 'Please wait' : 'may still be processing')
    expect(calls).toBe(1)
    await page.unroute('**/api/v1/investigations')
  }
})

test('detail 404 and invalid ID; dataset empty and network retry states', async ({ page }) => {
  await page.route('**/api/v1/investigations/99', route => route.fulfill({ status: 404, json: {} }))
  await page.goto('/investigations/99')
  await expect(page.getByRole('heading', { name: 'Investigation not found' })).toBeVisible()
  await page.goto('/investigations/invalid')
  await expect(page.getByText('Invalid investigation ID')).toBeVisible()
  await page.route('**/api/v1/datasets', route => route.fulfill({ json: { datasets: [] } }))
  await page.goto('/datasets')
  await expect(page.getByText(/No datasets/i).first()).toBeVisible()
  await page.route('**/api/v1/datasets', route => route.abort())
  await page.reload()
  await expect(page.getByRole('button', { name: 'Retry', exact: true })).toBeVisible()
})

test('history filters and view; source URLs; keyboard tabs and navigation', async ({ page }, testInfo) => {
  await page.goto('/history')
  await page.getByLabel('Search investigations').fill('session')
  await page.getByRole('button', { name: 'Search', exact: true }).click()
  await page.getByLabel('Filter by dataset').selectOption('Zookeeper')
  await page.getByLabel('Filter by grounding status').selectOption('grounded')
  await expect(page).toHaveURL(/status=grounded/)
  await expect(page).toHaveURL(/search=session/)
  await page.getByRole('link', { name: 'View investigation 7' }).click()
  await expect(page.getByText(report.final_report)).toBeVisible()
  await page.goto('/datasets')
  await expect(page.getByRole('link', { name: 'View original source for Zookeeper' })).toHaveAttribute('href', 'https://github.com/logpai/loghub/tree/master/Zookeeper')
  await page.goto('/architecture')
  const overview = page.getByRole('tab', { name: 'Architecture Overview' })
  await overview.focus()
  await page.keyboard.press('ArrowRight')
  await expect(page.getByRole('tab', { name: 'Design Decisions' })).toBeFocused()
  await expect(page.getByRole('tab', { name: 'Design Decisions' })).toHaveAttribute('aria-selected', 'true')
  const decision = architecture.sections[0].decisions[0]
  await expect(page.getByRole('tabpanel', { name: 'Design Decisions' }).getByText(`${decision.decision} ${decision.reason}`, { exact: true })).toBeVisible()
  await expect(page.getByRole('heading', { name: /^(Pros|Cons|Alternatives)$/ })).toHaveCount(0)
  await expect(page.getByText(decision.references[0].path, { exact: false })).toHaveCount(0)
  if (testInfo.project.name === '390px') {
    const open = page.getByRole('button', { name: 'Open navigation' })
    await open.focus()
    await page.keyboard.press('Enter')
    await expect(page.getByRole('dialog')).toBeVisible()
    await page.keyboard.press('Escape')
    await expect(page.getByRole('dialog')).not.toBeVisible()
    await expect(open).toBeFocused()
  } else {
    await page.getByRole('button', { name: 'Collapse sidebar' }).click()
    await expect(page.getByRole('link', { name: 'Overview', exact: true })).toBeVisible()
  }
})

test('leaving a pending investigation never navigates on its late response', async ({ page }) => {
  let release!: () => void
  const gate = new Promise<void>(resolve => { release = resolve })
  let finished!: () => void
  const done = new Promise<void>(resolve => { finished = resolve })
  await page.route('**/api/v1/investigations', async route => {
    await gate
    await route.fulfill({ json: report })
    finished()
  })
  await fillInvestigation(page)
  await page.getByRole('button', { name: 'Run investigation' }).click()
  await expect(page.getByRole('button', { name: 'Investigation in progress' })).toBeDisabled()
  if (await page.getByRole('button', { name: 'Open navigation' }).isVisible()) {
    await page.getByRole('button', { name: 'Open navigation' }).click()
  }
  await page.getByRole('link', { name: 'Datasets', exact: true }).filter({ visible: true }).click()
  await expect(page.getByRole('heading', { name: 'Datasets', exact: true })).toBeVisible()
  release()
  await done
  await expect(page.getByRole('heading', { name: 'Datasets', exact: true })).toBeVisible()
  await expect(page).toHaveURL(/\/datasets$/)
})


test('overview uses server totals and recent reports, with empty and retry states', async ({ page }) => {
  let empty = false
  let unavailable = false
  await page.route('**/api/v1/investigations?**', route => {
    const params = new URL(route.request().url()).searchParams
    if (unavailable) return route.fulfill({ status: 503, json: {} })
    expect(params.get('sort_by')).toBe('created_at')
    expect(params.get('order')).toBe('desc')
    return route.fulfill({ json: {
      records: empty ? [] : [{ ...report, created_at: '2026-11-12T12:00:00Z' }],
      total: empty ? 0 : params.get('status') === 'grounded' ? 30 : 40,
      page: 1, page_size: Number(params.get('page_size')),
    } })
  })
  await page.goto('/')
  const metrics = page.getByRole('region', { name: 'Summary metrics' })
  await expect(metrics.getByText('40', { exact: true })).toBeVisible()
  await expect(metrics.getByText('30', { exact: true })).toBeVisible()
  await expect(metrics.getByText('75.0%', { exact: true })).toBeVisible()
  await expect(page.getByText('API is healthy.', { exact: true })).toBeVisible()
  await page.getByRole('link', { name: report.question, exact: true }).click()
  await expect(page).toHaveURL(/\/investigations\/7$/)
  empty = true
  await page.goto('/')
  await expect(page.getByText('No investigations yet', { exact: true })).toBeVisible()
  await expect(metrics.getByText('—', { exact: true })).toBeVisible()
  unavailable = true
  await page.reload()
  await expect(page.getByText('Unable to load recent investigations')).toBeVisible()
  await expect(metrics.getByText('Unavailable', { exact: true })).toHaveCount(3)
  unavailable = false
  await page.getByRole('button', { name: 'Retry recent investigations' }).click()
  await page.getByRole('button', { name: 'Retry grounding metrics' }).click()
  await expect(page.getByText('No investigations yet', { exact: true })).toBeVisible()
  await expect(metrics.getByText('Unavailable', { exact: true })).toHaveCount(0)
})


test('configuration and persisted evidence render with historical and error states', async ({ page }) => {
  await page.goto('/investigate')
  await expect(page.getByText('test-model', { exact: true })).toBeVisible()
  await page.goto('/investigations/7')
  await expect(page.getByText('<script>literal evidence</script>', { exact: true })).toBeVisible()
  await expect(page.getByText('fixture.log : line 8', { exact: true })).toBeVisible()
  await page.reload()
  await expect(page.getByText('<script>literal evidence</script>', { exact: true })).toBeVisible()
  await page.route('**/investigations/7/evidence', route => route.fulfill({ json: { investigation_id: 7, status: 'not_recorded', relevant_logs: [], context_logs: [] } }))
  await page.reload()
  await expect(page.getByText(/Supporting log details were not saved/)).toBeVisible()
  await page.route('**/investigations/7/evidence', route => route.fulfill({ status: 503, json: {} }))
  await page.reload()
  await expect(page.getByRole('button', { name: 'Retry evidence' })).toBeVisible()
  await expect(page.getByText(report.final_report)).toBeVisible()
})
