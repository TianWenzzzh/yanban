import { assert, capture, isDirectRun, openLibraryDetails, withHarness, writeEvidence } from './harness.mjs'
import { dirname, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..')
let evidenceDir = resolve(root, 'artifacts', process.env.EVAL_CARD_EVIDENCE || '2026-11-28-eval-card-red')

async function openApp(browser, harness, { viewport = { width: 1440, height: 900 }, hash = '' } = {}) {
  const context = await browser.newContext({ viewport, locale: 'zh-CN' })
  context.setDefaultTimeout(6_000)
  const page = await context.newPage()
  const trace = { blocked: [], requestFailures: [], consoleMessages: [] }
  page.on('request', request => { if (!request.url().startsWith(harness.baseUrl)) trace.blocked.push(request.url()) })
  page.on('requestfailed', request => trace.requestFailures.push({ url: request.url(), error: request.failure()?.errorText ?? 'unknown' }))
  page.on('console', message => {
    if (message.type() === 'error' || message.type() === 'warning') trace.consoleMessages.push({ type: message.type(), text: message.text() })
  })
  page.on('pageerror', error => trace.consoleMessages.push({ type: 'pageerror', text: String(error) }))
  await context.route('**/*', route => {
    const url = new URL(route.request().url())
    if (url.hostname === '127.0.0.1' && String(url.port) === String(harness.port)) return route.continue()
    trace.blocked.push(route.request().url())
    return route.abort('blockedbyclient')
  })
  await page.goto(`${harness.baseUrl}/${hash}`, { waitUntil: 'domcontentloaded' })
  return { context, page, trace }
}

async function cardScenario(browser, harness) {
  const { context, page, trace } = await openApp(browser, harness)
  try {
    await page.getByRole('button', { name: /打开示例课题/ }).click()
    await page.locator('.tool-rail [role="tab"][data-tool="matrix"]').click()
    await page.waitForSelector('.matrix__table')
    await page.locator('.matrix__cell').first().click()
    await page.waitForSelector('dialog.drawer')
    const rows = page.locator('.evalcard li')
    assert(await rows.count() >= 10, `evaluation card must list every dimension, got ${await rows.count()}`)
    const unknown = await page.locator('.evalcard__value', { hasText: '未知' }).count()
    assert(unknown >= 6, `sample papers must show unknown rather than invented metrics, got ${unknown}`)
    const journal = page.locator('.evalcard li').filter({ hasText: '期刊 IF/分区/预警/录用率' })
    assert(await journal.count() === 1, 'journal metrics row must exist')
    assert((await journal.innerText()).includes('中科院'), 'journal row must disclose the CAS partition shutdown')
    assert((await journal.innerText()).includes('30.74'), 'journal row must carry the LetPub counter-example')
    assert(await page.locator('.evalcard__prov--unverified').count() >= 6, 'silent sources must render unverified badges, not invented official values')
    await page.locator('.evalcard').scrollIntoViewIfNeeded()
    await capture(page, resolve(evidenceDir, 'eval-card-desktop.png'))
    return { name: 'eval-card: dimensions with provenance and unknown fallback', status: 'PASS', ...trace }
  } finally { await context.close() }
}

async function richScenario(browser, harness) {
  const { context, page, trace } = await openApp(browser, harness)
  try {
    await context.route('**/functions/v1/app/search*', route => route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({
        papers: [{
          id: 'https://openalex.org/W1', title: 'A richly indexed study', abstract: 'We report a randomized controlled trial of agents.',
          authors: ['A. Author'], year: 2024, doi: '10.1/rich', url: 'https://doi.org/10.1/rich',
          source: 'openalex', status: 'unread', exclusionReason: '', retracted: false,
          citedBy: 42, fwci: 1.83, percentile: 0.91, venue: 'Nature Machine Intelligence', issn: '2522-5839',
          type: 'article', oa: true, designs: ['randomized controlled trial'],
          citesByYear: [{ year: 2024, count: 10 }, { year: 2025, count: 32 }],
        }],
        failedSources: [], failureDetails: [], unique_works_total: 1, single_source_evidence: false, missing_sources: [],
      }),
    }))
    await page.fill('#topic-query', 'richly indexed study')
    await page.getByRole('button', { name: '发送', exact: true }).click()
    await openLibraryDetails(page)
    await page.getByRole('button', { name: /逐句精读/ }).first().click()
    await page.waitForSelector('dialog.deepread')
    assert(await page.locator('.evalcard__prov--official').count() >= 4, 'official provenance badges must render for indexed metrics')
    const fwci = page.locator('.evalcard li').filter({ hasText: '领域归一引用影响' })
    assert((await fwci.innerText()).includes('1.83'), 'fwci value must come from the source, not invented')
    assert((await fwci.innerText()).includes('夜更'), 'fwci must disclose its update cadence')
    const venue = page.locator('.evalcard li').filter({ hasText: '发表载体' })
    assert((await venue.innerText()).includes('Nature Machine Intelligence'), 'venue must be retained from OpenAlex')
    return { name: 'eval-card: indexed metrics render with official provenance', status: 'PASS', ...trace }
  } finally { await context.close() }
}

async function noticeGateScenario(browser, harness) {
  const { context, page, trace } = await openApp(browser, harness)
  try {
    await context.route('**/functions/v1/app/search*', route => route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({
        papers: [{
          id: '10.1/notice-paper', title: 'A noticed study', abstract: 'We report an effect with sufficient detail.',
          authors: ['A. Author'], year: 2020, doi: '10.1/notice-paper', url: 'https://doi.org/10.1/notice-paper',
          source: 'crossref', status: 'unread', exclusionReason: '', retractionNotice: '10.1/notice',
        }],
        failedSources: [], failureDetails: [], unique_works_total: 1, single_source_evidence: false, missing_sources: [],
      }),
    }))
    await page.fill('#topic-query', 'noticed study')
    await page.getByRole('button', { name: '发送', exact: true }).click()
    await openLibraryDetails(page)
    await page.locator('.paper__title').first().waitFor()
    const badge = page.locator('.badge--retracted')
    assert(await badge.count() >= 1, 'a retraction notice must surface as a badge')
    assert((await badge.first().innerText()).includes('撤稿'), 'badge must name the retraction')
    const checkbox = page.locator('.paper__pick').first()
    assert(await checkbox.isDisabled(), 'a noticed paper must not be selectable for comparison')
    return { name: 'eval-card: retraction notice gates comparison like retraction', status: 'PASS', ...trace }
  } finally { await context.close() }
}

async function transparencyScenario(browser, harness) {
  const { context, page, trace } = await openApp(browser, harness, { hash: '#/evidence' })
  try {
    const section = page.locator('section[aria-label="评判系统"]')
    assert(await section.count() === 1, 'transparency page must document the evaluation system')
    assert((await section.innerText()).includes('DORA'), 'DORA stance must be disclosed')
    assert((await section.innerText()).includes('2026-09-30'), 'CAS partition shutdown date must be disclosed')
    assert(await section.locator('tbody tr').count() >= 8, 'metric-source table must list every dimension')
    return { name: 'eval-card: transparency page documents metric provenance', status: 'PASS', ...trace }
  } finally { await context.close() }
}

async function mobileScenario(browser, harness) {
  const { context, page, trace } = await openApp(browser, harness, { viewport: { width: 390, height: 844 } })
  try {
    await page.getByRole('button', { name: /打开示例课题/ }).click()
    await page.getByRole('button', { name: /展开工具：切换课题工具栏/ }).click()
    await page.locator('.tool-rail [role="tab"][data-tool="matrix"]').click()
    await page.waitForSelector('.matrix__table')
    await page.locator('.matrix__cell').first().click()
    await page.waitForSelector('dialog.drawer')
    const card = page.locator('.evalcard')
    const box = await card.boundingBox()
    assert(box !== null && box.width <= 390, `evaluation card must fit the mobile drawer: ${JSON.stringify(box)}`)
    await page.locator('.evalcard').scrollIntoViewIfNeeded()
    await capture(page, resolve(evidenceDir, 'eval-card-mobile.png'))
    return { name: 'eval-card: mobile drawer keeps the card readable', status: 'PASS', ...trace }
  } finally { await context.close() }
}

const scenarios = [cardScenario, richScenario, noticeGateScenario, transparencyScenario, mobileScenario]

export async function run(browser, harness) {
  evidenceDir = harness.evidenceDir
  const scenariosOut = []
  const failures = []
  for (const scenario of scenarios) {
    try {
      const result = await scenario(browser, harness)
      scenariosOut.push(result)
      console.log(`PASS  ${result.name}`)
    } catch (error) {
      failures.push({ name: scenario.name, error: String(error?.stack ?? error) })
      console.log(`FAIL  ${scenario.name}`)
    }
  }
  const evidence = { scenarios: scenariosOut, failures }
  await writeEvidence('browser-evidence.json', evidence, evidenceDir)
  if (failures.length > 0) throw new Error(`${failures.length} eval card scenario(s) failed:\n${failures.map(f => f.error).join('\n')}`)
  return evidence
}

if (isDirectRun(import.meta.url)) {
  await withHarness(run, { outputDir: evidenceDir }).then(() => { process.exitCode = 0 }).catch(error => { console.error(error); process.exitCode = 1 })
}