/**
 * Task 8 browser scenario: 文献库与真实检索界面.
 *
 * Runs against the real `dist` build served by `vite preview` in local Edge.
 * The only endpoint any request may reach is the same-origin preview server, and
 * the search glob in `SEARCH_ROUTE` is the single mocked route. No real literature source,
 * model, database or other external host is ever contacted.
 *
 * Fix round 1 adds: the excluded-row reason editor (Important 1), partial malformed
 * payloads (Important 2), reason accessible names carrying the paper title (Minor 1),
 * the restore-clears-reason persistence assertion (Minor 2, tightening), the redirect
 * wording pin (Minor 3, tightening) and three controlled storage-failure scenarios
 * (Minor 5, coverage additions for behaviour the original brief already required).
 *
 * Task 11 (R10-1) replaces the stale multi-project scenario: the 「只打开第一个」 warning and the
 * "search never rewrites the store" rule were superseded by the Task 10 switcher. The scenario now
 * pins switcher reachability, byte-identical closed entries and a normally persisting active entry.
 */
import { existsSync } from 'node:fs'
import { readFile } from 'node:fs/promises'
import { dirname, join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

import { assert, capture, closeExportCenter, createProject, isDirectRun, openExportCenter, openLibraryDetails, openToolCards, waitForEntranceAnimations, withHarness, writeEvidence } from './harness.mjs'

/** Task 11 hygiene: LIBRARY_EVIDENCE overrides the folder (RED uses *-red); the historical
 * task-8 evidence directories are never rewritten. */
const fixEvidenceDir = resolve(
  dirname(fileURLToPath(import.meta.url)), '..', 'artifacts',
  process.env.LIBRARY_EVIDENCE || '2026-11-07-task-11-library',
)

/**
 * The single mocked endpoint from the brief (the search glob over `functions/v1/app/search`).
 * A Playwright glob cannot carry the query string, so the same route is matched with an
 * anchored pattern on the path instead.
 */
const SEARCH_ROUTE = /\/functions\/v1\/app\/search(?:\?.*)?$/
const EMPTY_SENTENCE = '没有找到论文，可缩短检索式或打开示例课题'
const SETTLE_TIMEOUT_MS = 4_000

/** Fixtures shaped exactly like the Function's `SearchResult` success payload. */
const PAPER_A = {
  id: '2305.10601', title: 'Tree of Thoughts: Deliberate Problem Solving with Large Language Models',
  abstract: 'We explore the ability of language models to solve hard problems by searching over diverse reasoning branches and keeping the promising ones.',
  authors: ['Shunyu Yao', 'Dian Yu', 'Jeffrey Zhao'], year: 2023, doi: null,
  url: 'https://arxiv.org/abs/2305.10601', source: 'arxiv', status: 'unread', exclusionReason: '', key: '',
}
const PAPER_B = {
  id: 'w2947168803', title: 'Reflexion: Language Agents with Verbal Reinforcement Learning',
  abstract: 'Agents reflect on previous failures and store that feedback in episodic memory to improve the next attempt.',
  authors: ['Noah Shinn', 'Federico Cassano'], year: 2023, doi: '10.48550/arXiv.2302.04761',
  url: 'https://arxiv.org/abs/2302.04761', source: 'crossref', status: 'unread', exclusionReason: '', key: '',
}

const sleep = ms => new Promise(done => setTimeout(done, ms))
const escapeRegExp = value => value.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')

function ok(papers, failedSources = []) {
  return { status: 200, contentType: 'application/json; charset=utf-8', body: JSON.stringify({ papers, failedSources }) }
}

function httpError(status, code) {
  return { status, contentType: 'application/json; charset=utf-8', body: JSON.stringify({ error: code }) }
}

/** Polls a cheap probe until it reports `ok`, so React re-renders never race the assertions. */
async function until(probe, message) {
  const deadline = Date.now() + SETTLE_TIMEOUT_MS
  for (;;) {
    const result = await probe()
    if (result.ok) return result.value
    if (Date.now() >= deadline) throw new Error(message ?? `condition not met within ${SETTLE_TIMEOUT_MS}ms`)
    await sleep(80)
  }
}

/**
 * One context per scenario: same-origin-only network guard, the search mock, and the
 * console/network collectors. `mock(url, index)` returns the fulfilment descriptor.
 * `initScripts` run in the page before any app code (used by the controlled storage scenarios).
 */
async function openApp(browser, harness, mock, { initScripts = [] } = {}) {
  const context = await browser.newContext({ viewport: { width: 1440, height: 1000 }, locale: 'zh-CN' })
  context.setDefaultTimeout(5_000)
  const page = await context.newPage()
  const trace = { searchCalls: [], blocked: [], requestFailures: [], console: [] }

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
    const descriptor = mock(route.request().url(), trace.searchCalls.length)
    trace.searchCalls.push(route.request().url())
    try {
      if (descriptor.delayMs) await sleep(descriptor.delayMs)
      await route.fulfill({
        status: descriptor.status ?? 200,
        contentType: descriptor.contentType ?? 'application/json; charset=utf-8',
        headers: descriptor.headers,
        body: descriptor.body ?? '',
      })
    } catch {
      // The page aborted this request on purpose (stale supersession); nothing else to do.
    }
  })

  await page.goto(`${harness.baseUrl}/`, { waitUntil: 'domcontentloaded' })
  await openToolCards(page, 'matrix')
  await openLibraryDetails(page)

  /**
   * Closes the context and asserts the request guard plus the per-scenario error budget.
   * `allowedStatuses` lists the HTTP statuses this scenario injected on purpose: Chromium logs
   * one "Failed to load resource" console error per such response, which is the injected fault
   * itself and therefore explained. Anything else, and every page error, fails the scenario.
   */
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
    // The only tolerated request-failure shape is net::ERR_ABORTED on the mocked search route,
    // which is how the browser reports both a client-cancelled body and a manual redirect.
    const cancels = trace.requestFailures.filter(failure =>
      failure.error === 'net::ERR_ABORTED' && /\/functions\/v1\/app\/search/.test(failure.url))
    const otherFailures = trace.requestFailures.filter(failure => !cancels.includes(failure))
    assert(otherFailures.length === 0, `unexpected request failures: ${JSON.stringify(otherFailures)}`)
    assert(cancels.length === abortedRequests,
      `expected ${abortedRequests} deliberately cancelled bodies, saw ${JSON.stringify(cancels)}`)
    return {
      searchCalls: trace.searchCalls,
      requestFailures: trace.requestFailures,
      consoleMessages: trace.console,
      declaredResourceErrors: declared,
    }
  }
  return { context, page, trace, finish }
}

const forms = page => ({
  input: page.getByRole('textbox', { name: '课题关键词' }),
  button: page.getByRole('button', { name: '发送', exact: true }),
  status: page.getByRole('status'),
  alert: page.getByRole('alert'),
  filter: page.getByRole('combobox', { name: '论文筛选' }),
})

async function submitSearch(page, query) {
  const { input, button } = forms(page)
  await input.fill(query)
  await button.click()
  await openLibraryDetails(page)
}

const articleFor = (page, paper) => page.getByRole('article').filter({ has: page.getByRole('link', { name: paper.title }) })

/** Two frames that claim different states must not be the same bytes; otherwise one of them proves nothing. */
async function assertFramesDiffer(first, second, claim) {
  const { createHash } = await import('node:crypto')
  const shaOf = async path => createHash('sha256').update(await readFile(path)).digest('hex')
  const [a, b] = [await shaOf(first), await shaOf(second)]
  assert(a !== b, `${claim}: ${first} and ${second} are byte-identical (${a.slice(0, 12)}), so one frame is not evidence of its state`)
  return { first: a, second: b }
}

async function visibleTitles(page) {
  return page.getByRole('article').getByRole('link').evaluateAll(nodes => nodes.map(node => node.textContent ?? ''))
}

async function expectPapers(page, papers, where) {
  const expected = papers.map(paper => paper.title).sort()
  return until(async () => {
    const titles = (await visibleTitles(page)).sort()
    return { ok: JSON.stringify(titles) === JSON.stringify(expected), value: titles }
  }, `${where}: expected papers ${JSON.stringify(expected)}, visible ${JSON.stringify(await visibleTitles(page))}`)
}

async function expectAbsent(locator, what) {
  return until(async () => ({ ok: (await locator.count()) === 0 }), `${what}: still present`)
}

/** Returns the paper's status select and proves its accessible name carries the title. */
async function statusSelectOf(page, paper) {
  const article = articleFor(page, paper)
  await expectUntilVisible(article, `article for ${paper.id}`)
  const select = article.getByRole('combobox')
  const labels = await select.evaluate(element => Array.from(element.labels ?? []).map(label => label.textContent ?? ''))
  assert(labels.some(text => text.includes(paper.title)),
    `status select accessible name must include the paper title, labels were ${JSON.stringify(labels)}`)
  return select
}

/**
 * Minor 1: the exclusion-reason field must carry the paper title in its accessible name,
 * matching the status select pattern. Returns the input inside the paper's article.
 */
async function reasonInputOf(page, paper) {
  const article = articleFor(page, paper)
  await expectUntilVisible(article, `article for ${paper.id}`)
  const input = article.getByRole('textbox')
  const labels = await input.evaluate(element => Array.from(element.labels ?? []).map(label => label.textContent ?? ''))
  assert(labels.some(text => text.includes('排除理由') && text.includes(paper.title)),
    `reason input accessible name must include 排除理由 and the paper title, labels were ${JSON.stringify(labels)}`)
  return input
}

async function expectUntilVisible(locator, what) {
  try { await locator.first().waitFor({ state: 'visible' }) } catch {
    throw new Error(`${what}: not visible`)
  }
}

async function expectValue(locator, expected, what) {
  return until(async () => {
    const value = await locator.inputValue()
    return { ok: value === expected, value }
  }, `${what}: expected ${JSON.stringify(expected)}, got ${JSON.stringify(await locator.inputValue())}`)
}

async function readStoredProjects(page) {
  const entries = await page.evaluate(() => {
    const all = []
    for (let index = 0; index < window.localStorage.length; index += 1) {
      const key = window.localStorage.key(index)
      all.push({ key, raw: window.localStorage.getItem(key) })
    }
    return all
  })
  assert(entries.length === 1, `expected exactly one localStorage entry, got ${JSON.stringify(entries.map(e => e.key))}`)
  const projects = JSON.parse(entries[0].raw)
  assert(Array.isArray(projects) && projects.length === 1, 'localStorage must hold a single Project instance')
  return projects
}

/* ------------------------------------------------------------------ scenarios */

async function excludePaper(page, paper, reason) {
  const select = await statusSelectOf(page, paper)
  await select.selectOption({ label: '已排除' })
  const reasonInput = await reasonInputOf(page, paper)
  await reasonInput.fill(reason)
  await page.getByRole('button', { name: '保存排除理由' }).click()
}

async function goldenScenario(browser, harness) {
  const app = await openApp(browser, harness, () => ok([PAPER_A, PAPER_B]))
  const { page } = app
  const { input, button, status, filter } = forms(page)
  try {
    await input.waitFor()
    assert(await button.isDisabled(), 'send starts disabled while the composer input is empty')

    // A blank query never hits the network: send stays disabled and Enter is guarded.
    await input.fill('   ')
    assert(await button.isDisabled(), 'blank query must keep the send action disabled')
    await input.press('Enter')
    assert(app.trace.searchCalls.length === 0, 'blank query must not submit a search')

    await submitSearch(page, 'language agents')
    await expectPapers(page, [PAPER_A, PAPER_B], 'after the search')
    await status.getByText(/找到 2 篇/).waitFor()

    // Exclude A: the reason field must be reachable before the row leaves the main list.
    const selectA = await statusSelectOf(page, PAPER_A)
    await selectA.selectOption({ label: '已排除' })
    const reasonInput = await reasonInputOf(page, PAPER_A)
    await reasonInput.fill('不相关')
    await expectValue(reasonInput, '不相关', 'reason draft')

    // Desktop evidence frame: search form, receipt, both papers and the open exclusion editor.
    const desktopList = join(harness.evidenceDir, 'desktop-1440x1000.png')
    await expectPapers(page, [PAPER_A, PAPER_B], 'before the desktop screenshot')
    await capture(page, desktopList, { fullPage: true })

    await page.getByRole('button', { name: '保存排除理由' }).click()

    await expectAbsent(articleFor(page, PAPER_A), 'excluded paper in the default list')
    await expectPapers(page, [PAPER_B], 'default list after excluding')

    // The 已排除 filter lists it with the reason and a native restore button.
    await filter.selectOption('excluded')
    const excluded = articleFor(page, PAPER_A)
    await expectUntilVisible(excluded, 'excluded paper under the 已排除 filter')
    await expectValue(await reasonInputOf(page, PAPER_A), '不相关', 'stored exclusion reason')
    const restore = excluded.getByRole('button', { name: new RegExp(`恢复《${escapeRegExp(PAPER_A.title)}》`) })
    await expectUntilVisible(restore, 'restore button')

    // Filter switching must not refetch or overwrite the Project.
    assert(app.trace.searchCalls.length === 1, `filter switching must not refetch, saw ${app.trace.searchCalls.length} calls`)

    await restore.click()
    await expectAbsent(articleFor(page, PAPER_A), 'restored paper under the 已排除 filter')
    await filter.selectOption('all')
    await expectPapers(page, [PAPER_A, PAPER_B], 'default list after restore')
    await expectValue(await statusSelectOf(page, PAPER_A), 'unread', 'status after restore')
    assert(app.trace.searchCalls.length === 1, `restore must not refetch, saw ${app.trace.searchCalls.length} calls`)

    // Minor 2 (fix round 1): restore must also clear the stored reason, not only the status.
    await until(async () => {
      const restored = (await readStoredProjects(page))[0].papers.find(paper => paper.id === PAPER_A.id)
      return { ok: restored?.status === 'unread' && restored?.exclusionReason === '', value: restored }
    }, 'restore must persist status unread and exclusionReason cleared')

    // Re-exclude, reload from localStorage, the exact reason must survive.
    await excludePaper(page, PAPER_A, '不相关')
    const projects = await readStoredProjects(page)
    const persisted = projects[0].papers.find(paper => paper.id === PAPER_A.id)
    assert(persisted?.status === 'excluded', 'persisted status is excluded')
    assert(persisted?.exclusionReason === '不相关', 'persisted reason is 不相关')

    await page.reload({ waitUntil: 'domcontentloaded' })
    await openToolCards(page, 'matrix')
    await openLibraryDetails(page)
    await expectPapers(page, [PAPER_B], 'default list after reload')
    await filter.selectOption('excluded')
    await expectUntilVisible(articleFor(page, PAPER_A), 'excluded paper after reload')
    await expectValue(await reasonInputOf(page, PAPER_A), '不相关', 'exclusion reason after reload')
    await status.getByText(/缓存/).first().waitFor()

    // Screenshots: desktop excluded view after the reload, then the mobile list.
    const desktopExcluded = join(harness.evidenceDir, 'desktop-1440x1000-excluded.png')
    const reloadEntrance = await waitForEntranceAnimations(page)
    await capture(page, desktopExcluded, { fullPage: true, reveal: await reasonInputOf(page, PAPER_A) })

    await articleFor(page, PAPER_A).getByRole('button', { name: /^恢复/ }).click()
    await expectAbsent(articleFor(page, PAPER_A), 'restored paper before the mobile shot')
    await filter.selectOption('all')
    await page.setViewportSize({ width: 390, height: 844 })
    await openLibraryDetails(page)
    await expectPapers(page, [PAPER_A, PAPER_B], 'mobile screenshot state')
    const metrics = await page.evaluate(() => ({
      scrollWidth: document.documentElement.scrollWidth,
      innerWidth: window.innerWidth,
      bodyScrollWidth: document.body.scrollWidth,
    }))
    assert(metrics.scrollWidth <= metrics.innerWidth,
      `mobile horizontal overflow: scrollWidth ${metrics.scrollWidth} > innerWidth ${metrics.innerWidth}`)
    const mobileShot = join(harness.evidenceDir, 'mobile-390x844.png')
    await capture(page, mobileShot, { fullPage: false })
    // The list scrolls inside its own container, so a full-page shot is the same bytes as the
    // first screen unless the second card is brought into view first.
    const mobileFull = join(harness.evidenceDir, 'mobile-390x844-full.png')
    await capture(page, mobileFull, { fullPage: true, reveal: articleFor(page, PAPER_B) })
    const mobileFrameHashes = await assertFramesDiffer(mobileShot, mobileFull, 'mobile first screen vs second card')

    const evidence = await app.finish()
    return {
      ...evidence,
      mobileMetrics: metrics,
      mobileFrameHashes,
      reloadEntrance,
      screenshots: [
        { path: desktopList, viewport: '1440x1000', state: 'both papers with the pending exclusion reason' },
        { path: desktopExcluded, viewport: '1440x1000', state: '已排除 filter after reload with the persisted reason' },
        { path: mobileShot, viewport: '390x844', state: 'default filter, first screen, no horizontal overflow' },
        { path: mobileFull, viewport: '390x844', state: 'same list scrolled to the second card, proving the inner container scrolls' },
      ],
    }
  } catch (error) {
    await app.context.close()
    throw error
  }
}

async function loadingAndStaleScenario(browser, harness) {
  const app = await openApp(browser, harness, (url, index) => (
    index === 0 ? { ...ok([PAPER_A]), delayMs: 1_200 } : ok([PAPER_B])
  ))
  const { page } = app
  const { input, button, status, filter } = forms(page)
  try {
    await input.waitFor()
    await input.fill('slow first query')
    await button.click()
    await openLibraryDetails(page)
    await status.getByText(/正在检索/).waitFor()
    assert(await button.isDisabled(), 'search button must be disabled while loading')
    assert(app.trace.searchCalls.length === 1, 'first search issued')

    // Re-submitting the in-flight query is not a second search.
    await input.press('Enter')
    await sleep(150)
    assert(app.trace.searchCalls.length === 1, `duplicate query while loading must not search, saw ${app.trace.searchCalls.length}`)

    // A different query supersedes the in-flight one and its stale answer must not render.
    await input.fill('newer query')
    await input.press('Enter')
    await status.getByText(/找到 1 篇/).waitFor()
    await expectPapers(page, [PAPER_B], 'after the superseding search')
    assert(app.trace.searchCalls.length === 2, `expected two search requests, saw ${app.trace.searchCalls.length}`)
    assert(new URL(app.trace.searchCalls[1]).searchParams.get('q') === 'newer query', 'second request carries the new query')

    await sleep(1_400)
    await expectPapers(page, [PAPER_B], 'after the stale response would have landed')
    await expectValue(filter, 'all', 'filter untouched by the stale response')
    await status.getByText(/newer query/).waitFor()
    const projects = await readStoredProjects(page)
    assert(projects[0].query === 'newer query', 'persisted query belongs to the newest search')
    assert(projects[0].papers.length === 1 && projects[0].papers[0].id === PAPER_B.id, 'persisted papers are the newest result')
    assert(/^(doi|title):/.test(projects[0].papers[0].key), `papers need a stable client-assigned key, got ${projects[0].papers[0].key}`)

    // The aborted in-flight request is the one declared failure of this scenario.
    return await app.finish({ abortedRequests: 1 })
  } catch (error) {
    await app.context.close()
    throw error
  }
}

async function emptyResultScenario(browser, harness) {
  const app = await openApp(browser, harness, () => ok([]))
  const { page } = app
  try {
    await forms(page).input.waitFor()
    await submitSearch(page, 'a very narrow query')
    await expectUntilVisible(page.getByText(EMPTY_SENTENCE, { exact: true }), 'empty result sentence')
    await expectAbsent(page.getByRole('article'), 'articles after an empty success')
    // The empty success is still a success: it must survive a reload as the cached state.
    await page.reload({ waitUntil: 'domcontentloaded' })
    await openToolCards(page, 'matrix')
    await openLibraryDetails(page)
    await until(async () => ({ ok: (await page.getByRole('article').count()) === 0 }), 'articles still present after reload')
    return await app.finish()
  } catch (error) {
    await app.context.close()
    throw error
  }
}

async function failureKeepsCacheScenario(browser, harness) {
  const app = await openApp(browser, harness, (url, index) => (index === 0 ? ok([PAPER_A, PAPER_B]) : httpError(500, 'internal_error')))
  const { page } = app
  const { status, alert } = forms(page)
  try {
    await forms(page).input.waitFor()
    await submitSearch(page, 'cached query')
    await expectPapers(page, [PAPER_A, PAPER_B], 'before the failing search')

    await submitSearch(page, 'failing query')
    await alert.getByText(/检索失败/).waitFor()
    await expectPapers(page, [PAPER_A, PAPER_B], 'papers after the failing search')

    const alertText = await alert.innerText()
    assert(!alertText.includes('internal_error'), `alert must not echo the stable upstream code: ${alertText}`)
    assert(!alertText.includes('{'), `alert must not contain a raw response body: ${alertText}`)
    const bodyText = await page.locator('body').innerText()
    assert(bodyText.includes('缓存'), `cached-result marker must be visible; body started with:\n${bodyText.slice(0, 400)}`)
    assert(bodyText.includes('cached query'), 'the last successful query stays labelled')
    // The failed attempt is echoed as the user's own conversation message; the success receipts
    // (composer status + Agent status lines) must still name only the last successful query.
    const receiptText = await page.locator('.topic-search [role="status"]').innerText()
    const agentStatusTexts = await page.locator('.message--agent .message__status').allInnerTexts()
    assert(!receiptText.includes('failing query') && agentStatusTexts.every(text => !text.includes('failing query')),
      'a failed query must not be presented as the successful one')
    assert(app.trace.searchCalls.length === 2, 'each search issued exactly once')
    const projects = await readStoredProjects(page)
    assert(projects[0].query === 'cached query', 'failed search does not overwrite the stored query')
    assert(projects[0].papers.length === 2, 'failed search does not overwrite the stored papers')
    await status.getByText(/缓存|上次成功/).first().waitFor()
    return await app.finish({ allowedStatuses: [500] })
  } catch (error) {
    await app.context.close()
    throw error
  }
}

/**
 * `expectedAborts` counts the requests Chromium reports as net::ERR_ABORTED for this case:
 * either the client cancelling a body it refuses to read (401/403/non-JSON) or a redirect
 * handled by `redirect: 'manual'`, which the network stack also reports as aborted.
 */
const ERROR_CASES = [
  { name: 'http 401', descriptor: httpError(401, 'unauthorized'), expect: /未授权/, expectedAborts: 1 },
  { name: 'http 403', descriptor: httpError(403, 'forbidden'), expect: /拒绝/, expectedAborts: 1 },
  { name: '400 invalid_input', descriptor: httpError(400, 'invalid_input'), expect: /检索词/, expectedAborts: 0 },
  { name: '503 service_not_configured', descriptor: httpError(503, 'service_not_configured'), expect: /未配置/, expectedAborts: 0 },
  { name: '504 upstream_timeout', descriptor: httpError(504, 'upstream_timeout'), expect: /超时/, expectedAborts: 0 },
  { name: '500 internal_error', descriptor: httpError(500, 'internal_error'), expect: /失败/, expectedAborts: 0 },
  { name: 'non-json content type', descriptor: { status: 200, contentType: 'text/html; charset=utf-8', body: '<html>gateway page</html>' }, expect: /格式/, expectedAborts: 1 },
  // Minor 3 (fix round 1): exact wording so a generic failure text cannot pass this case.
  { name: 'redirect', descriptor: { status: 302, headers: { location: 'https://evil.example.test/steal' }, body: '' }, expect: /重定向/, expectedAborts: 1 },
]

async function errorMappingScenario(browser, harness) {
  const observed = []
  for (const testCase of ERROR_CASES) {
    const app = await openApp(browser, harness, () => testCase.descriptor)
    try {
      await forms(app.page).input.waitFor()
      await submitSearch(app.page, 'mapping probe')
      await app.page.getByRole('alert').getByText(testCase.expect).waitFor()
      await expectAbsent(app.page.getByRole('article'), `articles for ${testCase.name}`)
      const alertText = await app.page.getByRole('alert').innerText()
      assert(!/gateway page|evil\.example|steal/.test(alertText), `${testCase.name}: alert leaks upstream detail: ${alertText}`)
      const evidence = await app.finish({
        allowedStatuses: [testCase.descriptor.status],
        abortedRequests: testCase.expectedAborts,
      })
      observed.push({ name: testCase.name, alert: alertText })
      observed.at(-1).searchCalls = evidence.searchCalls.length
    } catch (error) {
      await app.context.close()
      throw new Error(`${testCase.name}: ${error instanceof Error ? error.message : String(error)}`, { cause: error })
    }
  }
  return { observed }
}

/**
 * Important 1 (fix round 1): an already-excluded row shows an editable reason field;
 * editing and saving it must open a draft for that same paper and really persist.
 * Cancel must discard the draft without touching the stored reason.
 */
async function excludedReasonEditorScenario(browser, harness) {
  const app = await openApp(browser, harness, () => ok([PAPER_A, PAPER_B]))
  const { page } = app
  const { filter } = forms(page)
  const storedPaper = async () => (await readStoredProjects(page))[0].papers.find(paper => paper.id === PAPER_A.id)
  try {
    await forms(page).input.waitFor()
    await submitSearch(page, 'language agents')
    await expectPapers(page, [PAPER_A, PAPER_B], 'after the search')

    await excludePaper(page, PAPER_A, '不相关')
    await filter.selectOption('excluded')
    const article = articleFor(page, PAPER_A)
    await expectUntilVisible(article, 'excluded paper under the 已排除 filter')
    // Located without the title assertion so this scenario's RED points at the discard itself.
    const reasonInput = article.getByRole('textbox')
    await expectValue(reasonInput, '不相关', 'the stored reason is shown on the excluded row')

    await reasonInput.fill('主题不匹配')
    await expectValue(reasonInput, '主题不匹配', 'the edited reason stays in the field (no silent discard)')
    await article.getByRole('button', { name: '保存排除理由' }).click()
    await until(async () => {
      const persisted = await storedPaper()
      return { ok: persisted?.status === 'excluded' && persisted?.exclusionReason === '主题不匹配', value: persisted }
    }, 'saving the edited reason must persist {excluded, 主题不匹配}')

    await reasonInput.fill('随手草稿')
    await article.getByRole('button', { name: '取消' }).click()
    await expectValue(article.getByRole('textbox'), '主题不匹配', 'cancel reverts the field to the stored reason')
    const afterCancel = await storedPaper()
    assert(afterCancel.status === 'excluded' && afterCancel.exclusionReason === '主题不匹配',
      `cancel must not change the stored reason, got ${JSON.stringify(afterCancel)}`)

    await page.reload({ waitUntil: 'domcontentloaded' })
    await openToolCards(page, 'matrix')
    await openLibraryDetails(page)
    await filter.selectOption('excluded')
    await expectUntilVisible(articleFor(page, PAPER_A), 'excluded paper after reload')
    await expectValue(await reasonInputOf(page, PAPER_A), '主题不匹配', 'edited reason after reload')
    await expectValue(await statusSelectOf(page, PAPER_A), 'excluded', 'the paper remains excluded after reload')
    // Visual evidence of the path this round fixes: an excluded row whose reason was edited and saved.
    const editedShot = join(harness.evidenceDir, 'desktop-1440x1000-excluded-reason-edited.png')
    const reloadEntrance = await waitForEntranceAnimations(page)
    // The sticky composer paints over the reason row in a full-page shot, so bring the edited row
    // into the first viewport; without this the frame is byte-identical to the plain excluded shot.
    await capture(page, editedShot, { fullPage: true, reveal: await reasonInputOf(page, PAPER_A) })
    const excludedShot = join(harness.evidenceDir, 'desktop-1440x1000-excluded.png')
    const editedFrameHashes = existsSync(excludedShot)
      ? await assertFramesDiffer(excludedShot, editedShot, 'persisted reason vs plain excluded row')
      : { skipped: 'golden-path excluded frame not present in this evidence dir' }
    const evidence = await app.finish()
    return {
      ...evidence,
      reloadEntrance,
      editedFrameHashes,
      screenshots: [{ path: editedShot, viewport: '1440x1000', state: '已排除 filter, edited reason 主题不匹配 saved and persisted after reload' }],
    }
  } catch (error) {
    await app.context.close()
    throw error
  }
}

/**
 * Important 2 (fix round 1): one malformed paper record must not discard the valid ones.
 * The second call has every record invalid, which still normalizes to invalid_response.
 */
async function partialMalformedPayloadScenario(browser, harness) {
  const malformed = Object.fromEntries(Object.entries(PAPER_B).filter(([field]) => field !== 'url'))
  const app = await openApp(browser, harness, (url, index) => (index === 0 ? ok([PAPER_A, malformed]) : ok([malformed])))
  const { page } = app
  const { status, alert } = forms(page)
  try {
    await forms(page).input.waitFor()
    await submitSearch(page, 'partial payload')
    await expectPapers(page, [PAPER_A], 'the one valid paper of the partial payload renders')
    await status.getByText(/找到 1 篇/).waitFor()
    assert((await alert.count()) === 0, 'a partial payload is a successful search, not an invalid_response alert')
    assert(app.trace.searchCalls.length === 1, `the partial payload issued exactly one request, saw ${app.trace.searchCalls.length}`)
    // Visual evidence: one valid card rendered, receipt counts it as a success, no failure region.
    const partialShot = join(harness.evidenceDir, 'desktop-1440x1000-partial-payload.png')
    await capture(page, partialShot, { fullPage: true })

    await submitSearch(page, 'all malformed')
    await alert.getByText(/格式/).waitFor()
    await expectPapers(page, [PAPER_A], 'the all-invalid payload must not wipe the cached papers')
    const evidence = await app.finish()
    return {
      ...evidence,
      screenshots: [{ path: partialShot, viewport: '1440x1000', state: 'partial payload: the valid paper renders, receipt says 找到 1 篇' }],
    }
  } catch (error) {
    await app.context.close()
    throw error
  }
}

/* ------------------------------------------------- storage failure (coverage additions)
 * These three scenarios characterize behaviour the original brief already required
 * (nonblocking save failure, corrupt storage is never overwritten, one-project guard);
 * they are fix-round coverage additions, expected to pass against the pre-fix build. */

const setItemThrowInit = { content: `
  window.__t8WriteAttempts = 0
  const original = window.Storage.prototype.setItem
  window.Storage.prototype.setItem = function (key, value) {
    if (String(key) === 'yanban.projects.v1') { window.__t8WriteAttempts += 1; throw new DOMException('simulated quota exceeded', 'QuotaExceededError') }
    return original.call(this, key, value)
  }
` }

const corruptSeedInit = { content: `window.localStorage.setItem('yanban.projects.v1', '{corrupt-seed')` }

const multiProjectSeedInit = { content: `
  const stamp = '2026-11-05T00:00:00.000Z'
  const project = (id, title) => ({ schemaVersion: 1, id, title, query: title, mode: 'live', papers: [], seenKeys: [],
    columns: [], matrixCache: {}, createdAt: stamp, updatedAt: stamp, lastCheckedAt: null, lastCheckFailedSources: [] })
  window.localStorage.setItem('yanban.projects.v1', JSON.stringify([project('p-first-seed', '第一个课题'), project('p-second-seed', '第二个课题')]))
` }

async function checkRecoveryDownload(page, recovery) {
  await createProject(page)
  await page.getByRole('button', { name: '打开示例课题', exact: true }).click()
  await openToolCards(page, 'matrix')
  await page.getByRole('region', { name: '比较矩阵' }).getByRole('table').waitFor()
  await openExportCenter(page)
  const regular = page.locator('.export-center').getByRole('button', { name: '导出课题 Markdown' })
  const download = async button => {
    const [file] = await Promise.all([page.waitForEvent('download'), button.click()])
    return { name: file.suggestedFilename(), bytes: await readFile(await file.path()) }
  }
  const normal = await download(regular)
  await closeExportCenter(page)
  const rescued = await download(recovery)
  assert(normal.name.endsWith('-sample.md'), 'the sample filename must identify the frozen example')
  assert(normal.bytes.toString('utf8').includes('\n## 当前比较的证据\n'), 'the sample must include current matrix evidence')
  assert(rescued.name === normal.name && rescued.bytes.equals(normal.bytes), 'the recovery button must download the same file')
  return { filename: rescued.name, bytes: rescued.bytes.length }
}

async function storageWriteFailureScenario(browser, harness) {
  const app = await openApp(browser, harness, () => ok([PAPER_A, PAPER_B]), { initScripts: [setItemThrowInit] })
  const { page } = app
  try {
    await forms(page).input.waitFor()
    await submitSearch(page, 'quota probe')
    await expectPapers(page, [PAPER_A, PAPER_B], 'rendering continues after the failing save')
    const warning = page.getByRole('status').filter({ hasText: '本机保存失败' })
    const recovery = warning.getByRole('button', { name: '导出当前课题' })
    await expectUntilVisible(recovery, 'export control offered on save failure')
    const recoveryDownload = await checkRecoveryDownload(page, recovery)
    const persisted = await page.evaluate(() => window.localStorage.getItem('yanban.projects.v1'))
    assert(persisted === null, `a failing setItem must not persist anything, stored ${JSON.stringify(persisted)}`)
    const attempts = await page.evaluate(() => window.__t8WriteAttempts)
    assert(attempts >= 1, 'the app must really have attempted the failing persist')
    assert(app.trace.searchCalls.length === 1, 'the recovery download must not search')
    return { ...await app.finish(), recoveryDownload }
  } catch (error) {
    await app.context.close()
    throw error
  }
}

async function corruptStorageScenario(browser, harness) {
  const app = await openApp(browser, harness, () => ok([PAPER_A, PAPER_B]), { initScripts: [corruptSeedInit] })
  const { page } = app
  const rawStored = () => page.evaluate(() => window.localStorage.getItem('yanban.projects.v1'))
  try {
    await forms(page).input.waitFor()
    const warning = page.getByRole('status').filter({ hasText: '无法解析' })
    const recovery = warning.getByRole('button', { name: '导出当前课题' })
    await expectUntilVisible(recovery, 'export control offered on corrupt storage')
    await submitSearch(page, 'corrupt probe')
    await expectPapers(page, [PAPER_A, PAPER_B], 'the page keeps working after a later search')
    const recoveryDownload = await checkRecoveryDownload(page, recovery)
    assert(await rawStored() === '{corrupt-seed', 'the unreadable raw value must never be overwritten')
    assert(app.trace.searchCalls.length === 1, 'the recovery download must not search')
    return { ...await app.finish(), recoveryDownload }
  } catch (error) {
    await app.context.close()
    throw error
  }
}

/**
 * R10-1 (Task 11): the Task 10 project switcher replaced the old 「只打开第一个」 warning and the
 * old "a search never rewrites the store" rule. The current contract is threefold: both seeded
 * projects stay reachable, the active project persists its search normally, and the closed
 * (non-active) entry is written back byte-identically — App.tsx persists [open, ...closed] and
 * closed projects pass by reference, so JSON.stringify of the same object must not change.
 */
async function multiProjectStorageScenario(browser, harness) {
  const app = await openApp(browser, harness, () => ok([PAPER_A, PAPER_B]), { initScripts: [multiProjectSeedInit] })
  const { page } = app
  const switcher = page.getByRole('combobox', { name: '当前课题' })
  const readProjects = async () => JSON.parse(await page.evaluate(() => window.localStorage.getItem('yanban.projects.v1')))
  const entryJson = (projects, id) => {
    const entry = projects.find(project => project.id === id)
    assert(entry !== undefined, `the stored project ${id} must survive, got ${JSON.stringify(projects.map(project => project.id))}`)
    return JSON.stringify(entry)
  }
  try {
    await forms(page).input.waitFor()
    await expectUntilVisible(switcher, 'project switcher select')

    // (a) Both seeded projects are reachable from the switcher; the first one opens by default.
    const optionValues = await switcher.locator('option').evaluateAll(nodes => nodes.map(node => node.value))
    assert(optionValues.includes('p-first-seed') && optionValues.includes('p-second-seed'),
      `the switcher must offer both seeded projects, got ${JSON.stringify(optionValues)}`)
    assert(await switcher.inputValue() === 'p-first-seed', 'the first stored project must open by default')
    assert(app.trace.searchCalls.length === 0, 'restoring two projects must not issue any request')
    const closedBefore = entryJson(await readProjects(), 'p-second-seed')

    // (c) The active project updates and persists normally.
    await submitSearch(page, 'multi probe')
    await expectPapers(page, [PAPER_A, PAPER_B], 'the active project stays usable')
    const projects = await until(async () => {
      const stored = await readProjects()
      const open = stored.find(project => project.id === 'p-first-seed')
      return { ok: open !== undefined && open.query === 'multi probe' && open.papers.length === 2, value: stored }
    }, 'the active project must persist the new query and its two papers')
    assert(projects.length === 2, `both projects must survive the search, got ${projects.length}`)
    const open = projects.find(project => project.id === 'p-first-seed')
    assert(open.mode === 'live' && open.papers.length === 2,
      `the active entry must keep its live mode and papers, got ${JSON.stringify({ mode: open.mode, papers: open.papers.length })}`)

    // (b) The closed entry is byte-identical, not merely deep-equal.
    const closedAfter = entryJson(projects, 'p-second-seed')
    assert(closedAfter === closedBefore,
      `the closed project must be persisted byte-identically:\nbefore ${closedBefore}\nafter  ${closedAfter}`)

    // Reaching the closed project through the switcher restores it untouched and refetches nothing.
    await switcher.selectOption('p-second-seed')
    await until(async () => ({ ok: (await visibleTitles(page)).length === 0 }), 'the closed project opens with its empty library')
    assert(app.trace.searchCalls.length === 1, `switching must not refetch, saw ${app.trace.searchCalls.length} calls`)
    const afterSwitch = await readProjects()
    assert(afterSwitch[0].id === 'p-second-seed', 'the switched project must become the open entry')
    assert(entryJson(afterSwitch, 'p-second-seed') === closedBefore,
      'opening the closed project must not rewrite its contents')
    return await app.finish()
  } catch (error) {
    await app.context.close()
    throw error
  }
}

async function sampleEntryScenario(browser, harness) {
  const app = await openApp(browser, harness, () => ok([]))
  try {
    const { page } = app
    const entry = page.getByRole('button', { name: '打开示例课题', exact: true })
    await entry.click()
    await openLibraryDetails(page)
    await until(async () => ({ ok: (await page.getByRole('article').count()) === 3 }), 'sample papers must appear after the real click')
    assert((await page.locator('.badge--mode').innerText()) === '冻结示例', 'mode badge must read 冻结示例')
    await openToolCards(page, 'matrix')
    const matrixStatus = await page.getByRole('region', { name: '比较矩阵' }).getByRole('status').innerText()
    assert(matrixStatus.includes('8 / 12') && matrixStatus.includes('未知 4'), `sample matrix counts wrong: ${matrixStatus}`)
    assert(app.trace.searchCalls.length === 0, 'opening the sample must not call search')
    assert((await entry.count()) === 0, 'the sample entry must hide while the sample is open')
    return await app.finish()
  } catch (error) {
    await app.context.close()
    throw error
  }
}

async function sampleEntrySwitchScenario(browser, harness) {
  const app = await openApp(browser, harness, () => ok([]))
  try {
    const { page } = app
    await page.getByRole('button', { name: '打开示例课题', exact: true }).click()
    await openLibraryDetails(page)
    await until(async () => ({ ok: (await page.getByRole('article').count()) === 3 }), 'sample open')
    await createProject(page)
    await until(async () => ({ ok: (await page.getByRole('article').count()) === 0 }), 'new live project empty')
    assert((await page.locator('.badge--mode').innerText()) === '真实检索', 'new project must be live')
    await page.getByRole('combobox', { name: '当前课题' }).selectOption('sample-reasoning-and-tools')
    await openLibraryDetails(page)
    await until(async () => ({ ok: (await page.getByRole('article').count()) === 3 }), 'sample reachable via switcher')
    assert(app.trace.searchCalls.length === 0, 'no search calls across sample open/switch')
    return await app.finish()
  } catch (error) {
    await app.context.close()
    throw error
  }
}

async function repeatSearchScreeningScenario(browser, harness) {
  const updated = { ...PAPER_A, abstract: 'The refreshed literature source includes a corrected abstract.' }
  const app = await openApp(browser, harness, (_url, index) => [
    ok([PAPER_A, PAPER_B]), ok([PAPER_B]), ok([updated, PAPER_B]),
  ][index])
  const { page } = app
  try {
    await submitSearch(page, 'language agents')
    await expectPapers(page, [PAPER_A, PAPER_B], 'initial search before the exclusion')
    await excludePaper(page, PAPER_A, '不属于本课题')
    await expectAbsent(articleFor(page, PAPER_A), 'saved exclusion in the default view')

    await submitSearch(page, 'language agents')
    await until(async () => {
      const project = (await readStoredProjects(page))[0]
      return { ok: project.papers.length === 1 && project.papers[0].id === PAPER_B.id }
    }, 'second search replaced the visible results with only the returning paper')
    await page.reload({ waitUntil: 'domcontentloaded' })
    await openToolCards(page, 'matrix')
    await openLibraryDetails(page)
    await expectPapers(page, [PAPER_B], 'narrower results after reload')
    assert(app.trace.searchCalls.length === 2, 'reload replayed a search while the excluded paper was absent')

    await submitSearch(page, 'language agents')
    await forms(page).status.getByText(/找到 2 篇/).waitFor({ state: 'attached' })
    await forms(page).filter.selectOption('excluded')
    const card = articleFor(page, PAPER_A)
    assert(await card.count() === 1, 'the returning paper lost its exclusion')
    await expectValue(await reasonInputOf(page, PAPER_A), '不属于本课题', 'exclusion reason after repeat search')
    assert(await card.getByText(updated.abstract, { exact: true }).count() === 1, 'repeat search must use fresh metadata')
    assert(app.trace.searchCalls.length === 3, 'only the three intentional searches may fire')
    return await app.finish()
  } catch (error) {
    await app.context.close()
    throw error
  }
}

const SCENARIOS = [
  ['golden path: search / exclude / restore / reload / screenshots', goldenScenario],
  ['repeat search retains the excluded reason after absence and reload', repeatSearchScreeningScenario],
  ['excluded reason editor persists', excludedReasonEditorScenario],
  ['partial malformed payload keeps valid papers', partialMalformedPayloadScenario],
  ['loading guard and stale supersession', loadingAndStaleScenario],
  ['empty success keeps the empty result', emptyResultScenario],
  ['failed search keeps cached papers', failureKeepsCacheScenario],
  ['error code mapping', errorMappingScenario],
  ['storage: setItem failure warns without blocking', storageWriteFailureScenario],
  ['storage: corrupt value is never overwritten', corruptStorageScenario],
  ['storage: both projects stay reachable; the closed entry persists byte-identically (R10-1)', multiProjectStorageScenario],
  ['sample entry: a real click loads the frozen sample with zero network', sampleEntryScenario],
  ['sample entry: stays reachable through the switcher after creating a live project', sampleEntrySwitchScenario],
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
  const reportPath = await writeEvidence('browser-evidence.json', evidence, harness?.evidenceDir)
  const passed = SCENARIOS.length - evidence.failures.length
  console.log(`\nscenarios ${passed}/${SCENARIOS.length} passed in ${((Date.now() - started) / 1000).toFixed(1)}s`)
  console.log(`evidence: ${reportPath}`)
  if (evidence.failures.length) {
    throw new Error(`${evidence.failures.length} of ${SCENARIOS.length} scenarios failed:\n`
      + evidence.failures.map(failure => `- ${failure.name}`).join('\n'))
  }
}

if (isDirectRun(import.meta.url)) {
  withHarness(run, { outputDir: fixEvidenceDir }).catch(error => {
    console.error(`\nlibrary e2e FAILED\n${error instanceof Error ? error.stack ?? error.message : String(error)}`)
    process.exitCode = 1
  })
}
