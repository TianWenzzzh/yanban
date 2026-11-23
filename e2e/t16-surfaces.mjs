/** T16 surfaces: transparency route, three frozen presets (zero compare), derived dashboard. */
import { assert, isDirectRun, withHarness, writeEvidence } from './harness.mjs'
import { dirname, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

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
      scenarios.push({ name, ...counts, consoleMessages: bag.consoleMessages, requestFailures: [], declaredResourceErrors: [] })
      console.log(`[t16] PASS ${name}`)
    } catch (error) {
      const message = error instanceof Error ? error.message : String(error)
      failures.push({ name, error: message })
      scenarios.push({ name, ...counts, consoleMessages: bag.consoleMessages, requestFailures: [], declaredResourceErrors: [], failed: true })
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
    assert(await page.locator('.transparency__table tbody tr').count() >= 1, 'fill-rate table empty')
    assert(await page.locator('.transparency ul li').count() >= 3, 'limitations list too short')
    assert(counts.compareCalls === 0 && counts.searchCalls === 0, 'transparency page issued requests')
  }, bag, counts)

  await check('T16b three presets load frozen matrices with zero compare', async () => {
    await page.goto(`${harness.baseUrl}/`)
    for (const label of ['推理 agents', '跨学科迁移', '撤稿警示']) {
      await page.getByRole('button', { name: label, exact: true }).click()
      await page.waitForSelector('.matrix__table')
      assert((await page.locator('.badge--mode').innerText()).includes('冻结示例'), `${label} not labelled frozen`)
    }
    assert(counts.compareCalls === 0, 'a preset issued a compare request')
  }, bag, counts)

  await check('T16b2 retraction preset badges and blocks the retracted paper', async () => {
    await page.getByRole('button', { name: '撤稿警示', exact: true }).click()
    await page.waitForSelector('.matrix__table')
    assert(await page.locator('.badge--retracted').count() >= 1, 'no retracted badge')
    const retractedCheckbox = page.locator('.matrix__option input[disabled]')
    assert(await retractedCheckbox.count() >= 1, 'retracted paper not disabled in selector')
  }, bag, counts)

  await check('T16c dashboard derives counts from state', async () => {
    await page.getByRole('button', { name: '推理 agents', exact: true }).click()
    await page.waitForSelector('.matrix__table')
    await page.getByRole('button', { name: '课题看板' }).click()
    await page.waitForSelector('.dash')
    const meta = await page.locator('.dash__meta').innerText()
    const paperCount = await page.locator('.matrix__options li').count()
    assert(meta.includes(`论文 ${paperCount} 篇`), `dashboard meta ${meta} != paper count ${paperCount}`)
    assert(await page.locator('.dash__row').count() >= 1, 'no source bars')
  }, bag, counts)

  await page.close()
  await writeEvidence('browser-evidence.json', { suite: 't16-surfaces', scenarios, failures }, harness.evidenceDir)
  console.log(`[t16] ${scenarios.length - failures.length}/${scenarios.length} passed`)
  if (failures.length > 0) throw new Error(`t16 failures: ${failures.map(f => f.name).join(', ')}`)
}

if (isDirectRun(import.meta.url)) {
  withHarness(run, { outputDir: evidenceDir }).catch(error => { console.error(error); process.exitCode = 1 })
}