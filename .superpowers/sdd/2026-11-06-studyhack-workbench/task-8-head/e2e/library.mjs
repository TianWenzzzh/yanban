/**
 * Task 8 browser scenario: 文献库与真实检索界面.
 *
 * Runs against the real `dist` build served by `vite preview` in local Edge.
 * The only endpoint any request may reach is the same-origin preview server, and
 * the search glob in `SEARCH_ROUTE` is the single mocked route. No real literature source,
 * model, database or other external host is ever contacted.
 */
import { join } from 'node:path'

import { assert, isDirectRun, withHarness, writeEvidence } from './harness.mjs'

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
 */
async function openApp(browser, harness, mock) {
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
  button: page.getByRole('button', { name: '检索', exact: true }),
  status: page.getByRole('status'),
  alert: page.getByRole('alert'),
  filter: page.getByRole('combobox', { name: '论文筛选' }),
})

async function submitSearch(page, query) {
  const { input, button } = forms(page)
  await input.fill(query)
  await button.click()
}

const articleFor = (page, paper) => page.getByRole('article').filter({ has: page.getByRole('link', { name: paper.title }) })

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
  const reasonInput = page.getByLabel('排除理由')
  await expectUntilVisible(reasonInput, 'exclusion reason field')
  await reasonInput.fill(reason)
  await page.getByRole('button', { name: '保存排除理由' }).click()
}

async function goldenScenario(browser, harness) {
  const app = await openApp(browser, harness, () => ok([PAPER_A, PAPER_B]))
  const { page } = app
  const { input, button, status, filter } = forms(page)
  try {
    await input.waitFor()
    assert(await button.isEnabled(), 'search button starts enabled')

    // A blank query never hits the network.
    await input.fill('   ')
    await button.click()
    assert(app.trace.searchCalls.length === 0, 'blank query must not submit a search')

    await submitSearch(page, 'language agents')
    await expectPapers(page, [PAPER_A, PAPER_B], 'after the search')
    await status.getByText(/找到 2 篇/).waitFor()

    // Exclude A: the reason field must be reachable before the row leaves the main list.
    const selectA = await statusSelectOf(page, PAPER_A)
    await selectA.selectOption({ label: '已排除' })
    const reasonInput = page.getByLabel('排除理由')
    await expectUntilVisible(reasonInput, 'exclusion reason field while pending')
    await reasonInput.fill('不相关')
    await expectValue(reasonInput, '不相关', 'reason draft')

    // Desktop evidence frame: search form, receipt, both papers and the open exclusion editor.
    const desktopList = join(harness.evidenceDir, 'desktop-1440x1000.png')
    await expectPapers(page, [PAPER_A, PAPER_B], 'before the desktop screenshot')
    await page.screenshot({ path: desktopList, fullPage: true })

    await page.getByRole('button', { name: '保存排除理由' }).click()

    await expectAbsent(articleFor(page, PAPER_A), 'excluded paper in the default list')
    await expectPapers(page, [PAPER_B], 'default list after excluding')

    // The 已排除 filter lists it with the reason and a native restore button.
    await filter.selectOption('excluded')
    const excluded = articleFor(page, PAPER_A)
    await expectUntilVisible(excluded, 'excluded paper under the 已排除 filter')
    await expectValue(page.getByLabel('排除理由'), '不相关', 'stored exclusion reason')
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

    // Re-exclude, reload from localStorage, the exact reason must survive.
    await excludePaper(page, PAPER_A, '不相关')
    const projects = await readStoredProjects(page)
    const persisted = projects[0].papers.find(paper => paper.id === PAPER_A.id)
    assert(persisted?.status === 'excluded', 'persisted status is excluded')
    assert(persisted?.exclusionReason === '不相关', 'persisted reason is 不相关')

    await page.reload({ waitUntil: 'domcontentloaded' })
    await expectPapers(page, [PAPER_B], 'default list after reload')
    await filter.selectOption('excluded')
    await expectUntilVisible(articleFor(page, PAPER_A), 'excluded paper after reload')
    await expectValue(page.getByLabel('排除理由'), '不相关', 'exclusion reason after reload')
    await status.getByText(/缓存/).first().waitFor()

    // Screenshots: desktop excluded view after the reload, then the mobile list.
    const desktopExcluded = join(harness.evidenceDir, 'desktop-1440x1000-excluded.png')
    await page.screenshot({ path: desktopExcluded, fullPage: true })

    await articleFor(page, PAPER_A).getByRole('button', { name: /^恢复/ }).click()
    await expectAbsent(articleFor(page, PAPER_A), 'restored paper before the mobile shot')
    await filter.selectOption('all')
    await page.setViewportSize({ width: 390, height: 844 })
    await expectPapers(page, [PAPER_A, PAPER_B], 'mobile screenshot state')
    const metrics = await page.evaluate(() => ({
      scrollWidth: document.documentElement.scrollWidth,
      innerWidth: window.innerWidth,
      bodyScrollWidth: document.body.scrollWidth,
    }))
    assert(metrics.scrollWidth <= metrics.innerWidth,
      `mobile horizontal overflow: scrollWidth ${metrics.scrollWidth} > innerWidth ${metrics.innerWidth}`)
    const mobileShot = join(harness.evidenceDir, 'mobile-390x844.png')
    await page.screenshot({ path: mobileShot, fullPage: false })
    // Same 390 px width, but tall enough to inspect the cards and the exclusion controls.
    const mobileFull = join(harness.evidenceDir, 'mobile-390x844-full.png')
    await page.screenshot({ path: mobileFull, fullPage: true })

    const evidence = await app.finish()
    return {
      ...evidence,
      mobileMetrics: metrics,
      screenshots: [
        { path: desktopList, viewport: '1440x1000', state: 'both papers with the pending exclusion reason' },
        { path: desktopExcluded, viewport: '1440x1000', state: '已排除 filter after reload with the persisted reason' },
        { path: mobileShot, viewport: '390x844', state: 'default filter, first screen, no horizontal overflow' },
        { path: mobileFull, viewport: '390x844', state: 'default filter, full page at 390 px width' },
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
    assert(!bodyText.includes('failing query'), 'a failed query must not be presented as the successful one')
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
  { name: 'redirect', descriptor: { status: 302, headers: { location: 'https://evil.example.test/steal' }, body: '' }, expect: /重定向|失败/, expectedAborts: 1 },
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

const SCENARIOS = [
  ['golden path: search / exclude / restore / reload / screenshots', goldenScenario],
  ['loading guard and stale supersession', loadingAndStaleScenario],
  ['empty success keeps the empty result', emptyResultScenario],
  ['failed search keeps cached papers', failureKeepsCacheScenario],
  ['error code mapping', errorMappingScenario],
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
  const reportPath = await writeEvidence('browser-evidence.json', evidence)
  const passed = SCENARIOS.length - evidence.failures.length
  console.log(`\nscenarios ${passed}/${SCENARIOS.length} passed in ${((Date.now() - started) / 1000).toFixed(1)}s`)
  console.log(`evidence: ${reportPath}`)
  if (evidence.failures.length) {
    throw new Error(`${evidence.failures.length} of ${SCENARIOS.length} scenarios failed:\n`
      + evidence.failures.map(failure => `- ${failure.name}`).join('\n'))
  }
}

if (isDirectRun(import.meta.url)) {
  withHarness(run).catch(error => {
    console.error(`\nlibrary e2e FAILED\n${error instanceof Error ? error.stack ?? error.message : String(error)}`)
    process.exitCode = 1
  })
}
