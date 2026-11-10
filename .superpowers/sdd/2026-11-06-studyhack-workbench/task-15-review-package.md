# Task 15 Review Package

BASE = task-14-head (frozen snapshot). Live = current project tree.
Modified: e2e/run-all.mjs (five assertions wired into overallRc + parseCsv + readExportInputs + capture call).
Created: e2e/capture.mjs (capture(browser,harness), 14 faces by interaction + manifest).

=== MODIFIED: e2e/run-all.mjs (frozen task-14-head -> live) ===
diff --git a/.superpowers/sdd/2026-11-06-studyhack-workbench/task-14-head/e2e/run-all.mjs b/e2e/run-all.mjs
index 207b6e7..2bb565b 100644
--- a/.superpowers/sdd/2026-11-06-studyhack-workbench/task-14-head/e2e/run-all.mjs
+++ b/e2e/run-all.mjs
@@ -10,14 +10,20 @@
  * are consumed unchanged (only their `run` export); all third-party requests stay intercepted by each
  * scenario's own route fixtures.
  *
+ * Task 15 (R15-2/R15-3): inside the SAME harness callback we also call `capture(browser, harness)`
+ * (frozen screenshot set) and aggregate the per-suite scenario evidence into FIVE orchestrator
+ * assertions. Every assertion is WIRED INTO overallRc — any suite FAIL, any assertion FAIL, or a
+ * capture FAIL forces overallRc=1 (not merely collected/printed).
+ *
  * Usage: node e2e/run-all.mjs [outputDir]   (default: artifacts/<UTC>-e2e)
- * Writes run-all-summary.json with per-suite PASS counts; exits 1 if any suite fails.
+ * Writes run-all-summary.json with per-suite PASS counts + the five assertions; exits 1 on any failure.
  */
 import { mkdir, readFile } from 'node:fs/promises'
 import { dirname, join, resolve } from 'node:path'
 import { fileURLToPath } from 'node:url'
 
 import { withHarness, writeEvidence } from './harness.mjs'
+import { capture } from './capture.mjs'
 
 const projectRoot = resolve(dirname(fileURLToPath(import.meta.url)), '..')
 
@@ -36,9 +42,186 @@ function utcStamp(date = new Date()) {
 
 const outputDir = process.argv[2] ? resolve(process.argv[2]) : join(projectRoot, 'artifacts', `${utcStamp()}-e2e`)
 
+/* ------------------------------------------------------------------ evidence normalization
+ * GOTCHA (verified 现读): the suites do NOT share one evidence shape. `library` writes searchCalls as
+ * an ARRAY of URL strings and omits compareCalls; matrix/follow-up/states/accessibility write both as
+ * NUMBERS. Normalize to counts so we never sum an array numerically nor read .length off a number. */
+const searchCount = sc => Array.isArray(sc.searchCalls) ? sc.searchCalls.length : (typeof sc.searchCalls === 'number' ? sc.searchCalls : 0)
+const compareCount = sc => Array.isArray(sc.compareCalls) ? sc.compareCalls.length : (typeof sc.compareCalls === 'number' ? sc.compareCalls : 0)
+const arr = value => Array.isArray(value) ? value : []
+
+function flatten(aggregated) {
+  const out = []
+  for (const [suite, evidence] of Object.entries(aggregated)) {
+    for (const sc of arr(evidence?.scenarios)) out.push({ suite, ...sc })
+  }
+  return out
+}
+
+/* ------------------------------------------------------------------ CSV parser (real parse, not existence)
+ * The export wraps every field in double quotes and doubles inner quotes (functions/core/export.ts
+ * csvCell). Fields may contain commas, doubled quotes and newlines, so a split(',') is wrong. */
+function parseCsv(text) {
+  const rows = []
+  let row = []
+  let field = ''
+  let inQuotes = false
+  for (let i = 0; i < text.length; i += 1) {
+    const ch = text[i]
+    if (inQuotes) {
+      if (ch === '"') {
+        if (text[i + 1] === '"') { field += '"'; i += 1 } else inQuotes = false
+      } else field += ch
+    } else if (ch === '"') inQuotes = true
+    else if (ch === ',') { row.push(field); field = '' }
+    else if (ch === '\n') { row.push(field); rows.push(row); row = []; field = '' }
+    else if (ch === '\r') { /* ignore CR (CRLF) */ }
+    else field += ch
+  }
+  // flush the last field/row (the export has no trailing newline)
+  if (field.length > 0 || row.length > 0) { row.push(field); rows.push(row) }
+  return rows
+}
+
+/** Reads the three export artefacts the matrix suite wrote — run-all's OWN read path for assertion 3. */
+async function readExportInputs(matrixDir) {
+  const read = async name => { try { return await readFile(join(matrixDir, name), 'utf8') } catch { return null } }
+  return {
+    dir: matrixDir,
+    matrixCsv: await read('export-matrix.csv'),
+    papersCsv: await read('export-papers.csv'),
+    md: await read('export-project.md'),
+  }
+}
+
+/* ------------------------------------------------------------------ the five orchestrator assertions
+ * Baselines are derived from the read-only suites' OWN source assertions (cited), not copied from a
+ * prior run: library golden search===1 (library.mjs:296/303, reload at :318); follow-up diff search===3
+ * (follow-up.mjs:291, reload no-replay :316); M1 reload search===1 (follow-up.mjs:809); states 429
+ * search===2 no-retry (states.mjs:384); matrix failed-compare compare===1 no-retry (matrix.mjs:1059). */
+const RELOAD_BASELINES = [
+  { suite: 'library', match: /golden path/, search: 1 },
+  { suite: 'follow-up', match: /reload without replay/, search: 3 },
+  { suite: 'follow-up', match: /survives a reload/, search: 1 },
+]
+const FAILURE_BASELINES = [
+  { suite: 'states', match: /search 429/, search: 2, compare: 0, requestFailures: 0 },
+  { suite: 'matrix', match: /failed compare/, search: 1, compare: 1, requestFailures: 0 },
+]
+
+function runAssertions(aggregated, exportInputs) {
+  const scenarios = flatten(aggregated)
+  const assertions = []
+
+  // (1) refresh zero-replay: reload scenarios keep the source-declared search count and never compare.
+  {
+    const detail = []
+    const violations = []
+    for (const base of RELOAD_BASELINES) {
+      const sc = scenarios.find(s => s.suite === base.suite && base.match.test(s.name))
+      if (!sc) { violations.push(`${base.suite} reload scenario missing (${base.match})`); continue }
+      const got = { suite: sc.suite, name: sc.name, search: searchCount(sc), expectedSearch: base.search, compare: compareCount(sc) }
+      detail.push(got)
+      if (got.search !== base.search) violations.push(`${sc.suite}/${sc.name}: reload search ${got.search} != ${base.search} (replay)`)
+      if (got.compare !== 0) violations.push(`${sc.suite}/${sc.name}: reload compare ${got.compare} != 0`)
+    }
+    assertions.push({ id: 1, name: 'refresh zero-replay', status: violations.length ? 'FAIL' : 'PASS', detail, violations })
+  }
+
+  // (2) sample zero-model: every sample scenario issues zero compare calls.
+  {
+    const samples = scenarios.filter(s => /sample|示例/i.test(s.name))
+    const detail = samples.map(sc => ({ suite: sc.suite, name: sc.name, compare: compareCount(sc) }))
+    const violations = []
+    if (samples.length === 0) violations.push('no sample scenarios found to verify')
+    for (const sc of samples) if (compareCount(sc) !== 0) violations.push(`${sc.suite}/${sc.name}: sample compare ${compareCount(sc)} != 0`)
+    assertions.push({ id: 2, name: 'sample zero-model', status: violations.length ? 'FAIL' : 'PASS', detail, violations })
+  }
+
+  // (3) exports parse: the three files truly parse with real, cross-consistent content.
+  {
+    const violations = []
+    const detail = {}
+    const matrixRows = exportInputs.matrixCsv === null ? null : parseCsv(exportInputs.matrixCsv)
+    const papersRows = exportInputs.papersCsv === null ? null : parseCsv(exportInputs.papersCsv)
+    const md = exportInputs.md
+    if (matrixRows === null) violations.push('export-matrix.csv missing/unreadable')
+    else {
+      detail.matrix = { rows: matrixRows.length, cols: matrixRows[0]?.length ?? 0, header: matrixRows[0] }
+      if (matrixRows.length < 2) violations.push(`matrix CSV has ${matrixRows.length} rows (need header + data)`)
+      if (matrixRows[0]?.[0] !== '论文') violations.push(`matrix CSV header[0] != 论文: ${JSON.stringify(matrixRows[0]?.[0])}`)
+      if ((matrixRows[0]?.length ?? 0) < 2) violations.push('matrix CSV has < 2 columns')
+      if (matrixRows.some(r => r.length !== matrixRows[0].length)) violations.push('matrix CSV ragged column count')
+    }
+    if (papersRows === null) violations.push('export-papers.csv missing/unreadable')
+    else {
+      detail.papers = { rows: papersRows.length, cols: papersRows[0]?.length ?? 0, header: papersRows[0] }
+      if (papersRows.length < 2) violations.push(`papers CSV has ${papersRows.length} rows (need header + data)`)
+      if (papersRows[0]?.[0] !== 'ID') violations.push(`papers CSV header[0] != ID: ${JSON.stringify(papersRows[0]?.[0])}`)
+      for (const need of ['标题', '摘要']) if (!papersRows[0]?.includes(need)) violations.push(`papers CSV header missing ${need}`)
+      if (papersRows.some(r => r.length !== papersRows[0].length)) violations.push('papers CSV ragged column count')
+    }
+    if (typeof md !== 'string' || md.trim().length === 0) violations.push('export-project.md missing/empty')
+    else {
+      const title = /^# "(.*)"$/m.exec(md)?.[1] ?? ''
+      const headings = (md.match(/^## /gm) ?? []).length
+      detail.md = { bytes: md.length, title, paperHeadings: headings }
+      if (title.trim().length === 0) violations.push('markdown H1 project title is empty')
+      if (headings < 1) violations.push('markdown has no paper headings')
+      // cross-parse: every exported paper title must appear as a markdown section heading
+      if (papersRows) for (const r of papersRows.slice(1)) {
+        const t = r[1]
+        if (t && !md.includes(`## "${t}"`)) violations.push(`markdown missing paper section for ${JSON.stringify(t)}`)
+      }
+    }
+    assertions.push({ id: 3, name: 'exports parse', status: violations.length ? 'FAIL' : 'PASS', detail, violations })
+  }
+
+  // (4) console no unexplained errors: aggregate consoleMessages/declaredResourceErrors/requestFailures.
+  {
+    const violations = []
+    let unexplainedConsole = 0
+    let unexplainedFailures = 0
+    for (const sc of scenarios) {
+      const declared = arr(sc.declaredResourceErrors)
+      for (const m of arr(sc.consoleMessages)) {
+        const explained = m.type === 'error' && declared.some(d => d.type === m.type && d.text === m.text)
+        if (m.type === 'pageerror' || (m.type === 'error' && !explained)) {
+          unexplainedConsole += 1
+          violations.push(`${sc.suite}/${sc.name}: unexplained console ${m.type}: ${String(m.text).slice(0, 120)}`)
+        }
+      }
+      for (const f of arr(sc.requestFailures)) {
+        const cancel = f.error === 'net::ERR_ABORTED' && /\/functions\/v1\/app\/(search|compare)/.test(f.url)
+        if (!cancel) { unexplainedFailures += 1; violations.push(`${sc.suite}/${sc.name}: unexplained requestFailure ${f.error} ${f.url}`) }
+      }
+    }
+    assertions.push({ id: 4, name: 'console no unexplained errors', status: violations.length ? 'FAIL' : 'PASS', detail: { scenarios: scenarios.length, unexplainedConsole, unexplainedFailures }, violations })
+  }
+
+  // (5) failure paths no hidden retry: canonical no-retry failure scenarios keep declared counts.
+  {
+    const detail = []
+    const violations = []
+    for (const base of FAILURE_BASELINES) {
+      const sc = scenarios.find(s => s.suite === base.suite && base.match.test(s.name))
+      if (!sc) { violations.push(`${base.suite} failure scenario missing (${base.match})`); continue }
+      const got = { suite: sc.suite, name: sc.name, search: searchCount(sc), compare: compareCount(sc), requestFailures: arr(sc.requestFailures).length, expected: { search: base.search, compare: base.compare, requestFailures: base.requestFailures } }
+      detail.push(got)
+      if (got.search !== base.search) violations.push(`${sc.suite}/${sc.name}: failure search ${got.search} != ${base.search} (hidden retry)`)
+      if (got.compare !== base.compare) violations.push(`${sc.suite}/${sc.name}: failure compare ${got.compare} != ${base.compare} (hidden retry)`)
+      if (got.requestFailures !== base.requestFailures) violations.push(`${sc.suite}/${sc.name}: failure requestFailures ${got.requestFailures} != ${base.requestFailures}`)
+    }
+    assertions.push({ id: 5, name: 'failure paths no hidden retry', status: violations.length ? 'FAIL' : 'PASS', detail, violations })
+  }
+
+  return assertions
+}
+
 async function main() {
-  const suites = await withHarness(async (browser, harness) => {
+  const run = await withHarness(async (browser, harness) => {
     const results = []
+    const aggregated = {}
     for (const suite of SUITES) {
       const sub = join(harness.evidenceDir, suite.name)
       await mkdir(sub, { recursive: true })
@@ -54,19 +237,46 @@ async function main() {
       }
       let passed = 0
       let total = 0
+      let evidence = null
       try {
-        const evidence = JSON.parse(await readFile(join(sub, 'browser-evidence.json'), 'utf8'))
+        evidence = JSON.parse(await readFile(join(sub, 'browser-evidence.json'), 'utf8'))
         passed = evidence.scenarios.length
         total = evidence.scenarios.length + evidence.failures.length
       } catch { /* suite did not produce evidence (e.g. crashed before writing) */ }
+      aggregated[suite.name] = evidence
       const durationMs = Date.now() - started
       results.push({ name: suite.name, status, passed, total, durationMs, error, evidenceDir: sub })
       console.log(`[run-all] ${suite.name}: ${status} ${passed}/${total} in ${(durationMs / 1000).toFixed(1)}s`)
     }
-    return results
+
+    // Assertion 3 reads the export artefacts from the matrix suite subdir (run-all's own read path).
+    const exportInputs = await readExportInputs(join(harness.evidenceDir, 'matrix'))
+
+    // R15-2: frozen screenshot capture in the SAME harness/browser (never a second service).
+    let captureResult
+    try {
+      captureResult = await capture(browser, harness)
+      console.log(`[run-all] capture: ${captureResult.status} ${captureResult.count} faces -> ${captureResult.captureDir}`)
+    } catch (caught) {
+      captureResult = { status: 'FAIL', error: caught instanceof Error ? caught.message : String(caught) }
+      console.log(`[run-all] capture: FAIL ${captureResult.error}`)
+    }
+
+    // === NEGATIVE-CONTROL PLANT INSERTION POINT (temporary; removed after the planted run) ===
+
+    const assertions = runAssertions(aggregated, exportInputs)
+    for (const a of assertions) {
+      console.log(`[run-all] assertion ${a.id} (${a.name}): ${a.status}${a.violations.length ? ` — ${a.violations.join('; ')}` : ''}`)
+    }
+    return { results, assertions, captureResult }
   }, { outputDir })
 
-  const overallRc = suites.some(suite => suite.status === 'FAIL') ? 1 : 0
+  const { results: suites, assertions, captureResult } = run
+  // R15-3: every assertion is wired into overallRc, alongside suite status and capture status.
+  const suiteFail = suites.some(suite => suite.status === 'FAIL')
+  const assertionFail = assertions.some(a => a.status === 'FAIL')
+  const captureFail = captureResult.status === 'FAIL'
+  const overallRc = (suiteFail || assertionFail || captureFail) ? 1 : 0
   const totalPassed = suites.reduce((sum, suite) => sum + suite.passed, 0)
   const totalScenarios = suites.reduce((sum, suite) => sum + suite.total, 0)
   const summary = {
@@ -76,9 +286,11 @@ async function main() {
     totalPassed,
     totalScenarios,
     suites,
+    assertions,
+    capture: captureResult,
   }
   await writeEvidence('run-all-summary.json', summary, outputDir)
-  console.log(`\n[run-all] overall rc=${overallRc}; scenarios ${totalPassed}/${totalScenarios} passed across ${suites.length} suites`)
+  console.log(`\n[run-all] overall rc=${overallRc}; scenarios ${totalPassed}/${totalScenarios} passed across ${suites.length} suites; assertions ${assertions.filter(a => a.status === 'PASS').length}/${assertions.length} PASS; capture ${captureResult.status}`)
   console.log(`[run-all] summary: ${join(outputDir, 'run-all-summary.json')}`)
   process.exitCode = overallRc
 }
=== CREATED: e2e/capture.mjs (/dev/null -> live) ===
diff --git a/e2e/capture.mjs b/e2e/capture.mjs
new file mode 100644
index 0000000..29368f2
--- /dev/null
+++ b/e2e/capture.mjs
@@ -0,0 +1,266 @@
+/**
+ * Task 15 frozen screenshot capture (R15-2 / R15-7).
+ *
+ * Mirrors each suite's `run(browser, harness)` signature and is called by run-all.mjs INSIDE the
+ * SAME `withHarness` callback — never boots its own preview or browser. The research build has no
+ * router/deep-link (src/main.tsx renders one <App/> into #root); the seven faces are sections and
+ * dialogs of the single `/` page, so every face is driven by INTERACTION exactly the way the five
+ * read-only suites already drive it:
+ *   - 首屏      : load `/` with an empty store (hero at scroll top)
+ *   - 文献库    : seed the frozen sample via localStorage (as states/matrix sampleSeed) -> 文献库 region
+ *   - 矩阵      : seed the frozen sample -> 比较矩阵 region table
+ *   - 证据      : seed the frozen sample -> click a matrix evidence cell (evidence/open) -> 证据原文 dialog
+ *   - 追新      : live search fixture (3 papers) -> 检查新文献 (a 4th is fresh) -> 追新 result
+ *   - 429       : search fixture (1st ok, 2nd HTTP 429) -> stable quota alert, cached library kept
+ *   - 移动抽屉  : seed the frozen sample -> open the evidence drawer (the drawer fitted at 390px)
+ *
+ * Two viewports (1440x900, 390x844) x seven faces -> capture/<viewport>-<slug>.png + capture-manifest.json.
+ * Every temp context is closed in `finally`. No real source/model/host is contacted: a same-origin
+ * guard aborts anything off the preview origin and the only API routes are local fixtures.
+ *
+ * This module PRODUCES screenshots and records a DOM overflow probe; it makes NO visual pass/fail
+ * verdict (R15-1: the controller Reads each frozen PNG personally).
+ */
+import { existsSync } from 'node:fs'
+import { mkdir, readFile } from 'node:fs/promises'
+import { dirname, join, resolve } from 'node:path'
+import { fileURLToPath } from 'node:url'
+
+import { DEFAULT_COLUMNS } from '../functions/core/project.ts'
+import { matrixCacheKey, validateMatrixPayload } from '../functions/core/matrix.ts'
+import { paperKey } from '../functions/core/paper.ts'
+
+import { assert, writeEvidence } from './harness.mjs'
+
+const here = dirname(fileURLToPath(import.meta.url))
+const projectRoot = resolve(here, '..')
+const samplePapersPath = join(projectRoot, 'src', 'demo', 'papers.json')
+const sampleMatrixPath = join(projectRoot, 'src', 'demo', 'sample-matrix.json')
+
+const SEARCH_ROUTE = /\/functions\/v1\/app\/search(?:\?.*)?$/
+const COMPARE_ROUTE = /\/functions\/v1\/app\/compare(?:\?.*)?$/
+const SETTLE_TIMEOUT_MS = 6_000
+const sleep = ms => new Promise(done => setTimeout(done, ms))
+
+const VIEWPORTS = [
+  { label: '1440x900', width: 1440, height: 900 },
+  { label: '390x844', width: 390, height: 844 },
+]
+
+/* ------------------------------------------------------------------ fixtures (local only) */
+
+const paper = (id, title, abstract) => ({
+  id, title, abstract, authors: ['Fixture Author'], year: 2024, doi: null,
+  url: `https://example.test/${id}`, source: 'arxiv', status: 'unread', exclusionReason: '', key: '',
+})
+const FU_A = paper('fu-a', 'Reasoning Branches for Tool Use', 'We search over reasoning branches and keep the promising ones.')
+const FU_B = paper('fu-b', 'Verbal Feedback for Agents', 'Agents store reflections in episodic memory and retry.')
+const FU_C = paper('fu-c', 'Sparse Memory Replays', 'The agent replays sparse tool traces to decide the next call.')
+const FU_D = paper('fu-d', 'Audited Evidence Synthesis', 'A fourth paper that is fresh relative to the seen set.')
+const ST_A = paper('st-a', 'Tree of Thoughts with Audited Evidence', 'We search over reasoning branches; the success rate rises by 15 points.')
+const ST_B = paper('st-b', 'Verbal Feedback for Language Agents', 'Agents store reflections and retry; the pass rate reaches 91 percent.')
+
+const ok = papers => ({ status: 200, contentType: 'application/json; charset=utf-8', body: JSON.stringify({ papers, failedSources: [] }) })
+const httpError = (status, code) => ({ status, contentType: 'application/json; charset=utf-8', body: JSON.stringify({ error: code }) })
+
+/** The frozen sample Project, built with the production core functions (identical to states/matrix sampleSeed). */
+async function sampleSeed() {
+  const snapshot = JSON.parse(await readFile(samplePapersPath, 'utf8'))
+  const payload = JSON.parse(await readFile(sampleMatrixPath, 'utf8'))
+  const papers = snapshot.papers.map(p => ({ ...p, key: paperKey(p), source: 'sample', status: 'unread', exclusionReason: '' }))
+  const matrix = validateMatrixPayload(payload, papers, DEFAULT_COLUMNS)
+  const project = {
+    schemaVersion: 1, id: 'sample-reasoning-and-tools', title: '冻结示例：推理、反思与工具使用',
+    query: 'reasoning agents and tool use', mode: 'sample', papers,
+    seenKeys: papers.map(p => p.key), columns: DEFAULT_COLUMNS,
+    matrixCache: { [matrixCacheKey(papers, DEFAULT_COLUMNS)]: matrix },
+    createdAt: snapshot.fetchedAt, updatedAt: snapshot.fetchedAt,
+    lastCheckedAt: null, lastCheckFailedSources: [],
+  }
+  return JSON.stringify([project])
+}
+const seedInit = raw => ({ content: `window.localStorage.setItem('yanban.projects.v1', ${JSON.stringify(raw)})` })
+
+/* ------------------------------------------------------------------ locators (mirror the suites) */
+
+const input = page => page.getByRole('textbox', { name: '课题关键词' })
+const searchButton = page => page.getByRole('button', { name: '检索', exact: true })
+const libraryRegion = page => page.getByRole('region', { name: '文献库' })
+const matrixRegion = page => page.getByRole('region', { name: '比较矩阵' })
+const followRegion = page => page.getByRole('region', { name: '追新' })
+const matrixTable = page => matrixRegion(page).locator('table')
+const evidenceDrawer = page => page.getByRole('dialog', { name: '证据原文' })
+const firstCellButton = page => matrixRegion(page).getByRole('button', { name: /^查看证据：《/ }).first()
+
+async function until(probe, message) {
+  const deadline = Date.now() + SETTLE_TIMEOUT_MS
+  for (;;) {
+    const result = await probe()
+    if (result.ok) return result.value
+    if (Date.now() >= deadline) throw new Error(message ?? `condition not met within ${SETTLE_TIMEOUT_MS}ms`)
+    await sleep(80)
+  }
+}
+async function submitSearch(page, query) {
+  await input(page).fill(query)
+  await searchButton(page).click()
+}
+const domProbe = page => page.evaluate(() => ({
+  scrollWidth: document.documentElement.scrollWidth,
+  clientWidth: document.documentElement.clientWidth,
+  innerWidth: window.innerWidth,
+  bodyScrollWidth: document.body.scrollWidth,
+}))
+
+/* ------------------------------------------------------------------ per-face interaction */
+
+/**
+ * Each face declares its seed/routes and an `act(page)` that drives the real interaction.
+ * `search`/`compare` are local fixtures; `seedSample` injects the frozen sample localStorage.
+ */
+const FACES = [
+  {
+    face: '首屏', slug: 'hero',
+    trigger: 'load / with an empty store; hero (h1 + tagline + search) at scroll top',
+    act: async page => {
+      await input(page).waitFor()
+      await page.evaluate(() => window.scrollTo(0, 0))
+    },
+  },
+  {
+    face: '文献库', slug: 'library', seedSample: true,
+    trigger: 'seed the frozen sample via localStorage (as states/matrix sampleSeed); scroll 文献库 region into view',
+    act: async page => {
+      await libraryRegion(page).waitFor()
+      await page.getByRole('article').first().waitFor()
+      await libraryRegion(page).scrollIntoViewIfNeeded()
+    },
+  },
+  {
+    face: '矩阵', slug: 'matrix', seedSample: true,
+    trigger: 'seed the frozen sample; scroll 比较矩阵 region (cached 3x4 table) into view',
+    act: async page => {
+      await matrixTable(page).waitFor()
+      await matrixRegion(page).scrollIntoViewIfNeeded()
+    },
+  },
+  {
+    face: '证据', slug: 'evidence', seedSample: true,
+    trigger: 'seed the frozen sample; click the first matrix evidence cell (evidence/open) -> 证据原文 dialog',
+    act: async page => {
+      await matrixTable(page).waitFor()
+      await firstCellButton(page).click()
+      await evidenceDrawer(page).waitFor()
+    },
+  },
+  {
+    face: '追新', slug: 'follow-up',
+    search: index => (index === 0 ? ok([FU_A, FU_B, FU_C]) : ok([FU_A, FU_B, FU_C, FU_D])),
+    trigger: 'live search fixture (3 papers) -> 检查新文献 (a 4th is fresh) -> 追新 result; scroll region into view',
+    act: async page => {
+      await input(page).waitFor()
+      await submitSearch(page, 'follow-up probe')
+      await until(async () => ({ ok: (await page.getByRole('article').count()) === 3 }), 'three papers after the live search')
+      await followRegion(page).getByRole('button', { name: '检查新文献', exact: true }).click()
+      await followRegion(page).getByText(/发现 1 篇新文献/).waitFor()
+      await followRegion(page).scrollIntoViewIfNeeded()
+    },
+  },
+  {
+    face: '429', slug: 'quota-429',
+    search: index => (index === 0 ? ok([ST_A, ST_B]) : httpError(429, 'upstream_rate_limited')),
+    trigger: 'search fixture: 1st ok (2 cached papers), 2nd HTTP 429 -> stable quota alert, cache kept; scroll to top',
+    act: async page => {
+      await input(page).waitFor()
+      await submitSearch(page, 'rate limit probe')
+      await until(async () => ({ ok: (await page.getByRole('article').count()) === 2 }), 'two cached papers after the first search')
+      await submitSearch(page, 'second query hits 429')
+      await page.getByRole('alert').getByText(/检索失败/).waitFor()
+      await page.evaluate(() => window.scrollTo(0, 0))
+    },
+  },
+  {
+    face: '移动抽屉', slug: 'mobile-drawer', seedSample: true,
+    trigger: 'seed the frozen sample; open the evidence drawer (the drawer fitted at 390px); DOM overflow probe recorded at the real viewport',
+    act: async page => {
+      await matrixTable(page).waitFor()
+      await firstCellButton(page).click()
+      await evidenceDrawer(page).waitFor()
+    },
+  },
+]
+
+/** Opens one temp context for a face, drives the interaction, shoots the viewport, closes in finally. */
+async function captureFace(browser, harness, viewport, face, captureDir, sampleRaw) {
+  const context = await browser.newContext({ viewport: { width: viewport.width, height: viewport.height }, locale: 'zh-CN' })
+  context.setDefaultTimeout(SETTLE_TIMEOUT_MS)
+  const blocked = []
+  const file = join(captureDir, `${viewport.label}-${face.slug}.png`)
+  try {
+    const page = await context.newPage()
+    page.on('request', request => { if (!request.url().startsWith(harness.baseUrl)) blocked.push(request.url()) })
+
+    if (face.seedSample) await context.addInitScript(seedInit(sampleRaw))
+
+    // Same-origin guard: only the preview origin may be reached; everything else is aborted.
+    await context.route('**/*', route => {
+      const url = new URL(route.request().url())
+      if (url.hostname === '127.0.0.1' && String(url.port) === String(harness.port)) return route.continue()
+      blocked.push(route.request().url())
+      return route.abort('blockedbyclient')
+    })
+    let searchIndex = 0
+    await context.route(SEARCH_ROUTE, async route => {
+      const descriptor = face.search ? face.search(searchIndex) : ok([])
+      searchIndex += 1
+      try {
+        await route.fulfill({ status: descriptor.status ?? 200, contentType: descriptor.contentType, body: descriptor.body ?? '' })
+      } catch { /* page cancelled on purpose */ }
+    })
+    await context.route(COMPARE_ROUTE, async route => {
+      // No capture face triggers a live compare; fulfil defensively so nothing reaches a real model.
+      try { await route.fulfill({ status: 200, contentType: 'application/json; charset=utf-8', body: JSON.stringify({ requestId: 'capture', matrix: { columns: [], rows: [], filled: 0, total: 0, unknown: 0 } }) }) } catch { /* cancelled */ }
+    })
+
+    await page.goto(`${harness.baseUrl}/`, { waitUntil: 'domcontentloaded' })
+    await face.act(page)
+    await sleep(250) // post-interaction / post-resize repaint settle (instrument discipline)
+    const probe = await domProbe(page)
+    await page.screenshot({ path: file, fullPage: false })
+    assert(existsSync(file), `screenshot was not written: ${file}`)
+    assert(blocked.length === 0, `capture face ${face.slug} left the preview origin: ${JSON.stringify(blocked)}`)
+    return {
+      path: file, viewport: viewport.label, face: face.face, slug: face.slug,
+      trigger: face.trigger, domProbe: probe,
+    }
+  } finally {
+    await context.close()
+  }
+}
+
+/**
+ * Captures two viewports x seven faces into <evidenceDir>/capture and writes capture-manifest.json.
+ * Returns a status object; run-all wires a capture failure into overallRc.
+ */
+export async function capture(browser, harness) {
+  const captureDir = join(harness.evidenceDir, 'capture')
+  await mkdir(captureDir, { recursive: true })
+  const sampleRaw = await sampleSeed()
+  const manifest = []
+  for (const viewport of VIEWPORTS) {
+    for (const face of FACES) {
+      manifest.push(await captureFace(browser, harness, viewport, face, captureDir, sampleRaw))
+    }
+  }
+  const manifestPath = await writeEvidence('capture-manifest.json', {
+    generatedAt: new Date().toISOString(),
+    baseUrl: harness.baseUrl,
+    viewports: VIEWPORTS.map(v => v.label),
+    faces: FACES.map(f => ({ face: f.face, slug: f.slug })),
+    note: 'Screenshots are produced here; the visual pass/fail verdict is the controller\'s (R15-1/R15-5). '
+      + '390px horizontal overflow is measured via domProbe.scrollWidth > domProbe.clientWidth at the real 390 viewport, '
+      + 'not from the PNG right edge (headless Edge pixel-instrument floor ~500px).',
+    entries: manifest,
+  }, captureDir)
+  return { status: 'PASS', captureDir, manifestPath, count: manifest.length }
+}
\ No newline at end of file
