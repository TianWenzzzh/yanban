# Task 8 fix round 1 scoped review package

Plan: D:/AIC智能体互联/code/yanban-studyhack/docs/superpowers/plans/2026-11-06-studyhack-workbench.md
Base: .superpowers\sdd\2026-11-06-studyhack-workbench\task-8-head
Head: .superpowers\sdd\2026-11-06-studyhack-workbench\task-8-fix-1-head
Head manifest: .superpowers\sdd\2026-11-06-studyhack-workbench\task-8-fix-1-head.sha256

Standalone no-Git snapshots; artifacts/screenshots excluded and reviewed live.

## Diff stat

```text
 .../e2e/harness.mjs"                               |   6 +-
 .../e2e/library.mjs"                               | 232 ++++++++++++++++++++-
 .../src/App.tsx"                                   |  11 +-
 .../src/components/PaperLibrary.tsx"               |  12 +-
 .../src/lib/api.ts"                                |  14 +-
 .../tests/app-reducer.test.ts"                     |  47 +++++
 6 files changed, 296 insertions(+), 26 deletions(-)
```

## Full diff

```diff
diff --git "a/.superpowers\\sdd\\2026-11-06-studyhack-workbench\\task-8-head/e2e/harness.mjs" "b/.superpowers\\sdd\\2026-11-06-studyhack-workbench\\task-8-fix-1-head/e2e/harness.mjs"
index 4b90ebd..99f174c 100644
--- "a/.superpowers\\sdd\\2026-11-06-studyhack-workbench\\task-8-head/e2e/harness.mjs"
+++ "b/.superpowers\\sdd\\2026-11-06-studyhack-workbench\\task-8-fix-1-head/e2e/harness.mjs"
@@ -143,20 +143,20 @@ export async function withHarness(run, { outputDir = evidenceDir } = {}) {
 export function isDirectRun(metaUrl) {
   const entry = process.argv[1]
   if (!entry) return false
   try {
     return fileURLToPath(metaUrl).toLowerCase() === resolve(entry).toLowerCase()
   } catch {
     return false
   }
 }
 
-export async function writeEvidence(fileName, value) {
-  await mkdir(evidenceDir, { recursive: true })
-  const target = join(evidenceDir, fileName)
+export async function writeEvidence(fileName, value, outputDir = evidenceDir) {
+  await mkdir(outputDir, { recursive: true })
+  const target = join(outputDir, fileName)
   await writeFile(target, typeof value === 'string' ? value : `${JSON.stringify(value, null, 2)}\n`, 'utf8')
   return target
 }
 
 export function assert(condition, message) {
   if (!condition) throw new Error(`assertion failed: ${message}`)
 }
diff --git "a/.superpowers\\sdd\\2026-11-06-studyhack-workbench\\task-8-head/e2e/library.mjs" "b/.superpowers\\sdd\\2026-11-06-studyhack-workbench\\task-8-fix-1-head/e2e/library.mjs"
index 0062865..6114cdf 100644
--- "a/.superpowers\\sdd\\2026-11-06-studyhack-workbench\\task-8-head/e2e/library.mjs"
+++ "b/.superpowers\\sdd\\2026-11-06-studyhack-workbench\\task-8-fix-1-head/e2e/library.mjs"
@@ -1,22 +1,32 @@
 /**
  * Task 8 browser scenario: 文献库与真实检索界面.
  *
  * Runs against the real `dist` build served by `vite preview` in local Edge.
  * The only endpoint any request may reach is the same-origin preview server, and
  * the search glob in `SEARCH_ROUTE` is the single mocked route. No real literature source,
  * model, database or other external host is ever contacted.
+ *
+ * Fix round 1 adds: the excluded-row reason editor (Important 1), partial malformed
+ * payloads (Important 2), reason accessible names carrying the paper title (Minor 1),
+ * the restore-clears-reason persistence assertion (Minor 2, tightening), the redirect
+ * wording pin (Minor 3, tightening) and three controlled storage-failure scenarios
+ * (Minor 5, coverage additions for behaviour the original brief already required).
  */
-import { join } from 'node:path'
+import { dirname, join, resolve } from 'node:path'
+import { fileURLToPath } from 'node:url'
 
 import { assert, isDirectRun, withHarness, writeEvidence } from './harness.mjs'
 
+/** Fix-round evidence folder, so a new acceptance round never overwrites the original task-8 evidence. */
+const fixEvidenceDir = resolve(dirname(fileURLToPath(import.meta.url)), '..', 'artifacts', '2026-11-06-task-8-fix-1')
+
 /**
  * The single mocked endpoint from the brief (the search glob over `functions/v1/app/search`).
  * A Playwright glob cannot carry the query string, so the same route is matched with an
  * anchored pattern on the path instead.
  */
 const SEARCH_ROUTE = /\/functions\/v1\/app\/search(?:\?.*)?$/
 const EMPTY_SENTENCE = '没有找到论文，可缩短检索式或打开示例课题'
 const SETTLE_TIMEOUT_MS = 4_000
 
 /** Fixtures shaped exactly like the Function's `SearchResult` success payload. */
@@ -51,34 +61,37 @@ async function until(probe, message) {
     const result = await probe()
     if (result.ok) return result.value
     if (Date.now() >= deadline) throw new Error(message ?? `condition not met within ${SETTLE_TIMEOUT_MS}ms`)
     await sleep(80)
   }
 }
 
 /**
  * One context per scenario: same-origin-only network guard, the search mock, and the
  * console/network collectors. `mock(url, index)` returns the fulfilment descriptor.
+ * `initScripts` run in the page before any app code (used by the controlled storage scenarios).
  */
-async function openApp(browser, harness, mock) {
+async function openApp(browser, harness, mock, { initScripts = [] } = {}) {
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
 
+  for (const initScript of initScripts) await context.addInitScript(initScript)
+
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
@@ -170,20 +183,34 @@ async function expectAbsent(locator, what) {
 async function statusSelectOf(page, paper) {
   const article = articleFor(page, paper)
   await expectUntilVisible(article, `article for ${paper.id}`)
   const select = article.getByRole('combobox')
   const labels = await select.evaluate(element => Array.from(element.labels ?? []).map(label => label.textContent ?? ''))
   assert(labels.some(text => text.includes(paper.title)),
     `status select accessible name must include the paper title, labels were ${JSON.stringify(labels)}`)
   return select
 }
 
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
 async function expectUntilVisible(locator, what) {
   try { await locator.first().waitFor({ state: 'visible' }) } catch {
     throw new Error(`${what}: not visible`)
   }
 }
 
 async function expectValue(locator, expected, what) {
   return until(async () => {
     const value = await locator.inputValue()
     return { ok: value === expected, value }
@@ -203,22 +230,21 @@ async function readStoredProjects(page) {
   const projects = JSON.parse(entries[0].raw)
   assert(Array.isArray(projects) && projects.length === 1, 'localStorage must hold a single Project instance')
   return projects
 }
 
 /* ------------------------------------------------------------------ scenarios */
 
 async function excludePaper(page, paper, reason) {
   const select = await statusSelectOf(page, paper)
   await select.selectOption({ label: '已排除' })
-  const reasonInput = page.getByLabel('排除理由')
-  await expectUntilVisible(reasonInput, 'exclusion reason field')
+  const reasonInput = await reasonInputOf(page, paper)
   await reasonInput.fill(reason)
   await page.getByRole('button', { name: '保存排除理由' }).click()
 }
 
 async function goldenScenario(browser, harness) {
   const app = await openApp(browser, harness, () => ok([PAPER_A, PAPER_B]))
   const { page } = app
   const { input, button, status, filter } = forms(page)
   try {
     await input.waitFor()
@@ -229,65 +255,70 @@ async function goldenScenario(browser, harness) {
     await button.click()
     assert(app.trace.searchCalls.length === 0, 'blank query must not submit a search')
 
     await submitSearch(page, 'language agents')
     await expectPapers(page, [PAPER_A, PAPER_B], 'after the search')
     await status.getByText(/找到 2 篇/).waitFor()
 
     // Exclude A: the reason field must be reachable before the row leaves the main list.
     const selectA = await statusSelectOf(page, PAPER_A)
     await selectA.selectOption({ label: '已排除' })
-    const reasonInput = page.getByLabel('排除理由')
-    await expectUntilVisible(reasonInput, 'exclusion reason field while pending')
+    const reasonInput = await reasonInputOf(page, PAPER_A)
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
-    await expectValue(page.getByLabel('排除理由'), '不相关', 'stored exclusion reason')
+    await expectValue(await reasonInputOf(page, PAPER_A), '不相关', 'stored exclusion reason')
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
 
+    // Minor 2 (fix round 1): restore must also clear the stored reason, not only the status.
+    await until(async () => {
+      const restored = (await readStoredProjects(page))[0].papers.find(paper => paper.id === PAPER_A.id)
+      return { ok: restored?.status === 'unread' && restored?.exclusionReason === '', value: restored }
+    }, 'restore must persist status unread and exclusionReason cleared')
+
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
-    await expectValue(page.getByLabel('排除理由'), '不相关', 'exclusion reason after reload')
+    await expectValue(await reasonInputOf(page, PAPER_A), '不相关', 'exclusion reason after reload')
     await status.getByText(/缓存/).first().waitFor()
 
     // Screenshots: desktop excluded view after the reload, then the mobile list.
     const desktopExcluded = join(harness.evidenceDir, 'desktop-1440x1000-excluded.png')
     await page.screenshot({ path: desktopExcluded, fullPage: true })
 
     await articleFor(page, PAPER_A).getByRole('button', { name: /^恢复/ }).click()
     await expectAbsent(articleFor(page, PAPER_A), 'restored paper before the mobile shot')
     await filter.selectOption('all')
     await page.setViewportSize({ width: 390, height: 844 })
@@ -422,21 +453,22 @@ async function failureKeepsCacheScenario(browser, harness) {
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
-  { name: 'redirect', descriptor: { status: 302, headers: { location: 'https://evil.example.test/steal' }, body: '' }, expect: /重定向|失败/, expectedAborts: 1 },
+  // Minor 3 (fix round 1): exact wording so a generic failure text cannot pass this case.
+  { name: 'redirect', descriptor: { status: 302, headers: { location: 'https://evil.example.test/steal' }, body: '' }, expect: /重定向/, expectedAborts: 1 },
 ]
 
 async function errorMappingScenario(browser, harness) {
   const observed = []
   for (const testCase of ERROR_CASES) {
     const app = await openApp(browser, harness, () => testCase.descriptor)
     try {
       await forms(app.page).input.waitFor()
       await submitSearch(app.page, 'mapping probe')
       await app.page.getByRole('alert').getByText(testCase.expect).waitFor()
@@ -450,48 +482,226 @@ async function errorMappingScenario(browser, harness) {
       observed.push({ name: testCase.name, alert: alertText })
       observed.at(-1).searchCalls = evidence.searchCalls.length
     } catch (error) {
       await app.context.close()
       throw new Error(`${testCase.name}: ${error instanceof Error ? error.message : String(error)}`, { cause: error })
     }
   }
   return { observed }
 }
 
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
 const SCENARIOS = [
   ['golden path: search / exclude / restore / reload / screenshots', goldenScenario],
+  ['excluded reason editor persists', excludedReasonEditorScenario],
+  ['partial malformed payload keeps valid papers', partialMalformedPayloadScenario],
   ['loading guard and stale supersession', loadingAndStaleScenario],
   ['empty success keeps the empty result', emptyResultScenario],
   ['failed search keeps cached papers', failureKeepsCacheScenario],
   ['error code mapping', errorMappingScenario],
+  ['storage: setItem failure warns without blocking', storageWriteFailureScenario],
+  ['storage: corrupt value is never overwritten', corruptStorageScenario],
+  ['storage: multi-project store is opened without rewrite', multiProjectStorageScenario],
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
-  const reportPath = await writeEvidence('browser-evidence.json', evidence)
+  const reportPath = await writeEvidence('browser-evidence.json', evidence, harness?.evidenceDir)
   const passed = SCENARIOS.length - evidence.failures.length
   console.log(`\nscenarios ${passed}/${SCENARIOS.length} passed in ${((Date.now() - started) / 1000).toFixed(1)}s`)
   console.log(`evidence: ${reportPath}`)
   if (evidence.failures.length) {
     throw new Error(`${evidence.failures.length} of ${SCENARIOS.length} scenarios failed:\n`
       + evidence.failures.map(failure => `- ${failure.name}`).join('\n'))
   }
 }
 
 if (isDirectRun(import.meta.url)) {
-  withHarness(run).catch(error => {
+  withHarness(run, { outputDir: fixEvidenceDir }).catch(error => {
     console.error(`\nlibrary e2e FAILED\n${error instanceof Error ? error.stack ?? error.message : String(error)}`)
     process.exitCode = 1
   })
 }
diff --git "a/.superpowers\\sdd\\2026-11-06-studyhack-workbench\\task-8-head/src/App.tsx" "b/.superpowers\\sdd\\2026-11-06-studyhack-workbench\\task-8-fix-1-head/src/App.tsx"
index a63afe7..4ae37f1 100644
--- "a/.superpowers\\sdd\\2026-11-06-studyhack-workbench\\task-8-head/src/App.tsx"
+++ "b/.superpowers\\sdd\\2026-11-06-studyhack-workbench\\task-8-fix-1-head/src/App.tsx"
@@ -29,37 +29,38 @@ type State = {
 }
 
 type Action =
   | { type: 'search/submit'; query: string }
   | { type: 'search/success'; id: number; query: string; papers: Paper[]; failedSources: PaperSource[]; at: string }
   | { type: 'search/failure'; id: number; code: SearchErrorCode }
   | { type: 'search/stale'; id: number }
   | { type: 'filter/change'; filter: PaperFilter }
   | { type: 'status/change'; key: string; status: PaperStatus; at: string }
   | { type: 'exclude/open'; key: string; reason: string }
-  | { type: 'exclude/draft'; reason: string }
+  | { type: 'exclude/draft'; key: string; reason: string }
   | { type: 'exclude/commit'; key: string; reason: string; at: string }
   | { type: 'exclude/cancel' }
   | { type: 'paper/restore'; key: string; at: string }
   | { type: 'storage/failed' }
 
 type Store = ReturnType<typeof createProjectStore>
 
 function now(): string {
   return new Date().toISOString()
 }
 
 function replacePapers(project: Project, papers: Paper[], at: string): Project {
   return { ...project, papers, seenKeys: [...new Set([...project.seenKeys, ...papers.map(paper => paper.key)])], updatedAt: at }
 }
 
-function reducer(state: State, action: Action): State {
+/** Exported as a unit-test seam: the stale-requestId guard is invisible to the browser e2e, because abort prevents the old response from ever arriving. */
+export function reducer(state: State, action: Action): State {
   switch (action.type) {
     case 'search/submit': {
       // The button is disabled while loading; a repeated identical submit is still refused,
       // while a different query replaces the running request (its effect cleanup aborts it).
       if (state.request !== null && state.request.query === action.query) return state
       const id = state.nextRequestId + 1
       return { ...state, nextRequestId: id, request: { id, query: action.query }, failure: null }
     }
 
     case 'search/success': {
@@ -109,21 +110,23 @@ function reducer(state: State, action: Action): State {
           state.project.papers.map(paper =>
             paper.key === action.key ? { ...paper, status: action.status, exclusionReason: '' } : paper),
           action.at,
         ),
       }
 
     case 'exclude/open':
       return { ...state, pending: { key: action.key, reason: action.reason } }
 
     case 'exclude/draft':
-      return state.pending === null ? state : { ...state, pending: { ...state.pending, reason: action.reason } }
+      // Editing a reason owns the draft for that paper, including a row that is already excluded;
+      // discarding the edit when no draft was opened would make the visible editor a fake control.
+      return { ...state, pending: { key: action.key, reason: action.reason } }
 
     case 'exclude/commit': {
       if (state.pending === null || state.pending.key !== action.key) return state
       return {
         ...state,
         pending: null,
         project: replacePapers(
           state.project,
           state.project.papers.map(paper =>
             paper.key === action.key ? { ...paper, status: 'excluded', exclusionReason: action.reason } : paper),
@@ -312,21 +315,21 @@ export default function App() {
         sourceNote={sourceNote}
         onFilterChange={filter => dispatch({ type: 'filter/change', filter })}
         onStatusChange={(key, status) => {
           if (status === 'excluded') {
             const paper = state.project.papers.find(candidate => candidate.key === key)
             dispatch({ type: 'exclude/open', key, reason: paper?.exclusionReason ?? '' })
             return
           }
           dispatch({ type: 'status/change', key, status, at: now() })
         }}
-        onReasonChange={reason => dispatch({ type: 'exclude/draft', reason })}
+        onReasonChange={(key, reason) => dispatch({ type: 'exclude/draft', key, reason })}
         onExcludeCommit={(key, reason) => dispatch({ type: 'exclude/commit', key, reason, at: now() })}
         onExcludeCancel={() => dispatch({ type: 'exclude/cancel' })}
         onRestore={key => dispatch({ type: 'paper/restore', key, at: now() })}
       />
 
       <footer className="foot">
         <p>检索结果来自本站 Function；示例课题与真实结果始终分开标识。</p>
       </footer>
     </main>
   )
diff --git "a/.superpowers\\sdd\\2026-11-06-studyhack-workbench\\task-8-head/src/components/PaperLibrary.tsx" "b/.superpowers\\sdd\\2026-11-06-studyhack-workbench\\task-8-fix-1-head/src/components/PaperLibrary.tsx"
index 6fd625a..5d87833 100644
--- "a/.superpowers\\sdd\\2026-11-06-studyhack-workbench\\task-8-head/src/components/PaperLibrary.tsx"
+++ "b/.superpowers\\sdd\\2026-11-06-studyhack-workbench\\task-8-fix-1-head/src/components/PaperLibrary.tsx"
@@ -27,21 +27,21 @@ export type PendingExclusion = { key: string; reason: string } | null
 type Props = {
   /** Already filtered by `visiblePapers`, the same array the export path consumes. */
   papers: Paper[]
   filter: PaperFilter
   pending: PendingExclusion
   emptyText: string
   loading: boolean
   sourceNote: string | null
   onFilterChange(filter: PaperFilter): void
   onStatusChange(key: string, status: PaperStatus): void
-  onReasonChange(reason: string): void
+  onReasonChange(key: string, reason: string): void
   onExcludeCommit(key: string, reason: string): void
   onExcludeCancel(): void
   onRestore(key: string): void
 }
 
 export default function PaperLibrary({
   papers, filter, pending, emptyText, loading, sourceNote,
   onFilterChange, onStatusChange, onReasonChange, onExcludeCommit, onExcludeCancel, onRestore,
 }: Props) {
   return (
@@ -117,33 +117,37 @@ function PaperItem({
         <select
           id={selectId}
           value={selectedStatus}
           onChange={event => onStatusChange(paper.key, event.target.value as PaperStatus)}
         >
           {STATUS_OPTIONS.map(option => <option key={option.value} value={option.value}>{option.label}</option>)}
         </select>
 
         {showReason && (
           <div className="paper__exclusion">
-            <label htmlFor={reasonId}>排除理由</label>
+            <label htmlFor={reasonId}>
+              排除理由<span className="visually-hidden">（《{paper.title}》）</span>
+            </label>
             <input
               id={reasonId}
               type="text"
               value={reason}
               maxLength={200}
               placeholder="例如：不相关"
-              onChange={event => onReasonChange(event.target.value)}
+              onChange={event => onReasonChange(paper.key, event.target.value)}
             />
             <button type="button" onClick={() => onExcludeCommit(paper.key, reason.trim())}>保存排除理由</button>
             {isPending && <button type="button" onClick={onExcludeCancel}>取消</button>}
             {paper.status === 'excluded' && (
               <button type="button" aria-label={`恢复《${paper.title}》为未读`} onClick={() => onRestore(paper.key)}>
                 恢复
               </button>
             )}
-            {isPending && <span className="paper__pending">保存后这篇会移到「已排除」。</span>}
+            {isPending && paper.status !== 'excluded' && (
+              <span className="paper__pending">保存后这篇会移到「已排除」。</span>
+            )}
           </div>
         )}
       </div>
     </article>
   )
 }
diff --git "a/.superpowers\\sdd\\2026-11-06-studyhack-workbench\\task-8-head/src/lib/api.ts" "b/.superpowers\\sdd\\2026-11-06-studyhack-workbench\\task-8-fix-1-head/src/lib/api.ts"
index 57220d0..73278b2 100644
--- "a/.superpowers\\sdd\\2026-11-06-studyhack-workbench\\task-8-head/src/lib/api.ts"
+++ "b/.superpowers\\sdd\\2026-11-06-studyhack-workbench\\task-8-fix-1-head/src/lib/api.ts"
@@ -71,28 +71,34 @@ function toPaper(value: unknown): Paper | null {
   if (!included(STATUSES, status)) return null
   if (typeof exclusionReason !== 'string') return null
   const link = httpUrl(url)
   if (link === null) return null
   return {
     key: '', id: id.trim(), title, abstract, authors: [...authors] as string[], year: year as number | null,
     doi: doi as string | null, url: link, source, status, exclusionReason,
   }
 }
 
-/** Structural gate for the `SearchResult` payload; `mergePapers` then assigns stable keys. */
+/**
+ * Structural gate for the `SearchResult` payload; `mergePapers` then assigns stable keys.
+ * Records are validated one by one: a malformed paper is dropped while the valid ones are kept,
+ * so a single bad entry cannot discard an entire successful payload. Required fields of the
+ * accepted records are not weakened. An empty `papers` list stays a valid empty success, while a
+ * non-empty list with no valid record remains `invalid_response`.
+ */
 export function parseSearchResult(value: unknown): SearchSuccess | null {
   if (!isRecord(value)) return null
   if (!Array.isArray(value.papers) || !Array.isArray(value.failedSources)) return null
   if (!value.failedSources.every(source => included(SOURCES, source))) return null
-  const papers = value.papers.map(toPaper)
-  if (papers.some(paper => paper === null)) return null
-  return { papers: mergePapers(papers as Paper[]), failedSources: [...value.failedSources] as PaperSource[] }
+  const papers = value.papers.map(toPaper).filter((paper): paper is Paper => paper !== null)
+  if (value.papers.length > 0 && papers.length === 0) return null
+  return { papers: mergePapers(papers), failedSources: [...value.failedSources] as PaperSource[] }
 }
 
 function isJson(contentType: string): boolean {
   return /^application\/(?:[\w.+-]+\+)?json\b/i.test(contentType)
 }
 
 function isAbortError(error: unknown): boolean {
   return error instanceof DOMException && error.name === 'AbortError'
 }
 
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
