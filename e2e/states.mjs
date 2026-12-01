/**
 * Task 11 browser scenarios: 加载/空/失败/离线/存储错误状态 + 移动布局 + 延期裁决 F7/F9/item 10.
 *
 * Runs against the real `dist` build served by `vite preview` in local Edge (e2e/harness.mjs).
 * Only two same-origin API routes may ever be requested — `/functions/v1/app/search` and
 * `/functions/v1/app/compare` — and both are fulfilled from fixtures in this file. The offline
 * scenario additionally fulfils the static document/assets from the real `dist` bytes on disk,
 * so no real literature source, model, database, cloud Function or other host is contacted.
 *
 * Scenario map (plan Task 11 Step 1 + controller rulings F7/F9/item 10):
 *   1 search 429: loading receipt, stable alert, cached papers kept, no retry (desktop + mobile)
 *   2 compare timeout: the client's own 45 s budget fires, stable alert, selection kept
 *   3 illegal model response: the undocumented {requestId, items} shape is refused (F7),
 *     a mismatched requestId and a non-JSON body are refused too
 *   4 no-abstract paper stays listed but unselectable (desktop + mobile)
 *   5 localStorage write failure warns without blocking (desktop + mobile)
 *   6 offline sample: the frozen sample opens with the network offline, zero API calls
 *   7 F9: sample exports carry -sample in all three file names, live exports do not
 *   8 item 10: HTTP 200 + zero papers + all live sources failed -> honest search wording,
 *     search atomicity (replace + stamp) unchanged
 *   9 item 10 negative control: 2-of-3 failed with zero papers -> normal 找到 0 篇 + partial note
 *  10 mobile 390x844: no page overflow, >=44px touch targets, named buttons, drawer close usable
 *
 * Evidence folder defaults to artifacts/2026-11-07-task-11-states (GREEN). The RED capture
 * overrides it with STATES_EVIDENCE=2026-11-07-task-11-states-red; the rounds never share a dir.
 */
import { readFile } from 'node:fs/promises'
import { dirname, join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

import { DEFAULT_COLUMNS } from '../functions/core/project.ts'
import { matrixCacheKey, validateMatrixPayload } from '../functions/core/matrix.ts'
import { paperKey } from '../functions/core/paper.ts'

import { assert, capture, captureElement, closeExportCenter, createProject, isDirectRun, openExportCenter, openLibraryDetails, openToolCards, withHarness, writeEvidence } from './harness.mjs'

const evidenceDir = resolve(
  dirname(fileURLToPath(import.meta.url)), '..', 'artifacts',
  process.env.STATES_EVIDENCE || '2026-11-07-task-11-states',
)
const distRoot = resolve(dirname(fileURLToPath(import.meta.url)), '..', 'dist')
const samplePapersPath = resolve(dirname(fileURLToPath(import.meta.url)), '..', 'src', 'demo', 'papers.json')
const sampleMatrixPath = resolve(dirname(fileURLToPath(import.meta.url)), '..', 'src', 'demo', 'sample-matrix.json')

const SEARCH_ROUTE = /\/functions\/v1\/app\/search(?:\?.*)?$/
const COMPARE_ROUTE = /\/functions\/v1\/app\/compare(?:\?.*)?$/
const EMPTY_SENTENCE = '没有找到论文，可缩短检索式或打开示例课题'
const NO_ABSTRACT_TEXT = '缺少摘要，不能比较'
const UNKNOWN_CELL_TEXT = '摘要中未找到可核验依据'
const ALL_FAILED_WORDING = '返回的来源中没有结果'
/** The client budget is 45 s; the mock answers one second later so the timeout really fires. */
const COMPARE_TIMEOUT_DELAY_MS = 46_000
const SETTLE_TIMEOUT_MS = 5_000

const sleep = ms => new Promise(done => setTimeout(done, ms))

/* ------------------------------------------------------------------ fixtures */

const ST_A = {
  id: 'st-a', title: 'Tree of Thoughts with Audited Evidence',
  abstract: 'We search over reasoning branches and keep the promising ones; the reported success rate rises by 15 points on Game of 24.',
  authors: ['Shunyu Yao', 'Dian Yu'], year: 2023, doi: null,
  url: 'https://example.test/st-a', source: 'arxiv', status: 'unread', exclusionReason: '', key: '',
}
const ST_B = {
  id: 'st-b', title: 'Verbal Feedback for Language Agents',
  abstract: 'Agents store reflections in episodic memory and retry; the pass rate reaches 91 percent on HumanEval.',
  authors: ['Noah Shinn'], year: 2023, doi: '10.1234/st.b',
  url: 'https://example.test/st-b', source: 'crossref', status: 'unread', exclusionReason: '', key: '',
}
const ST_C = {
  id: 'st-c', title: 'Sparse Memory Replays for Tool Use',
  abstract: 'The agent replays sparse tool traces to decide the next call.',
  authors: ['Li Wang'], year: 2024, doi: null,
  url: 'https://example.test/st-c', source: 'arxiv', status: 'unread', exclusionReason: '', key: '',
}
const ST_NO_ABSTRACT = { ...ST_C, id: 'st-no-abstract', title: 'Abstractless Preprint', abstract: '', url: 'https://example.test/st-no-abstract' }

const keyed = paper => ({ ...paper, key: paperKey(paper) })

function ok(papers, failedSources = []) {
  return { status: 200, contentType: 'application/json; charset=utf-8', body: JSON.stringify({ papers, failedSources }) }
}
function httpError(status, code) {
  return { status, contentType: 'application/json; charset=utf-8', body: JSON.stringify({ error: code }) }
}

/** The Task 7 success envelope `{ requestId, matrix }`, built from what the browser sent. */
function compareResponse(body, cells) {
  const rows = body.papers.map(paper => {
    const byKey = cells[paper.id] ?? {}
    const rowCells = {}
    for (const column of body.columns) {
      const pair = byKey[column.key]
      rowCells[column.key] = pair ? { value: pair[0], evidence: pair[1] } : { value: '未知', evidence: '' }
    }
    return { id: paper.id, title: paper.title, cells: rowCells }
  })
  const matrix = { columns: body.columns, rows, filled: rows.length, total: rows.length * body.columns.length, unknown: 0 }
  return { status: 200, contentType: 'application/json; charset=utf-8', body: JSON.stringify({ requestId: body.requestId, matrix }) }
}

const LEGAL_AND_FABRICATED = {
  'st-a': {
    method: ['在推理分支上搜索并保留有希望的分支', 'We search over reasoning branches and keep the promising ones'],
    dataset: ['="Game of 24" 数据集', 'the reported success rate rises by 15 points on Game of 24'],
  },
  'st-b': {
    method: ['Toolformer 自监督工具调用', 'Agents store reflections in episodic memory and retry'],
    dataset: ['HumanEval 编程基准', 'the pass rate reaches 91 percent on HumanEval'],
  },
}

/** The frozen sample Project, built with the production core functions (as src/demo/loadSample.ts). */
async function sampleSeed() {
  const snapshot = JSON.parse(await readFile(samplePapersPath, 'utf8'))
  const payload = JSON.parse(await readFile(sampleMatrixPath, 'utf8'))
  const papers = snapshot.papers.map(paper => ({ ...paper, key: paperKey(paper), source: 'sample', status: 'unread', exclusionReason: '' }))
  const matrix = validateMatrixPayload(payload, papers, DEFAULT_COLUMNS)
  const project = {
    schemaVersion: 1, id: 'sample-reasoning-and-tools', title: '冻结示例：推理、反思与工具使用',
    query: 'reasoning agents and tool use', mode: 'sample', papers,
    seenKeys: papers.map(paper => paper.key), columns: DEFAULT_COLUMNS,
    matrixCache: { [matrixCacheKey(papers, DEFAULT_COLUMNS)]: matrix },
    createdAt: snapshot.fetchedAt, updatedAt: snapshot.fetchedAt,
    lastCheckedAt: null, lastCheckFailedSources: [],
  }
  return { raw: JSON.stringify([project]), papers, matrix }
}

const seedInit = raw => ({ content: `window.localStorage.setItem('yanban.projects.v1', ${JSON.stringify(raw)})` })

const setItemThrowInit = { content: `
  window.__t11WriteAttempts = 0
  const original = window.Storage.prototype.setItem
  window.Storage.prototype.setItem = function (key, value) {
    if (String(key) === 'yanban.projects.v1') { window.__t11WriteAttempts += 1; throw new DOMException('simulated quota exceeded', 'QuotaExceededError') }
    return original.call(this, key, value)
  }
` }

const EXPORT_INIT = { content: `
  window.__t11Export = { created: [], revoked: [], clicks: [] }
  const create = URL.createObjectURL.bind(URL)
  URL.createObjectURL = function (blob) { const url = create(blob); window.__t11Export.created.push(url); return url }
  const revoke = URL.revokeObjectURL.bind(URL)
  URL.revokeObjectURL = function (url) { window.__t11Export.revoked.push(url); return revoke(url) }
  const click = HTMLAnchorElement.prototype.click
  HTMLAnchorElement.prototype.click = function () {
    if (this.hasAttribute('download')) { window.__t11Export.clicks.push({ href: this.href, name: this.download }); return undefined }
    return click.apply(this, arguments)
  }
` }

/* ------------------------------------------------------------------ app harness */

async function openApp(browser, harness, { search, compare, initScripts = [], offline = false }) {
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
    } catch { /* superseded or aborted by the client timeout */ }
  })

  if (offline) {
    // The last-registered route wins: same-origin static files are fulfilled from the real dist
    // bytes on disk (route.fulfill never touches the network, so offline emulation stays honest);
    // API paths fall back to the fixture handlers above, and anything else is blocked.
    await context.route('**/*', async route => {
      const url = new URL(route.request().url())
      if (url.hostname !== '127.0.0.1' || String(url.port) !== String(harness.port)) {
        trace.blocked.push(route.request().url())
        return route.abort('blockedbyclient')
      }
      if (SEARCH_ROUTE.test(url.pathname) || COMPARE_ROUTE.test(url.pathname)) return route.fallback()
      const relative = url.pathname === '/' ? 'index.html' : url.pathname.replace(/^\//, '')
      const target = resolve(distRoot, relative)
      if (!target.startsWith(distRoot)) return route.abort('blockedbyclient')
      try { await route.fulfill({ path: target }) } catch { return route.abort('blockedbyclient') }
    })
    await context.setOffline(true)
  }

  await page.goto(`${harness.baseUrl}/`, { waitUntil: 'domcontentloaded' })
  await openToolCards(page, 'matrix')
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

async function until(probe, message, timeoutMs = SETTLE_TIMEOUT_MS) {
  const deadline = Date.now() + timeoutMs
  for (;;) {
    const result = await probe()
    if (result.ok) return result.value
    if (Date.now() >= deadline) throw new Error(message ?? `condition not met within ${timeoutMs}ms`)
    await sleep(80)
  }
}

const forms = page => ({
  input: page.getByRole('textbox', { name: '课题关键词' }),
  search: page.getByRole('button', { name: '发送', exact: true }),
})
const searchReceipt = page => page.locator('.topic-search').getByRole('status')
const matrixRegion = page => page.getByRole('region', { name: '比较矩阵' })
const exportRegion = page => page.locator('.export-center')
const notice = page => matrixRegion(page).getByRole('alertdialog')
const drawer = page => page.getByRole('dialog', { name: '证据原文' })
const table = page => matrixRegion(page).locator('table')
const compareButton = page => matrixRegion(page).getByRole('button', { name: '开始比较', exact: true })
const checkboxFor = (page, paper) => matrixRegion(page).getByRole('checkbox', { name: paper.title })
const matrixFailure = page => matrixRegion(page).getByRole('alert')

async function submitSearch(page, query) {
  await forms(page).input.fill(query)
  await forms(page).search.click()
  await openLibraryDetails(page)
}
async function visibleTitles(page) {
  return (await page.getByRole('article').getByRole('link').evaluateAll(nodes => nodes.map(node => node.textContent ?? ''))).sort()
}
async function expectPapers(page, papers, where) {
  const expected = papers.map(paper => paper.title).sort()
  return until(async () => ({
    ok: JSON.stringify(await visibleTitles(page)) === JSON.stringify(expected),
    value: await visibleTitles(page),
  }), `${where}: expected ${JSON.stringify(expected)}, visible ${JSON.stringify(await visibleTitles(page))}`)
}
async function expectAbsent(locator, what) {
  return until(async () => ({ ok: (await locator.count()) === 0 }), `${what}: still present`)
}
async function expectUntilVisible(locator, what) {
  try { await locator.first().waitFor({ state: 'visible' }) } catch { throw new Error(`${what}: not visible`) }
}
async function checkBox(page, paper) {
  const box = checkboxFor(page, paper)
  const deadline = Date.now() + SETTLE_TIMEOUT_MS
  for (;;) {
    if (await box.isChecked().catch(() => false)) return
    if (Date.now() >= deadline) throw new Error(`selecting 《${paper.title}》 never stuck`)
    if (await box.isEnabled().catch(() => false)) await box.click({ timeout: 1_500 }).catch(() => undefined)
    await sleep(60)
  }
}
async function selectPapers(page, papers) {
  for (const paper of papers) await checkBox(page, paper)
}
async function startCompare(page) {
  await compareButton(page).click()
  if (await notice(page).count() > 0) await notice(page).getByRole('button', { name: '确认发送并比较' }).click()
}
async function mobileMetrics(page) {
  return page.evaluate(() => ({
    scrollWidth: document.documentElement.scrollWidth, innerWidth: window.innerWidth,
  }))
}
async function assertNoOverflow(page, where) {
  const metrics = await mobileMetrics(page)
  assert(metrics.scrollWidth <= metrics.innerWidth,
    `${where}: mobile horizontal overflow ${metrics.scrollWidth} > ${metrics.innerWidth}`)
  return metrics
}
async function readStored(page) {
  const raw = await page.evaluate(() => window.localStorage.getItem('yanban.projects.v1'))
  assert(raw !== null, 'localStorage must hold the project store')
  const projects = JSON.parse(raw)
  assert(Array.isArray(projects), 'the store is an array of Projects')
  return projects
}
const activeName = page => page.evaluate(() => {
  const node = document.activeElement
  if (!(node instanceof HTMLElement)) return ''
  return node.getAttribute('aria-label') ?? (node.textContent ?? '').trim()
})

/** Every visible button carries a non-empty accessible name (aria-label or text). */
async function unnamedButtons(page) {
  return page.evaluate(() => {
    const bad = []
    for (const button of document.querySelectorAll('button')) {
      const rect = button.getBoundingClientRect()
      if (rect.width === 0 || rect.height === 0) continue
      const name = (button.getAttribute('aria-label') ?? button.textContent ?? '').trim()
      if (name === '') bad.push(button.outerHTML.slice(0, 120))
    }
    return bad
  })
}

/* ------------------------------------------------------------------ scenario 1: search 429 */

async function search429Scenario(browser, harness) {
  const app = await openApp(browser, harness, {
    search: (url, index) => (index === 0 ? { ...ok([ST_A, ST_B]), delayMs: 600 } : httpError(429, 'upstream_rate_limited')),
    compare: () => { throw new Error('the search-failure path must never call /compare') },
  })
  const { page } = app
  try {
    await forms(page).input.waitFor()
    await forms(page).input.fill('rate limit probe')
    await forms(page).search.click()
    await openLibraryDetails(page)
    // Loading state: textual receipt (not colour alone) plus the disabled submit.
    await searchReceipt(page).getByText(/正在检索/).waitFor()
    assert(await searchReceipt(page).getAttribute('data-state') === 'loading', 'the loading receipt carries data-state=loading')
    assert(await forms(page).search.isDisabled(), 'the search button is disabled while loading')
    await expectPapers(page, [ST_A, ST_B], 'library after the first successful search')

    await submitSearch(page, 'second query hits 429')
    await page.getByRole('alert').getByText(/检索失败/).waitFor()
    const alertText = await page.getByRole('alert').innerText()
    assert(!alertText.includes('upstream_rate_limited') && !alertText.includes('429') && !alertText.includes('{'),
      `the 429 alert must stay stable wording, got: ${alertText}`)
    await expectPapers(page, [ST_A, ST_B], 'the cached library survives the 429')
    await searchReceipt(page).getByText(/检索未成功/).waitFor()
    assert(app.trace.searchCalls.length === 2, 'each submit issued exactly one request')
    await sleep(900)
    assert(app.trace.searchCalls.length === 2, 'no automatic retry after the 429')
    const stored = (await readStored(page))[0]
    assert(stored.query === 'rate limit probe' && stored.papers.length === 2, 'the failed search did not overwrite the store')

    const desktopShot = join(harness.evidenceDir, 'desktop-1440x1000-search-429.png')
    await capture(page, desktopShot, { fullPage: true })
    await page.setViewportSize({ width: 390, height: 844 })
    await sleep(300) // post-resize repaint settle (instrument discipline R10-F1-INST)
    const metrics = await assertNoOverflow(page, 'search 429 at 390px')
    const mobileShot = join(harness.evidenceDir, 'mobile-390x844-search-429.png')
    await capture(page, mobileShot, { fullPage: true, reveal: page.getByRole('alert').first() })

    const receipts = await app.finish({ allowedStatuses: [429] })
    return {
      ...receipts, alert: alertText, mobileMetrics: metrics,
      screenshots: [
        { path: desktopShot, viewport: '1440x1000', state: 'search 429: stable alert, cached papers kept' },
        { path: mobileShot, viewport: '390x844', state: 'the same 429 state at 390px, no overflow' },
      ],
    }
  } catch (error) {
    await app.context.close()
    throw error
  }
}

/* ------------------------------------------------------------------ scenario 2: compare timeout */

async function compareTimeoutScenario(browser, harness) {
  const app = await openApp(browser, harness, {
    search: () => ok([ST_A, ST_B]),
    // The answer lands after the client's own 45 s budget, so the timeout path really executes.
    compare: (body) => ({ ...compareResponse(body, LEGAL_AND_FABRICATED), delayMs: COMPARE_TIMEOUT_DELAY_MS }),
  })
  const { page } = app
  try {
    await forms(page).input.waitFor()
    await submitSearch(page, 'timeout probe')
    await expectPapers(page, [ST_A, ST_B], 'library before the slow compare')
    await selectPapers(page, [ST_A, ST_B])
    await startCompare(page)
    await matrixRegion(page).getByRole('status').getByText(/正在比较/).waitFor()
    assert(await compareButton(page).isDisabled(), 'the identical compare is disabled while loading')

    await matrixFailure(page).getByText(/比较超时/).waitFor({ timeout: 50_000 })
    const alertText = await matrixFailure(page).innerText()
    assert(alertText.includes('未自动重新提交'), `the timeout alert distinguishes server retry from client resubmission, got: ${alertText}`)
    assert((await table(page).count()) === 0, 'a timed-out compare shows no matrix')
    assert(await checkboxFor(page, ST_A).isChecked() && await checkboxFor(page, ST_B).isChecked(), 'the selection survives the timeout')
    assert(app.trace.compareCalls.length === 1, 'exactly one compare request was issued')
    const stored = (await readStored(page))[0]
    assert(Object.keys(stored.matrixCache).length === 0, 'nothing was cached from the timed-out compare')

    const shot = join(harness.evidenceDir, 'desktop-1440x1000-compare-timeout.png')
    await capture(page, shot, { fullPage: true })
    const receipts = await app.finish({ abortedRequests: 1 })
    return { ...receipts, alert: alertText, screenshots: [{ path: shot, viewport: '1440x1000', state: 'client 45s compare timeout: stable alert, selection kept' }] }
  } catch (error) {
    await app.context.close()
    throw error
  }
}

/* ------------------------------------------------------------------ scenario 3: illegal model response (F7) */

async function invalidModelResponseScenario(browser, harness) {
  const app = await openApp(browser, harness, {
    search: () => ok([ST_A, ST_B]),
    // Each answer carries a real round-trip latency: compare/submit clears the previous alert
    // (App.tsx) and the refusal re-sets it only when the body lands. With an instant fixture both
    // renders batch into one frame, so the cleared state would never be observable and the
    // "no stale receipt" probe below would race. 400ms models the network honestly.
    compare: (body, index) => {
      if (index === 0) {
        // The undocumented legacy shape: F7 requires the client to refuse it.
        return {
          status: 200, contentType: 'application/json; charset=utf-8', delayMs: 400,
          body: JSON.stringify({
            requestId: body.requestId,
            items: [{ id: 'st-a', method: { answer: '在推理分支上搜索', evidence: 'We search over reasoning branches' } }],
          }),
        }
      }
      if (index === 1) {
        return { status: 200, contentType: 'application/json; charset=utf-8', delayMs: 400, body: JSON.stringify({ requestId: 'not-my-request', matrix: { rows: [] } }) }
      }
      return { status: 200, contentType: 'application/json; charset=utf-8', delayMs: 400, body: 'this is not json' }
    },
  })
  const { page } = app
  try {
    await forms(page).input.waitFor()
    await submitSearch(page, 'invalid response probe')
    await expectPapers(page, [ST_A, ST_B], 'library before the invalid answers')
    await selectPapers(page, [ST_A, ST_B])

    const readings = []
    for (const label of ['items shape', 'mismatched requestId', 'non-JSON body']) {
      await compareButton(page).click()
      await notice(page).getByRole('button', { name: '确认发送并比较' }).click()
      // The submit clears the previous alert first, so waitFor cannot catch a stale receipt.
      await expectAbsent(matrixFailure(page), `${label}: previous alert cleared by the submit`)
      await matrixFailure(page).getByText(/比较响应格式不正确/).waitFor()
      const alertText = await matrixFailure(page).innerText()
      assert((await table(page).count()) === 0, `${label}: an invalid answer must not render a matrix`)
      assert(!alertText.includes('{') && !alertText.includes('not json'), `${label}: the alert never echoes the body: ${alertText}`)
      readings.push({ label, alert: alertText })
    }
    assert(app.trace.compareCalls.length === 3, 'three invalid answers are three requests, no retry')
    const stored = (await readStored(page))[0]
    assert(Object.keys(stored.matrixCache).length === 0, 'no invalid answer was cached')

    const shot = join(harness.evidenceDir, 'desktop-1440x1000-invalid-model-response.png')
    await capture(page, shot, { fullPage: true })
    const receipts = await app.finish()
    return { ...receipts, readings, screenshots: [{ path: shot, viewport: '1440x1000', state: 'illegal model responses refused with the stable invalid_response alert' }] }
  } catch (error) {
    await app.context.close()
    throw error
  }
}

/* ------------------------------------------------------------------ scenario 4: no abstract */

async function noAbstractScenario(browser, harness) {
  const app = await openApp(browser, harness, {
    search: () => ok([ST_A, ST_NO_ABSTRACT]),
    compare: () => { throw new Error('an unselectable paper can never reach /compare') },
  })
  const { page } = app
  try {
    await forms(page).input.waitFor()
    await submitSearch(page, 'no abstract probe')
    await expectPapers(page, [ST_A, ST_NO_ABSTRACT], 'both papers stay listed')
    await matrixRegion(page).getByText(NO_ABSTRACT_TEXT, { exact: true }).waitFor()
    assert(await checkboxFor(page, ST_NO_ABSTRACT).isDisabled(), 'the abstractless paper is unselectable')
    assert(await compareButton(page).isDisabled(), 'compare stays disabled without a valid selection')
    await checkBox(page, ST_A)
    assert(await compareButton(page).isDisabled(), 'one selected paper is still below the minimum')
    assert(app.trace.compareCalls.length === 0, 'no request is possible')

    const desktopShot = join(harness.evidenceDir, 'desktop-1440x1000-no-abstract.png')
    const unselectableCard = page.getByRole('article').filter({ hasText: ST_NO_ABSTRACT.title })
    await capture(page, desktopShot, { fullPage: true, reveal: unselectableCard })
    await page.setViewportSize({ width: 390, height: 844 })
    await sleep(300)
    const metrics = await assertNoOverflow(page, 'no-abstract at 390px')
    const mobileShot = join(harness.evidenceDir, 'mobile-390x844-no-abstract.png')
    await capture(page, mobileShot, { fullPage: true, reveal: unselectableCard })
    const receipts = await app.finish()
    return {
      ...receipts, mobileMetrics: metrics,
      screenshots: [
        { path: desktopShot, viewport: '1440x1000', state: 'abstractless paper listed with the fixed note' },
        { path: mobileShot, viewport: '390x844', state: 'the same state at 390px' },
      ],
    }
  } catch (error) {
    await app.context.close()
    throw error
  }
}

/* ------------------------------------------------------------------ scenario 5: storage write failure */

async function storageWriteFailureScenario(browser, harness) {
  const app = await openApp(browser, harness, {
    search: () => ok([ST_A, ST_B]),
    compare: () => { throw new Error('no compare on the storage path') },
    initScripts: [setItemThrowInit],
  })
  const { page } = app
  try {
    await forms(page).input.waitFor()
    await submitSearch(page, 'quota probe')
    await expectPapers(page, [ST_A, ST_B], 'rendering continues after the failing save')
    const warning = page.getByRole('status').filter({ hasText: '本机保存失败' })
    await expectUntilVisible(warning, 'the save-failure warning is a role=status receipt')
    await expectUntilVisible(page.getByRole('button', { name: '导出当前课题' }), 'export offered on save failure')
    const persisted = await page.evaluate(() => window.localStorage.getItem('yanban.projects.v1'))
    assert(persisted === null, `a failing setItem must not persist anything, stored ${JSON.stringify(persisted)}`)
    const attempts = await page.evaluate(() => window.__t11WriteAttempts)
    assert(attempts >= 1, 'the app really attempted the failing persist')
    const warningViewport = await warning.evaluate(node => {
      const rect = node.getBoundingClientRect()
      return { top: rect.top, bottom: rect.bottom, height: innerHeight, inViewport: rect.top >= 0 && rect.bottom <= innerHeight }
    })
    assert(warningViewport.inViewport, `the desktop save-failure warning must be inside the captured viewport: ${JSON.stringify(warningViewport)}`)
    const warningPaint = await until(() => warning.evaluate(node => ({
      opacity: Number(getComputedStyle(node).opacity),
      animationCount: node.getAnimations().length,
    })).then(value => ({ ok: value.opacity === 1, value })), 'the save-failure warning never became fully painted')
    assert(warningPaint.opacity === 1, `the save-failure warning must be fully painted before capture: ${JSON.stringify(warningPaint)}`)

    const desktopShot = join(harness.evidenceDir, 'desktop-1440x1000-storage-failure.png')
    const warningShot = join(harness.evidenceDir, 'desktop-1440x1000-storage-warning.png')
    await captureElement(page, warning, warningShot)
    await capture(page, desktopShot, { fullPage: true })
    await page.setViewportSize({ width: 390, height: 844 })
    await sleep(300)
    const metrics = await assertNoOverflow(page, 'storage failure at 390px')
    const mobileShot = join(harness.evidenceDir, 'mobile-390x844-storage-failure.png')
    await capture(page, mobileShot, { fullPage: true })
    const receipts = await app.finish()
    return {
      ...receipts, writeAttempts: attempts, mobileMetrics: metrics, warningViewport, warningPaint,
      screenshots: [
        { path: warningShot, viewport: '1440x1000', state: 'save-failure warning and export escape hatch, element capture' },
        { path: desktopShot, viewport: '1440x1000', state: 'save failure: role=status warning + export escape hatch' },
        { path: mobileShot, viewport: '390x844', state: 'the same warning at 390px' },
      ],
    }
  } catch (error) {
    await app.context.close()
    throw error
  }
}

/* ------------------------------------------------------------------ scenario 6: offline sample */

async function offlineSampleScenario(browser, harness) {
  const seed = await sampleSeed()
  const app = await openApp(browser, harness, {
    search: () => { throw new Error('the offline sample must never search') },
    compare: () => { throw new Error('the offline sample must never compare') },
    initScripts: [seedInit(seed.raw)],
    offline: true,
  })
  const { page } = app
  try {
    await forms(page).input.waitFor()
    await page.getByText('冻结示例', { exact: true }).first().waitFor()
    await expectPapers(page, seed.papers, 'the frozen sample library opens offline')
    await until(async () => ({ ok: (await table(page).count()) === 1 }), 'the sample matrix renders offline')
    assert(app.trace.searchCalls.length === 0 && app.trace.compareCalls.length === 0, 'the offline sample issues zero API calls')

    // The evidence drawer is fully usable with the network offline.
    const react = seed.papers.find(paper => paper.id === '2210.03629')
    const trigger = matrixRegion(page).getByRole('button', { name: /^查看证据：《ReAct/ }).first()
    const triggerName = await trigger.evaluate(node => node.getAttribute('aria-label') ?? '')
    await trigger.click()
    await expectUntilVisible(drawer(page), 'offline evidence drawer')
    await drawer(page).getByRole('heading', { name: react.title }).waitFor()
    const drawerShot = join(harness.evidenceDir, 'desktop-1440x1000-offline-drawer.png')
    await capture(page, drawerShot)
    await page.keyboard.press('Escape')
    await expectAbsent(drawer(page), 'offline drawer after Escape')
    assert(await activeName(page) === triggerName, 'Escape restores focus to the cell offline')

    const desktopShot = join(harness.evidenceDir, 'desktop-1440x1000-offline-sample.png')
    await capture(page, desktopShot, { fullPage: true })
    await page.setViewportSize({ width: 390, height: 844 })
    await sleep(300)
    const metrics = await assertNoOverflow(page, 'offline sample at 390px')
    const mobileShot = join(harness.evidenceDir, 'mobile-390x844-offline-sample.png')
    await capture(page, mobileShot, { fullPage: true })
    const receipts = await app.finish()
    return {
      ...receipts, mobileMetrics: metrics,
      screenshots: [
        { path: desktopShot, viewport: '1440x1000', state: 'frozen sample opened with the network offline' },
        { path: drawerShot, viewport: '1440x1000', state: 'offline evidence drawer' },
        { path: mobileShot, viewport: '390x844', state: 'offline sample at 390px' },
      ],
    }
  } catch (error) {
    await app.context.close()
    throw error
  }
}

/* ------------------------------------------------------------------ scenario 7: export naming (F9) */

async function exportNamingScenario(browser, harness) {
  const seed = await sampleSeed()
  const app = await openApp(browser, harness, {
    search: () => ok([ST_A, ST_B]),
    compare: () => { throw new Error('the export path must never compare') },
    initScripts: [seedInit(seed.raw), EXPORT_INIT],
  })
  const { page } = app
  try {
    await forms(page).input.waitFor()
    await expectPapers(page, seed.papers, 'sample library before the exports')
    await until(async () => ({ ok: (await table(page).count()) === 1 }), 'sample matrix before the exports')

    await openExportCenter(page)
    await exportRegion(page).getByRole('button', { name: '导出当前文献 CSV' }).click()
    await exportRegion(page).getByRole('button', { name: '导出比较矩阵 CSV' }).click()
    await exportRegion(page).getByRole('button', { name: '导出课题 Markdown' }).click()
    await sleep(150)
    const sampleClicks = await page.evaluate(() => window.__t11Export.clicks)
    assert(sampleClicks.length === 3, `three sample downloads, saw ${sampleClicks.length}`)
    assert(sampleClicks.every(click => click.name.includes('-sample')),
      `F9: every sample export name carries -sample, got ${JSON.stringify(sampleClicks.map(click => click.name))}`)
    assert(/-sample\.csv$/.test(sampleClicks[0].name), `papers CSV name, got ${sampleClicks[0].name}`)
    assert(/-sample-matrix\.csv$/.test(sampleClicks[1].name), `matrix CSV name, got ${sampleClicks[1].name}`)
    assert(/-sample\.md$/.test(sampleClicks[2].name), `markdown name, got ${sampleClicks[2].name}`)

    // Live mode negative control: a fresh live project exports without the frozen marker.
    await closeExportCenter(page)
    await createProject(page)
    await submitSearch(page, 'export live probe')
    await expectPapers(page, [ST_A, ST_B], 'live library before the exports')
    await openExportCenter(page)
    assert(await exportRegion(page).getByRole('button', { name: '导出比较矩阵 CSV' }).isDisabled(), 'no live matrix yet')
    await exportRegion(page).getByRole('button', { name: '导出当前文献 CSV' }).click()
    await exportRegion(page).getByRole('button', { name: '导出课题 Markdown' }).click()
    await sleep(150)
    const allClicks = await page.evaluate(() => window.__t11Export.clicks)
    assert(allClicks.length === 5, `five downloads total, saw ${allClicks.length}`)
    const liveClicks = allClicks.slice(3)
    assert(liveClicks.every(click => !click.name.includes('-sample')),
      `F9: live export names must not carry -sample, got ${JSON.stringify(liveClicks.map(click => click.name))}`)
    assert(liveClicks[0].name === 'export live probe.csv', `live papers CSV name, got ${liveClicks[0].name}`)
    assert(liveClicks[1].name === 'export live probe.md', `live markdown name, got ${liveClicks[1].name}`)

    const shot = join(harness.evidenceDir, 'desktop-1440x1000-export-naming.png')
    await capture(page, shot, { fullPage: true })
    const receipts = await app.finish()
    return {
      ...receipts, sampleNames: sampleClicks.map(click => click.name), liveNames: liveClicks.map(click => click.name),
      screenshots: [{ path: shot, viewport: '1440x1000', state: 'live export menu after the sample -sample downloads' }],
    }
  } catch (error) {
    await app.context.close()
    throw error
  }
}

/* ------------------------------------------------------------------ scenario 8: item 10 all-sources-failed search */

async function allSourcesFailedSearchScenario(browser, harness) {
  const app = await openApp(browser, harness, {
    // The server's reachable complete-failure shape: HTTP 200, zero papers, every live source failed.
    search: () => ok([], ['crossref', 'openalex', 'arxiv']),
    compare: () => { throw new Error('no compare on the search path') },
  })
  const { page } = app
  try {
    await forms(page).input.waitFor()
    await submitSearch(page, 'degenerate search probe')
    await until(async () => ({
      ok: (await searchReceipt(page).innerText()).includes(ALL_FAILED_WORDING),
    }), `item 10: the all-failed search shape needs the honest wording, receipt was: ${await searchReceipt(page).innerText()}`)
    const receiptText = await searchReceipt(page).innerText()
    assert(!receiptText.includes('检索完成'), `the degenerate shape must not claim 检索完成: ${receiptText}`)
    assert(!receiptText.includes('找到 0 篇'), `the degenerate shape must not claim 找到 0 篇: ${receiptText}`)
    assert((await page.getByRole('alert').count()) === 0, 'search atomicity is unchanged: the 200 shape is not an alert')
    const emptyText = await page.locator('.library__empty').innerText()
    assert(emptyText.includes(ALL_FAILED_WORDING), `the empty state stays honest too, got: ${emptyText}`)

    // Atomicity negative control: the legal replacement still stamps the project.
    const stored = (await readStored(page))[0]
    assert(stored.query === 'degenerate search probe' && stored.mode === 'live', 'the search still owns the project query')
    assert(stored.papers.length === 0 && stored.seenKeys.length === 0, 'the empty result legally replaces the library')
    assert(stored.lastCheckedAt !== null, 'the successful replacement still stamps lastCheckedAt')
    assert(JSON.stringify(stored.lastCheckFailedSources) === JSON.stringify(['crossref', 'openalex', 'arxiv']), 'the failed sources are persisted')
    assert(app.trace.searchCalls.length === 1, 'exactly one search request')

    const desktopShot = join(harness.evidenceDir, 'desktop-1440x1000-search-all-sources-failed.png')
    await capture(page, desktopShot, { fullPage: true, reveal: '.library__empty' })
    await page.setViewportSize({ width: 390, height: 844 })
    await sleep(300)
    const metrics = await assertNoOverflow(page, 'all-sources-failed search at 390px')
    const mobileShot = join(harness.evidenceDir, 'mobile-390x844-search-all-sources-failed.png')
    await capture(page, mobileShot, { fullPage: true, reveal: '.library__empty' })
    const receipts = await app.finish()
    return {
      ...receipts, receipt: receiptText, emptyText, mobileMetrics: metrics,
      screenshots: [
        { path: desktopShot, viewport: '1440x1000', state: 'HTTP 200 all-sources-failed search: honest wording, atomic stamp' },
        { path: mobileShot, viewport: '390x844', state: 'the same state at 390px' },
      ],
    }
  } catch (error) {
    await app.context.close()
    throw error
  }
}

/* ------------------------------------------------------------------ scenario 9: item 10 negative control (2-of-3) */

async function twoOfThreeSearchScenario(browser, harness) {
  const app = await openApp(browser, harness, {
    search: () => ok([], ['crossref', 'openalex']),
    compare: () => { throw new Error('no compare on the search path') },
  })
  const { page } = app
  try {
    await forms(page).input.waitFor()
    await submitSearch(page, 'two of three search probe')
    await searchReceipt(page).getByText(/找到 0 篇/).waitFor()
    const receiptText = await searchReceipt(page).innerText()
    assert(receiptText.includes('检索完成'), `a 2-of-3 failure is still a successful search: ${receiptText}`)
    assert(receiptText.includes('部分来源未返回'), `the partial-failure note is required: ${receiptText}`)
    assert(!receiptText.includes(ALL_FAILED_WORDING), '2-of-3 must not use the complete-failure wording')
    assert((await page.getByRole('alert').count()) === 0, 'no failure alert for a successful search')
    await page.getByText(EMPTY_SENTENCE, { exact: true }).waitFor()
    const receipts = await app.finish()
    return { ...receipts, receipt: receiptText }
  } catch (error) {
    await app.context.close()
    throw error
  }
}

/* ------------------------------------------------------------------ scenario 10: mobile touch targets + drawer */

async function mobileTouchTargetsScenario(browser, harness) {
  const app = await openApp(browser, harness, {
    search: () => ok([ST_A, ST_B, ST_C]),
    compare: body => compareResponse(body, LEGAL_AND_FABRICATED),
  })
  const { page } = app
  try {
    await forms(page).input.waitFor()
    await submitSearch(page, 'mobile touch probe')
    await expectPapers(page, [ST_A, ST_B, ST_C], 'library before the compare')
    await selectPapers(page, [ST_A, ST_B])
    await startCompare(page)
    await matrixRegion(page).getByRole('status').getByText(/比较完成/).waitFor()
    await until(async () => ({ ok: (await table(page).count()) === 1 }), 'matrix with unknown cells')
    // A custom column adds the small 移除 control to the audit surface.
    await matrixRegion(page).getByRole('button', { name: '添加自定义列' }).click()
    await matrixRegion(page).getByRole('textbox', { name: '自定义列名称' }).fill('风险')
    await matrixRegion(page).getByRole('button', { name: '添加此列' }).click()
    await until(async () => ({ ok: (await matrixRegion(page).getByRole('button', { name: /移除自定义列/ }).count()) === 1 }), 'the remove control exists')
    // The added column changed the cache key: compare again so the audit sees real cell buttons.
    await startCompare(page)
    await matrixRegion(page).getByRole('status').getByText(/比较完成/).waitFor()
    await until(async () => ({ ok: (await table(page).count()) === 1 }), 'the five-column matrix renders')

    await page.setViewportSize({ width: 390, height: 844 })
    await page.getByRole('button', { name: '展开工具：切换课题工具栏' }).click()
    await sleep(300)
    const metrics = await assertNoOverflow(page, 'mobile matrix at 390px')

    // Touch targets: every visible button/select/text input >=44x44; a checkbox's label is its target.
    const targets = await page.evaluate(() => {
      const out = []
      for (const el of document.querySelectorAll('button, select, textarea, input[type="text"], input[type="checkbox"]')) {
        const rect = el.getBoundingClientRect()
        if (rect.width === 0 || rect.height === 0) continue
        // Closed drawers are translated off-screen; their compact icon controls are neither
        // visible nor touchable here, so the 44px rule applies only to targets inside the viewport.
        if (rect.right <= 0 || rect.left >= innerWidth || rect.bottom <= 0 || rect.top >= innerHeight) continue
        const label = el.closest('label')
        const target = el.type === 'checkbox' && label ? label.getBoundingClientRect() : rect
        out.push({
          tag: el.tagName.toLowerCase(), type: el.type ?? '',
          name: (el.getAttribute('aria-label') ?? el.textContent ?? '').trim().slice(0, 40),
          width: Math.round(target.width * 10) / 10, height: Math.round(target.height * 10) / 10,
        })
      }
      return out
    })
    const tooSmall = targets.filter(target => target.width < 44 || target.height < 44)
    assert(tooSmall.length === 0, `mobile touch targets must be >=44px, too small: ${JSON.stringify(tooSmall)}`)
    const unnamed = await unnamedButtons(page)
    assert(unnamed.length === 0, `every button needs an accessible name, unnamed: ${JSON.stringify(unnamed)}`)

    const matrixShot = join(harness.evidenceDir, 'mobile-390x844-matrix-touch.png')
    await capture(page, matrixShot, { fullPage: true })

    // The drawer fits and never covers its own close button.
    await matrixRegion(page).getByRole('button', { name: /^查看证据：《Tree of Thoughts/ }).first().click()
    await expectUntilVisible(drawer(page), 'drawer at 390px')
    const closeButton = drawer(page).getByRole('button', { name: '关闭证据' })
    const box = await closeButton.boundingBox()
    assert(box !== null && box.x >= 0 && box.y >= 0 && box.x + box.width <= metrics.innerWidth,
      `the close button stays inside the viewport, got ${JSON.stringify(box)}`)
    const hittable = await closeButton.evaluate(button => {
      const rect = button.getBoundingClientRect()
      const hit = document.elementFromPoint(rect.x + rect.width / 2, rect.y + rect.height / 2)
      return hit === button || button.contains(hit)
    })
    assert(hittable, 'the drawer must not cover its close button')
    const drawerShot = join(harness.evidenceDir, 'mobile-390x844-drawer-close.png')
    await capture(page, drawerShot, { fullPage: false })
    await closeButton.click()
    await expectAbsent(drawer(page), 'drawer after clicking close at 390px')
    await assertNoOverflow(page, 'after closing the drawer')

    const receipts = await app.finish()
    return {
      ...receipts, mobileMetrics: metrics, touchTargets: targets.length,
      screenshots: [
        { path: matrixShot, viewport: '390x844', state: 'matrix + custom column at 390px, all touch targets >=44px' },
        { path: drawerShot, viewport: '390x844', state: 'evidence drawer with an unobstructed close button' },
      ],
    }
  } catch (error) {
    await app.context.close()
    throw error
  }
}

/* ------------------------------------------------------------------ runner */

const SCENARIOS = [
  ['search 429: loading receipt, stable alert, cache kept, no retry', search429Scenario],
  ['compare timeout: the client 45s budget fires with a stable alert', compareTimeoutScenario],
  ['illegal model response: items shape / wrong requestId / non-JSON refused', invalidModelResponseScenario],
  ['no-abstract paper stays listed but unselectable', noAbstractScenario],
  ['storage write failure warns without blocking', storageWriteFailureScenario],
  ['offline sample opens with zero API calls', offlineSampleScenario],
  ['F9: sample export names carry -sample, live names do not', exportNamingScenario],
  ['item 10: all-sources-failed search uses honest wording, atomicity unchanged', allSourcesFailedSearchScenario],
  ['item 10 negative control: 2-of-3 failed keeps 找到 0 篇 + partial note', twoOfThreeSearchScenario],
  ['mobile 390px: overflow, 44px targets, named buttons, drawer close usable', mobileTouchTargetsScenario],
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
    console.error(`\nstates e2e FAILED\n${error instanceof Error ? error.stack ?? error.message : String(error)}`)
    process.exitCode = 1
  })
}