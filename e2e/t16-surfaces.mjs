/** T16 surfaces: transparency route, three frozen presets (zero compare), derived dashboard. */
import { activateTool, assert, createProject, isDirectRun, openToolCards, withHarness, writeEvidence } from './harness.mjs'
import { dirname, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import transparency from '../src/demo/transparency.json' with { type: 'json' }

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..')
const evidenceDir = resolve(root, 'artifacts', process.env.T16_EVIDENCE || '2026-11-14-t16-red')
const SEARCH_ROUTE = /\/functions\/v1\/app\/search(?:\?.*)?$/
const COMPARE_ROUTE = /\/functions\/v1\/app\/compare(?:\?.*)?$/
const sleep = ms => new Promise(done => setTimeout(done, ms))

function watch(page, bag) {
  page.on('console', m => { if (m.type() === 'error') bag.consoleMessages.push({ type: m.type(), text: m.text() }) })
  page.on('pageerror', e => bag.consoleMessages.push({ type: 'pageerror', text: String(e.message ?? e) }))
}

export async function run(browser, harness) {
  const scenarios = []
  const failures = []
  async function check(name, fn, bag, counts) {
    try {
      await fn()
      scenarios.push({ name, status: 'PASS', ...counts, consoleMessages: bag.consoleMessages, requestFailures: [], declaredResourceErrors: [] })
      console.log(`[t16] PASS ${name}`)
    } catch (error) {
      const message = error instanceof Error ? error.message : String(error)
      failures.push({ name, error: message })
      scenarios.push({ name, status: 'FAIL', ...counts, consoleMessages: bag.consoleMessages, requestFailures: [], declaredResourceErrors: [], failed: true })
      console.log(`[t16] FAIL ${name}: ${message}`)
    }
  }

  const bag = { consoleMessages: [] }
  const counts = { searchCalls: 0, compareCalls: 0 }
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 } })
  watch(page, bag)
  await page.route(SEARCH_ROUTE, route => { counts.searchCalls += 1; return route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ papers: [], failedSources: [] }) }) })
  await page.route(COMPARE_ROUTE, route => { counts.compareCalls += 1; return route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ requestId: 'x', matrix: { columns: [], rows: [], filled: 0, total: 0, unknown: 0 } }) }) })

  await check('T16a transparency route shows full table + limitations with zero requests', async () => {
    await page.goto(`${harness.baseUrl}/#/evidence`)
    await page.waitForSelector('.transparency')
    assert((await page.locator('.transparency h1').innerText()).includes('透明页'), 'no transparency h1')
    assert(await page.locator('section[aria-label="填格率全表"] .transparency__table tbody tr').count() === transparency.fillRateTable.length, 'fill-rate table is not the complete payload')
    assert(JSON.stringify(await page.locator('section[aria-label="填格率全表"] .transparency__table tbody code').allTextContents()) === JSON.stringify(transparency.fillRateTable.map(row => row.evidencePath)), 'table evidence paths differ from payload')
    const text = await page.locator('.transparency').innerText()
    const expectedRange = `${(transparency.fillRateRange.minRate * 100).toFixed(1)}%–${(transparency.fillRateRange.maxRate * 100).toFixed(1)}%`
    assert(text.includes(`${transparency.fillRateRange.measuredRounds} 次`) && text.includes(expectedRange), 'derived real-comparison range missing')
    assert(!text.includes('3–6/16'), 'stale historical range survived')
    assert(await page.locator('.transparency ul li').count() >= 3, 'limitations list too short')
    await page.setViewportSize({ width: 390, height: 844 })
    const overflow = await page.locator('section[aria-label="填格率全表"] .transparency__table-wrap').evaluate(element => ({ scroll: element.scrollWidth, client: element.clientWidth }))
    assert(overflow.scroll > overflow.client, 'wide evidence table is not contained in a horizontal scroller')
    await page.setViewportSize({ width: 1440, height: 900 })
    assert(counts.compareCalls === 0 && counts.searchCalls === 0, 'transparency page issued requests')
  }, bag, counts)

  await check('T16b three presets load frozen matrices with zero compare', async () => {
    await page.goto(`${harness.baseUrl}/`)
    await openToolCards(page, 'matrix')
    for (const label of ['推理 agents', '跨学科迁移', '撤稿警示']) {
      await createProject(page)
      await page.getByRole('button', { name: label, exact: true }).click()
      await page.waitForSelector('.matrix__table')
      assert((await page.locator('.badge--mode').innerText()).includes('冻结示例'), `${label} not labelled frozen`)
    }
    assert(counts.compareCalls === 0, 'a preset issued a compare request')
  }, bag, counts)

  await check('T16b2 retraction preset badges and blocks the retracted paper', async () => {
    await createProject(page)
    await page.getByRole('button', { name: '撤稿警示', exact: true }).click()
    await page.waitForSelector('.matrix__table')
    assert(await page.locator('.badge--retracted').count() >= 1, 'no retracted badge')
    const retractedCheckbox = page.locator('.matrix__option input[disabled]')
    assert(await retractedCheckbox.count() >= 1, 'retracted paper not disabled in selector')
  }, bag, counts)

  await check('T16c dashboard derives counts from state', async () => {
    await createProject(page)
    await page.getByRole('button', { name: '推理 agents', exact: true }).click()
    await page.waitForSelector('.matrix__table')
    await activateTool(page, 'dashboard')
    await page.waitForSelector('.dash')
    const meta = await page.locator('.dash__meta').innerText()
    const paperCount = await page.locator('.matrix__options li').count()
    assert(meta.includes(`论文 ${paperCount} 篇`), `dashboard meta ${meta} != paper count ${paperCount}`)
    assert(await page.locator('.dash__row').count() >= 1, 'no source bars')
  }, bag, counts)

  await check('T16d dashboard follows a real UI state change', async () => {
    await createProject(page)
    await page.getByRole('button', { name: '推理 agents', exact: true }).click()
    // Only the active panel is visible: re-activate the matrix tab before waiting for its table.
    await activateTool(page, 'matrix')
    await page.waitForSelector('.matrix__table')
    await activateTool(page, 'dashboard')
    await page.waitForSelector('.dash')
    const first = await page.locator('.dash__meta').innerText()
    const firstRate = /填格 (\d+)\/(\d+)/.exec(first)
    assert(firstRate !== null, `dashboard meta must carry the fill counters: ${first}`)

    // A real UI state change: load another frozen preset, then read the dashboard again.
    await createProject(page)
    await page.getByRole('button', { name: '跨学科迁移', exact: true }).click()
    await activateTool(page, 'matrix')
    await page.waitForSelector('.matrix__table')
    await activateTool(page, 'dashboard')
    await page.waitForSelector('.dash')
    const second = await page.locator('.dash__meta').innerText()
    const secondRate = /填格 (\d+)\/(\d+)/.exec(second)
    assert(secondRate !== null, `dashboard meta must carry the fill counters after the change: ${second}`)
    assert(`${secondRate[1]}/${secondRate[2]}` !== `${firstRate[1]}/${firstRate[2]}`,
      `the dashboard must follow the new project state, still ${secondRate[1]}/${secondRate[2]}`)
    const rows = await page.locator('.dash__row').count()
    assert(rows >= 1, 'the dashboard lost its source bars after the state change')
  }, bag, counts)

  await page.close()
  await writeEvidence('browser-evidence.json', { suite: 't16-surfaces', scenarios, failures }, harness.evidenceDir)
  console.log(`[t16] ${scenarios.length - failures.length}/${scenarios.length} passed`)
  if (failures.length > 0) throw new Error(`t16 failures: ${failures.map(f => f.name).join(', ')}`)
}

if (isDirectRun(import.meta.url)) {
  withHarness(run, { outputDir: evidenceDir }).catch(error => { console.error(error); process.exitCode = 1 })
}