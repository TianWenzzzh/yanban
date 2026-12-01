/**
 * Task 10 browser scenarios: 手动追新（FollowUp）、本地多课题切换（ProjectSwitcher）与 F6 缓存再校验.
 *
 * Runs against the real `dist` build served by `vite preview` in local Edge (e2e/harness.mjs).
 * Only two same-origin routes may ever be requested — `/functions/v1/app/search` and
 * `/functions/v1/app/compare` — and both are fulfilled from fixtures in this file. No real
 * literature source, model, database, cloud Function or other external host is contacted.
 *
 * Scenario map (brief Steps 1-3 + controller rulings 1/3/4):
 *   1 follow-up diff: 3 fresh -> only the 4th -> none; reload restores with zero replay
 *   2 an excluded paper is never reported as fresh
 *   3 complete failure keeps lastCheckedAt and seenKeys unchanged (atomicity negative control)
 *   4 partial failure names the source and warns 结果可能不完整
 *   5 success list caps at 12 with 另有 N 篇
 *   6 switcher: create / switch / delete via a cancel-focused dialog, zero auto search/compare
 *   7 switching projects cancels an in-flight follow-up (stale sentinel never renders)
 *   8 F6: a tampered localStorage matrix cache is re-validated, fabricated cells render 未知
 *   9 I1: HTTP 200 + zero papers + all live sources failed is a complete failure (atomic alert)
 *  10 2-of-3 failed with zero fresh: honest receipt 返回的来源中没有新文献, the stamp advances
 *  11 M1: the persisted partial-failure warning survives a reload with zero replay
 *  12 M5: a successful new search voids the old follow-up receipt and owns the source warning
 *
 * Evidence folder defaults to artifacts/2026-11-07-task-10 (GREEN). The RED capture overrides it
 * with TASK10_EVIDENCE=2026-11-07-task-10-red so the two rounds never share a directory.
 * Fix round 1 (scenarios 9-12) uses TASK10_EVIDENCE=2026-11-07-task-10-fix-1-red for RED and
 * TASK10_EVIDENCE=2026-11-07-task-10-fix-1 for GREEN; historical directories are never rewritten.
 */
import { dirname, join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

import { DEFAULT_COLUMNS } from '../functions/core/project.ts'
import { matrixCacheKey } from '../functions/core/matrix.ts'
import { paperKey } from '../functions/core/paper.ts'

import { activateTool, assert, capture, createProject, isDirectRun, openLibraryDetails, openToolCards, prepareFullPageCapture, waitForEntranceAnimations, withHarness, writeEvidence } from './harness.mjs'

const evidenceDir = resolve(
  dirname(fileURLToPath(import.meta.url)), '..', 'artifacts',
  process.env.TASK10_EVIDENCE || '2026-11-07-task-10',
)

const SEARCH_ROUTE = /\/functions\/v1\/app\/search(?:\?.*)?$/
const COMPARE_ROUTE = /\/functions\/v1\/app\/compare(?:\?.*)?$/
const UNKNOWN_CELL_TEXT = '摘要中未找到可核验依据'
const SETTLE_TIMEOUT_MS = 5_000

const sleep = ms => new Promise(done => setTimeout(done, ms))

/* ------------------------------------------------------------------ fixtures */

const FU_A = {
  id: 'fu-a', title: 'Audited Reasoning Branches',
  abstract: 'We search over reasoning branches and keep the promising ones.',
  authors: ['Shunyu Yao'], year: 2023, doi: null,
  url: 'https://example.test/fu-a', source: 'arxiv', status: 'unread', exclusionReason: '', key: '',
}
const FU_B = {
  id: 'fu-b', title: 'Verbal Feedback for Language Agents',
  abstract: 'Agents store reflections in episodic memory and retry the next attempt.',
  authors: ['Noah Shinn'], year: 2023, doi: '10.1234/fu.b',
  url: 'https://example.test/fu-b', source: 'crossref', status: 'unread', exclusionReason: '', key: '',
}
const FU_C = {
  id: 'fu-c', title: 'Sparse Memory Replays for Tool Use',
  abstract: 'The agent replays sparse tool traces to decide the next call.',
  authors: ['Li Wang'], year: 2024, doi: null,
  url: 'https://example.test/fu-c', source: 'arxiv', status: 'unread', exclusionReason: '', key: '',
}
const FU_D = {
  id: 'fu-d', title: 'Programmatic Tool Invocation at Scale',
  abstract: 'A compiler emits tool calls from typed plans and validates each argument.',
  authors: ['Mei Chen'], year: 2024, doi: null,
  url: 'https://example.test/fu-d', source: 'openalex', status: 'unread', exclusionReason: '', key: '',
}

const keyed = paper => ({ ...paper, key: paperKey(paper) })

function ok(papers, failedSources = []) {
  return { status: 200, contentType: 'application/json; charset=utf-8', body: JSON.stringify({ papers, failedSources }) }
}
function httpError(status, code) {
  return { status, contentType: 'application/json; charset=utf-8', body: JSON.stringify({ error: code }) }
}

/** A live Project seed with a query but an empty library, so the first check reports everything as fresh. */
function projectSeed({ id, title, query, papers = [], seenKeys = [], mode = 'live', lastCheckedAt = null, lastCheckFailedSources = [], matrixCache = {} }) {
  const stamp = '2026-11-01T00:00:00.000Z'
  return {
    schemaVersion: 1, id, title, query, mode, papers, seenKeys,
    columns: DEFAULT_COLUMNS, matrixCache, createdAt: stamp, updatedAt: stamp,
    lastCheckedAt, lastCheckFailedSources,
  }
}
// addInitScript re-runs on every navigation (including reload), so the seed only applies to an
// empty store; a reload must keep whatever the app persisted instead of being reset to the fixture.
const seedInit = projects => ({ content: `
  if (window.localStorage.getItem('yanban.projects.v1') === null) {
    window.localStorage.setItem('yanban.projects.v1', ${JSON.stringify(JSON.stringify(projects))})
  }
` })

/* ------------------------------------------------------------------ app harness */

async function openApp(browser, harness, { search, compare, initScripts = [] }) {
  const context = await browser.newContext({ viewport: { width: 1440, height: 1000 }, locale: 'zh-CN' })
  context.setDefaultTimeout(6_000)
  const page = await context.newPage()
  const trace = { searchCalls: [], compareCalls: [], blocked: [], requestFailures: [], console: [] }

  page.on('request', request => { if (!request.url().startsWith(harness.baseUrl)) trace.blocked.push(request.url()) })
  page.on('requestfailed', request => trace.requestFailures.push({ url: request.url(), error: request.failure()?.errorText ?? 'unknown' }))
  page.on('console', message => {
    if (message.type() === 'error' || message.type() === 'warning') trace.console.push({ type: message.type(), text: message.text() })
  })
  page.on('pageerror', error => trace.console.push({ type: 'pageerror', text: String(error) }))

  for (const initScript of initScripts) await context.addInitScript(initScript)

  await context.route('**/*', route => {
    const url = new URL(route.request().url())
    if (url.hostname === '127.0.0.1' && String(url.port) === String(harness.port)) return route.continue()
    trace.blocked.push(route.request().url())
    return route.abort('blockedbyclient')
  })
  await context.route(SEARCH_ROUTE, async route => {
    trace.searchCalls.push(route.request().url())
    const descriptor = search(route.request().url(), trace.searchCalls.length - 1)
    try {
      if (descriptor.delayMs) await sleep(descriptor.delayMs)
      await route.fulfill({
        status: descriptor.status ?? 200,
        contentType: descriptor.contentType ?? 'application/json; charset=utf-8',
        headers: descriptor.headers, body: descriptor.body ?? '',
      })
    } catch { /* deliberately cancelled by the page */ }
  })
  await context.route(COMPARE_ROUTE, async route => {
    const raw = route.request().postData() ?? ''
    let parsed = null
    try { parsed = JSON.parse(raw) } catch { /* scenarios assert on the raw body instead */ }
    trace.compareCalls.push({ url: route.request().url(), raw, body: parsed })
    const descriptor = compare(parsed, trace.compareCalls.length - 1, raw)
    try {
      if (descriptor.delayMs) await sleep(descriptor.delayMs)
      await route.fulfill({
        status: descriptor.status ?? 200,
        contentType: descriptor.contentType ?? 'application/json; charset=utf-8',
        headers: descriptor.headers, body: descriptor.body ?? '',
      })
    } catch { /* superseded */ }
  })

  await page.goto(`${harness.baseUrl}/`, { waitUntil: 'domcontentloaded' })
  await openToolCards(page, 'followup')
  await openLibraryDetails(page)

  const finish = async ({ abortedRequests = 0, allowedStatuses = [] } = {}) => {
    await context.close()
    assert(trace.blocked.length === 0, `requests left the preview origin: ${JSON.stringify(trace.blocked)}`)
    const pageErrors = trace.console.filter(entry => entry.type === 'pageerror')
    assert(pageErrors.length === 0, `uncaught page errors: ${JSON.stringify(pageErrors)}`)
    const allowed = allowedStatuses.map(String)
    const declared = []
    const unexplained = []
    for (const entry of trace.console.filter(message => message.type === 'error')) {
      const status = /status of (\d{3})/.exec(entry.text)?.[1]
      if (status !== undefined && allowed.includes(status)) declared.push(entry)
      else unexplained.push(entry)
    }
    assert(unexplained.length === 0, `unexplained console errors: ${JSON.stringify(unexplained)}`)
    const cancels = trace.requestFailures.filter(failure =>
      failure.error === 'net::ERR_ABORTED' && /\/functions\/v1\/app\/(search|compare)/.test(failure.url))
    const otherFailures = trace.requestFailures.filter(failure => !cancels.includes(failure))
    assert(otherFailures.length === 0, `unexpected request failures: ${JSON.stringify(otherFailures)}`)
    assert(cancels.length === abortedRequests,
      `expected ${abortedRequests} deliberately cancelled bodies, saw ${JSON.stringify(cancels)}`)
    return {
      searchCalls: trace.searchCalls.length,
      compareCalls: trace.compareCalls.length,
      requestFailures: trace.requestFailures,
      consoleMessages: trace.console,
      declaredResourceErrors: declared,
    }
  }
  return { context, page, trace, finish }
}

/* ------------------------------------------------------------------ probes */

async function until(probe, message) {
  const deadline = Date.now() + SETTLE_TIMEOUT_MS
  for (;;) {
    const result = await probe()
    if (result.ok) return result.value
    if (Date.now() >= deadline) throw new Error(message ?? `condition not met within ${SETTLE_TIMEOUT_MS}ms`)
    await sleep(80)
  }
}

const forms = page => ({
  input: page.getByRole('textbox', { name: '课题关键词' }),
  search: page.getByRole('button', { name: '发送', exact: true }),
})
const followRegion = page => page.getByRole('region', { name: '追新' })
const followButton = page => followRegion(page).getByRole('button', { name: '检查新文献', exact: true })
const followReceipt = page => followRegion(page).getByRole('status')
const followAlert = page => followRegion(page).getByRole('alert')
const freshLinks = page => followRegion(page).getByRole('link')
const switcherSelect = page => page.getByRole('combobox', { name: '当前课题' })
const deleteDialog = page => page.getByRole('dialog', { name: '删除课题' })
const matrixRegion = page => page.getByRole('region', { name: '比较矩阵' })

async function expectUntilVisible(locator, what) {
  try { await locator.first().waitFor({ state: 'visible' }) } catch { throw new Error(`${what}: not visible`) }
}
async function expectAbsent(locator, what) {
  return until(async () => ({ ok: (await locator.count()) === 0 }), `${what}: still present`)
}
async function freshTitles(page) {
  return (await freshLinks(page).evaluateAll(nodes => nodes.map(node => node.textContent ?? ''))).sort()
}
async function expectFresh(page, papers, where) {
  const expected = papers.map(paper => paper.title).sort()
  return until(async () => ({
    ok: JSON.stringify(await freshTitles(page)) === JSON.stringify(expected),
    value: await freshTitles(page),
  }), `${where}: expected fresh ${JSON.stringify(expected)}, got ${JSON.stringify(await freshTitles(page))}`)
}
async function libraryTitles(page) {
  return (await page.getByRole('article').getByRole('link').evaluateAll(nodes => nodes.map(node => node.textContent ?? ''))).sort()
}
async function readStored(page) {
  const raw = await page.evaluate(() => window.localStorage.getItem('yanban.projects.v1'))
  assert(raw !== null, 'localStorage must hold the project store')
  const projects = JSON.parse(raw)
  assert(Array.isArray(projects), 'the store is an array of Projects')
  return projects
}
const activeText = page => page.evaluate(() => {
  const node = document.activeElement
  return node instanceof HTMLElement ? (node.textContent ?? '').trim() : ''
})
async function checkFollow(page) {
  await followButton(page).click()
  await followReceipt(page).getByText(/检查完成/).waitFor()
}

/* ------------------------------------------------------------------ scenario 1 */

async function diffScenario(browser, harness) {
  const seed = projectSeed({ id: 'fu-diff', title: '追新差分课题', query: 'follow-up diff probe' })
  const app = await openApp(browser, harness, {
    search: (url, index) => (index === 0 ? ok([FU_A, FU_B, FU_C]) : ok([FU_A, FU_B, FU_C, FU_D])),
    compare: () => { throw new Error('the follow-up path must never call /compare') },
    initScripts: [seedInit([seed])],
  })
  const { page } = app
  try {
    await forms(page).input.waitFor()
    await expectUntilVisible(followButton(page), 'follow-up button')
    // The hint must state the manual-only contract.
    await followRegion(page).getByText(/不会自动推送，点击时检查/).waitFor()
    assert(app.trace.searchCalls.length === 0, 'restoring a project must not auto-search')

    // Check 1: three papers, all fresh.
    await followButton(page).click()
    await expectFresh(page, [FU_A, FU_B, FU_C], 'after the first check')
    await followReceipt(page).getByText(/发现 3 篇新文献/).waitFor()
    let stored = (await readStored(page))[0]
    assert(stored.seenKeys.length === 3, `first check sees 3 keys, got ${stored.seenKeys.length}`)
    assert(stored.lastCheckedAt !== null, 'a successful check stamps lastCheckedAt')

    // Check 2: same three plus a fourth -> only the fourth is fresh.
    await checkFollow(page)
    await expectFresh(page, [FU_D], 'after the second check')
    await followReceipt(page).getByText(/发现 1 篇新文献/).waitFor()
    const secondTitles = await freshTitles(page)
    assert(!secondTitles.includes(FU_A.title), 'an already-seen paper is not re-reported')
    stored = (await readStored(page))[0]
    assert(stored.seenKeys.length === 4, `second check sees 4 keys, got ${stored.seenKeys.length}`)
    assert(stored.papers.length === 4, 'the library merges to four papers')

    // Desktop evidence: the follow-up result state showing only the new paper.
    const desktopShot = join(harness.evidenceDir, 'desktop-1440x1000-follow-up.png')
    await capture(page, desktopShot, { fullPage: true })

    // Check 3: identical results report nothing new.
    await checkFollow(page)
    await expectFresh(page, [], 'after the third check')
    await followReceipt(page).getByText(/没有新文献/).waitFor()
    stored = (await readStored(page))[0]
    assert(stored.seenKeys.length === 4, 'the third check adds no keys')
    assert(app.trace.searchCalls.length === 3, `three checks are three searches, saw ${app.trace.searchCalls.length}`)

    // Mobile evidence of the same result state.
    await page.setViewportSize({ width: 390, height: 844 })
    // Settle the post-resize repaint: the opacity-composited disabled button otherwise captures blank (visual-probe evidence).
    await sleep(300)
    if (await page.locator('.shell__tools').getAttribute('data-open') !== 'true') {
      await page.getByRole('button', { name: /课题工具栏/ }).click()
    }
    await page.waitForFunction(() => document.querySelector('.shell__tools')?.getAttribute('data-open') === 'true')
    await expectUntilVisible(followRegion(page), 'follow-up region at 390px')
    const metrics = await page.evaluate(() => ({
      scrollWidth: document.documentElement.scrollWidth, innerWidth: window.innerWidth,
    }))
    assert(metrics.scrollWidth <= metrics.innerWidth,
      `mobile horizontal overflow: ${metrics.scrollWidth} > ${metrics.innerWidth}`)
    const mobileShot = join(harness.evidenceDir, 'mobile-390x844-follow-up.png')
    await capture(page, mobileShot, { fullPage: true })
    await page.setViewportSize({ width: 1440, height: 1000 })

    // Reload restores the merged library and stamps, with zero replayed requests.
    const callsBeforeReload = app.trace.searchCalls.length
    await page.reload({ waitUntil: 'domcontentloaded' })
    await openToolCards(page, 'followup')
    await openLibraryDetails(page)
    await forms(page).input.waitFor()
    const expectedLibrary = [FU_A, FU_B, FU_C, FU_D].map(p => p.title).sort()
    await until(async () => ({
      ok: JSON.stringify(await libraryTitles(page)) === JSON.stringify(expectedLibrary),
      value: await libraryTitles(page),
    }), `the merged library must survive a reload, want ${JSON.stringify(expectedLibrary)}, got ${JSON.stringify(await libraryTitles(page))}`)
    assert(app.trace.searchCalls.length === callsBeforeReload, 'a reload must not replay the search')
    assert(app.trace.compareCalls.length === 0, 'a reload must not call compare')
    stored = (await readStored(page))[0]
    assert(stored.lastCheckedAt !== null && stored.seenKeys.length === 4, 'the check stamp and seen keys survive a reload')

    const receipts = await app.finish()
    return {
      ...receipts, mobileMetrics: metrics,
      screenshots: [
        { path: desktopShot, viewport: '1440x1000', state: 'follow-up result: only the fourth paper is fresh' },
        { path: mobileShot, viewport: '390x844', state: 'follow-up result at 390px, no horizontal overflow' },
      ],
    }
  } catch (error) {
    await app.context.close()
    throw error
  }
}

/* ------------------------------------------------------------------ scenario 2 */

async function excludedNotFreshScenario(browser, harness) {
  // A is already in the library but excluded and NOT yet in seenKeys: applyCheck must still skip it.
  const excludedA = { ...keyed(FU_A), status: 'excluded', exclusionReason: '不相关' }
  const seed = projectSeed({ id: 'fu-excluded', title: '排除负控', query: 'excluded probe', papers: [excludedA], seenKeys: [] })
  const app = await openApp(browser, harness, {
    search: () => ok([FU_A, FU_B]),
    compare: () => { throw new Error('no compare on the follow-up path') },
    initScripts: [seedInit([seed])],
  })
  const { page } = app
  try {
    await forms(page).input.waitFor()
    await checkFollow(page)
    await expectFresh(page, [FU_B], 'the excluded paper must not be fresh')
    const titles = await freshTitles(page)
    assert(!titles.includes(FU_A.title), 'an excluded paper is never reported as new')
    const stored = (await readStored(page))[0]
    const storedA = stored.papers.find(paper => paper.id === FU_A.id)
    assert(storedA.status === 'excluded' && storedA.exclusionReason === '不相关', 'the check preserves the exclusion and reason')
    assert(stored.seenKeys.includes(paperKey(FU_A)), 'the scanned excluded key is still recorded as seen')
    const receipts = await app.finish()
    return { ...receipts, fresh: titles }
  } catch (error) {
    await app.context.close()
    throw error
  }
}

/* ------------------------------------------------------------------ scenario 3 */

async function failureAtomicityScenario(browser, harness) {
  const stamp = '2026-01-01T00:00:00.000Z'
  const a = keyed(FU_A)
  const seed = projectSeed({
    id: 'fu-atomic', title: '失败原子性', query: 'atomic probe',
    papers: [a], seenKeys: [a.key], lastCheckedAt: stamp,
  })
  const app = await openApp(browser, harness, {
    search: () => httpError(500, 'internal_error'),
    compare: () => { throw new Error('no compare on the follow-up path') },
    initScripts: [seedInit([seed])],
  })
  const { page } = app
  try {
    await forms(page).input.waitFor()
    await followButton(page).click()
    await followAlert(page).getByText(/检索/).waitFor()
    const alertText = await followAlert(page).innerText()
    assert(!alertText.includes('internal_error'), `the alert must not echo the stable code: ${alertText}`)
    assert(!alertText.includes('{'), `the alert must not contain a raw body: ${alertText}`)
    await followReceipt(page).getByText(/保持不变/).waitFor()

    const stored = (await readStored(page))[0]
    assert(stored.lastCheckedAt === stamp, `a failed check must not move lastCheckedAt, got ${stored.lastCheckedAt}`)
    assert(JSON.stringify(stored.seenKeys) === JSON.stringify([a.key]), 'a failed check must not change seenKeys')
    assert(stored.papers.length === 1 && stored.papers[0].id === FU_A.id, 'a failed check must not change the library')
    assert(app.trace.searchCalls.length === 1, 'the failed check issued exactly one request')
    await sleep(800)
    assert(app.trace.searchCalls.length === 1, 'no automatic retry after a failed check')
    const receipts = await app.finish({ allowedStatuses: [500] })
    return { ...receipts, alert: alertText, lastCheckedAt: stored.lastCheckedAt }
  } catch (error) {
    await app.context.close()
    throw error
  }
}

/* ------------------------------------------------------------------ scenario 4 */

async function partialFailureScenario(browser, harness) {
  const seed = projectSeed({ id: 'fu-partial', title: '部分失败', query: 'partial probe' })
  const app = await openApp(browser, harness, {
    search: () => ok([FU_A, FU_B], ['openalex']),
    compare: () => { throw new Error('no compare on the follow-up path') },
    initScripts: [seedInit([seed])],
  })
  const { page } = app
  try {
    await forms(page).input.waitFor()
    await checkFollow(page)
    await expectFresh(page, [FU_A, FU_B], 'partial success still reports the returned papers')
    const regionText = await followRegion(page).innerText()
    assert(regionText.includes('OpenAlex'), `the failed source must be named, got: ${regionText}`)
    assert(regionText.includes('结果可能不完整'), `the partial-failure warning is required, got: ${regionText}`)
    const stored = (await readStored(page))[0]
    assert(JSON.stringify(stored.lastCheckFailedSources) === JSON.stringify(['openalex']), 'the failed sources are persisted')
    assert(stored.lastCheckedAt !== null, 'a partial success still stamps lastCheckedAt')
    const receipts = await app.finish()
    return { ...receipts, regionText }
  } catch (error) {
    await app.context.close()
    throw error
  }
}

/* ------------------------------------------------------------------ scenario 5 */

async function overflowScenario(browser, harness) {
  const many = Array.from({ length: 15 }, (_, index) => ({
    ...FU_A, id: `fu-many-${index}`, title: `Overflow Paper Number ${index}`,
    url: `https://example.test/fu-many-${index}`, doi: null,
  }))
  const seed = projectSeed({ id: 'fu-overflow', title: '溢出列表', query: 'overflow probe' })
  const app = await openApp(browser, harness, {
    search: () => ok(many),
    compare: () => { throw new Error('no compare on the follow-up path') },
    initScripts: [seedInit([seed])],
  })
  const { page } = app
  try {
    await forms(page).input.waitFor()
    await checkFollow(page)
    await until(async () => ({ ok: (await freshLinks(page).count()) === 12 }), 'the fresh list caps at 12')
    const regionText = await followRegion(page).innerText()
    assert(regionText.includes('另有 3 篇'), `the overflow count is required, got: ${regionText}`)
    await followReceipt(page).getByText(/发现 15 篇新文献/).waitFor()
    const stored = (await readStored(page))[0]
    assert(stored.papers.length === 15 && stored.seenKeys.length === 15, 'all 15 papers are merged and seen even though only 12 are listed')
    const receipts = await app.finish()
    return { ...receipts, listed: 12, total: 15 }
  } catch (error) {
    await app.context.close()
    throw error
  }
}

/* ------------------------------------------------------------------ scenario 6 */

async function switcherScenario(browser, harness) {
  const alpha = projectSeed({ id: 'p-alpha', title: 'alpha 课题', query: 'alpha', papers: [keyed(FU_A)], seenKeys: [paperKey(FU_A)] })
  const beta = projectSeed({ id: 'p-beta', title: 'beta 课题', query: 'beta', papers: [keyed(FU_B)], seenKeys: [paperKey(FU_B)] })
  const app = await openApp(browser, harness, {
    search: () => ok([FU_C]),
    compare: () => { throw new Error('switching must never call /compare') },
    initScripts: [seedInit([alpha, beta])],
  })
  const { page } = app
  try {
    await forms(page).input.waitFor()
    await expectUntilVisible(switcherSelect(page), 'project switcher select')
    assert(app.trace.searchCalls.length === 0, 'restoring must not auto-search')
    assert(app.trace.compareCalls.length === 0, 'restoring must not auto-compare')
    await until(async () => ({
      ok: JSON.stringify(await libraryTitles(page)) === JSON.stringify([FU_A.title]),
      value: await libraryTitles(page),
    }), 'the first project opens with its own paper')

    // Switch to beta: only state restoration, zero requests.
    await switcherSelect(page).selectOption('p-beta')
    await until(async () => ({
      ok: JSON.stringify(await libraryTitles(page)) === JSON.stringify([FU_B.title]),
      value: await libraryTitles(page),
    }), 'switching to beta shows beta’s paper')
    assert(app.trace.searchCalls.length === 0, 'switching must not search')
    assert(app.trace.compareCalls.length === 0, 'switching must not compare')

    // Desktop switcher evidence with both projects listed.
    const switcherShot = join(harness.evidenceDir, 'desktop-1440x1000-switcher.png')
    const switcherCapture = await prepareFullPageCapture(page)
    await capture(page, switcherShot, { fullPage: true })

    // Create a new empty project: zero requests, empty library.
    await createProject(page)
    await until(async () => ({ ok: (await page.getByRole('article').count()) === 0 }), 'a new project starts empty')
    assert(app.trace.searchCalls.length === 0, 'creating must not search')
    const options = await switcherSelect(page).locator('option').count()
    assert(options === 3, `three projects after create, got ${options}`)

    // Delete the current (empty) project: the dialog focuses cancel by default.
    await page.getByRole('button', { name: '删除当前课题' }).click()
    await expectUntilVisible(deleteDialog(page), 'delete confirmation dialog')
    assert(await activeText(page) === '取消', `the dialog must default focus to cancel, got ${JSON.stringify(await activeText(page))}`)
    const dialogShot = join(harness.evidenceDir, 'desktop-1440x1000-delete-dialog.png')
    await capture(page, dialogShot)

    // Cancel keeps the project.
    await deleteDialog(page).getByRole('button', { name: '取消', exact: true }).click()
    await expectAbsent(deleteDialog(page), 'dialog after cancel')
    assert((await switcherSelect(page).locator('option').count()) === 3, 'cancel must not delete')

    // Confirm deletes the current project and opens the next one.
    await page.getByRole('button', { name: '删除当前课题' }).click()
    await expectUntilVisible(deleteDialog(page), 'delete dialog again')
    await deleteDialog(page).getByRole('button', { name: '确认删除' }).click()
    await expectAbsent(deleteDialog(page), 'dialog after confirm')
    await until(async () => ({ ok: (await switcherSelect(page).locator('option').count()) === 2 }), 'two projects after delete')
    assert(app.trace.searchCalls.length === 0, 'deleting must not search')
    assert(app.trace.compareCalls.length === 0, 'deleting must not compare')
    const stored = await readStored(page)
    assert(stored.length === 2 && !stored.some(project => project.title === ''), 'the empty project is gone, the two seeds survive')
    assert(stored.some(project => project.id === 'p-alpha') && stored.some(project => project.id === 'p-beta'), 'unopened projects are never discarded')

    // Mobile evidence: switcher + delete dialog at 390px. The rail is a drawer there, so the
    // reader opens it before touching the project controls.
    await page.setViewportSize({ width: 390, height: 844 })
    await sleep(300)
    await page.getByRole('button', { name: '打开导航' }).click()
    await expectUntilVisible(switcherSelect(page), 'switcher at 390px')
    const metrics = await page.evaluate(() => ({
      scrollWidth: document.documentElement.scrollWidth, innerWidth: window.innerWidth,
    }))
    assert(metrics.scrollWidth <= metrics.innerWidth, `mobile overflow: ${metrics.scrollWidth} > ${metrics.innerWidth}`)
    const mobileSwitcher = join(harness.evidenceDir, 'mobile-390x844-switcher.png')
    await capture(page, mobileSwitcher, { fullPage: true })
    await page.getByRole('button', { name: '删除当前课题' }).click()
    await expectUntilVisible(deleteDialog(page), 'delete dialog at 390px')
    const box = await deleteDialog(page).boundingBox()
    assert(box !== null && box.width <= metrics.innerWidth && box.x >= -1, `the dialog fits the viewport, got ${JSON.stringify(box)}`)
    const mobileDialog = join(harness.evidenceDir, 'mobile-390x844-delete-dialog.png')
    await capture(page, mobileDialog, { fullPage: false })
    await deleteDialog(page).getByRole('button', { name: '取消', exact: true }).click()
    await expectAbsent(deleteDialog(page), 'mobile dialog after cancel')

    const receipts = await app.finish()
    return {
      ...receipts, mobileMetrics: metrics, switcherCapture,
      screenshots: [
        { path: switcherShot, viewport: '1440x1000', state: 'project switcher with both seeded projects' },
        { path: dialogShot, viewport: '1440x1000', state: 'delete confirmation dialog, cancel focused' },
        { path: mobileSwitcher, viewport: '390x844', state: 'project switcher at 390px' },
        { path: mobileDialog, viewport: '390x844', state: 'delete dialog inside the mobile viewport' },
      ],
    }
  } catch (error) {
    await app.context.close()
    throw error
  }
}

/* ------------------------------------------------------------------ scenario 7 */

async function cancelOnSwitchScenario(browser, harness) {
  const slow = projectSeed({ id: 'p-slow', title: '慢追新课题', query: 'cancel probe' })
  const other = projectSeed({ id: 'p-other', title: '另一课题', query: 'other', papers: [keyed(FU_B)], seenKeys: [paperKey(FU_B)] })
  const app = await openApp(browser, harness, {
    search: (url, index) => (index === 0 ? { ...ok([FU_A]), delayMs: 1_500 } : ok([FU_C])),
    compare: () => { throw new Error('no compare on the follow-up path') },
    initScripts: [seedInit([slow, other])],
  })
  const { page } = app
  try {
    await forms(page).input.waitFor()
    await followButton(page).click()
    await followReceipt(page).getByText(/正在检查/).waitFor()
    assert(app.trace.searchCalls.length === 1, 'the follow-up issued one request')

    // Switch away while the check is in flight: the request is aborted and its answer dropped.
    await switcherSelect(page).selectOption('p-other')
    await until(async () => ({
      ok: JSON.stringify(await libraryTitles(page)) === JSON.stringify([FU_B.title]),
      value: await libraryTitles(page),
    }), 'the other project opens')
    await sleep(1_800)
    assert((await freshLinks(page).count()) === 0, 'the stale follow-up answer must never render')
    const regionText = await followRegion(page).innerText()
    assert(!regionText.includes(FU_A.title), `the cancelled check left a fresh list behind: ${regionText}`)
    assert(app.trace.searchCalls.length === 1, 'switching does not issue a new search')
    const stored = await readStored(page)
    const slowStored = stored.find(project => project.id === 'p-slow')
    assert(slowStored.papers.length === 0 && slowStored.lastCheckedAt === null, 'the cancelled check wrote nothing to its project')

    // M4 (Task 11): switching back to p-slow must not resurrect the aborted answer in its rightful
    // project either — no old fresh list, the default follow-up receipt, and no late storage write.
    await switcherSelect(page).selectOption('p-slow')
    await until(async () => ({
      ok: JSON.stringify(await libraryTitles(page)) === JSON.stringify([]),
      value: await libraryTitles(page),
    }), 'p-slow reopens with its empty library')
    await sleep(300)
    assert((await freshLinks(page).count()) === 0, 'M4: the aborted answer must not render after switching back')
    const backText = await followRegion(page).innerText()
    assert(!backText.includes(FU_A.title), `M4: the cancelled check left a fresh list in p-slow: ${backText}`)
    assert(backText.includes('点击「检查新文献」'), `M4: follow-up must be back at its default receipt, got: ${backText}`)
    const storedBack = await readStored(page)
    const slowBack = storedBack.find(project => project.id === 'p-slow')
    assert(slowBack.papers.length === 0 && slowBack.lastCheckedAt === null, 'M4: the late answer never wrote p-slow')
    assert(app.trace.searchCalls.length === 1, 'M4: switching back issues no request')

    const receipts = await app.finish({ abortedRequests: 1 })
    return { ...receipts }
  } catch (error) {
    await app.context.close()
    throw error
  }
}

/* ------------------------------------------------------------------ scenario 8 (F6) */

async function tamperedCacheScenario(browser, harness) {
  const paper = { ...keyed(FU_A), source: 'sample' }
  const columns = DEFAULT_COLUMNS
  const key = matrixCacheKey([paper], columns)
  const cell = (value, evidence) => ({ value, evidence })
  // A cache that bypassed validation: one legal cell, one fabricated name, one fabricated number.
  const matrix = {
    columns,
    rows: [{
      id: paper.id, title: paper.title,
      cells: {
        method: cell('在推理分支上搜索', 'We search over reasoning branches'),
        dataset: cell('ToolformerX 数据集', 'keep the promising ones'),
        metric: cell('准确率 99.9%', 'We search over reasoning branches'),
        limitation: cell('未知', ''),
      },
    }],
    filled: 3, total: 4, unknown: 1,
  }
  const seed = projectSeed({
    id: 'fu-tampered', title: '冻结示例：篡改缓存负控', query: 'reasoning branches',
    mode: 'sample', papers: [paper], seenKeys: [paper.key], matrixCache: { [key]: matrix },
  })
  const app = await openApp(browser, harness, {
    search: () => ok([]),
    compare: () => { throw new Error('the sample path must never call /compare') },
    initScripts: [seedInit([seed])],
  })
  const { page } = app
  try {
    await forms(page).input.waitFor()
    // The tampered-cache assertions read the comparison matrix, which now lives in its own tab panel.
    await activateTool(page, 'matrix')
    await until(async () => ({ ok: (await matrixRegion(page).locator('table').count()) === 1 }), 'the cached matrix renders')
    const regionText = await matrixRegion(page).innerText()
    assert(!regionText.includes('ToolformerX'), `the fabricated name must be re-validated to 未知: ${regionText}`)
    assert(!regionText.includes('99.9'), `the fabricated number must be re-validated to 未知: ${regionText}`)
    assert(regionText.includes(UNKNOWN_CELL_TEXT), `unknown cells must use the fixed wording: ${regionText}`)
    // The legal cell survives re-validation as an evidence button.
    await matrixRegion(page).getByRole('button', { name: /查看证据：《Audited Reasoning Branches》的「方法」/ }).waitFor()
    const unknownCells = await matrixRegion(page).getByText(UNKNOWN_CELL_TEXT, { exact: true }).count()
    assert(unknownCells === 3, `three cells must fall back to 未知, got ${unknownCells}`)
    assert(app.trace.searchCalls.length === 0 && app.trace.compareCalls.length === 0, 'the sample cache path issues no requests')
    const shot = join(harness.evidenceDir, 'desktop-1440x1000-tampered-cache.png')
    await capture(page, shot, { fullPage: true })
    const receipts = await app.finish()
    return { ...receipts, unknownCells, screenshots: [{ path: shot, viewport: '1440x1000', state: 'tampered cache re-validated: fabricated cells render 未知' }] }
  } catch (error) {
    await app.context.close()
    throw error
  }
}

/* ------------------------------------------------------------------ scenario 9 (I1) */

async function degenerateFullFailureScenario(browser, harness) {
  const stamp = '2026-11-01T00:00:00.000Z'
  const a = keyed(FU_A)
  const seed = projectSeed({
    id: 'fu-degenerate', title: '完全失败退化形态', query: 'degenerate probe',
    papers: [a], seenKeys: [a.key], lastCheckedAt: stamp, lastCheckFailedSources: ['crossref'],
  })
  const app = await openApp(browser, harness, {
    // The server's reachable complete-failure shape: HTTP 200, zero papers, all three live sources failed.
    // A real round-trip latency keeps the 正在检查 pending receipt observable: with an instant fixture
    // the pending and settled renders batch into one frame and the waitFor below would race (same
    // pattern as the M4 in-flight fixture). The atomicity assertions are unchanged.
    search: () => ({ ...ok([], ['crossref', 'openalex', 'arxiv']), delayMs: 400 }),
    compare: () => { throw new Error('no compare on the follow-up path') },
    initScripts: [seedInit([seed])],
  })
  const { page } = app
  try {
    await forms(page).input.waitFor()
    await followButton(page).click()
    await followReceipt(page).getByText(/正在检查/).waitFor()
    await until(async () => ({ ok: await followButton(page).isEnabled() }), 'the degenerate check settles')
    const receiptText = await followReceipt(page).innerText()
    assert((await followAlert(page).count()) === 1,
      `the 200 all-failed shape must surface the failure alert, receipt was: ${receiptText}`)
    const alertText = await followAlert(page).innerText()
    assert(alertText.includes('所有文献来源均未返回'), `the alert must use the all_sources_failed wording: ${alertText}`)
    assert(receiptText === '本次检查未成功，已见集合与上次检查时间保持不变。',
      `the atomic failure receipt is required, got: ${receiptText}`)
    assert((await page.getByText('检查完成：没有新文献。', { exact: true }).count()) === 0,
      'a fully failed check must not claim 检查完成：没有新文献。')
    assert((await followRegion(page).getByText(/部分来源未返回/).count()) === 0,
      'a totally failed check must not show the stale partial-source banner carried over from the prior search')
    const stored = (await readStored(page))[0]
    assert(stored.lastCheckedAt === stamp, `lastCheckedAt must stay ${stamp}, got ${stored.lastCheckedAt}`)
    assert(JSON.stringify(stored.seenKeys) === JSON.stringify([a.key]), 'seenKeys must stay exactly the seed')
    assert(app.trace.searchCalls.length === 1, `the failed check issued exactly one request, saw ${app.trace.searchCalls.length}`)

    // Evidence: the full-failure alert state on desktop and mobile.
    const desktopShot = join(harness.evidenceDir, 'desktop-1440x1000-all-sources-failed.png')
    await capture(page, desktopShot, { fullPage: true })
    await page.setViewportSize({ width: 390, height: 844 })
    await sleep(300)
    if (await page.locator('.shell__tools').getAttribute('data-open') !== 'true') {
      await page.getByRole('button', { name: /课题工具栏/ }).click()
    }
    await page.waitForFunction(() => document.querySelector('.shell__tools')?.getAttribute('data-open') === 'true')
    await expectUntilVisible(followRegion(page), 'follow-up region at 390px')
    const metrics = await page.evaluate(() => ({
      scrollWidth: document.documentElement.scrollWidth, innerWidth: window.innerWidth,
    }))
    assert(metrics.scrollWidth <= metrics.innerWidth,
      `mobile horizontal overflow: ${metrics.scrollWidth} > ${metrics.innerWidth}`)
    const mobileShot = join(harness.evidenceDir, 'mobile-390x844-all-sources-failed.png')
    await capture(page, mobileShot, { fullPage: true })
    await page.setViewportSize({ width: 1440, height: 1000 })

    const receipts = await app.finish()
    return {
      ...receipts, alert: alertText, lastCheckedAt: stored.lastCheckedAt, mobileMetrics: metrics,
      screenshots: [
        { path: desktopShot, viewport: '1440x1000', state: 'HTTP 200 all-sources-failed: alert + atomic receipt' },
        { path: mobileShot, viewport: '390x844', state: 'the same alert state at 390px, no horizontal overflow' },
      ],
    }
  } catch (error) {
    await app.context.close()
    throw error
  }
}

/* ------------------------------------------------------------------ scenario 10 (2-of-3 negative control) */

async function twoOfThreeFailedScenario(browser, harness) {
  const stamp = '2026-11-01T00:00:00.000Z'
  const a = keyed(FU_A)
  const seed = projectSeed({
    id: 'fu-two-of-three', title: '两源失败负控', query: 'two of three probe',
    papers: [a], seenKeys: [a.key], lastCheckedAt: stamp,
  })
  const app = await openApp(browser, harness, {
    // The third source succeeded with zero results: a successful check, not a complete failure.
    search: () => ok([], ['crossref', 'openalex']),
    compare: () => { throw new Error('no compare on the follow-up path') },
    initScripts: [seedInit([seed])],
  })
  const { page } = app
  try {
    await forms(page).input.waitFor()
    await checkFollow(page)
    const receiptText = await followReceipt(page).innerText()
    assert(receiptText === '检查完成：返回的来源中没有新文献。',
      `zero fresh with partial failure needs the honest receipt, got: ${receiptText}`)
    const regionText = await followRegion(page).innerText()
    assert(regionText.includes('Crossref') && regionText.includes('OpenAlex'),
      `both failed sources must be named, got: ${regionText}`)
    assert(regionText.includes('结果可能不完整'), `the partial-failure warning is required, got: ${regionText}`)
    assert(!regionText.includes('所有文献来源均未返回'), '2-of-3 failed is not a complete failure')
    assert((await followAlert(page).count()) === 0, 'a successful check must not raise the failure alert')
    const stored = (await readStored(page))[0]
    assert(stored.lastCheckedAt !== null && Date.parse(stored.lastCheckedAt) > Date.parse(stamp),
      `this successful check must advance lastCheckedAt, got ${stored.lastCheckedAt}`)
    assert(app.trace.searchCalls.length === 1, `one check is one search, saw ${app.trace.searchCalls.length}`)
    const receipts = await app.finish()
    return { ...receipts, receipt: receiptText, lastCheckedAt: stored.lastCheckedAt }
  } catch (error) {
    await app.context.close()
    throw error
  }
}

/* ------------------------------------------------------------------ scenario 11 (M1) */

async function reloadWarningScenario(browser, harness) {
  const seed = projectSeed({ id: 'fu-reload', title: '警告持久化', query: 'reload warning probe' })
  const app = await openApp(browser, harness, {
    search: () => ok([FU_D], ['arxiv']),
    compare: () => { throw new Error('no compare on the follow-up path') },
    initScripts: [seedInit([seed])],
  })
  const { page } = app
  try {
    await forms(page).input.waitFor()
    await checkFollow(page)
    await expectFresh(page, [FU_D], 'the partial check reports the returned paper')
    const beforeText = await followRegion(page).innerText()
    assert(beforeText.includes('arXiv'), `the failed source must be named before reload: ${beforeText}`)
    const storedBefore = (await readStored(page))[0]
    assert(JSON.stringify(storedBefore.lastCheckFailedSources) === JSON.stringify(['arxiv']), 'the warning is persisted')
    assert(storedBefore.lastCheckedAt !== null, 'the successful check stamped lastCheckedAt')
    const callsBeforeReload = app.trace.searchCalls.length

    await page.reload({ waitUntil: 'domcontentloaded' })
    await openToolCards(page, 'followup')
    await openLibraryDetails(page)
    await forms(page).input.waitFor()
    await until(async () => ({
      ok: (await followRegion(page).innerText()).includes('arXiv'),
    }), 'the persisted arXiv warning must survive a reload')
    const regionText = await followRegion(page).innerText()
    assert(regionText.includes('结果可能不完整'), `the warning wording survives the reload, got: ${regionText}`)
    assert(regionText.includes(`上次检查：${storedBefore.lastCheckedAt}`), 'the check stamp survives the reload')
    assert(app.trace.searchCalls.length === callsBeforeReload, 'a reload must not replay the search')
    assert((await freshLinks(page).count()) === 0, 'the session-only fresh list must not resurrect after reload')
    const storedAfter = (await readStored(page))[0]
    assert(storedAfter.lastCheckedAt === storedBefore.lastCheckedAt, 'reload does not move the stamp')
    assert(JSON.stringify(storedAfter.lastCheckFailedSources) === JSON.stringify(['arxiv']), 'reload keeps the persisted warning')

    const shot = join(harness.evidenceDir, 'desktop-1440x1000-reload-warning.png')
    const reloadEntrance = await waitForEntranceAnimations(page)
    await capture(page, shot, { fullPage: true })
    const receipts = await app.finish()
    return {
      ...receipts, regionText,
      reloadEntrance,
      screenshots: [{ path: shot, viewport: '1440x1000', state: 'after reload: persisted arXiv warning restored, fresh list gone' }],
    }
  } catch (error) {
    await app.context.close()
    throw error
  }
}

/* ------------------------------------------------------------------ scenario 12 (M5) */

async function searchInvalidatesFollowUpScenario(browser, harness) {
  const queryA = 'follow-up reset probe A'
  const queryB = 'brand new search probe B'
  const seed = projectSeed({ id: 'fu-reset', title: '新检索作废回执', query: queryA })
  const app = await openApp(browser, harness, {
    search: (url, index) => (index === 0 ? ok([FU_A]) : ok([FU_B], ['openalex'])),
    compare: () => { throw new Error('no compare on this path') },
    initScripts: [seedInit([seed])],
  })
  const { page } = app
  try {
    await forms(page).input.waitFor()
    await checkFollow(page)
    await expectFresh(page, [FU_A], 'the follow-up reports FU_A')
    assert(new URL(app.trace.searchCalls[0]).searchParams.get('q') === queryA, 'the first call is the follow-up on query A')

    // A new TopicSearch submit succeeds and updates the library: the old follow-up receipt is void.
    await forms(page).input.fill(queryB)
    await forms(page).search.click()
    await openLibraryDetails(page)
    await until(async () => ({
      ok: JSON.stringify(await libraryTitles(page)) === JSON.stringify([FU_B.title]),
      value: await libraryTitles(page),
    }), `the new search shows FU_B, got ${JSON.stringify(await libraryTitles(page))}`)
    assert(app.trace.searchCalls.length === 2, `one follow-up plus one search, saw ${app.trace.searchCalls.length}`)
    assert(new URL(app.trace.searchCalls[1]).searchParams.get('q') === queryB, 'the second call is the new query B')
    assert((await freshLinks(page).count()) === 0, 'the old FU_A fresh list must be invalidated by the new search')
    const receiptText = await followReceipt(page).innerText()
    assert(receiptText === '点击「检查新文献」按当前检索式复查，不会自动推送。',
      `the follow-up receipt resets to the default hint, got: ${receiptText}`)
    const regionText = await followRegion(page).innerText()
    assert(!regionText.includes(FU_A.title), `FU_A must not linger in the follow-up region: ${regionText}`)
    assert(regionText.includes('OpenAlex') && regionText.includes('结果可能不完整'),
      `the warning describes the latest successful update (this search), got: ${regionText}`)
    const stored = (await readStored(page))[0]
    assert(JSON.stringify(stored.lastCheckFailedSources) === JSON.stringify(['openalex']), 'the search persists its own failed sources')
    const receipts = await app.finish()
    return { ...receipts, receipt: receiptText, regionText }
  } catch (error) {
    await app.context.close()
    throw error
  }
}

/* ------------------------------------------------------------------ runner */

const SCENARIOS = [
  ['follow-up diff: 3 fresh -> only the 4th -> none, reload without replay', diffScenario],
  ['an excluded paper is never reported as fresh', excludedNotFreshScenario],
  ['complete failure keeps lastCheckedAt and seenKeys (atomicity)', failureAtomicityScenario],
  ['partial failure names the source and warns 结果可能不完整', partialFailureScenario],
  ['success list caps at 12 with 另有 N 篇', overflowScenario],
  ['switcher: create / switch / delete dialog, zero auto requests', switcherScenario],
  ['switching cancels an in-flight follow-up; switching back never resurrects it (M4)', cancelOnSwitchScenario],
  ['F6: tampered localStorage cache re-validated to 未知', tamperedCacheScenario],
  ['I1: HTTP 200 all-sources-failed stays atomic with the failure alert', degenerateFullFailureScenario],
  ['2-of-3 failed with zero fresh: honest receipt, stamp advances', twoOfThreeFailedScenario],
  ['M1: the persisted source warning survives a reload', reloadWarningScenario],
  ['M5: a successful new search voids the old follow-up receipt', searchInvalidatesFollowUpScenario],
]

export async function run(browser, harness) {
  const started = Date.now()
  const evidence = { baseUrl: harness.baseUrl, generatedAt: new Date().toISOString(), scenarios: [], failures: [] }
  for (const [name, scenario] of SCENARIOS) {
    try {
      const detail = await scenario(browser, harness)
      evidence.scenarios.push({ name, status: 'PASS', ...detail })
      console.log(`PASS  ${name}`)
    } catch (error) {
      const message = error instanceof Error ? error.message : String(error)
      evidence.failures.push({ name, error: message })
      console.log(`FAIL  ${name}\n      ${message.split('\n').join('\n      ')}`)
    }
  }
  const reportPath = await writeEvidence('browser-evidence.json', evidence, harness.evidenceDir)
  const passed = SCENARIOS.length - evidence.failures.length
  console.log(`\nscenarios ${passed}/${SCENARIOS.length} passed in ${((Date.now() - started) / 1000).toFixed(1)}s`)
  console.log(`evidence: ${reportPath}`)
  if (evidence.failures.length) {
    throw new Error(`${evidence.failures.length} of ${SCENARIOS.length} scenarios failed:\n`
      + evidence.failures.map(failure => `- ${failure.name}`).join('\n'))
  }
}

if (isDirectRun(import.meta.url)) {
  withHarness(run, { outputDir: evidenceDir }).catch(error => {
    console.error(`\nfollow-up e2e FAILED\n${error instanceof Error ? error.stack ?? error.message : String(error)}`)
    process.exitCode = 1
  })
}