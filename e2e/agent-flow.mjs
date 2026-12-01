/**
 * B0 agent-flow suite: T07 trace panel + abort, T09 draft resume, T10 keyboard/reading mode,
 * T11 failure attribution, plus the T01 merge window and the single-storage-entry invariant.
 * RED-first against the build that precedes these features.
 */
import { activateTool, assert, captureElement, isDirectRun, openLibraryDetails, openToolCards, withHarness, writeEvidence } from './harness.mjs'
import { matrixCacheKey, UNKNOWN } from '../functions/core/matrix.ts'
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
function compareReply(body, fillFirst, quotaRemaining) {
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
      ...(quotaRemaining === undefined ? {} : { quotaRemaining }),
    }),
  }
}

/** Deliberately conflicts with the cached a.method cell so a blind overwrite is observable. */
function resumeReply(body) {
  const parsed = JSON.parse(body)
  const rows = (parsed.papers ?? []).map((paper, index) => ({
    id: paper.id, title: paper.title,
    cells: Object.fromEntries((parsed.columns ?? []).map(column => [column.key,
      index === 0 && column.key === 'method'
        ? { value: 'reasoning branches', evidence: 'We search over reasoning branches' }
        : index === 1 && column.key === 'method'
          ? { value: 'store reflections', evidence: 'Agents store reflections' }
          : { value: UNKNOWN, evidence: '' }]))
  }))
  const total = rows.length * (parsed.columns ?? []).length
  return {
    status: 200, contentType: 'application/json; charset=utf-8',
    body: JSON.stringify({
      requestId: parsed.requestId,
      matrix: { columns: parsed.columns, rows, filled: 2, total, unknown: total - 2 },
      quotaRemaining: 59,
    }),
  }
}

async function readProject(page) {
  return page.evaluate(() => JSON.parse(window.localStorage.getItem('yanban.projects.v1') ?? '[]')[0])
}

async function seedPartialResumeCache(page) {
  const project = await readProject(page)
  assert(project?.draft !== undefined, 'cannot seed a resume cache without the persisted draft')
  const papers = project.papers.filter(paper => project.draft.selection.includes(paper.key))
  const columns = project.columns
  assert(columns.length === project.draft.columnKeys.length, 'draft columns do not match the project')
  const previous = {
    columns,
    rows: papers.map((paper, index) => ({
      id: paper.id, title: paper.title,
      cells: Object.fromEntries(columns.map(column => [column.key,
        index === 0 && column.key === 'method'
          ? { value: 'promising ones', evidence: 'keep the promising ones' }
          : { value: UNKNOWN, evidence: '' }])),
    })),
    filled: 1, total: papers.length * columns.length, unknown: papers.length * columns.length - 1,
  }
  const key = matrixCacheKey(papers, columns)
  await page.evaluate(({ key, previous }) => {
    const projects = JSON.parse(window.localStorage.getItem('yanban.projects.v1') ?? '[]')
    projects[0].matrixCache[key] = previous
    window.localStorage.setItem('yanban.projects.v1', JSON.stringify(projects))
  }, { key, previous })
  return { key, previous }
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
  await page.getByRole('button', { name: '发送', exact: true }).click()
  await openLibraryDetails(page)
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
      scenarios.push({ name, status: 'PASS', ...counts, consoleMessages: bag.consoleMessages, requestFailures: bag.requestFailures, declaredResourceErrors: bag.declared })
      console.log(`[agent-flow] PASS ${name}`)
    } catch (error) {
      const message = error instanceof Error ? error.message : String(error)
      failures.push({ name, error: message })
      scenarios.push({ name, status: 'FAIL', ...counts, consoleMessages: bag.consoleMessages, requestFailures: bag.requestFailures, declaredResourceErrors: bag.declared, failed: true })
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
  await openToolCards(p1, 'matrix')
  await searchAndPick(p1)
  // Open the trace first, then wait for the abort control: it only renders while a compare is
  // really in flight, so this is the deterministic signal that the compare step was recorded.
  // The rail shows one panel at a time: hop to trace for the toggle, back to matrix to confirm,
  // then to trace again for the in-flight abort control.
  await activateTool(p1, 'trace')
  await p1.locator('.trace__toggle').click()
  await activateTool(p1, 'matrix')
  await confirmCompare(p1)
  await activateTool(p1, 'trace')
  await p1.waitForSelector('.trace__abort', { timeout: 10_000 })

  await check('A1 trace panel lists every step with kind, time, detail, latency and quota delta', async () => {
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
    assert(await p1.locator('.trace__step-latency').count() === await items.count(), 'not every trace step exposes its own latency')
    assert(await p1.locator('.trace__step-quota').count() === await items.count(), 'not every trace step exposes its quota reading and delta')
    const stepReadings = await p1.locator('.trace__step-quota').allInnerTexts()
    assert(stepReadings.every(text => text.includes('未知') && text.includes('Δ未知')), `unread quota was invented: ${stepReadings.join(' | ')}`)
    const result = p1.locator('.trace__item[data-kind="search"]').last()
    assert(/\d+ ms/.test(await result.locator('.trace__step-latency').innerText()), 'completed search has no measured latency')
    await p1.setViewportSize({ width: 390, height: 844 })
    // Below 1280px the rail is a closed drawer; open it so the active trace panel has geometry.
    await p1.getByRole('button', { name: '展开工具：切换课题工具栏' }).click()
    await p1.waitForFunction(() => document.querySelector('.shell__tools')?.getAttribute('data-open') === 'true')
    const trace = p1.locator('.trace')
    const width = await trace.evaluate(element => ({ client: element.clientWidth, scroll: element.scrollWidth }))
    assert(width.scroll <= width.client, `trace overflows at 390px: ${JSON.stringify(width)}`)
    const clippedTraceText = await trace.locator('.trace__detail, .trace__observations').evaluateAll(elements => elements
      .filter(element => element.scrollWidth > element.clientWidth)
      .map(element => ({ className: element.className, client: element.clientWidth, scroll: element.scrollWidth, text: element.textContent })))
    assert(clippedTraceText.length === 0, `trace text is clipped at 390px: ${JSON.stringify(clippedTraceText)}`)
    const traceBounds = await trace.boundingBox()
    const overflowingTextRects = await trace.locator('.trace__detail, .trace__observations').evaluateAll((elements, panel) => elements.flatMap(element => {
      const range = document.createRange()
      range.selectNodeContents(element)
      return [...range.getClientRects()].filter(rect => rect.right > panel.x + panel.width + 0.5)
        .map(rect => ({ className: element.className, right: rect.right, panelRight: panel.x + panel.width, text: element.textContent }))
    }), traceBounds)
    assert(overflowingTextRects.length === 0, `trace glyphs extend beyond the panel at 390px: ${JSON.stringify(overflowingTextRects)}`)
    await writeEvidence('trace-layout-390.json', {
      viewport: p1.viewportSize(), traceBounds, overflowingTextRects,
      details: await trace.locator('.trace__detail').evaluateAll(elements => elements.map(element => {
        const rect = element.getBoundingClientRect()
        const range = document.createRange()
        range.selectNodeContents(element)
        return { text: element.textContent, left: rect.left, right: rect.right, width: rect.width, textRects: [...range.getClientRects()].map(box => ({ left: box.left, right: box.right, width: box.width })) }
      })),
    }, evidenceDir)
    await captureElement(p1, trace, join(harness.evidenceDir, 'trace-390.png'))
  }, bag1, counts1)

  await check('A1b trace panel collapses and reopens from its own toggle', async () => {
    await p1.setViewportSize({ width: 1440, height: 900 })
    const toggle = p1.locator('.trace__toggle')
    assert(await toggle.getAttribute('aria-expanded') === 'true', 'the trace body must be expanded before the collapse check')
    assert(await p1.locator('#trace-body').count() === 1, 'the trace body must exist while expanded')
    await toggle.click()
    await p1.waitForFunction(() => document.querySelector('.trace__toggle')?.getAttribute('aria-expanded') === 'false')
    assert(await p1.locator('#trace-body').count() === 0, 'collapsing the trace must remove its body')
    assert(await p1.locator('.trace__item').count() === 0, 'collapsed trace must not keep step rows in the DOM')
    await toggle.click()
    await p1.waitForSelector('#trace-body')
    assert(await toggle.getAttribute('aria-expanded') === 'true', 'the trace must reopen from the same toggle')
    assert(await p1.locator('.trace__item').count() >= 2, 'reopening the trace must restore the recorded steps')
  }, bag1, counts1)

  await check('A2 abort button interrupts the running compare', async () => {
    const abort = p1.locator('.trace__abort')
    assert(await abort.count() === 1, 'no abort button while comparing')
    await abort.click()
    await sleep(600)
    assert(await p1.locator('.trace__abort').count() === 0, 'abort button still present after interrupt')
    // The matrix receipt is only exposed while its tab is active.
    await activateTool(p1, 'matrix')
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
  const compareRequests2 = []
  const p2 = await browser.newPage({ viewport: { width: 1440, height: 900 } })
  watch(p2, bag2)
  const day1 = '2026-11-23T23:59:00.000Z'
  const day2 = '2026-11-24T00:01:00.000Z'
  await p2.clock.install({ time: new Date(day1) })
  let exhausted = true
  await p2.route(SEARCH_ROUTE, route => { counts2.searchCalls += 1; return route.fulfill(okSearch) })
  await p2.route(COMPARE_ROUTE, async route => {
    counts2.compareCalls += 1
    const body = route.request().postData() ?? '{}'
    compareRequests2.push(JSON.parse(body))
    if (exhausted) {
      return route.fulfill({ status: 429, contentType: 'application/json; charset=utf-8', body: JSON.stringify({ error: 'quota_exhausted' }) })
    }
    return route.fulfill(resumeReply(body))
  })
  await p2.goto(harness.baseUrl)
  await openToolCards(p2, 'matrix')
  await searchAndPick(p2)
  await p2.clock.setFixedTime(new Date(day1))
  await confirmCompare(p2)
  await p2.waitForSelector('.matrix .alert')

  await check('A5 failure alert carries an attribution line', async () => {
    const attribution = p2.locator('.failure-attribution')
    assert(await attribution.count() === 1, 'no attribution line beside the failure alert')
    const text = await attribution.innerText()
    assert(text.includes('归因'), `attribution has no 归因 label: ${text}`)
    assert(text.includes('最后失败决策：failure'), `attribution is not linked to the failure decision: ${text}`)
    assert(text.includes('来源 strikes：未知'), `quota failure invented source strikes: ${text}`)
    assert(text.includes('今日不可重试'), `quota exhaustion not marked unretryable today: ${text}`)
  }, bag2, counts2)

  await check('A3 quota draft resumes next day, merges only unknown cells and sends once', async () => {
    const region = matrixRegion(p2)
    const resume = region.getByRole('button', { name: '继续上次未完成的比较' })
    assert(await resume.count() === 1, 'no resume control after quota exhaustion')
    await p2.waitForFunction(() => JSON.parse(window.localStorage.getItem('yanban.projects.v1') ?? '[]')[0]?.draft !== undefined)
    const day1Project = await readProject(p2)
    assert(day1Project.draft.at.startsWith('2026-11-23T'), `draft was not written on the fake day-1 clock: ${day1Project.draft.at}`)
    const seeded = await seedPartialResumeCache(p2)

    await p2.clock.setFixedTime(new Date(day2))
    await p2.reload({ waitUntil: 'domcontentloaded' })
    await openToolCards(p2, 'matrix')
    await region.getByRole('heading', { name: '比较矩阵' }).waitFor()
    assert((await p2.evaluate(() => new Date().toISOString())).startsWith('2026-11-24T'), 'browser clock did not cross into the next day')
    assert(counts2.compareCalls === 1 && counts2.searchCalls === 1, 'reload sent a search or compare')
    assert(await resume.count() === 1, 'persisted draft has no resume control after reload')
    const day2Project = await readProject(p2)
    assert(day2Project.draft.at === day1, 'reload rewrote the original draft timestamp')
    assert(day2Project.matrixCache[seeded.key] !== undefined, 'compatible partial matrix was not restored')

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
    await p2.waitForFunction(() => {
      const project = JSON.parse(window.localStorage.getItem('yanban.projects.v1') ?? '[]')[0]
      return project?.draft === undefined && project.updatedAt.startsWith('2026-11-24T')
    })
    assert(counts2.compareCalls === 2, `resume spent ${counts2.compareCalls - 1} extra compares, expected exactly 1`)
    assert(await resume.count() === 0, 'draft control still present after a successful resume')

    const resumedProject = await readProject(p2)
    const merged = resumedProject.matrixCache[seeded.key]
    assert(merged !== undefined, 'resume result was not stored under the compatible cache identity')
    assert(merged.rows[0].cells.method.value === 'promising ones', 'resume overwrote a previously verified answer')
    assert(merged.rows[0].cells.method.evidence === 'keep the promising ones', 'resume replaced the previous evidence span')
    assert(merged.rows[1].cells.method.value === 'store reflections', 'resume did not fill a previously unknown cell')
    assert(merged.rows[1].cells.method.evidence === 'Agents store reflections', 'new cell lost its evidence span')
    assert(merged.rows[0].cells.dataset.value === UNKNOWN, 'resume invented a value for an unanswered cell')
    assert(merged.filled === 2 && merged.total === 12 && merged.unknown === 10, `merged counters are wrong: ${merged.filled}/${merged.total}, unknown ${merged.unknown}`)

    const request = compareRequests2[1]
    assert(request !== undefined, 'resume request body was not captured')
    assert(request.requestId !== compareRequests2[0].requestId, 'resume reused the exhausted request identity')
    assert(request.papers.map(paper => paper.id).join(',') === seeded.previous.rows.map(row => row.id).join(','), 'resume changed the paper selection')
    assert(JSON.stringify(request.columns) === JSON.stringify(seeded.previous.columns), 'resume changed the comparison columns')
    assert(!Object.hasOwn(request, 'resumeFrom'), 'client-only resume metadata leaked into the HTTP contract')
    await writeEvidence('t09-cross-day-resume.json', {
      day1, day2, compareCalls: counts2.compareCalls, resumeCacheKey: seeded.key,
      resumeFromTransport: 'client-only; proven by the preserved cell under the compatible cache key',
      previous: seeded.previous, request, merged,
    }, harness.evidenceDir)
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
    return route.fulfill(compareReply(route.request().postData() ?? '{}', true, 60 - counts3.compareCalls))
  })
  await p3.goto(harness.baseUrl)
  await openToolCards(p3, 'matrix')
  await searchAndPick(p3)

  await check('A4a Ctrl+Enter starts the compare', async () => {
    const searches = counts3.searchCalls
    const input = p3.locator('#topic-query')
    await input.focus()
    await p3.keyboard.press('Control+Enter')
    const notice = matrixRegion(p3).getByRole('alertdialog')
    const cancel = notice.getByRole('button', { name: '取消', exact: true })
    await cancel.waitFor({ state: 'visible', timeout: 5000 })
    assert(await cancel.evaluate(node => node === document.activeElement), 'comparison notice did not focus the safe cancel action')
    assert(counts3.compareCalls === 0, 'opening the notice sent a compare')
    await p3.keyboard.press('Escape')
    await notice.waitFor({ state: 'hidden' })
    assert(await input.evaluate(node => node === document.activeElement), 'closing the notice did not restore focus to the shortcut origin')
    assert(counts3.compareCalls === 0, 'cancelling the notice sent a compare')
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
    const cell = p3.locator('.matrix__cell').first()
    const readStyle = () => cell.evaluate(node => {
      const style = getComputedStyle(node)
      return { fontFamily: style.fontFamily, lineHeight: style.lineHeight }
    })
    const before = await readStyle()
    assert(await toggle.count() === 1, 'no reading-mode toggle')
    assert(await toggle.getAttribute('aria-pressed') === 'false', 'reading mode starts pressed')
    await toggle.click()
    assert(await toggle.getAttribute('aria-pressed') === 'true', 'reading mode did not press')
    assert(await p3.locator('.reading-mode').count() >= 1, 'no reading-mode class applied')
    const reading = await readStyle()
    assert(reading.fontFamily !== before.fontFamily && /serif/.test(reading.fontFamily), `reading mode did not apply a serif family: ${reading.fontFamily}`)
    assert(Number.parseFloat(reading.lineHeight) > Number.parseFloat(before.lineHeight), 'reading mode did not increase line height')
    await toggle.click()
    assert(await toggle.getAttribute('aria-pressed') === 'false', 'reading mode did not unpress')
    assert((await readStyle()).fontFamily === before.fontFamily, 'leaving reading mode did not restore the original font')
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
    await activateTool(p3, 'trace')
    if (await p3.locator('.trace__toggle').getAttribute('aria-expanded') !== 'true') await p3.locator('.trace__toggle').click()
    const results = p3.locator('.trace__item[data-kind="compare"]').filter({ hasText: '填入' })
    assert(await results.count() === 2, `expected two completed compare steps, got ${await results.count()}`)
    assert((await results.nth(0).innerText()).includes('剩余 59 次'), 'first completed compare did not show its authoritative quota reading')
    const second = await results.nth(1).innerText()
    assert(second.includes('剩余 58 次') && second.includes('Δ -1 次'), `second compare has no reconciled quota delta: ${second}`)
    await p3.setViewportSize({ width: 390, height: 844 })
    // Below 1280px the rail is a closed drawer; open it so the active trace panel has geometry.
    await p3.getByRole('button', { name: '展开工具：切换课题工具栏' }).click()
    await p3.waitForFunction(() => document.querySelector('.shell__tools')?.getAttribute('data-open') === 'true')
    const trace = p3.locator('.trace')
    const toast = p3.locator('.toasts')
    // The compare toast may have expired during the resize; raise a fresh transient toast
    // through a real product action so the overlap measurement always has a live subject.
    await p3.keyboard.press('Control+e')
    await toast.waitFor({ state: 'visible', timeout: 5000 })
    await trace.scrollIntoViewIfNeeded()
    const traceBounds = await trace.boundingBox()
    const toastBounds = await toast.boundingBox()
    assert(toastBounds !== null && traceBounds !== null, 'trace and transient toast must both have geometry')
    const lastStepBounds = await trace.locator('.trace__item').last().boundingBox()
    assert(lastStepBounds !== null, 'the final trace step must have geometry')
    const overlapHeight = Math.max(0, Math.min(toastBounds.y + toastBounds.height, lastStepBounds.y + lastStepBounds.height)
      - Math.max(toastBounds.y, lastStepBounds.y))
    assert(overlapHeight <= 0.5, `transient toast obscures the final trace step by ${overlapHeight}px`)
    await toast.waitFor({ state: 'hidden', timeout: 5000 })
    const overflowingTextRects = await trace.locator('.trace__detail, .trace__observations').evaluateAll((elements, panel) => elements.flatMap(element => {
      const range = document.createRange()
      range.selectNodeContents(element)
      return [...range.getClientRects()].filter(rect => rect.right > panel.x + panel.width + 0.5)
        .map(rect => ({ className: element.className, right: rect.right, panelRight: panel.x + panel.width, text: element.textContent }))
    }), traceBounds)
    assert(overflowingTextRects.length === 0, `trace glyphs extend beyond the panel at 390px: ${JSON.stringify(overflowingTextRects)}`)
    await writeEvidence('trace-quota-layout-390.json', {
      viewport: p3.viewportSize(), traceBounds, overflowingTextRects,
      details: await trace.locator('.trace__detail').evaluateAll(elements => elements.map(element => ({ text: element.textContent, rect: element.getBoundingClientRect().toJSON() }))),
    }, evidenceDir)
    await captureElement(p3, trace, join(harness.evidenceDir, 'trace-quota-delta-390.png'))
  }, bag3, counts3)
  await p3.close()

  /* ---- A7/A8: search and follow-up failures expose only observed source strikes ---- */
  const bag4 = { consoleMessages: [], requestFailures: [], declared: [] }
  const counts4 = { searchCalls: 0, compareCalls: 0 }
  const p4 = await browser.newPage({ viewport: { width: 1440, height: 900 } })
  watch(p4, bag4)
  const failureDetails = [
    { source: 'crossref', reason: 'upstream_timeout', strikes: 2 },
    { source: 'arxiv', reason: 'upstream_rate_limited' },
  ]
  await p4.route(SEARCH_ROUTE, route => {
    counts4.searchCalls += 1
    if (counts4.searchCalls === 1 || counts4.searchCalls === 3) {
      return route.fulfill({ status: 200, contentType: 'application/json; charset=utf-8', body: JSON.stringify({
        status: 'unavailable', papers: [], missing_sources: ['crossref', 'openalex', 'arxiv'],
        unavailable_reason: 'upstream_timeout', failure_details: failureDetails,
        unique_works_total: 0, single_source_evidence: false,
      }) })
    }
    return route.fulfill(okSearch)
  })
  await p4.goto(harness.baseUrl)
  await openToolCards(p4, 'screening')
  await p4.fill('#topic-query', 'reasoning agents')
  await p4.getByRole('button', { name: '发送', exact: true }).click()
  await p4.locator('.alert').waitFor()

  await check('A7 search failure shows the last failure decision and real source strikes', async () => {
    const attribution = p4.locator('.failure-attribution')
    assert(await attribution.count() === 1, 'search failure has no adjacent attribution line')
    const text = await attribution.innerText()
    assert(text.includes('最后失败决策：failure'), `search attribution has no decision kind: ${text}`)
    assert(text.includes('Crossref strikes=2'), `observed Crossref strikes were lost: ${text}`)
    assert(text.includes('arXiv strikes=未知'), `missing arXiv strikes were not kept unknown: ${text}`)
    assert(text.includes('可重试'), `search timeout was not marked retryable: ${text}`)
    const project = await readProject(p4)
    const lastFailure = project.decisions.filter(decision => decision.kind === 'failure').at(-1)
    assert(JSON.stringify(lastFailure?.sourceFailures) === JSON.stringify(failureDetails), 'failure observations were not persisted verbatim')
    await captureElement(p4, attribution, join(harness.evidenceDir, 'search-failure-attribution.png'))
  }, bag4, counts4)

  await check('A8 retry recovers, then follow-up failure uses the same honest attribution', async () => {
    await p4.getByRole('button', { name: '重试', exact: true }).click()
    await openLibraryDetails(p4)
    await p4.waitForSelector('.paper__title a')
    assert(counts4.searchCalls === 2, 'search retry did not issue exactly one new request')
    assert(await p4.locator('.alert').count() === 0, 'successful retry left the old failure alert visible')
    // 检查新文献 and its failure receipt live in the follow-up panel.
    await activateTool(p4, 'followup')
    await p4.getByRole('button', { name: '检查新文献', exact: true }).click()
    await p4.locator('.follow-up .alert').waitFor()
    const attribution = p4.locator('.follow-up .failure-attribution')
    assert(await attribution.count() === 1, 'follow-up failure has no adjacent attribution line')
    const text = await attribution.innerText()
    assert(text.includes('最后失败决策：failure'), `follow-up attribution has no decision kind: ${text}`)
    assert(text.includes('Crossref strikes=2') && text.includes('arXiv strikes=未知'), `follow-up strikes are not the observed values: ${text}`)
    const project = await readProject(p4)
    const lastFailure = project.decisions.filter(decision => decision.kind === 'failure').at(-1)
    assert(lastFailure?.requestId.startsWith('f'), 'follow-up failure did not record its own failure decision')
    assert(JSON.stringify(lastFailure?.sourceFailures) === JSON.stringify(failureDetails), 'follow-up observations were not persisted verbatim')
    await captureElement(p4, attribution, join(harness.evidenceDir, 'followup-failure-attribution.png'))
  }, bag4, counts4)
  await p4.close()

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