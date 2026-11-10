# Task 8 final review package

Plan: D:/AIC智能体互联/code/yanban-studyhack/docs/superpowers/plans/2026-11-06-studyhack-workbench.md
Base: .superpowers\sdd\2026-11-06-studyhack-workbench\task-7-fix-1-head
Head: .superpowers\sdd\2026-11-06-studyhack-workbench\task-8-fix-1-head
Head manifest: .superpowers\sdd\2026-11-06-studyhack-workbench\task-8-fix-1-head.sha256

Standalone no-Git snapshots; artifacts/screenshots excluded and reviewed live.

## Diff stat

```text
 .../e2e/harness.mjs"                               | 162 +++++
 .../e2e/library.mjs"                               | 707 +++++++++++++++++++++
 .../src/App.tsx"                                   | 336 +++++++++-
 .../src/components/PaperLibrary.tsx"               | 153 +++++
 .../src/components/TopicSearch.tsx"                |  53 ++
 .../src/globals.css"                               | 105 ++-
 .../src/lib/api.ts"                                | 208 ++++++
 .../tests/app-reducer.test.ts"                     |  47 ++
 8 files changed, 1755 insertions(+), 16 deletions(-)
```

## Full diff

```diff
diff --git "a/.superpowers\\sdd\\2026-11-06-studyhack-workbench\\task-8-fix-1-head/e2e/harness.mjs" "b/.superpowers\\sdd\\2026-11-06-studyhack-workbench\\task-8-fix-1-head/e2e/harness.mjs"
new file mode 100644
index 0000000..99f174c
--- /dev/null
+++ "b/.superpowers\\sdd\\2026-11-06-studyhack-workbench\\task-8-fix-1-head/e2e/harness.mjs"
@@ -0,0 +1,162 @@
+/**
+ * Browser harness for StudyHack e2e scenarios.
+ *
+ * Owns exactly two resources and releases both in `finally`:
+ *  - one `vite preview` child process serving the real `dist` build (PID recorded, killed by PID only),
+ *  - one local Microsoft Edge instance driven through `playwright-core` (no browser download).
+ *
+ * Scenarios export `run(browser, harness)`; executing a scenario file directly wraps it in
+ * `withHarness`, importing it from an aggregate entry point does not start anything twice.
+ */
+import { spawn } from 'node:child_process'
+import { existsSync } from 'node:fs'
+import { mkdir, writeFile } from 'node:fs/promises'
+import { createServer } from 'node:net'
+import { once } from 'node:events'
+import { dirname, join, resolve } from 'node:path'
+import { fileURLToPath } from 'node:url'
+
+import { chromium } from 'playwright-core'
+
+const harnessDir = dirname(fileURLToPath(import.meta.url))
+const projectRoot = resolve(harnessDir, '..')
+const evidenceDir = join(projectRoot, 'artifacts', '2026-11-06-task-8-library')
+
+const VITE_BIN = join(projectRoot, 'node_modules', 'vite', 'bin', 'vite.js')
+const EDGE_CANDIDATES = [
+  'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',
+  'C:/Program Files/Microsoft/Edge/Application/msedge.exe',
+]
+
+const PREVIEW_READY_TIMEOUT_MS = 30_000
+const KILL_GRACE_MS = 5_000
+
+function describeChildLogs(logs) {
+  const text = logs.join('')
+  return text.trim() === '' ? '<no output>' : text.trim()
+}
+
+/** Picks a port the OS just released; `--strictPort` makes preview fail loudly instead of drifting. */
+async function reservePort() {
+  const probe = createServer()
+  probe.listen(0, '127.0.0.1')
+  await once(probe, 'listening')
+  const address = probe.address()
+  await new Promise(done => probe.close(done))
+  return address.port
+}
+
+async function waitForPreview(port, logs) {
+  const deadline = Date.now() + PREVIEW_READY_TIMEOUT_MS
+  let lastError = 'unknown'
+  while (Date.now() < deadline) {
+    try {
+      const response = await fetch(`http://127.0.0.1:${port}/`, { cache: 'no-store' })
+      if (response.ok) return
+      lastError = `HTTP ${response.status}`
+    } catch (error) {
+      lastError = error instanceof Error ? error.message : String(error)
+    }
+    await new Promise(done => setTimeout(done, 100))
+  }
+  throw new Error(
+    `preview did not become ready on 127.0.0.1:${port} (${lastError})\nchild output:\n${describeChildLogs(logs)}`,
+  )
+}
+
+async function startPreview() {
+  if (!existsSync(VITE_BIN)) throw new Error(`vite binary missing at ${VITE_BIN}`)
+  const port = await reservePort()
+  const logs = []
+  const child = spawn(
+    process.execPath,
+    [VITE_BIN, 'preview', '--host', '127.0.0.1', '--port', String(port), '--strictPort'],
+    { cwd: projectRoot, stdio: ['ignore', 'pipe', 'pipe'], windowsHide: true },
+  )
+  child.stdout.setEncoding('utf8')
+  child.stderr.setEncoding('utf8')
+  child.stdout.on('data', chunk => logs.push(String(chunk)))
+  child.stderr.on('data', chunk => logs.push(String(chunk)))
+  let exited = false
+  child.once('exit', () => { exited = true })
+
+  const ready = waitForPreview(port, logs)
+  const earlyExit = new Promise((_resolve, reject) => {
+    child.once('exit', (code, signal) => {
+      reject(new Error(`preview exited early (code=${code} signal=${signal})\nchild output:\n${describeChildLogs(logs)}`))
+    })
+  })
+  try {
+    await Promise.race([ready, earlyExit])
+  } catch (error) {
+    if (!exited) await stopPreview(child)
+    throw error
+  }
+  return { child, port, baseUrl: `http://127.0.0.1:${port}`, logs }
+}
+
+/** Terminates only the recorded PID (and its own children); never matches by image name. */
+async function stopPreview(child) {
+  if (child.exitCode !== null || child.signalCode !== null) return
+  child.kill()
+  const graceful = await Promise.race([
+    once(child, 'exit').then(() => true),
+    new Promise(done => setTimeout(() => done(false), KILL_GRACE_MS)),
+  ])
+  if (graceful) return
+  const killer = spawn('taskkill.exe', ['/PID', String(child.pid), '/T', '/F'], {
+    stdio: 'ignore',
+    windowsHide: true,
+  })
+  await once(killer, 'exit')
+}
+
+function edgeExecutable() {
+  const found = EDGE_CANDIDATES.find(candidate => existsSync(candidate))
+  if (!found) throw new Error(`no local Edge executable found; probed:\n${EDGE_CANDIDATES.join('\n')}`)
+  return found
+}
+
+async function launchEdge() {
+  return chromium.launch({ headless: true, executablePath: edgeExecutable() })
+}
+
+/**
+ * Boots preview + Edge, awaits `run(browser, { baseUrl, evidenceDir, preview })`, then always
+ * closes the browser and kills only its own preview PID.
+ */
+export async function withHarness(run, { outputDir = evidenceDir } = {}) {
+  await mkdir(outputDir, { recursive: true })
+  const preview = await startPreview()
+  let browser
+  try {
+    browser = await launchEdge()
+    return await run(browser, { baseUrl: preview.baseUrl, port: preview.port, evidenceDir: outputDir, preview })
+  } finally {
+    if (browser) {
+      try { await browser.close() } catch { /* already gone */ }
+    }
+    await stopPreview(preview.child)
+  }
+}
+
+export function isDirectRun(metaUrl) {
+  const entry = process.argv[1]
+  if (!entry) return false
+  try {
+    return fileURLToPath(metaUrl).toLowerCase() === resolve(entry).toLowerCase()
+  } catch {
+    return false
+  }
+}
+
+export async function writeEvidence(fileName, value, outputDir = evidenceDir) {
+  await mkdir(outputDir, { recursive: true })
+  const target = join(outputDir, fileName)
+  await writeFile(target, typeof value === 'string' ? value : `${JSON.stringify(value, null, 2)}\n`, 'utf8')
+  return target
+}
+
+export function assert(condition, message) {
+  if (!condition) throw new Error(`assertion failed: ${message}`)
+}
diff --git "a/.superpowers\\sdd\\2026-11-06-studyhack-workbench\\task-8-fix-1-head/e2e/library.mjs" "b/.superpowers\\sdd\\2026-11-06-studyhack-workbench\\task-8-fix-1-head/e2e/library.mjs"
new file mode 100644
index 0000000..6114cdf
--- /dev/null
+++ "b/.superpowers\\sdd\\2026-11-06-studyhack-workbench\\task-8-fix-1-head/e2e/library.mjs"
@@ -0,0 +1,707 @@
+/**
+ * Task 8 browser scenario: 文献库与真实检索界面.
+ *
+ * Runs against the real `dist` build served by `vite preview` in local Edge.
+ * The only endpoint any request may reach is the same-origin preview server, and
+ * the search glob in `SEARCH_ROUTE` is the single mocked route. No real literature source,
+ * model, database or other external host is ever contacted.
+ *
+ * Fix round 1 adds: the excluded-row reason editor (Important 1), partial malformed
+ * payloads (Important 2), reason accessible names carrying the paper title (Minor 1),
+ * the restore-clears-reason persistence assertion (Minor 2, tightening), the redirect
+ * wording pin (Minor 3, tightening) and three controlled storage-failure scenarios
+ * (Minor 5, coverage additions for behaviour the original brief already required).
+ */
+import { dirname, join, resolve } from 'node:path'
+import { fileURLToPath } from 'node:url'
+
+import { assert, isDirectRun, withHarness, writeEvidence } from './harness.mjs'
+
+/** Fix-round evidence folder, so a new acceptance round never overwrites the original task-8 evidence. */
+const fixEvidenceDir = resolve(dirname(fileURLToPath(import.meta.url)), '..', 'artifacts', '2026-11-06-task-8-fix-1')
+
+/**
+ * The single mocked endpoint from the brief (the search glob over `functions/v1/app/search`).
+ * A Playwright glob cannot carry the query string, so the same route is matched with an
+ * anchored pattern on the path instead.
+ */
+const SEARCH_ROUTE = /\/functions\/v1\/app\/search(?:\?.*)?$/
+const EMPTY_SENTENCE = '没有找到论文，可缩短检索式或打开示例课题'
+const SETTLE_TIMEOUT_MS = 4_000
+
+/** Fixtures shaped exactly like the Function's `SearchResult` success payload. */
+const PAPER_A = {
+  id: '2305.10601', title: 'Tree of Thoughts: Deliberate Problem Solving with Large Language Models',
+  abstract: 'We explore the ability of language models to solve hard problems by searching over diverse reasoning branches and keeping the promising ones.',
+  authors: ['Shunyu Yao', 'Dian Yu', 'Jeffrey Zhao'], year: 2023, doi: null,
+  url: 'https://arxiv.org/abs/2305.10601', source: 'arxiv', status: 'unread', exclusionReason: '', key: '',
+}
+const PAPER_B = {
+  id: 'w2947168803', title: 'Reflexion: Language Agents with Verbal Reinforcement Learning',
+  abstract: 'Agents reflect on previous failures and store that feedback in episodic memory to improve the next attempt.',
+  authors: ['Noah Shinn', 'Federico Cassano'], year: 2023, doi: '10.48550/arXiv.2302.04761',
+  url: 'https://arxiv.org/abs/2302.04761', source: 'crossref', status: 'unread', exclusionReason: '', key: '',
+}
+
+const sleep = ms => new Promise(done => setTimeout(done, ms))
+const escapeRegExp = value => value.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
+
+function ok(papers, failedSources = []) {
+  return { status: 200, contentType: 'application/json; charset=utf-8', body: JSON.stringify({ papers, failedSources }) }
+}
+
+function httpError(status, code) {
+  return { status, contentType: 'application/json; charset=utf-8', body: JSON.stringify({ error: code }) }
+}
+
+/** Polls a cheap probe until it reports `ok`, so React re-renders never race the assertions. */
+async function until(probe, message) {
+  const deadline = Date.now() + SETTLE_TIMEOUT_MS
+  for (;;) {
+    const result = await probe()
+    if (result.ok) return result.value
+    if (Date.now() >= deadline) throw new Error(message ?? `condition not met within ${SETTLE_TIMEOUT_MS}ms`)
+    await sleep(80)
+  }
+}
+
+/**
+ * One context per scenario: same-origin-only network guard, the search mock, and the
+ * console/network collectors. `mock(url, index)` returns the fulfilment descriptor.
+ * `initScripts` run in the page before any app code (used by the controlled storage scenarios).
+ */
+async function openApp(browser, harness, mock, { initScripts = [] } = {}) {
+  const context = await browser.newContext({ viewport: { width: 1440, height: 1000 }, locale: 'zh-CN' })
+  context.setDefaultTimeout(5_000)
+  const page = await context.newPage()
+  const trace = { searchCalls: [], blocked: [], requestFailures: [], console: [] }
+
+  page.on('request', request => { if (!request.url().startsWith(harness.baseUrl)) trace.blocked.push(request.url()) })
+  page.on('requestfailed', request => trace.requestFailures.push({ url: request.url(), error: request.failure()?.errorText ?? 'unknown' }))
+  page.on('console', message => {
+    if (message.type() === 'error' || message.type() === 'warning') trace.console.push({ type: message.type(), text: message.text() })
+  })
+  page.on('pageerror', error => trace.console.push({ type: 'pageerror', text: String(error) }))
+
+  for (const initScript of initScripts) await context.addInitScript(initScript)
+
+  await context.route('**/*', route => {
+    const url = new URL(route.request().url())
+    if (url.hostname === '127.0.0.1' && String(url.port) === String(harness.port)) return route.continue()
+    trace.blocked.push(route.request().url())
+    return route.abort('blockedbyclient')
+  })
+  await context.route(SEARCH_ROUTE, async route => {
+    const descriptor = mock(route.request().url(), trace.searchCalls.length)
+    trace.searchCalls.push(route.request().url())
+    try {
+      if (descriptor.delayMs) await sleep(descriptor.delayMs)
+      await route.fulfill({
+        status: descriptor.status ?? 200,
+        contentType: descriptor.contentType ?? 'application/json; charset=utf-8',
+        headers: descriptor.headers,
+        body: descriptor.body ?? '',
+      })
+    } catch {
+      // The page aborted this request on purpose (stale supersession); nothing else to do.
+    }
+  })
+
+  await page.goto(`${harness.baseUrl}/`, { waitUntil: 'domcontentloaded' })
+
+  /**
+   * Closes the context and asserts the request guard plus the per-scenario error budget.
+   * `allowedStatuses` lists the HTTP statuses this scenario injected on purpose: Chromium logs
+   * one "Failed to load resource" console error per such response, which is the injected fault
+   * itself and therefore explained. Anything else, and every page error, fails the scenario.
+   */
+  const finish = async ({ abortedRequests = 0, allowedStatuses = [] } = {}) => {
+    await context.close()
+    assert(trace.blocked.length === 0, `requests left the preview origin: ${JSON.stringify(trace.blocked)}`)
+    const pageErrors = trace.console.filter(entry => entry.type === 'pageerror')
+    assert(pageErrors.length === 0, `uncaught page errors: ${JSON.stringify(pageErrors)}`)
+    const allowed = allowedStatuses.map(String)
+    const declared = []
+    const unexplained = []
+    for (const entry of trace.console.filter(message => message.type === 'error')) {
+      const status = /status of (\d{3})/.exec(entry.text)?.[1]
+      if (status !== undefined && allowed.includes(status)) declared.push(entry)
+      else unexplained.push(entry)
+    }
+    assert(unexplained.length === 0, `unexplained console errors: ${JSON.stringify(unexplained)}`)
+    // The only tolerated request-failure shape is net::ERR_ABORTED on the mocked search route,
+    // which is how the browser reports both a client-cancelled body and a manual redirect.
+    const cancels = trace.requestFailures.filter(failure =>
+      failure.error === 'net::ERR_ABORTED' && /\/functions\/v1\/app\/search/.test(failure.url))
+    const otherFailures = trace.requestFailures.filter(failure => !cancels.includes(failure))
+    assert(otherFailures.length === 0, `unexpected request failures: ${JSON.stringify(otherFailures)}`)
+    assert(cancels.length === abortedRequests,
+      `expected ${abortedRequests} deliberately cancelled bodies, saw ${JSON.stringify(cancels)}`)
+    return {
+      searchCalls: trace.searchCalls,
+      requestFailures: trace.requestFailures,
+      consoleMessages: trace.console,
+      declaredResourceErrors: declared,
+    }
+  }
+  return { context, page, trace, finish }
+}
+
+const forms = page => ({
+  input: page.getByRole('textbox', { name: '课题关键词' }),
+  button: page.getByRole('button', { name: '检索', exact: true }),
+  status: page.getByRole('status'),
+  alert: page.getByRole('alert'),
+  filter: page.getByRole('combobox', { name: '论文筛选' }),
+})
+
+async function submitSearch(page, query) {
+  const { input, button } = forms(page)
+  await input.fill(query)
+  await button.click()
+}
+
+const articleFor = (page, paper) => page.getByRole('article').filter({ has: page.getByRole('link', { name: paper.title }) })
+
+async function visibleTitles(page) {
+  return page.getByRole('article').getByRole('link').evaluateAll(nodes => nodes.map(node => node.textContent ?? ''))
+}
+
+async function expectPapers(page, papers, where) {
+  const expected = papers.map(paper => paper.title).sort()
+  return until(async () => {
+    const titles = (await visibleTitles(page)).sort()
+    return { ok: JSON.stringify(titles) === JSON.stringify(expected), value: titles }
+  }, `${where}: expected papers ${JSON.stringify(expected)}, visible ${JSON.stringify(await visibleTitles(page))}`)
+}
+
+async function expectAbsent(locator, what) {
+  return until(async () => ({ ok: (await locator.count()) === 0 }), `${what}: still present`)
+}
+
+/** Returns the paper's status select and proves its accessible name carries the title. */
+async function statusSelectOf(page, paper) {
+  const article = articleFor(page, paper)
+  await expectUntilVisible(article, `article for ${paper.id}`)
+  const select = article.getByRole('combobox')
+  const labels = await select.evaluate(element => Array.from(element.labels ?? []).map(label => label.textContent ?? ''))
+  assert(labels.some(text => text.includes(paper.title)),
+    `status select accessible name must include the paper title, labels were ${JSON.stringify(labels)}`)
+  return select
+}
+
+/**
+ * Minor 1: the exclusion-reason field must carry the paper title in its accessible name,
+ * matching the status select pattern. Returns the input inside the paper's article.
+ */
+async function reasonInputOf(page, paper) {
+  const article = articleFor(page, paper)
+  await expectUntilVisible(article, `article for ${paper.id}`)
+  const input = article.getByRole('textbox')
+  const labels = await input.evaluate(element => Array.from(element.labels ?? []).map(label => label.textContent ?? ''))
+  assert(labels.some(text => text.includes('排除理由') && text.includes(paper.title)),
+    `reason input accessible name must include 排除理由 and the paper title, labels were ${JSON.stringify(labels)}`)
+  return input
+}
+
+async function expectUntilVisible(locator, what) {
+  try { await locator.first().waitFor({ state: 'visible' }) } catch {
+    throw new Error(`${what}: not visible`)
+  }
+}
+
+async function expectValue(locator, expected, what) {
+  return until(async () => {
+    const value = await locator.inputValue()
+    return { ok: value === expected, value }
+  }, `${what}: expected ${JSON.stringify(expected)}, got ${JSON.stringify(await locator.inputValue())}`)
+}
+
+async function readStoredProjects(page) {
+  const entries = await page.evaluate(() => {
+    const all = []
+    for (let index = 0; index < window.localStorage.length; index += 1) {
+      const key = window.localStorage.key(index)
+      all.push({ key, raw: window.localStorage.getItem(key) })
+    }
+    return all
+  })
+  assert(entries.length === 1, `expected exactly one localStorage entry, got ${JSON.stringify(entries.map(e => e.key))}`)
+  const projects = JSON.parse(entries[0].raw)
+  assert(Array.isArray(projects) && projects.length === 1, 'localStorage must hold a single Project instance')
+  return projects
+}
+
+/* ------------------------------------------------------------------ scenarios */
+
+async function excludePaper(page, paper, reason) {
+  const select = await statusSelectOf(page, paper)
+  await select.selectOption({ label: '已排除' })
+  const reasonInput = await reasonInputOf(page, paper)
+  await reasonInput.fill(reason)
+  await page.getByRole('button', { name: '保存排除理由' }).click()
+}
+
+async function goldenScenario(browser, harness) {
+  const app = await openApp(browser, harness, () => ok([PAPER_A, PAPER_B]))
+  const { page } = app
+  const { input, button, status, filter } = forms(page)
+  try {
+    await input.waitFor()
+    assert(await button.isEnabled(), 'search button starts enabled')
+
+    // A blank query never hits the network.
+    await input.fill('   ')
+    await button.click()
+    assert(app.trace.searchCalls.length === 0, 'blank query must not submit a search')
+
+    await submitSearch(page, 'language agents')
+    await expectPapers(page, [PAPER_A, PAPER_B], 'after the search')
+    await status.getByText(/找到 2 篇/).waitFor()
+
+    // Exclude A: the reason field must be reachable before the row leaves the main list.
+    const selectA = await statusSelectOf(page, PAPER_A)
+    await selectA.selectOption({ label: '已排除' })
+    const reasonInput = await reasonInputOf(page, PAPER_A)
+    await reasonInput.fill('不相关')
+    await expectValue(reasonInput, '不相关', 'reason draft')
+
+    // Desktop evidence frame: search form, receipt, both papers and the open exclusion editor.
+    const desktopList = join(harness.evidenceDir, 'desktop-1440x1000.png')
+    await expectPapers(page, [PAPER_A, PAPER_B], 'before the desktop screenshot')
+    await page.screenshot({ path: desktopList, fullPage: true })
+
+    await page.getByRole('button', { name: '保存排除理由' }).click()
+
+    await expectAbsent(articleFor(page, PAPER_A), 'excluded paper in the default list')
+    await expectPapers(page, [PAPER_B], 'default list after excluding')
+
+    // The 已排除 filter lists it with the reason and a native restore button.
+    await filter.selectOption('excluded')
+    const excluded = articleFor(page, PAPER_A)
+    await expectUntilVisible(excluded, 'excluded paper under the 已排除 filter')
+    await expectValue(await reasonInputOf(page, PAPER_A), '不相关', 'stored exclusion reason')
+    const restore = excluded.getByRole('button', { name: new RegExp(`恢复《${escapeRegExp(PAPER_A.title)}》`) })
+    await expectUntilVisible(restore, 'restore button')
+
+    // Filter switching must not refetch or overwrite the Project.
+    assert(app.trace.searchCalls.length === 1, `filter switching must not refetch, saw ${app.trace.searchCalls.length} calls`)
+
+    await restore.click()
+    await expectAbsent(articleFor(page, PAPER_A), 'restored paper under the 已排除 filter')
+    await filter.selectOption('all')
+    await expectPapers(page, [PAPER_A, PAPER_B], 'default list after restore')
+    await expectValue(await statusSelectOf(page, PAPER_A), 'unread', 'status after restore')
+    assert(app.trace.searchCalls.length === 1, `restore must not refetch, saw ${app.trace.searchCalls.length} calls`)
+
+    // Minor 2 (fix round 1): restore must also clear the stored reason, not only the status.
+    await until(async () => {
+      const restored = (await readStoredProjects(page))[0].papers.find(paper => paper.id === PAPER_A.id)
+      return { ok: restored?.status === 'unread' && restored?.exclusionReason === '', value: restored }
+    }, 'restore must persist status unread and exclusionReason cleared')
+
+    // Re-exclude, reload from localStorage, the exact reason must survive.
+    await excludePaper(page, PAPER_A, '不相关')
+    const projects = await readStoredProjects(page)
+    const persisted = projects[0].papers.find(paper => paper.id === PAPER_A.id)
+    assert(persisted?.status === 'excluded', 'persisted status is excluded')
+    assert(persisted?.exclusionReason === '不相关', 'persisted reason is 不相关')
+
+    await page.reload({ waitUntil: 'domcontentloaded' })
+    await expectPapers(page, [PAPER_B], 'default list after reload')
+    await filter.selectOption('excluded')
+    await expectUntilVisible(articleFor(page, PAPER_A), 'excluded paper after reload')
+    await expectValue(await reasonInputOf(page, PAPER_A), '不相关', 'exclusion reason after reload')
+    await status.getByText(/缓存/).first().waitFor()
+
+    // Screenshots: desktop excluded view after the reload, then the mobile list.
+    const desktopExcluded = join(harness.evidenceDir, 'desktop-1440x1000-excluded.png')
+    await page.screenshot({ path: desktopExcluded, fullPage: true })
+
+    await articleFor(page, PAPER_A).getByRole('button', { name: /^恢复/ }).click()
+    await expectAbsent(articleFor(page, PAPER_A), 'restored paper before the mobile shot')
+    await filter.selectOption('all')
+    await page.setViewportSize({ width: 390, height: 844 })
+    await expectPapers(page, [PAPER_A, PAPER_B], 'mobile screenshot state')
+    const metrics = await page.evaluate(() => ({
+      scrollWidth: document.documentElement.scrollWidth,
+      innerWidth: window.innerWidth,
+      bodyScrollWidth: document.body.scrollWidth,
+    }))
+    assert(metrics.scrollWidth <= metrics.innerWidth,
+      `mobile horizontal overflow: scrollWidth ${metrics.scrollWidth} > innerWidth ${metrics.innerWidth}`)
+    const mobileShot = join(harness.evidenceDir, 'mobile-390x844.png')
+    await page.screenshot({ path: mobileShot, fullPage: false })
+    // Same 390 px width, but tall enough to inspect the cards and the exclusion controls.
+    const mobileFull = join(harness.evidenceDir, 'mobile-390x844-full.png')
+    await page.screenshot({ path: mobileFull, fullPage: true })
+
+    const evidence = await app.finish()
+    return {
+      ...evidence,
+      mobileMetrics: metrics,
+      screenshots: [
+        { path: desktopList, viewport: '1440x1000', state: 'both papers with the pending exclusion reason' },
+        { path: desktopExcluded, viewport: '1440x1000', state: '已排除 filter after reload with the persisted reason' },
+        { path: mobileShot, viewport: '390x844', state: 'default filter, first screen, no horizontal overflow' },
+        { path: mobileFull, viewport: '390x844', state: 'default filter, full page at 390 px width' },
+      ],
+    }
+  } catch (error) {
+    await app.context.close()
+    throw error
+  }
+}
+
+async function loadingAndStaleScenario(browser, harness) {
+  const app = await openApp(browser, harness, (url, index) => (
+    index === 0 ? { ...ok([PAPER_A]), delayMs: 1_200 } : ok([PAPER_B])
+  ))
+  const { page } = app
+  const { input, button, status, filter } = forms(page)
+  try {
+    await input.waitFor()
+    await input.fill('slow first query')
+    await button.click()
+    await status.getByText(/正在检索/).waitFor()
+    assert(await button.isDisabled(), 'search button must be disabled while loading')
+    assert(app.trace.searchCalls.length === 1, 'first search issued')
+
+    // Re-submitting the in-flight query is not a second search.
+    await input.press('Enter')
+    await sleep(150)
+    assert(app.trace.searchCalls.length === 1, `duplicate query while loading must not search, saw ${app.trace.searchCalls.length}`)
+
+    // A different query supersedes the in-flight one and its stale answer must not render.
+    await input.fill('newer query')
+    await input.press('Enter')
+    await status.getByText(/找到 1 篇/).waitFor()
+    await expectPapers(page, [PAPER_B], 'after the superseding search')
+    assert(app.trace.searchCalls.length === 2, `expected two search requests, saw ${app.trace.searchCalls.length}`)
+    assert(new URL(app.trace.searchCalls[1]).searchParams.get('q') === 'newer query', 'second request carries the new query')
+
+    await sleep(1_400)
+    await expectPapers(page, [PAPER_B], 'after the stale response would have landed')
+    await expectValue(filter, 'all', 'filter untouched by the stale response')
+    await status.getByText(/newer query/).waitFor()
+    const projects = await readStoredProjects(page)
+    assert(projects[0].query === 'newer query', 'persisted query belongs to the newest search')
+    assert(projects[0].papers.length === 1 && projects[0].papers[0].id === PAPER_B.id, 'persisted papers are the newest result')
+    assert(/^(doi|title):/.test(projects[0].papers[0].key), `papers need a stable client-assigned key, got ${projects[0].papers[0].key}`)
+
+    // The aborted in-flight request is the one declared failure of this scenario.
+    return await app.finish({ abortedRequests: 1 })
+  } catch (error) {
+    await app.context.close()
+    throw error
+  }
+}
+
+async function emptyResultScenario(browser, harness) {
+  const app = await openApp(browser, harness, () => ok([]))
+  const { page } = app
+  try {
+    await forms(page).input.waitFor()
+    await submitSearch(page, 'a very narrow query')
+    await expectUntilVisible(page.getByText(EMPTY_SENTENCE, { exact: true }), 'empty result sentence')
+    await expectAbsent(page.getByRole('article'), 'articles after an empty success')
+    // The empty success is still a success: it must survive a reload as the cached state.
+    await page.reload({ waitUntil: 'domcontentloaded' })
+    await until(async () => ({ ok: (await page.getByRole('article').count()) === 0 }), 'articles still present after reload')
+    return await app.finish()
+  } catch (error) {
+    await app.context.close()
+    throw error
+  }
+}
+
+async function failureKeepsCacheScenario(browser, harness) {
+  const app = await openApp(browser, harness, (url, index) => (index === 0 ? ok([PAPER_A, PAPER_B]) : httpError(500, 'internal_error')))
+  const { page } = app
+  const { status, alert } = forms(page)
+  try {
+    await forms(page).input.waitFor()
+    await submitSearch(page, 'cached query')
+    await expectPapers(page, [PAPER_A, PAPER_B], 'before the failing search')
+
+    await submitSearch(page, 'failing query')
+    await alert.getByText(/检索失败/).waitFor()
+    await expectPapers(page, [PAPER_A, PAPER_B], 'papers after the failing search')
+
+    const alertText = await alert.innerText()
+    assert(!alertText.includes('internal_error'), `alert must not echo the stable upstream code: ${alertText}`)
+    assert(!alertText.includes('{'), `alert must not contain a raw response body: ${alertText}`)
+    const bodyText = await page.locator('body').innerText()
+    assert(bodyText.includes('缓存'), `cached-result marker must be visible; body started with:\n${bodyText.slice(0, 400)}`)
+    assert(bodyText.includes('cached query'), 'the last successful query stays labelled')
+    assert(!bodyText.includes('failing query'), 'a failed query must not be presented as the successful one')
+    assert(app.trace.searchCalls.length === 2, 'each search issued exactly once')
+    const projects = await readStoredProjects(page)
+    assert(projects[0].query === 'cached query', 'failed search does not overwrite the stored query')
+    assert(projects[0].papers.length === 2, 'failed search does not overwrite the stored papers')
+    await status.getByText(/缓存|上次成功/).first().waitFor()
+    return await app.finish({ allowedStatuses: [500] })
+  } catch (error) {
+    await app.context.close()
+    throw error
+  }
+}
+
+/**
+ * `expectedAborts` counts the requests Chromium reports as net::ERR_ABORTED for this case:
+ * either the client cancelling a body it refuses to read (401/403/non-JSON) or a redirect
+ * handled by `redirect: 'manual'`, which the network stack also reports as aborted.
+ */
+const ERROR_CASES = [
+  { name: 'http 401', descriptor: httpError(401, 'unauthorized'), expect: /未授权/, expectedAborts: 1 },
+  { name: 'http 403', descriptor: httpError(403, 'forbidden'), expect: /拒绝/, expectedAborts: 1 },
+  { name: '400 invalid_input', descriptor: httpError(400, 'invalid_input'), expect: /检索词/, expectedAborts: 0 },
+  { name: '503 service_not_configured', descriptor: httpError(503, 'service_not_configured'), expect: /未配置/, expectedAborts: 0 },
+  { name: '504 upstream_timeout', descriptor: httpError(504, 'upstream_timeout'), expect: /超时/, expectedAborts: 0 },
+  { name: '500 internal_error', descriptor: httpError(500, 'internal_error'), expect: /失败/, expectedAborts: 0 },
+  { name: 'non-json content type', descriptor: { status: 200, contentType: 'text/html; charset=utf-8', body: '<html>gateway page</html>' }, expect: /格式/, expectedAborts: 1 },
+  // Minor 3 (fix round 1): exact wording so a generic failure text cannot pass this case.
+  { name: 'redirect', descriptor: { status: 302, headers: { location: 'https://evil.example.test/steal' }, body: '' }, expect: /重定向/, expectedAborts: 1 },
+]
+
+async function errorMappingScenario(browser, harness) {
+  const observed = []
+  for (const testCase of ERROR_CASES) {
+    const app = await openApp(browser, harness, () => testCase.descriptor)
+    try {
+      await forms(app.page).input.waitFor()
+      await submitSearch(app.page, 'mapping probe')
+      await app.page.getByRole('alert').getByText(testCase.expect).waitFor()
+      await expectAbsent(app.page.getByRole('article'), `articles for ${testCase.name}`)
+      const alertText = await app.page.getByRole('alert').innerText()
+      assert(!/gateway page|evil\.example|steal/.test(alertText), `${testCase.name}: alert leaks upstream detail: ${alertText}`)
+      const evidence = await app.finish({
+        allowedStatuses: [testCase.descriptor.status],
+        abortedRequests: testCase.expectedAborts,
+      })
+      observed.push({ name: testCase.name, alert: alertText })
+      observed.at(-1).searchCalls = evidence.searchCalls.length
+    } catch (error) {
+      await app.context.close()
+      throw new Error(`${testCase.name}: ${error instanceof Error ? error.message : String(error)}`, { cause: error })
+    }
+  }
+  return { observed }
+}
+
+/**
+ * Important 1 (fix round 1): an already-excluded row shows an editable reason field;
+ * editing and saving it must open a draft for that same paper and really persist.
+ * Cancel must discard the draft without touching the stored reason.
+ */
+async function excludedReasonEditorScenario(browser, harness) {
+  const app = await openApp(browser, harness, () => ok([PAPER_A, PAPER_B]))
+  const { page } = app
+  const { filter } = forms(page)
+  const storedPaper = async () => (await readStoredProjects(page))[0].papers.find(paper => paper.id === PAPER_A.id)
+  try {
+    await forms(page).input.waitFor()
+    await submitSearch(page, 'language agents')
+    await expectPapers(page, [PAPER_A, PAPER_B], 'after the search')
+
+    await excludePaper(page, PAPER_A, '不相关')
+    await filter.selectOption('excluded')
+    const article = articleFor(page, PAPER_A)
+    await expectUntilVisible(article, 'excluded paper under the 已排除 filter')
+    // Located without the title assertion so this scenario's RED points at the discard itself.
+    const reasonInput = article.getByRole('textbox')
+    await expectValue(reasonInput, '不相关', 'the stored reason is shown on the excluded row')
+
+    await reasonInput.fill('主题不匹配')
+    await expectValue(reasonInput, '主题不匹配', 'the edited reason stays in the field (no silent discard)')
+    await article.getByRole('button', { name: '保存排除理由' }).click()
+    await until(async () => {
+      const persisted = await storedPaper()
+      return { ok: persisted?.status === 'excluded' && persisted?.exclusionReason === '主题不匹配', value: persisted }
+    }, 'saving the edited reason must persist {excluded, 主题不匹配}')
+
+    await reasonInput.fill('随手草稿')
+    await article.getByRole('button', { name: '取消' }).click()
+    await expectValue(article.getByRole('textbox'), '主题不匹配', 'cancel reverts the field to the stored reason')
+    const afterCancel = await storedPaper()
+    assert(afterCancel.status === 'excluded' && afterCancel.exclusionReason === '主题不匹配',
+      `cancel must not change the stored reason, got ${JSON.stringify(afterCancel)}`)
+
+    await page.reload({ waitUntil: 'domcontentloaded' })
+    await filter.selectOption('excluded')
+    await expectUntilVisible(articleFor(page, PAPER_A), 'excluded paper after reload')
+    await expectValue(await reasonInputOf(page, PAPER_A), '主题不匹配', 'edited reason after reload')
+    await expectValue(await statusSelectOf(page, PAPER_A), 'excluded', 'the paper remains excluded after reload')
+    // Visual evidence of the path this round fixes: an excluded row whose reason was edited and saved.
+    const editedShot = join(harness.evidenceDir, 'desktop-1440x1000-excluded-reason-edited.png')
+    await page.screenshot({ path: editedShot, fullPage: true })
+    const evidence = await app.finish()
+    return {
+      ...evidence,
+      screenshots: [{ path: editedShot, viewport: '1440x1000', state: '已排除 filter, edited reason 主题不匹配 saved and persisted after reload' }],
+    }
+  } catch (error) {
+    await app.context.close()
+    throw error
+  }
+}
+
+/**
+ * Important 2 (fix round 1): one malformed paper record must not discard the valid ones.
+ * The second call has every record invalid, which still normalizes to invalid_response.
+ */
+async function partialMalformedPayloadScenario(browser, harness) {
+  const malformed = Object.fromEntries(Object.entries(PAPER_B).filter(([field]) => field !== 'url'))
+  const app = await openApp(browser, harness, (url, index) => (index === 0 ? ok([PAPER_A, malformed]) : ok([malformed])))
+  const { page } = app
+  const { status, alert } = forms(page)
+  try {
+    await forms(page).input.waitFor()
+    await submitSearch(page, 'partial payload')
+    await expectPapers(page, [PAPER_A], 'the one valid paper of the partial payload renders')
+    await status.getByText(/找到 1 篇/).waitFor()
+    assert((await alert.count()) === 0, 'a partial payload is a successful search, not an invalid_response alert')
+    assert(app.trace.searchCalls.length === 1, `the partial payload issued exactly one request, saw ${app.trace.searchCalls.length}`)
+    // Visual evidence: one valid card rendered, receipt counts it as a success, no failure region.
+    const partialShot = join(harness.evidenceDir, 'desktop-1440x1000-partial-payload.png')
+    await page.screenshot({ path: partialShot, fullPage: true })
+
+    await submitSearch(page, 'all malformed')
+    await alert.getByText(/格式/).waitFor()
+    await expectPapers(page, [PAPER_A], 'the all-invalid payload must not wipe the cached papers')
+    const evidence = await app.finish()
+    return {
+      ...evidence,
+      screenshots: [{ path: partialShot, viewport: '1440x1000', state: 'partial payload: the valid paper renders, receipt says 找到 1 篇' }],
+    }
+  } catch (error) {
+    await app.context.close()
+    throw error
+  }
+}
+
+/* ------------------------------------------------- storage failure (coverage additions)
+ * These three scenarios characterize behaviour the original brief already required
+ * (nonblocking save failure, corrupt storage is never overwritten, one-project guard);
+ * they are fix-round coverage additions, expected to pass against the pre-fix build. */
+
+const setItemThrowInit = { content: `
+  window.__t8WriteAttempts = 0
+  const original = window.Storage.prototype.setItem
+  window.Storage.prototype.setItem = function (key, value) {
+    if (String(key) === 'yanban.projects.v1') { window.__t8WriteAttempts += 1; throw new DOMException('simulated quota exceeded', 'QuotaExceededError') }
+    return original.call(this, key, value)
+  }
+` }
+
+const corruptSeedInit = { content: `window.localStorage.setItem('yanban.projects.v1', '{corrupt-seed')` }
+
+const multiProjectSeedInit = { content: `
+  const stamp = '2026-11-05T00:00:00.000Z'
+  const project = (id, title) => ({ schemaVersion: 1, id, title, query: title, mode: 'live', papers: [], seenKeys: [],
+    columns: [], matrixCache: {}, createdAt: stamp, updatedAt: stamp, lastCheckedAt: null, lastCheckFailedSources: [] })
+  window.localStorage.setItem('yanban.projects.v1', JSON.stringify([project('p-first-seed', '第一个课题'), project('p-second-seed', '第二个课题')]))
+` }
+
+async function storageWriteFailureScenario(browser, harness) {
+  const app = await openApp(browser, harness, () => ok([PAPER_A, PAPER_B]), { initScripts: [setItemThrowInit] })
+  const { page } = app
+  try {
+    await forms(page).input.waitFor()
+    await submitSearch(page, 'quota probe')
+    await expectPapers(page, [PAPER_A, PAPER_B], 'rendering continues after the failing save')
+    await page.getByText(/本机保存失败/).waitFor()
+    await expectUntilVisible(page.getByRole('button', { name: '导出当前课题' }), 'export control offered on save failure')
+    const persisted = await page.evaluate(() => window.localStorage.getItem('yanban.projects.v1'))
+    assert(persisted === null, `a failing setItem must not persist anything, stored ${JSON.stringify(persisted)}`)
+    const attempts = await page.evaluate(() => window.__t8WriteAttempts)
+    assert(attempts >= 1, 'the app must really have attempted the failing persist')
+    return await app.finish()
+  } catch (error) {
+    await app.context.close()
+    throw error
+  }
+}
+
+async function corruptStorageScenario(browser, harness) {
+  const app = await openApp(browser, harness, () => ok([PAPER_A, PAPER_B]), { initScripts: [corruptSeedInit] })
+  const { page } = app
+  const rawStored = () => page.evaluate(() => window.localStorage.getItem('yanban.projects.v1'))
+  try {
+    await forms(page).input.waitFor()
+    await page.getByText(/无法解析/).waitFor()
+    await expectUntilVisible(page.getByRole('button', { name: '导出当前课题' }), 'export control offered on corrupt storage')
+    await submitSearch(page, 'corrupt probe')
+    await expectPapers(page, [PAPER_A, PAPER_B], 'the page keeps working after a later search')
+    assert(await rawStored() === '{corrupt-seed', 'the unreadable raw value must never be overwritten')
+    return await app.finish()
+  } catch (error) {
+    await app.context.close()
+    throw error
+  }
+}
+
+async function multiProjectStorageScenario(browser, harness) {
+  const app = await openApp(browser, harness, () => ok([PAPER_A, PAPER_B]), { initScripts: [multiProjectSeedInit] })
+  const { page } = app
+  try {
+    await forms(page).input.waitFor()
+    await page.getByText(/只打开第一个/).waitFor()
+    const seedRaw = await page.evaluate(() => window.localStorage.getItem('yanban.projects.v1'))
+    await submitSearch(page, 'multi probe')
+    await expectPapers(page, [PAPER_A, PAPER_B], 'the first project stays usable')
+    const rawNow = await page.evaluate(() => window.localStorage.getItem('yanban.projects.v1'))
+    assert(rawNow === seedRaw, 'a later search must not rewrite the multi-project store')
+    const projects = JSON.parse(rawNow)
+    assert(projects.length === 2 && projects[0].id === 'p-first-seed' && projects[1].id === 'p-second-seed',
+      `both stored projects must survive untouched, got ${JSON.stringify(projects.map(stored => stored.id))}`)
+    return await app.finish()
+  } catch (error) {
+    await app.context.close()
+    throw error
+  }
+}
+
+const SCENARIOS = [
+  ['golden path: search / exclude / restore / reload / screenshots', goldenScenario],
+  ['excluded reason editor persists', excludedReasonEditorScenario],
+  ['partial malformed payload keeps valid papers', partialMalformedPayloadScenario],
+  ['loading guard and stale supersession', loadingAndStaleScenario],
+  ['empty success keeps the empty result', emptyResultScenario],
+  ['failed search keeps cached papers', failureKeepsCacheScenario],
+  ['error code mapping', errorMappingScenario],
+  ['storage: setItem failure warns without blocking', storageWriteFailureScenario],
+  ['storage: corrupt value is never overwritten', corruptStorageScenario],
+  ['storage: multi-project store is opened without rewrite', multiProjectStorageScenario],
+]
+
+export async function run(browser, harness) {
+  const started = Date.now()
+  const evidence = { baseUrl: harness.baseUrl, generatedAt: new Date().toISOString(), scenarios: [], failures: [] }
+  for (const [name, scenario] of SCENARIOS) {
+    try {
+      const detail = await scenario(browser, harness)
+      evidence.scenarios.push({ name, status: 'PASS', ...detail })
+      console.log(`PASS  ${name}`)
+    } catch (error) {
+      const message = error instanceof Error ? error.message : String(error)
+      evidence.failures.push({ name, error: message })
+      console.log(`FAIL  ${name}\n      ${message.split('\n').join('\n      ')}`)
+    }
+  }
+  const reportPath = await writeEvidence('browser-evidence.json', evidence, harness?.evidenceDir)
+  const passed = SCENARIOS.length - evidence.failures.length
+  console.log(`\nscenarios ${passed}/${SCENARIOS.length} passed in ${((Date.now() - started) / 1000).toFixed(1)}s`)
+  console.log(`evidence: ${reportPath}`)
+  if (evidence.failures.length) {
+    throw new Error(`${evidence.failures.length} of ${SCENARIOS.length} scenarios failed:\n`
+      + evidence.failures.map(failure => `- ${failure.name}`).join('\n'))
+  }
+}
+
+if (isDirectRun(import.meta.url)) {
+  withHarness(run, { outputDir: fixEvidenceDir }).catch(error => {
+    console.error(`\nlibrary e2e FAILED\n${error instanceof Error ? error.stack ?? error.message : String(error)}`)
+    process.exitCode = 1
+  })
+}
diff --git "a/.superpowers\\sdd\\2026-11-06-studyhack-workbench\\task-7-fix-1-head/src/App.tsx" "b/.superpowers\\sdd\\2026-11-06-studyhack-workbench\\task-8-fix-1-head/src/App.tsx"
index afc2a0c..4ae37f1 100644
--- "a/.superpowers\\sdd\\2026-11-06-studyhack-workbench\\task-7-fix-1-head/src/App.tsx"
+++ "b/.superpowers\\sdd\\2026-11-06-studyhack-workbench\\task-8-fix-1-head/src/App.tsx"
@@ -1,10 +1,336 @@
+import { useEffect, useReducer, useRef } from 'react'
+
+import PaperLibrary, { type PendingExclusion } from './components/PaperLibrary'
+import TopicSearch from './components/TopicSearch'
+import { SEARCH_ERROR_TEXT, searchPapers, type SearchErrorCode } from './lib/api'
+import { createProjectStore } from './lib/store'
+import { projectToMarkdown, visiblePapers, type PaperFilter } from '../functions/core/export'
+import type { Paper, PaperSource, PaperStatus } from '../functions/core/paper'
+import { createProject, type Project } from '../functions/core/project'
+import { APP_VERSION, productName } from './config'
+
+const EMPTY_RESULT_TEXT = '没有找到论文，可缩短检索式或打开示例课题'
+
+type Request = { id: number; query: string }
+/** Where the displayed papers come from, so the cache is never presented as a fresh result. */
+type Origin = 'none' | 'search' | 'restored'
+
+type State = {
+  project: Project
+  filter: PaperFilter
+  request: Request | null
+  nextRequestId: number
+  failure: SearchErrorCode | null
+  pending: PendingExclusion
+  origin: Origin
+  failedSources: PaperSource[]
+  saveWarning: boolean
+  storageWarning: string | null
+}
+
+type Action =
+  | { type: 'search/submit'; query: string }
+  | { type: 'search/success'; id: number; query: string; papers: Paper[]; failedSources: PaperSource[]; at: string }
+  | { type: 'search/failure'; id: number; code: SearchErrorCode }
+  | { type: 'search/stale'; id: number }
+  | { type: 'filter/change'; filter: PaperFilter }
+  | { type: 'status/change'; key: string; status: PaperStatus; at: string }
+  | { type: 'exclude/open'; key: string; reason: string }
+  | { type: 'exclude/draft'; key: string; reason: string }
+  | { type: 'exclude/commit'; key: string; reason: string; at: string }
+  | { type: 'exclude/cancel' }
+  | { type: 'paper/restore'; key: string; at: string }
+  | { type: 'storage/failed' }
+
+type Store = ReturnType<typeof createProjectStore>
+
+function now(): string {
+  return new Date().toISOString()
+}
+
+function replacePapers(project: Project, papers: Paper[], at: string): Project {
+  return { ...project, papers, seenKeys: [...new Set([...project.seenKeys, ...papers.map(paper => paper.key)])], updatedAt: at }
+}
+
+/** Exported as a unit-test seam: the stale-requestId guard is invisible to the browser e2e, because abort prevents the old response from ever arriving. */
+export function reducer(state: State, action: Action): State {
+  switch (action.type) {
+    case 'search/submit': {
+      // The button is disabled while loading; a repeated identical submit is still refused,
+      // while a different query replaces the running request (its effect cleanup aborts it).
+      if (state.request !== null && state.request.query === action.query) return state
+      const id = state.nextRequestId + 1
+      return { ...state, nextRequestId: id, request: { id, query: action.query }, failure: null }
+    }
+
+    case 'search/success': {
+      if (state.request === null || state.request.id !== action.id) return state
+      const { project } = state
+      const nextProject: Project = {
+        ...project,
+        title: project.title === '' ? action.query : project.title,
+        query: action.query,
+        mode: 'live',
+        papers: action.papers,
+        seenKeys: [...new Set([...project.seenKeys, ...action.papers.map(paper => paper.key)])],
+        lastCheckedAt: action.at,
+        lastCheckFailedSources: action.failedSources,
+        updatedAt: action.at,
+      }
+      return {
+        ...state,
+        project: nextProject,
+        request: null,
+        failure: null,
+        pending: null,
+        origin: 'search',
+        failedSources: action.failedSources,
+      }
+    }
+
+    case 'search/failure': {
+      if (state.request === null || state.request.id !== action.id) return state
+      // A failed search must not touch papers, the last successful query or the filter.
+      return { ...state, request: null, failure: action.code }
+    }
+
+    case 'search/stale':
+      // Superseded or cancelled responses are dropped: they cannot render or dispatch success.
+      return state
+
+    case 'filter/change':
+      return { ...state, filter: action.filter, pending: null }
+
+    case 'status/change':
+      return {
+        ...state,
+        pending: null,
+        project: replacePapers(
+          state.project,
+          state.project.papers.map(paper =>
+            paper.key === action.key ? { ...paper, status: action.status, exclusionReason: '' } : paper),
+          action.at,
+        ),
+      }
+
+    case 'exclude/open':
+      return { ...state, pending: { key: action.key, reason: action.reason } }
+
+    case 'exclude/draft':
+      // Editing a reason owns the draft for that paper, including a row that is already excluded;
+      // discarding the edit when no draft was opened would make the visible editor a fake control.
+      return { ...state, pending: { key: action.key, reason: action.reason } }
+
+    case 'exclude/commit': {
+      if (state.pending === null || state.pending.key !== action.key) return state
+      return {
+        ...state,
+        pending: null,
+        project: replacePapers(
+          state.project,
+          state.project.papers.map(paper =>
+            paper.key === action.key ? { ...paper, status: 'excluded', exclusionReason: action.reason } : paper),
+          action.at,
+        ),
+      }
+    }
+
+    case 'exclude/cancel':
+      return { ...state, pending: null }
+
+    case 'paper/restore':
+      return {
+        ...state,
+        pending: null,
+        project: replacePapers(
+          state.project,
+          state.project.papers.map(paper =>
+            paper.key === action.key ? { ...paper, status: 'unread', exclusionReason: '' } : paper),
+          action.at,
+        ),
+      }
+
+    case 'storage/failed':
+      return state.saveWarning ? state : { ...state, saveWarning: true }
+  }
+}
+
+function initialState(store: Store): State {
+  const base: State = {
+    project: createProject(''),
+    filter: 'all',
+    request: null,
+    nextRequestId: 0,
+    failure: null,
+    pending: null,
+    origin: 'none',
+    failedSources: [],
+    saveWarning: false,
+    storageWarning: null,
+  }
+  let stored: Project[]
+  try {
+    stored = store.loadProjects()
+  } catch {
+    // Never clear or overwrite unreadable storage; the page keeps working in memory only.
+    return { ...base, storageWarning: '本机保存的数据无法解析，已停止写入以免覆盖。你可以先导出当前课题自行备份。' }
+  }
+  const project = stored[0]
+  if (!project) return base
+  return {
+    ...base,
+    project,
+    origin: 'restored',
+    // Opening one project is Task 8's scope; a multi-project store must never be rewritten.
+    storageWarning: stored.length > 1
+      ? `本机存有 ${stored.length} 个课题，本版本只打开第一个，其余课题未被修改。` : null,
+  }
+}
+
+function downloadMarkdown(project: Project, papers: Paper[]) {
+  const name = (project.query || 'yanban').replace(/[\\/:*?"<>|]/g, '_').slice(0, 60)
+  const url = URL.createObjectURL(new Blob([projectToMarkdown(project, papers)], { type: 'text/markdown;charset=utf-8' }))
+  const anchor = document.createElement('a')
+  anchor.href = url
+  anchor.download = `${name}.md`
+  anchor.click()
+  URL.revokeObjectURL(url)
+}
+
 export default function App() {
+  const storeRef = useRef<Store | null>(null)
+  if (storeRef.current === null) storeRef.current = createProjectStore(window.localStorage)
+  const store = storeRef.current
+
+  const [state, dispatch] = useReducer(reducer, store, initialState)
+  const shownPapers = visiblePapers(state.project, state.filter)
+
+  // One effect per request identity: replacing the request aborts the previous fetch.
+  const { request } = state
+  useEffect(() => {
+    if (request === null) return
+    const controller = new AbortController()
+    let cancelled = false
+    void searchPapers(request.query, controller.signal).then(outcome => {
+      if (cancelled) return
+      if (outcome.kind === 'stale') dispatch({ type: 'search/stale', id: request.id })
+      else if (outcome.kind === 'error') dispatch({ type: 'search/failure', id: request.id, code: outcome.code })
+      else dispatch({
+        type: 'search/success', id: request.id, query: request.query,
+        papers: outcome.result.papers, failedSources: outcome.result.failedSources, at: now(),
+      })
+    })
+    return () => {
+      cancelled = true
+      controller.abort()
+    }
+  }, [request])
+
+  // Single store instance, saved only after a state change that produced a new Project.
+  const savedRef = useRef<Project | null>(null)
+  useEffect(() => {
+    if (savedRef.current === null) {
+      savedRef.current = state.project
+      return
+    }
+    if (savedRef.current === state.project) return
+    savedRef.current = state.project
+    if (state.storageWarning !== null) return
+    const result = store.saveProjects([state.project])
+    if (!result.ok) dispatch({ type: 'storage/failed' })
+  }, [state, store])
+
+  const loading = state.request !== null
+  const paperCount = state.project.papers.length
+
+  let statusText = '输入课题后点击检索，结果只保存在这台设备。'
+  if (loading) statusText = `正在检索：${state.request?.query}…`
+  else if (state.failure !== null) {
+    statusText = paperCount === 0
+      ? '检索未成功，本机没有可展示的缓存结果。'
+      : `检索未成功，当前展示的是缓存结果：${state.project.query} · ${paperCount} 篇`
+  }
+  else if (state.origin === 'search') statusText = `检索完成：${state.project.query} · 找到 ${paperCount} 篇`
+  else if (state.origin === 'restored') statusText = `已从本机缓存恢复上次结果：${state.project.query} · ${paperCount} 篇`
+  if (!loading && state.failure === null && state.origin !== 'none' && state.failedSources.length > 0) {
+    statusText += `（部分来源未返回：${state.failedSources.join('、')}）`
+  }
+
+  // The cache marker only appears when there actually is a cached paper list to show.
+  let sourceNote: string | null = null
+  if (state.project.papers.length > 0) {
+    if (state.failure !== null) sourceNote = `当前展示的是缓存结果 · 上次成功：${state.project.query}`
+    else if (state.origin === 'restored') sourceNote = `来自本机缓存 · 上次成功：${state.project.query}`
+  }
+
+  let emptyText = '输入课题后点击检索，结果只保存在这台设备。'
+  if (state.project.papers.length > 0) emptyText = '这个筛选下暂时没有论文，可切换上方筛选。'
+  else if (state.failure !== null) emptyText = '检索失败，且本机没有可展示的缓存结果。'
+  else if (state.origin === 'search') emptyText = EMPTY_RESULT_TEXT
+  else if (state.origin === 'restored') emptyText = `本机缓存的课题「${state.project.query}」没有论文。`
+
   return (
-    <main>
-      <p>StudyHack · 课题跟踪工作台</p>
-      <h1>不只找到论文，更让课题接着走。</h1>
-      <button type="button">打开示例课题</button>
-      <button type="button">输入我的课题</button>
+    <main className="workbench">
+      <header className="topbar">
+        <p className="brand">{productName} · 课题跟踪工作台</p>
+        <p className="badges">
+          <span className="badge badge--mode">{state.project.mode === 'sample' ? '冻结示例' : '真实检索'}</span>
+          <span className="badge">v{APP_VERSION}</span>
+          <span className="badge badge--local">仅存本机</span>
+        </p>
+      </header>
+
+      <h1>{state.project.title === '' ? '不只找到论文，更让课题接着走。' : state.project.title}</h1>
+      <p className="tagline">真实文献检索、逐篇状态标记与排除理由，全部保存在这台浏览器里。</p>
+
+      <TopicSearch loading={loading} statusText={statusText} onSubmit={query => dispatch({ type: 'search/submit', query })} />
+
+      {state.failure !== null && (
+        <p role="alert" className="alert">
+          {SEARCH_ERROR_TEXT[state.failure]}。
+          {paperCount === 0
+            ? '本次没有可展示的缓存结果，重新检索即可。'
+            : `已保留上次成功的 ${paperCount} 篇结果，未覆盖你的论文库。`}
+        </p>
+      )}
+      {state.storageWarning !== null && (
+        <p role="status" className="notice">
+          {state.storageWarning}
+          <button type="button" onClick={() => downloadMarkdown(state.project, shownPapers)}>导出当前课题</button>
+        </p>
+      )}
+      {state.saveWarning && (
+        <p role="status" className="notice notice--warn">
+          本机保存失败，最近的改动只存在于当前页面。
+          <button type="button" onClick={() => downloadMarkdown(state.project, shownPapers)}>导出当前课题</button>
+        </p>
+      )}
+
+      <PaperLibrary
+        papers={shownPapers}
+        filter={state.filter}
+        pending={state.pending}
+        emptyText={emptyText}
+        loading={loading}
+        sourceNote={sourceNote}
+        onFilterChange={filter => dispatch({ type: 'filter/change', filter })}
+        onStatusChange={(key, status) => {
+          if (status === 'excluded') {
+            const paper = state.project.papers.find(candidate => candidate.key === key)
+            dispatch({ type: 'exclude/open', key, reason: paper?.exclusionReason ?? '' })
+            return
+          }
+          dispatch({ type: 'status/change', key, status, at: now() })
+        }}
+        onReasonChange={(key, reason) => dispatch({ type: 'exclude/draft', key, reason })}
+        onExcludeCommit={(key, reason) => dispatch({ type: 'exclude/commit', key, reason, at: now() })}
+        onExcludeCancel={() => dispatch({ type: 'exclude/cancel' })}
+        onRestore={key => dispatch({ type: 'paper/restore', key, at: now() })}
+      />
+
+      <footer className="foot">
+        <p>检索结果来自本站 Function；示例课题与真实结果始终分开标识。</p>
+      </footer>
     </main>
   )
 }
diff --git "a/.superpowers\\sdd\\2026-11-06-studyhack-workbench\\task-8-fix-1-head/src/components/PaperLibrary.tsx" "b/.superpowers\\sdd\\2026-11-06-studyhack-workbench\\task-8-fix-1-head/src/components/PaperLibrary.tsx"
new file mode 100644
index 0000000..5d87833
--- /dev/null
+++ "b/.superpowers\\sdd\\2026-11-06-studyhack-workbench\\task-8-fix-1-head/src/components/PaperLibrary.tsx"
@@ -0,0 +1,153 @@
+import type { ChangeEvent } from 'react'
+
+import type { PaperFilter } from '../../functions/core/export'
+import type { Paper, PaperSource, PaperStatus } from '../../functions/core/paper'
+
+const STATUS_OPTIONS: { value: PaperStatus; label: string }[] = [
+  { value: 'unread', label: '未读' },
+  { value: 'read', label: '已读' },
+  { value: 'favorite', label: '收藏' },
+  { value: 'excluded', label: '已排除' },
+]
+
+const FILTER_OPTIONS: { value: PaperFilter; label: string }[] = [
+  { value: 'all', label: '全部（不含已排除）' },
+  { value: 'unread', label: '未读' },
+  { value: 'read', label: '已读' },
+  { value: 'favorite', label: '收藏' },
+  { value: 'excluded', label: '已排除' },
+]
+
+const SOURCE_LABELS: Record<PaperSource, string> = {
+  crossref: 'Crossref', openalex: 'OpenAlex', arxiv: 'arXiv', sample: '冻结示例',
+}
+
+export type PendingExclusion = { key: string; reason: string } | null
+
+type Props = {
+  /** Already filtered by `visiblePapers`, the same array the export path consumes. */
+  papers: Paper[]
+  filter: PaperFilter
+  pending: PendingExclusion
+  emptyText: string
+  loading: boolean
+  sourceNote: string | null
+  onFilterChange(filter: PaperFilter): void
+  onStatusChange(key: string, status: PaperStatus): void
+  onReasonChange(key: string, reason: string): void
+  onExcludeCommit(key: string, reason: string): void
+  onExcludeCancel(): void
+  onRestore(key: string): void
+}
+
+export default function PaperLibrary({
+  papers, filter, pending, emptyText, loading, sourceNote,
+  onFilterChange, onStatusChange, onReasonChange, onExcludeCommit, onExcludeCancel, onRestore,
+}: Props) {
+  return (
+    <section className="library" aria-labelledby="library-title" aria-busy={loading}>
+      <div className="library__bar">
+        <h2 id="library-title">文献库</h2>
+        <div className="library__filter">
+          <label htmlFor="paper-filter">论文筛选</label>
+          <select
+            id="paper-filter"
+            value={filter}
+            onChange={(event: ChangeEvent<HTMLSelectElement>) => onFilterChange(event.target.value as PaperFilter)}
+          >
+            {FILTER_OPTIONS.map(option => <option key={option.value} value={option.value}>{option.label}</option>)}
+          </select>
+        </div>
+        <p className="library__count">当前 {papers.length} 篇</p>
+        {sourceNote !== null && <p className="library__note">{sourceNote}</p>}
+      </div>
+
+      {papers.length === 0
+        ? <p className="library__empty">{emptyText}</p>
+        : (
+          <ul className="library__list">
+            {papers.map(paper => (
+              <li key={paper.key}>
+                <PaperItem
+                  paper={paper}
+                  pending={pending}
+                  onStatusChange={onStatusChange}
+                  onReasonChange={onReasonChange}
+                  onExcludeCommit={onExcludeCommit}
+                  onExcludeCancel={onExcludeCancel}
+                  onRestore={onRestore}
+                />
+              </li>
+            ))}
+          </ul>
+        )}
+    </section>
+  )
+}
+
+function PaperItem({
+  paper, pending, onStatusChange, onReasonChange, onExcludeCommit, onExcludeCancel, onRestore,
+}: { paper: Paper } & Pick<Props,
+'pending' | 'onStatusChange' | 'onReasonChange' | 'onExcludeCommit' | 'onExcludeCancel' | 'onRestore'>) {
+  const isPending = pending?.key === paper.key
+  const selectedStatus: PaperStatus = isPending ? 'excluded' : paper.status
+  const reason = isPending ? (pending?.reason ?? '') : paper.exclusionReason
+  const showReason = isPending || paper.status === 'excluded'
+  const selectId = `status-${paper.key}`
+  const reasonId = `reason-${paper.key}`
+  const titleId = `paper-${paper.key}`
+
+  return (
+    <article className="paper" aria-labelledby={titleId}>
+      <h3 id={titleId} className="paper__title">
+        <a href={paper.url} target="_blank" rel="noreferrer noopener">{paper.title}</a>
+      </h3>
+      <p className="paper__meta">
+        {paper.authors.length > 0 ? paper.authors.join('、') : '作者未知'}
+        {' · '}{paper.year ?? '年份未知'}
+        {' · '}{SOURCE_LABELS[paper.source]}
+      </p>
+      {paper.doi !== null && paper.doi !== '' && <p className="paper__doi">DOI：{paper.doi}</p>}
+      <p className="paper__abstract">{paper.abstract === '' ? '暂无摘要。' : paper.abstract}</p>
+
+      <div className="paper__actions">
+        <label htmlFor={selectId}>
+          阅读状态<span className="visually-hidden">（《{paper.title}》）</span>
+        </label>
+        <select
+          id={selectId}
+          value={selectedStatus}
+          onChange={event => onStatusChange(paper.key, event.target.value as PaperStatus)}
+        >
+          {STATUS_OPTIONS.map(option => <option key={option.value} value={option.value}>{option.label}</option>)}
+        </select>
+
+        {showReason && (
+          <div className="paper__exclusion">
+            <label htmlFor={reasonId}>
+              排除理由<span className="visually-hidden">（《{paper.title}》）</span>
+            </label>
+            <input
+              id={reasonId}
+              type="text"
+              value={reason}
+              maxLength={200}
+              placeholder="例如：不相关"
+              onChange={event => onReasonChange(paper.key, event.target.value)}
+            />
+            <button type="button" onClick={() => onExcludeCommit(paper.key, reason.trim())}>保存排除理由</button>
+            {isPending && <button type="button" onClick={onExcludeCancel}>取消</button>}
+            {paper.status === 'excluded' && (
+              <button type="button" aria-label={`恢复《${paper.title}》为未读`} onClick={() => onRestore(paper.key)}>
+                恢复
+              </button>
+            )}
+            {isPending && paper.status !== 'excluded' && (
+              <span className="paper__pending">保存后这篇会移到「已排除」。</span>
+            )}
+          </div>
+        )}
+      </div>
+    </article>
+  )
+}
diff --git "a/.superpowers\\sdd\\2026-11-06-studyhack-workbench\\task-8-fix-1-head/src/components/TopicSearch.tsx" "b/.superpowers\\sdd\\2026-11-06-studyhack-workbench\\task-8-fix-1-head/src/components/TopicSearch.tsx"
new file mode 100644
index 0000000..e17b663
--- /dev/null
+++ "b/.superpowers\\sdd\\2026-11-06-studyhack-workbench\\task-8-fix-1-head/src/components/TopicSearch.tsx"
@@ -0,0 +1,53 @@
+import { useState, type FormEvent, type KeyboardEvent } from 'react'
+
+const MAX_QUERY_CHARS = 120
+
+type Props = {
+  loading: boolean
+  /** One-line receipt for the `role="status"` region (running / success / cached wording). */
+  statusText: string
+  onSubmit(query: string): void
+}
+
+export default function TopicSearch({ loading, statusText, onSubmit }: Props) {
+  const [value, setValue] = useState('')
+
+  function handleSubmit(event: FormEvent<HTMLFormElement>) {
+    event.preventDefault()
+    const query = value.trim()
+    if (query === '') return
+    onSubmit(query)
+  }
+
+  // Enter is handled here so a deliberate new query can still supersede a running search
+  // while the submit button itself stays disabled against double clicks.
+  function handleKeyDown(event: KeyboardEvent<HTMLInputElement>) {
+    if (event.key !== 'Enter') return
+    event.preventDefault()
+    const query = value.trim()
+    if (query === '') return
+    onSubmit(query)
+  }
+
+  return (
+    <form className="topic-search" onSubmit={handleSubmit}>
+      <div className="topic-search__row">
+        <label htmlFor="topic-query">课题关键词</label>
+        <input
+          id="topic-query"
+          name="q"
+          type="text"
+          value={value}
+          maxLength={MAX_QUERY_CHARS}
+          autoComplete="off"
+          placeholder="例如：language agents"
+          onChange={event => setValue(event.target.value)}
+          onKeyDown={handleKeyDown}
+        />
+        <button type="submit" disabled={loading}>检索</button>
+      </div>
+      <p className="topic-search__hint">检索词会送往本站文献 Function，结果只保存在这台设备。</p>
+      <p role="status" aria-live="polite" data-state={loading ? 'loading' : 'idle'}>{statusText}</p>
+    </form>
+  )
+}
diff --git "a/.superpowers\\sdd\\2026-11-06-studyhack-workbench\\task-7-fix-1-head/src/globals.css" "b/.superpowers\\sdd\\2026-11-06-studyhack-workbench\\task-8-fix-1-head/src/globals.css"
index 19bb2ae..6186245 100644
--- "a/.superpowers\\sdd\\2026-11-06-studyhack-workbench\\task-7-fix-1-head/src/globals.css"
+++ "b/.superpowers\\sdd\\2026-11-06-studyhack-workbench\\task-8-fix-1-head/src/globals.css"
@@ -1,33 +1,116 @@
 :root {
   --site-bg: #f5f7f4; --site-fg: #17221b; --site-accent: #176b4d;
   --site-on-accent: #fff; --site-surface: #fff; --site-muted: #647168;
   --site-border: #d8dfd9; --site-font: system-ui, sans-serif;
   --site-radius: 14px; --site-space: 1; --site-type: 1; --site-motion: 1;
+  --site-danger: #a3282a; --site-danger-bg: #fdf0ef; --site-warn-bg: #fff7e6;
 }
 * { box-sizing: border-box; }
-body { margin: 0; color: var(--site-fg); background: var(--site-bg); font-family: var(--site-font); }
-main {
-  max-width: 960px;
-  margin: calc(48px * var(--site-space)) auto;
+body { margin: 0; color: var(--site-fg); background: var(--site-bg); font-family: var(--site-font); line-height: 1.6; }
+main.workbench {
+  max-width: 1080px;
+  margin: calc(40px * var(--site-space)) auto;
   padding: calc(32px * var(--site-space));
   background: var(--site-surface);
   border: 1px solid var(--site-border);
   border-radius: var(--site-radius);
 }
-p { color: var(--site-muted); }
+.topbar { display: flex; flex-wrap: wrap; gap: calc(8px * var(--site-space)); align-items: baseline; justify-content: space-between; }
+.topbar p { margin: 0; }
+.brand { color: var(--site-muted); font-size: calc(15px * var(--site-type)); }
+.badges { display: flex; flex-wrap: wrap; gap: calc(6px * var(--site-space)); }
+.badge {
+  border: 1px solid var(--site-border); border-radius: 999px; padding: 2px 10px;
+  font-size: calc(13px * var(--site-type)); color: var(--site-muted); background: var(--site-bg);
+}
+.badge--mode { color: var(--site-on-accent); background: var(--site-accent); border-color: var(--site-accent); }
+h1 { font-size: calc(34px * var(--site-type)); line-height: 1.25; margin: calc(14px * var(--site-space)) 0 calc(6px * var(--site-space)); overflow-wrap: anywhere; }
+h2 { font-size: calc(20px * var(--site-type)); margin: 0; }
+h3 { font-size: calc(17px * var(--site-type)); line-height: 1.35; margin: 0 0 calc(4px * var(--site-space)); overflow-wrap: anywhere; }
+p { color: var(--site-fg); }
+.tagline, .hint, .topic-search__hint, .paper__meta, .paper__doi, .library__count, .library__note, .foot p {
+  color: var(--site-muted);
+}
+.tagline { margin: 0 0 calc(20px * var(--site-space)); }
+
 button {
   border: 1px solid var(--site-accent);
-  border-radius: var(--site-radius);
-  padding: calc(10px * var(--site-space));
+  border-radius: calc(10px * var(--site-space));
+  padding: calc(9px * var(--site-space)) calc(14px * var(--site-space));
   color: var(--site-on-accent);
   background: var(--site-accent);
+  font: inherit;
+  cursor: pointer;
   transition: filter calc(120ms * var(--site-motion));
 }
-button + button { margin-left: calc(8px * var(--site-space)); }
-h1 { font-size: calc(40px * var(--site-type)); }
+button:hover:not(:disabled) { filter: brightness(1.08); }
+button:disabled { opacity: .55; cursor: progress; }
+input, select {
+  font: inherit;
+  color: var(--site-fg);
+  background: var(--site-surface);
+  border: 1px solid var(--site-border);
+  border-radius: calc(10px * var(--site-space));
+  padding: calc(9px * var(--site-space)) calc(11px * var(--site-space));
+  max-width: 100%;
+}
 :focus-visible { outline: 3px solid var(--site-accent); outline-offset: 3px; }
+.visually-hidden {
+  position: absolute; width: 1px; height: 1px; margin: -1px; padding: 0;
+  overflow: hidden; clip-path: inset(50%); white-space: nowrap; border: 0;
+}
+
+/* search */
+.topic-search { margin-bottom: calc(20px * var(--site-space)); }
+.topic-search__row { display: flex; flex-wrap: wrap; gap: calc(10px * var(--site-space)); align-items: end; }
+.topic-search__row label { display: block; font-weight: 600; }
+.topic-search__row input { flex: 1 1 240px; min-width: 0; }
+.topic-search__hint { font-size: calc(13px * var(--site-type)); margin: calc(6px * var(--site-space)) 0 0; }
+.topic-search [role="status"] { margin: calc(6px * var(--site-space)) 0 0; font-weight: 600; }
+.topic-search [role="status"][data-state="loading"] { color: var(--site-accent); }
+
+/* notices */
+.alert, .notice {
+  border-radius: var(--site-radius); padding: calc(12px * var(--site-space)) calc(14px * var(--site-space));
+  margin: 0 0 calc(18px * var(--site-space)); display: flex; flex-wrap: wrap; gap: calc(10px * var(--site-space)); align-items: center;
+}
+.alert { border: 1px solid var(--site-danger); background: var(--site-danger-bg); color: var(--site-danger); }
+.notice { border: 1px solid var(--site-border); background: var(--site-bg); }
+.notice--warn { border-color: #c8922a; background: var(--site-warn-bg); }
+
+/* library */
+.library { border-top: 1px solid var(--site-border); padding-top: calc(18px * var(--site-space)); }
+.library__bar { display: flex; flex-wrap: wrap; gap: calc(12px * var(--site-space)); align-items: center; margin-bottom: calc(14px * var(--site-space)); }
+.library__filter { display: flex; gap: calc(8px * var(--site-space)); align-items: center; }
+.library__count, .library__note { margin: 0; font-size: calc(14px * var(--site-type)); }
+.library__note {
+  border: 1px dashed var(--site-border); border-radius: 999px; padding: 2px 10px;
+  color: var(--site-fg); background: var(--site-bg);
+}
+.library__empty { margin: 0; color: var(--site-muted); }
+.library__list { list-style: none; margin: 0; padding: 0; display: grid; gap: calc(14px * var(--site-space)); }
+.paper {
+  border: 1px solid var(--site-border); border-radius: var(--site-radius);
+  padding: calc(16px * var(--site-space)); background: var(--site-surface);
+}
+.paper__title a { color: var(--site-accent); }
+.paper__meta, .paper__doi { margin: 0 0 calc(4px * var(--site-space)); font-size: calc(14px * var(--site-type)); overflow-wrap: anywhere; }
+.paper__abstract { margin: calc(8px * var(--site-space)) 0; overflow-wrap: anywhere; }
+.paper__actions { display: flex; flex-wrap: wrap; gap: calc(10px * var(--site-space)); align-items: center; }
+.paper__actions label { font-weight: 600; }
+.paper__exclusion { display: flex; flex-wrap: wrap; gap: calc(10px * var(--site-space)); align-items: center; width: 100%; }
+.paper__exclusion input { flex: 1 1 180px; min-width: 0; }
+.paper__pending { margin: 0; color: var(--site-muted); font-size: calc(13px * var(--site-type)); }
+.foot { margin-top: calc(24px * var(--site-space)); border-top: 1px solid var(--site-border); padding-top: calc(12px * var(--site-space)); }
+.foot p { margin: 0; font-size: calc(13px * var(--site-type)); }
+
 @media (max-width: 640px) {
-  main { margin: calc(16px * var(--site-space)); padding: calc(24px * var(--site-space)); }
-  h1 { font-size: calc(32px * var(--site-type)); }
+  main.workbench { margin: calc(16px * var(--site-space)); padding: calc(20px * var(--site-space)); }
+  h1 { font-size: calc(26px * var(--site-type)); }
+  .topic-search__row { align-items: stretch; flex-direction: column; }
+  /* The row rule's flex-basis would become a 240px height once the row stacks vertically. */
+  .topic-search__row input { flex: 0 0 auto; width: 100%; }
+  .topic-search__row button { width: 100%; }
+  .library__bar { align-items: flex-start; flex-direction: column; gap: calc(8px * var(--site-space)); }
 }
 @media (prefers-reduced-motion: reduce) { * { scroll-behavior: auto !important; transition: none !important; } }
diff --git "a/.superpowers\\sdd\\2026-11-06-studyhack-workbench\\task-8-fix-1-head/src/lib/api.ts" "b/.superpowers\\sdd\\2026-11-06-studyhack-workbench\\task-8-fix-1-head/src/lib/api.ts"
new file mode 100644
index 0000000..73278b2
--- /dev/null
+++ "b/.superpowers\\sdd\\2026-11-06-studyhack-workbench\\task-8-fix-1-head/src/lib/api.ts"
@@ -0,0 +1,208 @@
+import { mergePapers, type Paper, type PaperSource, type PaperStatus } from '../../functions/core/paper'
+
+/**
+ * Browser-side client for the search Function.
+ *
+ * Only the relative same-origin path is ever requested, so the browser resolves it against
+ * the current origin; no absolute or caller-supplied URL can reach `fetch`.
+ */
+export const SEARCH_PATH = '/functions/v1/app/search'
+
+/** Matches the search provider's own 12 s budget. */
+export const SEARCH_TIMEOUT_MS = 12_000
+
+export type SearchSuccess = { papers: Paper[]; failedSources: PaperSource[] }
+
+/** Narrow client errors; the raw upstream body never leaves this module. */
+export type SearchErrorCode =
+  | 'timeout'
+  | 'network'
+  | 'redirect'
+  | 'invalid_response'
+  | 'invalid_input'
+  | 'unauthorized'
+  | 'forbidden'
+  | 'upstream_timeout'
+  | 'service_not_configured'
+  | 'internal_error'
+
+export type SearchOutcome =
+  | { kind: 'ok'; result: SearchSuccess }
+  /** Superseded or caller-aborted request: a sentinel that must never render or dispatch success. */
+  | { kind: 'stale' }
+  | { kind: 'error'; code: SearchErrorCode }
+
+const SOURCES: readonly PaperSource[] = ['crossref', 'openalex', 'arxiv', 'sample']
+const STATUSES: readonly PaperStatus[] = ['unread', 'read', 'favorite', 'excluded']
+
+const STABLE_CODES = new Set<SearchErrorCode>([
+  'invalid_input', 'upstream_timeout', 'service_not_configured', 'internal_error',
+])
+
+function isRecord(value: unknown): value is Record<string, unknown> {
+  return typeof value === 'object' && value !== null && !Array.isArray(value)
+}
+
+function included<T extends string>(list: readonly T[], value: unknown): value is T {
+  return typeof value === 'string' && (list as readonly string[]).includes(value)
+}
+
+/** Only http(s) links may reach an `href`; anything else fails the payload. */
+function httpUrl(value: unknown): string | null {
+  if (typeof value !== 'string') return null
+  try {
+    const url = new URL(value)
+    return url.protocol === 'https:' || url.protocol === 'http:' ? url.href : null
+  } catch {
+    return null
+  }
+}
+
+function toPaper(value: unknown): Paper | null {
+  if (!isRecord(value)) return null
+  const { id, title, abstract, authors, year, doi, url, source, status, exclusionReason } = value
+  if (typeof id !== 'string' || id.trim() === '') return null
+  if (typeof title !== 'string' || title.trim() === '') return null
+  if (typeof abstract !== 'string') return null
+  if (!Array.isArray(authors) || !authors.every(author => typeof author === 'string')) return null
+  if (year !== null && !(typeof year === 'number' && Number.isInteger(year))) return null
+  if (doi !== null && typeof doi !== 'string') return null
+  if (typeof source !== 'string' || !included(SOURCES, source)) return null
+  if (!included(STATUSES, status)) return null
+  if (typeof exclusionReason !== 'string') return null
+  const link = httpUrl(url)
+  if (link === null) return null
+  return {
+    key: '', id: id.trim(), title, abstract, authors: [...authors] as string[], year: year as number | null,
+    doi: doi as string | null, url: link, source, status, exclusionReason,
+  }
+}
+
+/**
+ * Structural gate for the `SearchResult` payload; `mergePapers` then assigns stable keys.
+ * Records are validated one by one: a malformed paper is dropped while the valid ones are kept,
+ * so a single bad entry cannot discard an entire successful payload. Required fields of the
+ * accepted records are not weakened. An empty `papers` list stays a valid empty success, while a
+ * non-empty list with no valid record remains `invalid_response`.
+ */
+export function parseSearchResult(value: unknown): SearchSuccess | null {
+  if (!isRecord(value)) return null
+  if (!Array.isArray(value.papers) || !Array.isArray(value.failedSources)) return null
+  if (!value.failedSources.every(source => included(SOURCES, source))) return null
+  const papers = value.papers.map(toPaper).filter((paper): paper is Paper => paper !== null)
+  if (value.papers.length > 0 && papers.length === 0) return null
+  return { papers: mergePapers(papers), failedSources: [...value.failedSources] as PaperSource[] }
+}
+
+function isJson(contentType: string): boolean {
+  return /^application\/(?:[\w.+-]+\+)?json\b/i.test(contentType)
+}
+
+function isAbortError(error: unknown): boolean {
+  return error instanceof DOMException && error.name === 'AbortError'
+}
+
+/**
+ * Releases a body we deliberately never read, so no upstream payload is buffered or surfaced.
+ * The browser reports the cancelled stream as `net::ERR_ABORTED`, which the e2e declares.
+ */
+function abandon(response: Response): void {
+  void response.body?.cancel().catch(() => undefined)
+}
+
+/**
+ * GET /search with a bounded, cancellable request.
+ * `callerSignal` cancels a superseded search; a timeout of the caller's signal is reported as
+ * `stale`, the client's own 12 s budget as `timeout`.
+ */
+export async function searchPapers(query: string, callerSignal?: AbortSignal): Promise<SearchOutcome> {
+  const trimmed = query.trim()
+  if (trimmed === '') return { kind: 'error', code: 'invalid_input' }
+  if (callerSignal?.aborted) return { kind: 'stale' }
+
+  const timeout = AbortSignal.timeout(SEARCH_TIMEOUT_MS)
+  const signal = callerSignal ? AbortSignal.any([callerSignal, timeout]) : timeout
+  const url = `${SEARCH_PATH}?${new URLSearchParams({ q: trimmed })}`
+
+  let response: Response
+  try {
+    response = await fetch(url, {
+      method: 'GET',
+      headers: { accept: 'application/json' },
+      redirect: 'manual',
+      credentials: 'same-origin',
+      signal,
+    })
+  } catch (error) {
+    if (callerSignal?.aborted) return { kind: 'stale' }
+    if (timeout.aborted || isAbortError(error)) return { kind: 'error', code: 'timeout' }
+    return { kind: 'error', code: 'network' }
+  }
+
+  // A response can still settle after an abort; it must not be applied.
+  if (callerSignal?.aborted) { abandon(response); return { kind: 'stale' } }
+  if (response.type === 'opaqueredirect' || (response.status >= 300 && response.status < 400)) {
+    abandon(response)
+    return { kind: 'error', code: 'redirect' }
+  }
+  if (response.status === 401) { abandon(response); return { kind: 'error', code: 'unauthorized' } }
+  if (response.status === 403) { abandon(response); return { kind: 'error', code: 'forbidden' } }
+  if (!response.ok) {
+    const code = await stableErrorCode(response)
+    if (callerSignal?.aborted) return { kind: 'stale' }
+    return { kind: 'error', code }
+  }
+  if (!isJson(response.headers.get('content-type') ?? '')) {
+    abandon(response)
+    return { kind: 'error', code: 'invalid_response' }
+  }
+
+  let payload: unknown
+  try {
+    payload = await response.json()
+  } catch {
+    if (callerSignal?.aborted) return { kind: 'stale' }
+    return { kind: 'error', code: 'invalid_response' }
+  }
+  if (callerSignal?.aborted) return { kind: 'stale' }
+
+  if (isRecord(payload) && typeof payload.error === 'string') {
+    const code = payload.error
+    return { kind: 'error', code: STABLE_CODES.has(code as SearchErrorCode) ? code as SearchErrorCode : 'internal_error' }
+  }
+  const result = parseSearchResult(payload)
+  if (result === null) return { kind: 'error', code: 'invalid_response' }
+  return { kind: 'ok', result }
+}
+
+/** Reads only the `{ error }` envelope of a non-2xx JSON reply; bodies are never surfaced. */
+async function stableErrorCode(response: Response): Promise<SearchErrorCode> {
+  if (!isJson(response.headers.get('content-type') ?? '')) {
+    abandon(response)
+    return 'invalid_response'
+  }
+  try {
+    const payload = await response.json()
+    if (isRecord(payload) && typeof payload.error === 'string') {
+      const code = payload.error
+      if (STABLE_CODES.has(code as SearchErrorCode)) return code as SearchErrorCode
+    }
+  } catch {
+    // Fall through: an unparseable failure body is still just an internal error.
+  }
+  return 'internal_error'
+}
+
+/** Human-readable, stable wording per client error code. */
+export const SEARCH_ERROR_TEXT: Record<SearchErrorCode, string> = {
+  timeout: '检索超时，请稍后重试',
+  network: '网络连接异常，检索失败',
+  redirect: '检索请求被重定向，已中止',
+  invalid_response: '检索响应格式不正确',
+  invalid_input: '检索词不被支持，请缩短后重试',
+  unauthorized: '检索未授权，请检查访问权限',
+  forbidden: '检索服务拒绝本次访问',
+  upstream_timeout: '文献源响应超时，检索失败',
+  service_not_configured: '检索服务尚未配置',
+  internal_error: '检索服务暂时不可用，检索失败',
+}
diff --git "a/.superpowers\\sdd\\2026-11-06-studyhack-workbench\\task-8-fix-1-head/tests/app-reducer.test.ts" "b/.superpowers\\sdd\\2026-11-06-studyhack-workbench\\task-8-fix-1-head/tests/app-reducer.test.ts"
new file mode 100644
index 0000000..ba2d4e4
--- /dev/null
+++ "b/.superpowers\\sdd\\2026-11-06-studyhack-workbench\\task-8-fix-1-head/tests/app-reducer.test.ts"
@@ -0,0 +1,47 @@
+import { expect, it } from 'vitest'
+
+import { reducer } from '../src/App'
+import { createProject, type Project } from '../functions/core/project'
+import type { Paper } from '../functions/core/paper'
+
+// The task-8 requestId guard is invisible to the browser e2e (abort prevents the stale
+// response from ever being delivered), so it is pinned directly at the reducer layer.
+type State = Parameters<typeof reducer>[0]
+
+const PAPER_OLD: Paper = {
+  key: 'doi:10.1/old', id: 'old', title: 'Old paper', abstract: 'Old abstract.',
+  authors: ['A. Author'], year: 2023, doi: '10.1/old', url: 'https://example.test/old',
+  source: 'crossref', status: 'unread', exclusionReason: '',
+}
+const PAPER_NEW: Paper = {
+  ...PAPER_OLD, key: 'doi:10.1/new', id: 'new', title: 'New paper',
+  doi: '10.1/new', url: 'https://example.test/new',
+}
+
+function runningState(): State {
+  const project: Project = { ...createProject('newer query'), papers: [PAPER_NEW] }
+  return {
+    project, filter: 'all', request: { id: 2, query: 'newer query' }, nextRequestId: 2,
+    failure: null, pending: null, origin: 'search', failedSources: [], saveWarning: false, storageWarning: null,
+  }
+}
+
+it('drops a search/success whose requestId is older than the running request', () => {
+  const state = runningState()
+  const next = reducer(state, {
+    type: 'search/success', id: 1, query: 'slow old query',
+    papers: [PAPER_OLD], failedSources: [], at: '2026-11-06T00:00:00.000Z',
+  })
+  expect(next).toBe(state)
+})
+
+it('applies a search/success whose requestId matches the running request', () => {
+  const state = runningState()
+  const next = reducer(state, {
+    type: 'search/success', id: 2, query: 'newer query',
+    papers: [PAPER_NEW], failedSources: [], at: '2026-11-06T00:00:01.000Z',
+  })
+  expect(next).not.toBe(state)
+  expect(next.request).toBe(null)
+  expect(next.project.papers.map(paper => paper.id)).toEqual(['new'])
+})
```
