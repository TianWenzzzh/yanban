/**
 * B0 agent-flow suite: T07 trace panel + abort, T09 draft resume, T10 keyboard/reading mode,
 * T11 failure attribution, plus the T01 merge window and the single-storage-entry invariant.
 * RED-first against the build that precedes these features.
 */
import { assert, isDirectRun, withHarness, writeEvidence } from './harness.mjs'
import { dirname, join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..')
const evidenceDir = resolve(root, 'artifacts', process.env.AGENTFLOW_EVIDENCE || '2026-11-14-agent-flow-red')
const SEARCH_ROUTE = /\/functions\/v1\/app\/search(?:\?.*)?$/
const COMPARE_ROUTE = /\/functions\/v1\/app\/compare(?:\?.*)?$/
const sleep = ms => new Promise(done => setTimeout(done, ms))

const P = (id, abstract) => ({
  id, title: `Paper ${id} on reasoning agents`, abstract, authors: ['A. Author'], year: 2024,
  doi: `10.1234/${id}`, url: `https://example.test/${id}`, source: 'crossref', status: 'unread', exclusionReason: '',
})
const PAPERS = [
  P('a', 'We search over reasoning branches and keep the promising ones; success rises by 15 points.'),
  P('b', 'Agents store reflections and retry; the pass rate reaches 91 percent.'),
  P('c', 'Sparse tool traces are replayed to decide the next call.'),
]
const okSearch = { status: 200, contentType: 'application/json; charset=utf-8', body: JSON.stringify({ papers: PAPERS, failedSources: [] }) }

/** The compare reply must echo the caller's requestId and use the server matrix shape. */
function compareReply(body, fillFirst) {
  const parsed = JSON.parse(body)
  const rows = (parsed.papers ?? []).map((paper, index) => ({
    id: paper.id, title: paper.title,
    cells: Object.fromEntries((parsed.columns ?? []).map(column => [column.key,
      index === 0 && fillFirst && column.key === 'method'
        ? { value: 'reasoning branches', evidence: 'We search over reasoning branches' }
        : { value: '未知', evidence: '' }]))
  }))
  const total = rows.length * (parsed.columns ?? []).length
  const filled = fillFirst ? 1 : 0
  return {
    status: 200, contentType: 'application/json; charset=utf-8',
    body: JSON.stringify({
      requestId: parsed.requestId,
      matrix: { columns: parsed.columns, rows, filled, total, unknown: total - filled },
    }),
  }
}

function watch(page, bag) {
  page.on('console', m => { if (m.type() === 'error') bag.consoleMessages.push({ type: m.type(), text: m.text() }) })
  page.on('pageerror', e => bag.consoleMessages.push({ type: 'pageerror', text: String(e.message ?? e) }))
  page.on('requestfailed', r => bag.requestFailures.push({ url: r.url(), error: r.failure()?.errorText ?? 'unknown' }))
}

const matrixRegion = page => page.getByRole('region', { name: '比较矩阵' })
const compareButton = page => matrixRegion(page).getByRole('button', { name: '开始比较', exact: true })
const titleOf = id => `Paper ${id} on reasoning agents`

/** The compare selection lives in the matrix region; the library's .paper__pick is bulk-pick state. */
async function searchAndPick(page, count = 3) {
  await page.fill('#topic-query', 'reasoning agents')
  await page.getByRole('button', { name: '检索', exact: true }).click()
  await page.waitForSelector('.paper__title a')
  const region = matrixRegion(page)
  for (const id of ['a', 'b', 'c'].slice(0, count)) {
    const box = region.getByRole('checkbox', { name: titleOf(id) })
    const deadline = Date.now() + 10_000
    for (;;) {
      if (await box.isChecked().catch(() => false)) break
      if (Date.now() >= deadline) throw new Error(`selecting 《${titleOf(id)}》 never stuck`)
      if (await box.isEnabled().catch(() => false)) await box.click({ timeout: 1_500 }).catch(() => undefined)
      await sleep(80)
    }
  }
  const deadline = Date.now() + 6_000
  while (Date.now() < deadline) {
    if (await compareButton(page).isEnabled().catch(() => false)) return
    await sleep(120)
  }
  throw new Error('compare button never enabled after selecting in the matrix region')
}

async function confirmCompare(page) {
  await compareButton(page).click()
  const confirm = matrixRegion(page).getByRole('button', { name: '确认发送并比较' })
  // The notice renders asynchronously: waiting for it is what makes the submit deterministic.
  await confirm.waitFor({ state: 'visible', timeout: 5_000 }).catch(() => undefined)
  if (await confirm.count() > 0) await confirm.click()
}

export async function run(browser, harness) {
  const scenarios = []
  const failures = []
  async function check(name, fn, bag, counts) {
    try {
      await fn()
      scenarios.push({ name, ...counts, consoleMessages: bag.consoleMessages, requestFailures: bag.requestFailures, declaredResourceErrors: bag.declared })
      console.log(`[agent-flow] PASS ${name}`)
    } catch (error) {
      const message = error instanceof Error ? error.message : String(error)
      failures.push({ name, error: message })
      scenarios.push({ name, ...counts, consoleMessages: bag.consoleMessages, requestFailures: bag.requestFailures, declaredResourceErrors: bag.declared, failed: true })
      console.log(`[agent-flow] FAIL ${name}: ${message}`)
    }
  }

  /* ---- A1/A2: trace panel, meters and a real interrupt ---- */
  const bag1 = { consoleMessages: [], requestFailures: [], declared: [] }
  const counts1 = { searchCalls: 0, compareCalls: 0 }
  const p1 = await browser.newPage({ viewport: { width: 1440, height: 900 } })
  watch(p1, bag1)
  await p1.route(SEARCH_ROUTE, route => { counts1.searchCalls += 1; return route.fulfill(okSearch) })
  await p1.route(COMPARE_ROUTE, async route => {
    counts1.compareCalls += 1
    await sleep(4000)
    return route.fulfill(compareReply(route.request().postData() ?? '{}', true))
  })
  await p1.goto(harness.baseUrl)
  await searchAndPick(p1)
  // Open the trace first, then wait for the abort control: it only renders while a compare is
  // really in flight, so this is the deterministic signal that the compare step was recorded.
  await p1.locator('.trace__toggle').click()
  await confirmCompare(p1)
  await p1.waitForSelector('.trace__abort', { timeout: 10_000 })

  await check('A1 trace panel lists every step with kind, time and detail', async () => {
    await p1.waitForSelector('.trace__item')
    const items = p1.locator('.trace__item')
    assert(await items.count() >= 2, 'trace shows fewer than two steps')
    const kinds = await items.evaluateAll(nodes => nodes.map(n => n.getAttribute('data-kind')))
    assert(kinds.includes('search'), 'trace has no search step')
    assert(kinds.includes('compare'), 'trace has no compare step')
    assert(await p1.locator('.trace__latency').count() === 1, 'no latency meter')
    assert(await p1.locator('.trace__quota').count() === 1, 'no quota meter')
    const quota = await p1.locator('.trace__quota').innerText()
    assert(/未知|次/.test(quota), `quota meter reads neither unknown nor a count: ${quota}`)
  }, bag1, counts1)

  await check('A2 abort button interrupts the running compare', async () => {
    const abort = p1.locator('.trace__abort')
    assert(await abort.count() === 1, 'no abort button while comparing')
    await abort.click()
    await sleep(600)
    assert(await p1.locator('.trace__abort').count() === 0, 'abort button still present after interrupt')
    const status = await matrixRegion(p1).getByRole('status').innerText()
    assert(!/正在比较/.test(status), `still comparing after abort: ${status}`)
    assert(bag1.requestFailures.some(f => /compare/.test(f.url)), 'abort did not cancel the compare request')
    bag1.declared.push(...bag1.requestFailures.filter(f => /compare/.test(f.url)).map(f => ({ type: 'error', text: f.error })))
  }, bag1, counts1)
  await p1.close()

  /* ---- A3/A5: quota exhaustion draft, resume and attribution ---- */
  const bag2 = { consoleMessages: [], requestFailures: [], declared: [
    // The 429 is the deliberate quota-exhaustion fixture, not an unexplained error.
    { type: 'error', text: 'Failed to load resource: the server responded with a status of 429 (Too Many Requests)' },
  ] }
  const counts2 = { searchCalls: 0, compareCalls: 0 }
  const p2 = await browser.newPage({ viewport: { width: 1440, height: 900 } })
  watch(p2, bag2)
  let exhausted = true
  await p2.route(SEARCH_ROUTE, route => { counts2.searchCalls += 1; return route.fulfill(okSearch) })
  await p2.route(COMPARE_ROUTE, async route => {
    counts2.compareCalls += 1
    if (exhausted) {
      return route.fulfill({ status: 429, contentType: 'application/json; charset=utf-8', body: JSON.stringify({ error: 'quota_exhausted' }) })
    }
    return route.fulfill(compareReply(route.request().postData() ?? '{}', true))
  })
  await p2.goto(harness.baseUrl)
  await searchAndPick(p2)
  await confirmCompare(p2)
  await p2.waitForSelector('.matrix .alert')

  await check('A5 failure alert carries an attribution line', async () => {
    const attribution = p2.locator('.failure-attribution')
    assert(await attribution.count() === 1, 'no attribution line beside the failure alert')
    const text = await attribution.innerText()
    assert(text.includes('归因'), `attribution has no 归因 label: ${text}`)
    assert(text.includes('今日不可重试'), `quota exhaustion not marked unretryable today: ${text}`)
  }, bag2, counts2)

  await check('A3 quota draft survives reload and sends once after explicit confirmation', async () => {
    const region = matrixRegion(p2)
    const resume = region.getByRole('button', { name: '继续上次未完成的比较' })
    assert(await resume.count() === 1, 'no resume control after quota exhaustion')
    await p2.reload({ waitUntil: 'domcontentloaded' })
    await region.getByRole('heading', { name: '比较矩阵' }).waitFor()
    assert(counts2.compareCalls === 1 && counts2.searchCalls === 1, 'reload sent a search or compare')
    assert(await resume.count() === 1, 'persisted draft has no resume control after reload')

    exhausted = false
    await resume.click()
    const notice = region.getByRole('alertdialog')
    await notice.waitFor()
    assert(counts2.compareCalls === 1, 'opening the draft sent a compare before confirmation')
    assert(await region.getByRole('checkbox', { checked: true }).count() === 3, 'the draft selections were not restored')
    await notice.getByRole('button', { name: '取消', exact: true }).click()
    await notice.waitFor({ state: 'hidden' })
    assert(counts2.compareCalls === 1 && await resume.isVisible(), 'cancelling must not send or delete the draft')
    await resume.click()
    await notice.getByRole('button', { name: '确认发送并比较' }).click()
    await region.getByRole('table').waitFor()
    assert(counts2.compareCalls === 2, `resume spent ${counts2.compareCalls - 1} extra compares, expected exactly 1`)
    assert(await resume.count() === 0, 'draft control still present after a successful resume')
  }, bag2, counts2)

  await check('A6 storage stays exactly one entry after the whole flow', async () => {
    const keys = await p2.evaluate(() => Object.keys(window.localStorage))
    assert(keys.length === 1, `localStorage has ${keys.length} entries: ${keys.join(',')}`)
    assert(keys[0] === 'yanban.projects.v1', `unexpected storage key ${keys[0]}`)
  }, bag2, counts2)
  await p2.close()

  /* ---- A4: keyboard-first and reading mode ---- */
  const bag3 = { consoleMessages: [], requestFailures: [], declared: [] }
  const counts3 = { searchCalls: 0, compareCalls: 0 }
  const p3 = await browser.newPage({ viewport: { width: 1440, height: 900 } })
  watch(p3, bag3)
  await p3.route(SEARCH_ROUTE, route => { counts3.searchCalls += 1; return route.fulfill(okSearch) })
  await p3.route(COMPARE_ROUTE, route => {
    counts3.compareCalls += 1
    return route.fulfill(compareReply(route.request().postData() ?? '{}', true))
  })
  await p3.goto(harness.baseUrl)
  await searchAndPick(p3)

  await check('A4a Ctrl+Enter starts the compare', async () => {
    const searches = counts3.searchCalls
    await p3.locator('#topic-query').focus()
    await p3.keyboard.press('Control+Enter')
    const confirm = matrixRegion(p3).getByRole('button', { name: '确认发送并比较' })
    await confirm.click({ timeout: 5000 })
    await p3.waitForSelector('.matrix__table')
    assert(counts3.compareCalls === 1, `Ctrl+Enter produced ${counts3.compareCalls} compares`)
    assert(counts3.searchCalls === searches, 'Ctrl+Enter also submitted the search field')
  }, bag3, counts3)

  await check('A4b Ctrl+J checks for new literature', async () => {
    const before = counts3.searchCalls
    await p3.keyboard.press('Control+j')
    await sleep(900)
    assert(counts3.searchCalls === before + 1, `Ctrl+J produced ${counts3.searchCalls - before} searches`)
  }, bag3, counts3)

  await check('A4c Ctrl+E exports the project markdown', async () => {
    const download = p3.waitForEvent('download', { timeout: 5000 })
    await p3.keyboard.press('Control+e')
    const file = await download
    assert(/\.md$/.test(file.suggestedFilename()), `Ctrl+E downloaded ${file.suggestedFilename()}`)
  }, bag3, counts3)

  await check('A4d reading mode toggles aria-pressed and the reading class', async () => {
    const toggle = p3.getByRole('button', { name: '阅读模式' })
    assert(await toggle.count() === 1, 'no reading-mode toggle')
    assert(await toggle.getAttribute('aria-pressed') === 'false', 'reading mode starts pressed')
    await toggle.click()
    assert(await toggle.getAttribute('aria-pressed') === 'true', 'reading mode did not press')
    assert(await p3.locator('.reading-mode').count() >= 1, 'no reading-mode class applied')
    await toggle.click()
    assert(await toggle.getAttribute('aria-pressed') === 'false', 'reading mode did not unpress')
  }, bag3, counts3)

  await check('A4e rapid double submit merges into one request', async () => {
    const before = counts3.compareCalls
    const region = matrixRegion(p3)
    const box = region.getByRole('checkbox', { name: titleOf('a') })
    await box.uncheck()
    assert(await region.getByRole('checkbox', { checked: true }).count() === 2, 'the second comparison must use a different pair')
    await compareButton(p3).dblclick()
    await region.getByRole('status').filter({ hasText: '本次比较完成' }).waitFor({ timeout: 5000 })
    assert(counts3.compareCalls - before === 1, `double submit produced ${counts3.compareCalls - before} compares`)
  }, bag3, counts3)
  await p3.close()

  await writeEvidence('browser-evidence.json', { suite: 'agent-flow', scenarios, failures }, harness.evidenceDir)
  console.log(`[agent-flow] ${scenarios.length - failures.length}/${scenarios.length} passed`)
  if (failures.length > 0) throw new Error(`agent-flow failures: ${failures.map(f => f.name).join(', ')}`)
}

if (isDirectRun(import.meta.url)) {
  withHarness(run, { outputDir: evidenceDir }).catch(error => {
    console.error(error)
    process.exitCode = 1
  })
}