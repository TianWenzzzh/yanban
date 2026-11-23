/**
 * Task 9 browser scenarios: comparison matrix, evidence drawer, cache, stale requestId, export.
 *
 * Runs against the real `dist` build served by `vite preview` in local Edge (e2e/harness.mjs).
 * Only two same-origin routes may ever be requested — `/functions/v1/app/search` and
 * `/functions/v1/app/compare` — and both are fulfilled from fixtures in this file. No real
 * literature source, model, database, cloud Function or other external host is contacted.
 *
 * Scenario map (brief "Browser e2e requirements" 1-7 plus Required product behavior 2, 3, 7, 12):
 *   1 sample frozen matrix, zero compare calls, legal <mark> evidence
 *   2 empty-abstract paper stays listed, unselectable, exact wording
 *   3 live compare: privacy notice cancel/confirm, legal cell drawer, fabricated cells unknown,
 *     Escape focus restoration
 *   4 two rapid submissions: only the current requestId commits, a stale response writes nothing
 *   5 repeated selection/columns is served from the cache with zero new compare requests
 *   6 export: matrix CSV equals the current matrix byte for byte, papers CSV follows the visible
 *     filter, Markdown is offered, every Blob URL is revoked
 *   7 custom columns: two maximum hides the add control, empty/duplicate labels refused, <=40 chars
 *   8 compare failure: stable alert without upstream text, selection kept, no automatic retry,
 *     the privacy notice returns until the first success
 *   9 mobile 390px: matrix + drawer usable, no page-level horizontal overflow
 *  10 selection guards: 2-4 papers, the maximum never hides what is already selected
 *  12 Task 11 N1/N2: cache-hit confirm with the notice open fires nothing and closes the notice
 */
import { readFile } from 'node:fs/promises'
import { dirname, join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

import { DEFAULT_COLUMNS } from '../functions/core/project.ts'
import { matrixCacheKey, validateMatrixPayload } from '../functions/core/matrix.ts'
import { paperKey } from '../functions/core/paper.ts'

import { assert, isDirectRun, withHarness, writeEvidence } from './harness.mjs'

// Task 11 hygiene: MATRIX_EVIDENCE overrides the folder (RED uses *-red); historical task-8/9/10
// evidence directories are never rewritten.
const evidenceDir = resolve(
  dirname(fileURLToPath(import.meta.url)), '..', 'artifacts',
  process.env.MATRIX_EVIDENCE || '2026-11-07-task-11-matrix',
)
const samplePapersPath = resolve(dirname(fileURLToPath(import.meta.url)), '..', 'src', 'demo', 'papers.json')
const sampleMatrixPath = resolve(dirname(fileURLToPath(import.meta.url)), '..', 'src', 'demo', 'sample-matrix.json')

const SEARCH_ROUTE = /\/functions\/v1\/app\/search(?:\?.*)?$/
const COMPARE_ROUTE = /\/functions\/v1\/app\/compare(?:\?.*)?$/

const PRIVACY_TEXT = '所选标题、摘要和列将发往文献 Function 与模型提供方；排除理由和完整课题不会发送。'
const NO_ABSTRACT_TEXT = '缺少摘要，不能比较'
const MAX_SELECTED_TEXT = '最多比较 4 篇，请先取消一篇'
const UNKNOWN_CELL_TEXT = '摘要中未找到可核验依据'
const UUID_PATTERN = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i

const SETTLE_TIMEOUT_MS = 5_000

const sleep = ms => new Promise(done => setTimeout(done, ms))
const escapeRegExp = value => value.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')

/* ------------------------------------------------------------------ fixtures */

const LIVE_A = {
  id: 'live-a',
  title: 'Tree of Thoughts with Audited Evidence',
  abstract: 'We search over reasoning branches and keep the promising ones; the reported success rate rises by 15 points on Game of 24.',
  authors: ['Shunyu Yao', 'Dian Yu'], year: 2023, doi: null,
  url: 'https://example.test/live-a', source: 'arxiv', status: 'unread', exclusionReason: '', key: '',
}
const LIVE_B = {
  id: 'live-b',
  title: 'Verbal Feedback for Language Agents',
  abstract: 'Agents store reflections in episodic memory and retry; the pass rate reaches 91 percent on HumanEval.',
  authors: ['Noah Shinn'], year: 2023, doi: '10.1234/live.b',
  url: 'https://example.test/live-b', source: 'crossref', status: 'unread', exclusionReason: '', key: '',
}
const LIVE_C = {
  id: 'live-c',
  title: 'Sparse Memory Replays for Tool Use',
  abstract: 'The agent replays sparse tool traces to decide the next call.',
  authors: ['Li Wang'], year: 2024, doi: null,
  url: 'https://example.test/live-c', source: 'arxiv', status: 'unread', exclusionReason: '', key: '',
}
const LIVE_D = {
  id: 'live-d',
  title: 'Programmatic Tool Invocation at Scale',
  abstract: 'A compiler emits tool calls from typed plans and validates each argument.',
  authors: ['Mei Chen'], year: 2024, doi: null,
  url: 'https://example.test/live-d', source: 'openalex', status: 'unread', exclusionReason: '', key: '',
}
const LIVE_E = {
  id: 'live-e',
  title: 'Audited Retrieval Benchmarks for Agents',
  abstract: 'The benchmark audits every retrieved passage against the answer key.',
  authors: ['Rui Lin'], year: 2025, doi: null,
  url: 'https://example.test/live-e', source: 'arxiv', status: 'unread', exclusionReason: '', key: '',
}
/** The empty-abstract negative control: it stays in the library but can never enter a compare. */
const LIVE_NO_ABSTRACT = {
  ...LIVE_C, id: 'live-no-abstract', title: 'Abstractless Preprint', abstract: '',
  url: 'https://example.test/live-no-abstract',
}

/**
 * Cells for the two-paper live matrix, keyed `[paper id][column key]`.
 * `A.method`/`A.dataset`/`B.dataset`/`B.limitation` are supported by contiguous abstract text;
 * `B.method` smuggles a fabricated product name and `B.metric` a fabricated number, so both must
 * fall back to 未知 even though their evidence strings are real: the answers carry tokens the
 * source never mentions.
 */
const CELLS_LEGAL_AND_FABRICATED = {
  'live-a': {
    method: ['在推理分支上搜索并保留有希望的分支', 'We search over reasoning branches and keep the promising ones'],
    dataset: ['="Game of 24" 数据集', 'the reported success rate rises by 15 points on Game of 24'],
    metric: ['未提供', ''],
    limitation: ['', ''],
  },
  'live-b': {
    method: ['Toolformer 自监督工具调用', 'Agents store reflections in episodic memory and retry'],
    dataset: ['HumanEval 编程基准', 'the pass rate reaches 91 percent on HumanEval'],
    metric: ['通过率为 87%', 'the pass rate reaches 91 percent on HumanEval'],
    limitation: ['重试机制依赖 episodic memory 存储反思', 'Agents store reflections in episodic memory and retry'],
  },
}

/** Exactly what `matrixToCsv` must emit for that matrix, hand-written from the fixture. */
const EXPECTED_MATRIX_CSV = [
  '"论文","方法","数据","指标","局限"',
  '"Tree of Thoughts with Audited Evidence","在推理分支上搜索并保留有希望的分支","\'=""Game of 24"" 数据集","未知","未知"',
  '"Verbal Feedback for Language Agents","未知","HumanEval 编程基准","未知","重试机制依赖 episodic memory 存储反思"',
].join('\n')

/** Exactly what `papersToCsv` must emit for the two visible (non-excluded) papers. */
const EXPECTED_PAPERS_CSV = [
  '"ID","标题","作者","年份","DOI","链接","来源","状态","排除理由","撤稿","摘要"',
  `"${LIVE_A.id}","${LIVE_A.title}","Shunyu Yao; Dian Yu","2023","","${LIVE_A.url}","arxiv","unread","","未核验",${JSON.stringify(LIVE_A.abstract)}`,
  `"${LIVE_B.id}","${LIVE_B.title}","Noah Shinn","2023","10.1234/live.b","${LIVE_B.url}","crossref","unread","","未核验",${JSON.stringify(LIVE_B.abstract)}`,
].join('\n')

function ok(papers, failedSources = []) {
  return { status: 200, contentType: 'application/json; charset=utf-8', body: JSON.stringify({ papers, failedSources }) }
}

function httpError(status, code) {
  return { status, contentType: 'application/json; charset=utf-8', body: JSON.stringify({ error: code }) }
}

/**
 * The Task 7 success envelope `{ requestId, matrix }`, built from the columns and papers the
 * browser actually sent, so a mocked answer can never be matched to a column by luck. Row titles
 * are deliberately wrong: the browser must render its own paper titles.
 */
function compareResponse(body, cells) {
  const rows = body.papers.map(paper => {
    const byKey = cells[paper.id] ?? {}
    const rowCells = {}
    for (const column of body.columns) {
      const pair = byKey[column.key]
      rowCells[column.key] = pair ? { value: pair[0], evidence: pair[1] } : { value: '未知', evidence: '' }
    }
    return { id: paper.id, title: `伪造标题-${paper.id}`, cells: rowCells }
  })
  const matrix = {
    columns: body.columns, rows,
    filled: rows.length, total: rows.length * body.columns.length, unknown: 0,
  }
  return { status: 200, contentType: 'application/json; charset=utf-8', body: JSON.stringify({ requestId: body.requestId, matrix }) }
}

/** One legal cell for live-a and nothing else, so a race has a unique readable value. */
const singleLegalCell = value => ({ 'live-a': { method: [value, 'We search over reasoning branches and keep the promising ones; the reported success rate rises by 15 points on Game of 24.'] } })

/**
 * The frozen sample Project, built with the *production* core functions this browser app imports:
 * `paperKey` for the keys and `matrixCacheKey` for the cache slot, exactly as
 * `src/demo/loadSample.ts` does. Task 10 owns the user-facing sample entry point, so this
 * scenario seeds localStorage instead.
 */
async function sampleSeed() {
  const snapshot = JSON.parse(await readFile(samplePapersPath, 'utf8'))
  const payload = JSON.parse(await readFile(sampleMatrixPath, 'utf8'))
  const papers = snapshot.papers.map(paper => ({
    ...paper, key: paperKey(paper), source: 'sample', status: 'unread', exclusionReason: '',
  }))
  // The validator is the same one the sample loader ran, so the seed is the real contract, not a copy.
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

const seedSampleInit = raw => ({ content: `window.localStorage.setItem('yanban.projects.v1', ${JSON.stringify(raw)})` })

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
    } catch {
      // Deliberately cancelled by the page; counted in `requestFailures` instead.
    }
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
    } catch {
      // Superseded by a newer requestId: the browser reports this as net::ERR_ABORTED.
    }
  })

  await page.goto(`${harness.baseUrl}/`, { waitUntil: 'domcontentloaded' })

  /**
   * Closes the context and asserts the origin guard plus the error budget. `allowedStatuses` are
   * the HTTP statuses this scenario injected on purpose (Chromium logs one resource error per such
   * response); `abortedRequests` are the deliberate client-side cancellations the brief's
   * supersession rule requires on the mocked search/compare routes.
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
    const cancels = trace.requestFailures.filter(failure =>
      failure.error === 'net::ERR_ABORTED' && /\/functions\/v1\/app\/(search|compare)/.test(failure.url))
    const otherFailures = trace.requestFailures.filter(failure => !cancels.includes(failure))
    assert(otherFailures.length === 0, `unexpected request failures: ${JSON.stringify(otherFailures)}`)
    assert(cancels.length === abortedRequests,
      `expected ${abortedRequests} deliberately cancelled bodies, saw ${JSON.stringify(cancels)}`)
    return {
      searchCalls: trace.searchCalls.length,
      compareCalls: trace.compareCalls.length,
      compareBodies: trace.compareCalls.map(call => call.raw),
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

const matrixRegion = page => page.getByRole('region', { name: '比较矩阵' })
const exportRegion = page => page.getByRole('region', { name: '导出' })
const drawer = page => page.getByRole('dialog', { name: '证据原文' })
// A `[role=alertdialog]` element is not matched by getByRole('dialog'), so this locator and the
// evidence drawer's `dialog` role never overlap.
const notice = page => matrixRegion(page).getByRole('alertdialog')
const receipt = page => matrixRegion(page).getByRole('status')
const failure = page => matrixRegion(page).getByRole('alert')
const table = page => matrixRegion(page).locator('table')

const forms = page => ({
  input: page.getByRole('textbox', { name: '课题关键词' }),
  search: page.getByRole('button', { name: '检索', exact: true }),
})

async function submitSearch(page, query) {
  const { input, search } = forms(page)
  await input.fill(query)
  await search.click()
}

async function visibleTitles(page) {
  return (await page.getByRole('article').getByRole('link')
    .evaluateAll(nodes => nodes.map(node => node.textContent ?? ''))).sort()
}

async function expectPapers(page, papers, where) {
  const expected = papers.map(paper => paper.title).sort()
  return until(async () => ({
    ok: JSON.stringify(await visibleTitles(page)) === JSON.stringify(expected),
    value: await visibleTitles(page),
  }), `${where}: expected ${JSON.stringify(expected)}, visible ${JSON.stringify(await visibleTitles(page))}`)
}

const checkboxFor = (page, paper) => matrixRegion(page).getByRole('checkbox', { name: paper.title })
const compareButton = page => matrixRegion(page).getByRole('button', { name: '开始比较', exact: true })

async function selectPapers(page, papers) {
  for (const paper of papers) await checkBox(page, paper)
}

/**
 * Chromium drops a click that lands while a re-render replaces the checkbox node, so selection is
 * retried until it sticks. That is an instrument limitation, not a product behaviour: the state
 * guard in the app still refuses a fifth paper, which the scenario asserts separately.
 */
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

/** The one live submit path: click 开始比较, then confirm the privacy notice while it is required. */
async function startCompare(page) {
  await compareButton(page).click()
  if (await notice(page).count() > 0) await notice(page).getByRole('button', { name: '确认发送并比较' }).click()
}

async function expectAbsent(locator, what) {
  return until(async () => ({ ok: (await locator.count()) === 0 }), `${what}: still present`)
}

async function expectUntilVisible(locator, what) {
  try { await locator.first().waitFor({ state: 'visible' }) } catch { throw new Error(`${what}: not visible`) }
}

const cellButton = (page, paper, label, value) =>
  matrixRegion(page).getByRole('button', { name: `查看证据：《${paper.title}》的「${label}」，${value}`, exact: true })

const cellButtonsFor = (page, paper, label) =>
  matrixRegion(page).getByRole('button', { name: new RegExp(`^查看证据：《${escapeRegExp(paper.title)}》的「${escapeRegExp(label)}」`) })

/** Row headers carry the paper titles, column headers the column labels; `scope` must be set. */
async function readTable(page) {
  return table(page).evaluate(element => {
    const header = Array.from(element.querySelectorAll('thead th')).map(node => ({
      text: (node.textContent ?? '').trim(), scope: node.getAttribute('scope'),
    }))
    const rows = Array.from(element.querySelectorAll('tbody tr')).map(row => {
      const head = row.querySelector('th')
      return {
        head: { text: (head?.textContent ?? '').trim(), scope: head?.getAttribute('scope') },
        cells: Array.from(row.querySelectorAll('td')).map(cell => ({
          text: (cell.textContent ?? '').trim(),
          interactive: Boolean(cell.querySelector('button')),
        })),
      }
    })
    return { header, rows }
  })
}

const activeName = page => page.evaluate(() => {
  const node = document.activeElement
  if (!(node instanceof HTMLElement)) return ''
  return node.getAttribute('aria-label') ?? (node.textContent ?? '').trim()
})

const focusInsideDialog = page => page.evaluate(() => {
  const active = document.activeElement
  // A tag name, not a class: this only proves focus sits inside the open dialog.
  return active instanceof HTMLElement && Boolean(active.closest('dialog'))
})

async function readStoredProject(page) {
  const entries = await page.evaluate(() => {
    const all = []
    for (let index = 0; index < window.localStorage.length; index += 1) {
      const key = window.localStorage.key(index)
      all.push({ key, raw: window.localStorage.getItem(key) })
    }
    return all
  })
  assert(entries.length === 1, `expected exactly one localStorage entry, got ${JSON.stringify(entries.map(entry => entry.key))}`)
  const projects = JSON.parse(entries[0].raw)
  assert(Array.isArray(projects) && projects.length === 1, 'localStorage must hold a single Project instance')
  return projects[0]
}

/* ------------------------------------------------------------------ scenario 1 */

async function sampleMatrixScenario(browser, harness) {
  const seed = await sampleSeed()
  const app = await openApp(browser, harness, {
    search: () => ok([]),
    compare: () => { throw new Error('the sample path must never call /compare') },
    initScripts: [seedSampleInit(seed.raw)],
  })
  const { page } = app
  try {
    await forms(page).input.waitFor()
    await expectPapers(page, seed.papers, 'sample library after restore')
    await until(async () => ({ ok: (await table(page).count()) === 1 }), 'sample matrix table')

    const view = await readTable(page)
    assert(view.header.every(cell => cell.scope === 'col'),
      `every column header needs scope="col", got ${JSON.stringify(view.header)}`)
    assert(view.rows.length === seed.papers.length, 'one row per sample paper')
    assert(view.rows.every(row => row.head.scope === 'row'),
      `every row header needs scope="row", got ${JSON.stringify(view.rows.map(row => row.head))}`)
    assert(JSON.stringify(view.rows.map(row => row.head.text)) === JSON.stringify(seed.papers.map(paper => paper.title)),
      `row headers are the paper titles in order, got ${JSON.stringify(view.rows.map(row => row.head.text))}`)

    // Cells mirror the validated cache: legal cells are buttons, unknown cells say the fixed sentence.
    const expectedButtons = seed.matrix.rows.reduce((sum, row) =>
      sum + seed.matrix.columns.map(column => row.cells[column.key]).filter(cell => cell.value !== '未知').length, 0)
    const interactive = view.rows.flatMap(row => row.cells).filter(cell => cell.interactive).length
    assert(interactive === expectedButtons, `legal cells must match the cached filled count, saw ${interactive} want ${expectedButtons}`)
    for (const [rowIndex, row] of seed.matrix.rows.entries()) {
      for (const [columnIndex, column] of seed.matrix.columns.entries()) {
        const cell = row.cells[column.key]
        const shown = view.rows[rowIndex].cells[columnIndex]
        if (cell.value === '未知') {
          assert(shown.text === UNKNOWN_CELL_TEXT && !shown.interactive,
            `unknown cell ${row.id}/${column.key} must read exactly ${UNKNOWN_CELL_TEXT} with no button, got ${JSON.stringify(shown)}`)
        }
        else {
          assert(shown.text === cell.value && shown.interactive,
            `legal cell ${row.id}/${column.key} must show ${JSON.stringify(cell.value)}, got ${JSON.stringify(shown)}`)
        }
      }
    }

    // Hard-coded independent reading of the frozen fixture: ReAct x 方法 is legal, x 局限 is unknown.
    const react = seed.papers.find(paper => paper.id === '2210.03629')
    const legalValue = '交错生成推理轨迹与任务动作（ReAct）'
    const evidence = 'we explore the use of LLMs to generate both reasoning traces and task-specific actions in an interleaved manner'
    await cellButton(page, react, '方法', legalValue).waitFor()
    assert(react.abstract.includes(evidence), 'fixture self-check: the evidence is real abstract text')
    await expectAbsent(cellButtonsFor(page, react, '局限'), 'a button for the unknown ReAct limitation cell')

    assert(app.trace.compareCalls.length === 0, `sample mode must not call /compare, saw ${app.trace.compareCalls.length}`)
    assert(app.trace.searchCalls.length === 0, `opening the sample must not search, saw ${app.trace.searchCalls.length}`)
    await page.getByText('冻结示例', { exact: true }).first().waitFor()
    await receipt(page).getByText(/示例|缓存/).first().waitFor()
    // F2: sample mode is read-only — the add-column control must not be offered.
    await expectAbsent(matrixRegion(page).getByRole('button', { name: '添加自定义列' }), 'sample add-column button')

    const matrixShot = join(harness.evidenceDir, 'desktop-1440x1000-sample-matrix.png')
    await page.screenshot({ path: matrixShot, fullPage: true })

    // The drawer shows the real evidence as the only <mark>, verbatim inside the abstract.
    const trigger = cellButton(page, react, '方法', legalValue)
    const triggerName = await trigger.evaluate(node => node.getAttribute('aria-label') ?? '')
    await trigger.click()
    await expectUntilVisible(drawer(page), 'sample evidence drawer')
    await drawer(page).getByRole('heading', { name: react.title }).waitFor()
    await drawer(page).getByText(react.abstract, { exact: true }).waitFor()
    const marks = await drawer(page).getByRole('mark').evaluateAll(nodes => nodes.map(node => node.textContent ?? ''))
    assert(marks.length === 1, `exactly one <mark> per legal cell, got ${JSON.stringify(marks)}`)
    assert(marks[0] === evidence, `the mark must be the exact evidence, got ${JSON.stringify(marks[0])}`)
    assert(await focusInsideDialog(page), 'opening the drawer must move focus into the dialog')
    const drawerShot = join(harness.evidenceDir, 'desktop-1440x1000-sample-drawer.png')
    await page.screenshot({ path: drawerShot })

    await drawer(page).getByRole('button', { name: '关闭证据' }).click()
    await expectAbsent(drawer(page), 'sample evidence drawer after close')
    assert(await activeName(page) === triggerName, `close must restore focus to the cell, active ${JSON.stringify(await activeName(page))}`)

    await page.setViewportSize({ width: 390, height: 844 })
    const markdown = await downloadMarkdownFile(page, () => page.keyboard.press('Control+e'))
    assert(markdown.name.endsWith('-sample.md'), `sample shortcut filename must say sample: ${markdown.name}`)
    assert(markdown.text.includes('- 模式：冻结示例'), 'the downloaded document must identify the frozen example')
    const appendix = markdown.text.split('\n## 当前比较的证据\n')[1] ?? ''
    assert(appendix.includes('- 来源：sample\n- 文献 ID：2210.03629\n- 链接：https://arxiv.org/abs/2210.03629v3'),
      'the downloaded sample must identify the paper and the source of its abstract')
    assert(appendix.includes(`- 方法：${legalValue}\n  - 摘要引句：${evidence}`), 'the downloaded quote must match the drawer')
    assert(appendix.includes('- 局限：未知'), 'the downloaded sample must preserve unknowns')
    assert(app.trace.searchCalls.length === 0 && app.trace.compareCalls.length === 0,
      'sample export must not issue a search or comparison request')
    await writeEvidence('export-sample-project.md', markdown.text, harness.evidenceDir)

    const receipts = await app.finish()
    return {
      ...receipts, downloadedMarkdown: markdown.name,
      matrix: view.rows.map(row => ({ title: row.head.text, cells: row.cells.map(cell => cell.text) })),
      drawerMarks: marks,
      cached: { filled: seed.matrix.filled, unknown: seed.matrix.unknown, total: seed.matrix.total },
      screenshots: [
        { path: matrixShot, viewport: '1440x1000', state: 'frozen sample matrix, 3 rows x 4 columns' },
        { path: drawerShot, viewport: '1440x1000', state: 'sample evidence drawer with one <mark>' },
      ],
    }
  } catch (error) {
    await app.context.close()
    throw error
  }
}

/* ------------------------------------------------------------------ scenario 2 */

async function noAbstractSelectionScenario(browser, harness) {
  const app = await openApp(browser, harness, {
    search: () => ok([LIVE_A, LIVE_NO_ABSTRACT]),
    compare: body => compareResponse(body, singleLegalCell('unused')),
  })
  const { page } = app
  try {
    await forms(page).input.waitFor()
    await submitSearch(page, 'language agents')
    await expectPapers(page, [LIVE_A, LIVE_NO_ABSTRACT], 'library after the live search')

    // The empty-abstract paper stays listed, shows the fixed wording, and its control is really off.
    const note = matrixRegion(page).getByText(NO_ABSTRACT_TEXT, { exact: true })
    await note.waitFor()
    assert(await checkboxFor(page, LIVE_NO_ABSTRACT).isDisabled(), 'a paper without an abstract must not be selectable')
    const boxText = await matrixRegion(page).innerText()
    assert(boxText.includes(LIVE_NO_ABSTRACT.title), 'the unselectable paper is still named in the selection list')

    // 0 or 1 selectable papers: compare stays disabled and no request is possible.
    assert(await compareButton(page).isDisabled(), 'compare needs at least two selected papers')
    await checkboxFor(page, LIVE_A).check()
    assert(await compareButton(page).isDisabled(), 'one selected paper must keep compare disabled')
    assert(app.trace.compareCalls.length === 0, 'a single selection cannot compare')

    const shot = join(harness.evidenceDir, 'desktop-1440x1000-no-abstract.png')
    await page.screenshot({ path: shot, fullPage: true })
    const noteText = await note.innerText()
    const receipts = await app.finish()
    return {
      ...receipts,
      noteText,
      screenshots: [{ path: shot, viewport: '1440x1000', state: 'empty-abstract paper listed with 缺少摘要，不能比较' }],
    }
  } catch (error) {
    await app.context.close()
    throw error
  }
}

/* ------------------------------------------------------------------ scenario 3 */

async function liveCompareEvidenceScenario(browser, harness) {
  const app = await openApp(browser, harness, {
    search: () => ok([LIVE_A, LIVE_B]),
    compare: body => compareResponse(body, CELLS_LEGAL_AND_FABRICATED),
  })
  const { page } = app
  try {
    await forms(page).input.waitFor()
    await submitSearch(page, 'zeta-topic-sentinel')
    await expectPapers(page, [LIVE_A, LIVE_B], 'library after the live search')

    await selectPapers(page, [LIVE_A, LIVE_B])
    await until(async () => ({ ok: await compareButton(page).isEnabled() }), 'compare enabled for two papers')

    // Privacy notice first: opening it sends nothing, cancelling sends nothing.
    await compareButton(page).click()
    await notice(page).waitFor()
    await notice(page).getByText(PRIVACY_TEXT, { exact: true }).waitFor()
    assert(app.trace.compareCalls.length === 0, 'the notice alone must not send a request')
    const noticeShot = join(harness.evidenceDir, 'desktop-1440x1000-privacy-notice.png')
    await page.screenshot({ path: noticeShot, fullPage: true })

    await notice(page).getByRole('button', { name: '取消' }).click()
    await expectAbsent(notice(page), 'notice after cancel')
    assert(app.trace.compareCalls.length === 0, `cancel must send zero compare requests, saw ${app.trace.compareCalls.length}`)
    assert(await checkboxFor(page, LIVE_A).isChecked() && await checkboxFor(page, LIVE_B).isChecked(), 'cancel keeps the selection')

    // Confirm: exactly one request, carrying only the contract fields.
    await compareButton(page).click()
    await notice(page).getByRole('button', { name: '确认发送并比较' }).click()
    await receipt(page).getByText(/比较完成/).waitFor()
    assert(app.trace.compareCalls.length === 1, `confirm must send exactly one request, saw ${app.trace.compareCalls.length}`)

    const call = app.trace.compareCalls[0]
    assert(new URL(call.url).pathname === '/functions/v1/app/compare', `compare uses the relative Function path, got ${call.url}`)
    assert(JSON.stringify(Object.keys(call.body).sort()) === JSON.stringify(['columns', 'papers', 'requestId']),
      `the body carries only requestId/papers/columns, got ${JSON.stringify(Object.keys(call.body))}`)
    assert(UUID_PATTERN.test(call.body.requestId), `requestId must be a UUID, got ${JSON.stringify(call.body.requestId)}`)
    assert(call.body.papers.length === 2, 'only the selected papers are sent')
    for (const paper of call.body.papers) {
      assert(JSON.stringify(Object.keys(paper).sort()) === JSON.stringify(['abstract', 'id', 'title']),
        `each sent paper is id/title/abstract only, got ${JSON.stringify(Object.keys(paper))}`)
      assert(paper.abstract.length <= 6000, 'the abstract is capped to the compare contract')
    }
    assert(!call.raw.includes('exclusionReason') && !call.raw.includes('zeta-topic-sentinel'),
      `exclusion reasons and the full topic must not leave the browser, body ${call.raw.slice(0, 240)}`)
    assert(JSON.stringify(call.body.columns) === JSON.stringify(DEFAULT_COLUMNS), 'the current columns are sent')

    // The table shows the client-validated matrix: fabricated cells became 未知.
    await until(async () => ({ ok: (await table(page).count()) === 1 }), 'live matrix table')
    const view = await readTable(page)
    assert(JSON.stringify(view.header.map(cell => cell.text)) === JSON.stringify(['论文', '方法', '数据', '指标', '局限']),
      `column headers, got ${JSON.stringify(view.header.map(cell => cell.text))}`)
    const rowText = view.rows.flatMap(row => [row.head.text, ...row.cells.map(cell => cell.text)])
    assert(rowText.includes(LIVE_A.title) && rowText.includes(LIVE_B.title), 'row headers are the browser-side titles')
    assert(!rowText.some(text => text.includes('伪造标题')), `a server-supplied title must not be rendered: ${JSON.stringify(rowText)}`)

    const unknownColumns = { 0: ['metric', 'limitation'], 1: ['method', 'metric'] }
    for (const [rowIndex, keys] of Object.entries(unknownColumns)) {
      for (const key of keys) {
        const shown = view.rows[Number(rowIndex)].cells[DEFAULT_COLUMNS.findIndex(column => column.key === key)]
        assert(shown.text === UNKNOWN_CELL_TEXT && !shown.interactive,
          `unsupported cell row ${rowIndex} column ${key} must read ${UNKNOWN_CELL_TEXT}, got ${JSON.stringify(shown)}`)
      }
    }
    assert(!rowText.some(text => text.includes('87%')), `the fabricated number must not appear: ${JSON.stringify(rowText)}`)
    assert(!rowText.some(text => text.includes('Toolformer')), `the fabricated name must not appear: ${JSON.stringify(rowText)}`)

    const legalCount = DEFAULT_COLUMNS.length * 2 - 4
    const buttons = await matrixRegion(page).getByRole('button', { name: /^查看证据：《/ }).count()
    assert(buttons === legalCount, `only legal cells get a button, saw ${buttons} want ${legalCount}`)

    const matrixShot = join(harness.evidenceDir, 'desktop-1440x1000-matrix.png')
    await page.screenshot({ path: matrixShot, fullPage: true })

    // Legal cell -> drawer: title, full abstract, exactly one <mark>; Escape restores focus.
    const trigger = cellButton(page, LIVE_A, '数据', '="Game of 24" 数据集')
    const triggerName = await trigger.evaluate(node => node.getAttribute('aria-label') ?? '')
    assert(triggerName.includes(LIVE_A.title) && triggerName.includes('数据'),
      `the cell accessible name must carry the title and the column label, got ${triggerName}`)
    await trigger.click()
    await expectUntilVisible(drawer(page), 'evidence drawer')
    await drawer(page).getByRole('heading', { name: LIVE_A.title }).waitFor()
    await drawer(page).getByText(LIVE_A.abstract, { exact: true }).waitFor()
    const marks = await drawer(page).getByRole('mark').evaluateAll(nodes => nodes.map(node => node.textContent ?? ''))
    assert(marks.length === 1, `exactly one mark for a legal cell, got ${JSON.stringify(marks)}`)
    assert(marks[0] === 'the reported success rate rises by 15 points on Game of 24', `the mark is the exact evidence, got ${JSON.stringify(marks[0])}`)
    assert(LIVE_A.abstract.includes(marks[0]), 'the mark text is real abstract text')
    assert(await focusInsideDialog(page), 'focus must move into the dialog')
    const drawerShot = join(harness.evidenceDir, 'desktop-1440x1000-evidence-drawer.png')
    await page.screenshot({ path: drawerShot, fullPage: true })

    await page.keyboard.press('Escape')
    await expectAbsent(drawer(page), 'drawer after Escape')
    assert(await activeName(page) === triggerName, `Escape must restore focus to the cell, active ${JSON.stringify(await activeName(page))}`)

    // Selection jitter on an unchanged key sends nothing at all.
    await checkboxFor(page, LIVE_B).uncheck()
    await checkboxFor(page, LIVE_B).check()
    assert(app.trace.compareCalls.length === 1, `selection jitter sends no extra request, saw ${app.trace.compareCalls.length}`)

    const project = await readStoredProject(page)
    const keys = Object.keys(project.matrixCache)
    assert(keys.length === 1, `the validated matrix is stored under exactly one cache key, got ${keys.length}`)
    const selected = project.papers.filter(paper => [LIVE_A.id, LIVE_B.id].includes(paper.id))
    assert(keys[0] === matrixCacheKey(selected, DEFAULT_COLUMNS), 'the cache key is the selected paper set and current columns')
    const stored = project.matrixCache[keys[0]]
    assert(stored.filled === 4 && stored.unknown === 4,
      `counts must be recomputed by the client validator, got ${JSON.stringify({ filled: stored.filled, unknown: stored.unknown })}`)

    const receipts = await app.finish()
    return {
      ...receipts,
      compareBody: call.raw,
      matrix: view.rows.map(row => ({ title: row.head.text, cells: row.cells.map(cell => cell.text) })),
      drawerMarks: marks,
      storedCounts: { filled: stored.filled, unknown: stored.unknown },
      screenshots: [
        { path: noticeShot, viewport: '1440x1000', state: 'privacy notice with the exact required wording' },
        { path: matrixShot, viewport: '1440x1000', state: 'live matrix: 4 legal cells, 4 unknown' },
        { path: drawerShot, viewport: '1440x1000', state: 'evidence drawer with the single <mark>' },
      ],
    }
  } catch (error) {
    await app.context.close()
    throw error
  }
}

/* ------------------------------------------------------------------ scenario 4 */

async function staleRequestIdScenario(browser, harness) {
  const FIRST = '保留有希望的分支（15 点）'
  const SECOND = '推理分支搜索：Game of 24 上的 15 点'
  const app = await openApp(browser, harness, {
    search: () => ok([LIVE_A, LIVE_B]),
    compare: (body, index) => (index === 0
      ? { ...compareResponse(body, singleLegalCell(FIRST)), delayMs: 1_400 }
      : compareResponse(body, singleLegalCell(SECOND))),
  })
  const { page } = app
  try {
    await forms(page).input.waitFor()
    await submitSearch(page, 'stale probe')
    await expectPapers(page, [LIVE_A, LIVE_B], 'library before the race')
    await selectPapers(page, [LIVE_A, LIVE_B])

    await startCompare(page)
    await receipt(page).getByText(/正在比较/).waitFor()
    assert(await compareButton(page).isDisabled(), 'the identical request is disabled while loading')
    assert(app.trace.compareCalls.length === 1, 'first compare issued')

    // New columns change the request identity: the second submit supersedes the first one.
    await matrixRegion(page).getByRole('button', { name: '添加自定义列' }).click()
    await matrixRegion(page).getByRole('textbox', { name: '自定义列名称' }).nth(0).fill('风险')
    await matrixRegion(page).getByRole('button', { name: '添加此列' }).click()
    await until(async () => ({ ok: await compareButton(page).isEnabled() }), 'compare re-enabled for the changed columns')
    await startCompare(page)
    await receipt(page).getByText(/比较完成/).waitFor()

    assert(app.trace.compareCalls.length === 2, `two submits are two requests, saw ${app.trace.compareCalls.length}`)
    const first = app.trace.compareCalls[0].body
    const second = app.trace.compareCalls[1].body
    assert(UUID_PATTERN.test(second.requestId) && second.requestId !== first.requestId,
      'the second submit carries a fresh requestId')
    assert(second.columns.length === first.columns.length + 1, 'the second request carries the added column')

    // Only the second requestId reached the UI.
    await until(async () => {
      const text = await matrixRegion(page).innerText()
      return { ok: text.includes(SECOND) && !text.includes(FIRST), value: text }
    }, `the stale first response must never render: ${JSON.stringify(await matrixRegion(page).innerText())}`)
    const view = await readTable(page)
    assert(view.header.map(cell => cell.text).includes('风险'), 'the current columns drive the table')
    assert(view.rows[0].cells.length === 5, `five columns for the second request, saw ${view.rows[0].cells.length}`)

    await sleep(1_600)
    const lateText = await matrixRegion(page).innerText()
    assert(!lateText.includes(FIRST), `the delayed stale response landed after the fact: ${lateText.slice(0, 300)}`)
    assert((await failure(page).count()) === 0, 'a cancelled request is not an error')

    // And it wrote nothing: its key is a cache miss, so submitting it again really runs.
    await matrixRegion(page).getByRole('button', { name: /移除自定义列/ }).first().click()
    await until(async () => ({ ok: (await table(page).count()) === 0 }),
      'the matrix view clears once the key no longer matches the cache')
    assert(app.trace.compareCalls.length === 2, 'viewing another key sends nothing by itself')
    await compareButton(page).click()
    await receipt(page).getByText(/比较完成/).waitFor()
    assert(app.trace.compareCalls.length === 3,
      `the stale response must not have written its cache key, saw ${app.trace.compareCalls.length} calls`)

    const project = await readStoredProject(page)
    const stored = project.matrixCache
    const keys = Object.keys(stored)
    assert(keys.length === 2, `one entry per committed key, got ${JSON.stringify(keys.length)}`)
    assert(!JSON.stringify(stored).includes(FIRST), 'the stale response wrote no cache entry at all')
    const fourColumnKey = matrixCacheKey(project.papers.filter(paper => [LIVE_A.id, LIVE_B.id].includes(paper.id)), DEFAULT_COLUMNS)
    assert(stored[fourColumnKey] !== undefined, 'the retried key is the one that was missing before')
    assert(stored[fourColumnKey].rows[0].cells.method.value === SECOND, 'the retried request wrote the current value')

    const receipts = await app.finish({ abortedRequests: 1 })
    return { ...receipts, committedValue: SECOND, staleValue: FIRST, columns: view.header.map(cell => cell.text), cacheKeys: keys.length }
  } catch (error) {
    await app.context.close()
    throw error
  }
}

/* ------------------------------------------------------------------ scenario 5 */

async function cacheHitScenario(browser, harness) {
  const app = await openApp(browser, harness, {
    search: () => ok([LIVE_A, LIVE_B]),
    compare: body => compareResponse(body, CELLS_LEGAL_AND_FABRICATED),
  })
  const { page } = app
  try {
    await forms(page).input.waitFor()
    await submitSearch(page, 'cache probe')
    await expectPapers(page, [LIVE_A, LIVE_B], 'library before the first compare')
    await selectPapers(page, [LIVE_A, LIVE_B])
    await startCompare(page)
    await receipt(page).getByText(/比较完成/).waitFor()
    assert(app.trace.compareCalls.length === 1, 'first compare issued')

    // Same selection plus same columns: the matrix reappears from cache with zero new requests.
    await checkboxFor(page, LIVE_A).uncheck()
    await until(async () => ({ ok: (await table(page).count()) === 0 }), 'matrix cleared for the changed selection')
    assert(app.trace.compareCalls.length === 1, 'unchecking alone never requests')
    await checkboxFor(page, LIVE_A).check()
    await until(async () => ({ ok: (await table(page).count()) === 1 }), 'matrix restored from the cache')
    const cachedReceipt = await receipt(page).innerText()
    assert(/缓存/.test(cachedReceipt), `the receipt must mark a cached matrix, got ${JSON.stringify(cachedReceipt)}`)
    assert(app.trace.compareCalls.length === 1, `cache hit issued no request, saw ${app.trace.compareCalls.length}`)

    // Clicking compare again is still a pure cache hit, and consent is not asked twice.
    await compareButton(page).click()
    await sleep(400)
    assert(app.trace.compareCalls.length === 1, `repeat compare stays cached, saw ${app.trace.compareCalls.length}`)
    assert((await notice(page).count()) === 0, 'the privacy notice is not shown again after the first success')
    const cachedText = await matrixRegion(page).innerText()
    assert(!cachedText.includes(PRIVACY_TEXT), 'the notice is gone from the page after consent')

    // Different columns are a different key: no cache, so one new request.
    await matrixRegion(page).getByRole('button', { name: '添加自定义列' }).click()
    await matrixRegion(page).getByRole('textbox', { name: '自定义列名称' }).nth(0).fill('样本量')
    await matrixRegion(page).getByRole('button', { name: '添加此列' }).click()
    await until(async () => ({ ok: (await table(page).count()) === 0 }), 'a new column invalidates the displayed matrix')
    await compareButton(page).click()
    await receipt(page).getByText(/比较完成/).waitFor()
    assert(app.trace.compareCalls.length === 2, 'the changed column set is a fresh request')

    const project = await readStoredProject(page)
    assert(Object.keys(project.matrixCache).length === 2, `both keys stay cached, got ${JSON.stringify(Object.keys(project.matrixCache).length)}`)
    const receipts = await app.finish()
    return { ...receipts, cacheKeys: Object.keys(project.matrixCache).length, cachedReceipt }
  } catch (error) {
    await app.context.close()
    throw error
  }
}

/* ------------------------------------------------------------------ scenario 6 */

const EXPORT_INIT = { content: `
  window.__t9Export = { created: [], revoked: [], clicks: [] }
  window.__t9Blobs = new Map()
  const create = URL.createObjectURL.bind(URL)
  URL.createObjectURL = function (blob) {
    const url = create(blob)
    window.__t9Export.created.push(url)
    window.__t9Blobs.set(url, blob)
    return url
  }
  const revoke = URL.revokeObjectURL.bind(URL)
  URL.revokeObjectURL = function (url) {
    window.__t9Export.revoked.push(url)
    return revoke(url)
  }
  const click = HTMLAnchorElement.prototype.click
  HTMLAnchorElement.prototype.click = function () {
    if (this.hasAttribute('download')) {
      window.__t9Export.clicks.push({ href: this.href, name: this.download })
      if (this.download.endsWith('.csv')) return undefined
    }
    return click.apply(this, arguments)
  }
` }

async function downloadMarkdownFile(page, trigger) {
  const [file] = await Promise.all([page.waitForEvent('download', { timeout: 6000 }), trigger()])
  return { name: file.suggestedFilename(), text: await readFile(await file.path(), 'utf8') }
}

/** Reads back the Blob the download anchor actually received. */
async function downloadedText(page, index) {
  return page.evaluate(async position => {
    const record = window.__t9Export.clicks[position]
    if (!record) return null
    const blob = window.__t9Blobs.get(record.href)
    return { text: blob ? await blob.text() : null, href: record.href, name: record.name }
  }, index)
}

async function exportScenario(browser, harness) {
  const app = await openApp(browser, harness, {
    search: () => ok([LIVE_A, LIVE_B, LIVE_C]),
    compare: body => compareResponse(body, CELLS_LEGAL_AND_FABRICATED),
    initScripts: [EXPORT_INIT],
  })
  const { page } = app
  try {
    await forms(page).input.waitFor()
    await submitSearch(page, 'export probe')
    await expectPapers(page, [LIVE_A, LIVE_B, LIVE_C], 'library before the export')
    await selectPapers(page, [LIVE_A, LIVE_B])
    await startCompare(page)
    await receipt(page).getByText(/比较完成/).waitFor()

    // Exclude the third paper: the papers CSV must follow the same visible array the list shows.
    const article = page.getByRole('article').filter({ has: page.getByRole('link', { name: LIVE_C.title }) })
    await article.getByRole('combobox').selectOption({ label: '已排除' })
    await article.getByRole('textbox').fill('超出课题范围')
    await page.getByRole('button', { name: '保存排除理由' }).click()
    await expectPapers(page, [LIVE_A, LIVE_B], 'library after excluding the third paper')

    const requestCounts = () => [app.trace.searchCalls.length, app.trace.compareCalls.length]
    const beforeExport = requestCounts()
    const exportMarkdown = () => exportRegion(page).getByRole('button', { name: '导出课题 Markdown' }).click()
    await exportRegion(page).getByRole('button', { name: '导出比较矩阵 CSV' }).click()
    await exportRegion(page).getByRole('button', { name: '导出当前文献 CSV' }).click()
    const markdown = await downloadMarkdownFile(page, exportMarkdown)

    assert((await page.evaluate(() => window.__t9Export.clicks)).length === 3, 'three downloads were triggered')
    const matrixCsv = await downloadedText(page, 0)
    const papersCsv = await downloadedText(page, 1)

    assert(matrixCsv.text === EXPECTED_MATRIX_CSV,
      `matrix CSV must equal the current matrix:\n--- got ---\n${matrixCsv.text}\n--- want ---\n${EXPECTED_MATRIX_CSV}`)
    assert(/\.csv$/.test(matrixCsv.name), `the matrix download is a .csv file, got ${matrixCsv.name}`)
    assert(papersCsv.text === EXPECTED_PAPERS_CSV,
      `papers CSV must equal the visible papers:\n--- got ---\n${papersCsv.text}\n--- want ---\n${EXPECTED_PAPERS_CSV}`)
    assert(!papersCsv.text.includes(LIVE_C.id), 'the excluded paper is not exported')
    assert(markdown.text.includes('# export probe'), 'markdown carries the project title')
    assert(markdown.text.includes('- 模式：真实课题'), 'markdown labels the live project')
    assert(markdown.text.includes(LIVE_A.abstract), 'markdown carries the abstracts')
    assert(markdown.text.includes('超出课题范围'), 'markdown keeps the excluded paper reason')
    const appendix = markdown.text.split('\n## 当前比较的证据\n')[1] ?? ''
    const [first, second] = appendix.split('\n### ').slice(1)
    assert(first?.startsWith(`${LIVE_A.title}\n`), 'the first evidence group identifies the first matrix row')
    assert(first.includes('- 来源：arxiv\n- 文献 ID：live-a\n- 链接：https://example.test/live-a'), 'the first group cites its own abstract source')
    assert(first.includes('- 方法：在推理分支上搜索并保留有希望的分支\n  - 摘要引句：We search over reasoning branches and keep the promising ones'),
      'the method value and the exact cited span belong to the same cell')
    assert(second?.startsWith(`${LIVE_B.title}\n`), 'the second evidence group identifies the second matrix row')
    assert(second.includes('- 来源：crossref\n- 文献 ID：live-b\n- DOI：10.1234/live.b\n- 链接：https://example.test/live-b'),
      'the second group cites its own abstract source and DOI')
    assert(second.includes('- 方法：未知\n- 数据：HumanEval 编程基准\n  - 摘要引句：the pass rate reaches 91 percent on HumanEval\n- 指标：未知'),
      'a real quote belongs to its verified cell and cannot rescue a neighboring unsupported cell')
    assert(!appendix.includes('Toolformer') && !appendix.includes('87%'), 'unsupported model content cannot escape as evidence')

    // Every Object URL is created once, handed to the download and revoked.
    const accounting = await page.evaluate(() => window.__t9Export)
    assert(accounting.created.length === 3, `three Blob URLs created, saw ${JSON.stringify(accounting.created)}`)
    assert(JSON.stringify(accounting.revoked) === JSON.stringify(accounting.created),
      `every created URL must be revoked, got ${JSON.stringify(accounting)}`)
    for (const [index, click] of accounting.clicks.entries()) {
      assert(click.href === accounting.created[index], `download ${index} used the URL created for it`)
      assert(accounting.revoked.includes(click.href), `download ${index} released its URL`)
    }

    // Exporting again creates and revokes again: nothing leaks.
    await exportRegion(page).getByRole('button', { name: '导出比较矩阵 CSV' }).click()
    await sleep(120)
    const again = await page.evaluate(() => window.__t9Export)
    assert(again.created.length === 4 && again.revoked.length === 4 && again.revoked[3] === again.created[3],
      `the second matrix export also revokes its URL, got ${JSON.stringify(again)}`)
    assert(again.created.every((url, index) => again.created.indexOf(url) === index), 'each Blob URL is unique')

    const shot = join(harness.evidenceDir, 'desktop-1440x1000-export.png')
    await page.screenshot({ path: shot, fullPage: true })

    await page.getByRole('combobox', { name: '论文筛选' }).selectOption('excluded')
    await expectPapers(page, [LIVE_C], 'library filtered independently of the current comparison')
    const filtered = await downloadMarkdownFile(page, exportMarkdown)
    const [bibliography, filteredAppendix] = filtered.text.split('\n## 当前比较的证据\n')
    assert(bibliography.includes(`## ${LIVE_C.title}\n`) && !bibliography.includes(LIVE_A.title), 'the bibliography tracks the library filter')
    assert(filteredAppendix === appendix, 'changing the library filter cannot change evidence for the current comparison')
    const shortcut = await downloadMarkdownFile(page, () => page.keyboard.press('Control+e'))
    await page.keyboard.press('Control+k')
    const command = page.getByRole('dialog', { name: '命令面板' }).getByRole('combobox', { name: '搜索命令' })
    await command.fill('导出课题 Markdown')
    const palette = await downloadMarkdownFile(page, () => command.press('Enter'))
    for (const alternative of [shortcut, palette]) {
      assert(alternative.name === filtered.name && alternative.text === filtered.text,
        'all Markdown export entry points produce the same download')
    }

    await page.getByRole('link', { name: '透明页', exact: true }).click()
    await page.getByRole('heading', { name: '透明页 · 闸门与实测全表' }).waitFor()
    const transparencyExport = await downloadMarkdownFile(page, () => page.keyboard.press('Control+e'))
    assert(transparencyExport.name === filtered.name && transparencyExport.text === bibliography.trimEnd(),
      'the transparency shortcut only exports the bibliography while the matrix is hidden')
    await page.goBack()
    await exportRegion(page).waitFor()
    await page.getByRole('combobox', { name: '论文筛选' }).selectOption('all')
    await expectPapers(page, [LIVE_A, LIVE_B], 'restore the comparison controls before deselecting')
    const selected = checkboxFor(page, LIVE_B)
    assert(await selected.isChecked(), 'the filter must not reset the comparison selection')
    await selected.press('Space')
    await until(async () => ({ ok: (await table(page).count()) === 0 }), 'deselecting a paper clears the displayed matrix')
    const withoutMatrix = await downloadMarkdownFile(page, exportMarkdown)
    assert(!withoutMatrix.text.includes('## 当前比较的证据'), 'a cached but hidden matrix must not be exported')
    const afterExport = requestCounts()
    assert(afterExport.every((count, i) => count === beforeExport[i]), 'exports must not issue search or comparison requests')

    await writeEvidence('export-matrix.csv', matrixCsv.text, harness.evidenceDir)
    await writeEvidence('export-papers.csv', papersCsv.text, harness.evidenceDir)
    await writeEvidence('export-project.md', markdown.text, harness.evidenceDir)

    const receipts = await app.finish()
    return {
      ...receipts,
      downloads: accounting.clicks,
      revoked: accounting.revoked.length,
      matrixCsvHeader: matrixCsv.text.split('\n')[0],
      screenshots: [{ path: shot, viewport: '1440x1000', state: 'export menu with the current matrix and visible papers' }],
    }
  } catch (error) {
    await app.context.close()
    throw error
  }
}

/* ------------------------------------------------------------------ scenario 7 */

async function columnLimitScenario(browser, harness) {
  const app = await openApp(browser, harness, {
    search: () => ok([LIVE_A, LIVE_B, LIVE_C]),
    compare: (body, index) => compareResponse(body, singleLegalCell(
      index === 0 ? '在推理分支上搜索并保留有希望的分支' : '推理分支搜索：Game of 24 上的 15 点')),
  })
  const { page } = app
  const adder = matrixRegion(page).getByRole('button', { name: '添加自定义列' })
  const commit = matrixRegion(page).getByRole('button', { name: '添加此列' })
  const nameField = matrixRegion(page).getByRole('textbox', { name: '自定义列名称' })
  const removers = matrixRegion(page).getByRole('button', { name: /移除自定义列/ })
  try {
    await forms(page).input.waitFor()
    await submitSearch(page, 'column probe')
    await expectPapers(page, [LIVE_A, LIVE_B, LIVE_C], 'library before the column edits')
    await selectPapers(page, [LIVE_A, LIVE_B, LIVE_C])
    assert(await compareButton(page).isEnabled(), 'three papers can compare')

    // A draft column commits only on demand, and an empty label is refused with a receipt.
    await adder.click()
    await expectUntilVisible(nameField.first(), 'custom column name field')
    await commit.click()
    await failure(page).getByText(/列名/).waitFor()
    assert(await removers.count() === 0, 'an empty label adds no column')

    await nameField.nth(0).fill('超出 40 字符上限的自定义列名称测试超出 40 字符上限的自定义列名称测试超出')
    assert((await nameField.nth(0).inputValue()).length === 40, 'the label input is capped at 40 characters')
    await nameField.nth(0).fill('风险')
    await commit.click()
    await until(async () => ({ ok: await removers.count() === 1 }), 'one custom column added')

    // A duplicate label is refused before any request could waste quota.
    await adder.click()
    await nameField.first().fill('风险')
    await commit.click()
    await failure(page).getByText(/重复/).waitFor()
    assert(await removers.count() === 1, 'a duplicate label adds no column')

    // Two custom columns is the maximum: the add control disappears, both columns stay.
    await nameField.first().fill('样本量')
    await commit.click()
    await until(async () => ({ ok: await removers.count() === 2 }), 'two custom columns')
    await expectAbsent(adder, 'add control at the two-column maximum')

    await startCompare(page)
    await receipt(page).getByText(/比较完成/).waitFor()
    const sent = app.trace.compareCalls[0].body.columns
    assert(sent.length === 6, `six columns sent, got ${JSON.stringify(sent.map(column => column.label))}`)
    assert(JSON.stringify(sent.map(column => column.label)) === JSON.stringify(['方法', '数据', '指标', '局限', '风险', '样本量']),
      `column labels in order, got ${JSON.stringify(sent.map(column => column.label))}`)
    assert(new Set(sent.map(column => column.key)).size === 6, 'column keys are unique')
    assert(sent.every(column => column.key.length > 0 && column.key.length <= 40 && column.label.length <= 40),
      'every sent column key and label is nonempty and within 40 characters')

    // Removing a column clears the displayed matrix instead of showing a table that no longer fits.
    await removers.first().click()
    await until(async () => ({ ok: (await table(page).count()) === 0 }), 'matrix cleared after removing a column')
    assert(app.trace.compareCalls.length === 1, 'removing a column never auto-requests')
    await until(async () => ({ ok: await adder.isVisible() }), 'the add control returns below the maximum')

    await startCompare(page)
    await receipt(page).getByText(/比较完成/).waitFor()
    const view = await readTable(page)
    assert(view.rows.length === 3, `three rows for three papers, saw ${view.rows.length}`)
    assert(app.trace.compareCalls.length === 2, `two requested column sets are two keys, saw ${app.trace.compareCalls.length}`)
    assert(app.trace.compareCalls.every(call => call.body.papers.length === 3), 'every request carries the three selected papers')

    const shot = join(harness.evidenceDir, 'desktop-1440x1000-columns.png')
    await page.screenshot({ path: shot, fullPage: true })
    const receipts = await app.finish()
    return {
      ...receipts,
      sentColumns: app.trace.compareCalls.map(call => call.body.columns.map(column => column.label)),
      screenshots: [{ path: shot, viewport: '1440x1000', state: 'custom columns with the add control back below the maximum' }],
    }
  } catch (error) {
    await app.context.close()
    throw error
  }
}

/* ------------------------------------------------------------------ scenario 8 */

async function compareFailureScenario(browser, harness) {
  const app = await openApp(browser, harness, {
    search: () => ok([LIVE_A, LIVE_B]),
    compare: () => httpError(429, 'quota_exhausted'),
  })
  const { page } = app
  try {
    await forms(page).input.waitFor()
    await submitSearch(page, 'failure probe')
    await expectPapers(page, [LIVE_A, LIVE_B], 'library before the failing compare')
    await selectPapers(page, [LIVE_A, LIVE_B])
    await compareButton(page).click()
    await notice(page).getByRole('button', { name: '确认发送并比较' }).click()

    await failure(page).getByText(/配额/).waitFor()
    const alertText = await failure(page).innerText()
    assert(!alertText.includes('quota_exhausted'), `the alert must not echo the stable code: ${alertText}`)
    assert(!alertText.includes('{'), `the alert must not contain a raw body: ${alertText}`)
    assert((await table(page).count()) === 0, 'a failed compare shows no matrix')
    assert(await checkboxFor(page, LIVE_A).isChecked() && await checkboxFor(page, LIVE_B).isChecked(), 'failure keeps the selection')
    await until(async () => ({ ok: await compareButton(page).isEnabled() }), 'loading cleared after the failure')

    await sleep(1_200)
    assert(app.trace.compareCalls.length === 1, `no automatic retry, saw ${app.trace.compareCalls.length} calls`)

    // Consent is only granted by a first success, so the notice comes back for the next attempt.
    await compareButton(page).click()
    await expectUntilVisible(notice(page), 'privacy notice again after a failure')
    await notice(page).getByRole('button', { name: '取消' }).click()
    assert(app.trace.compareCalls.length === 1, 'cancelling the re-shown notice sends nothing')

    const project = await readStoredProject(page)
    assert(Object.keys(project.matrixCache).length === 0, 'nothing was cached from the failed compare')
    assert(project.papers.length === 2, 'the failed compare left the library untouched')

    const shot = join(harness.evidenceDir, 'desktop-1440x1000-compare-failure.png')
    await page.screenshot({ path: shot, fullPage: true })
    const receipts = await app.finish({ allowedStatuses: [429] })
    return {
      ...receipts,
      alert: alertText,
      screenshots: [{ path: shot, viewport: '1440x1000', state: 'stable failure alert with the selection kept' }],
    }
  } catch (error) {
    await app.context.close()
    throw error
  }
}

/* ------------------------------------------------------------------ scenario 9 */

async function mobileScenario(browser, harness) {
  const app = await openApp(browser, harness, {
    search: () => ok([LIVE_A, LIVE_B]),
    compare: body => compareResponse(body, CELLS_LEGAL_AND_FABRICATED),
  })
  const { page } = app
  const metrics = () => page.evaluate(() => ({
    scrollWidth: document.documentElement.scrollWidth,
    innerWidth: window.innerWidth,
    bodyScrollWidth: document.body.scrollWidth,
    // The table may scroll inside its own container; the tag selector is evidence, not a locator.
    tableWrapper: (() => {
      const wrapper = document.querySelector('table')?.parentElement
      return wrapper ? { scrollWidth: wrapper.scrollWidth, clientWidth: wrapper.clientWidth } : null
    })(),
  }))
  try {
    await forms(page).input.waitFor()
    await page.setViewportSize({ width: 390, height: 844 })
    await submitSearch(page, 'mobile probe')
    await expectPapers(page, [LIVE_A, LIVE_B], 'library at 390px')
    await selectPapers(page, [LIVE_A, LIVE_B])
    await startCompare(page)
    await receipt(page).getByText(/比较完成/).waitFor()
    await until(async () => ({ ok: (await table(page).count()) === 1 }), 'matrix table at 390px')

    const before = await metrics()
    assert(before.scrollWidth <= before.innerWidth,
      `the mobile page must not overflow horizontally: scrollWidth ${before.scrollWidth} > innerWidth ${before.innerWidth}`)
    assert(before.tableWrapper !== null && before.tableWrapper.scrollWidth > before.tableWrapper.clientWidth,
      `the table should scroll inside its own container, got ${JSON.stringify(before.tableWrapper)}`)
    const matrixShot = join(harness.evidenceDir, 'mobile-390x844-matrix.png')
    await page.screenshot({ path: matrixShot, fullPage: true })

    await cellButton(page, LIVE_A, '方法', '在推理分支上搜索并保留有希望的分支').click()
    await expectUntilVisible(drawer(page), 'drawer at 390px')
    const box = await drawer(page).boundingBox()
    assert(box !== null && box.width <= before.innerWidth && box.x >= -1,
      `the drawer must fit the viewport, got ${JSON.stringify(box)}`)
    const drawerShot = join(harness.evidenceDir, 'mobile-390x844-drawer.png')
    await page.screenshot({ path: drawerShot, fullPage: false })

    await page.keyboard.press('Escape')
    await expectAbsent(drawer(page), 'drawer after Escape at 390px')
    const after = await metrics()
    assert(after.scrollWidth <= after.innerWidth, `no overflow after closing the drawer: ${JSON.stringify(after)}`)

    const receipts = await app.finish()
    return {
      ...receipts, mobileMetrics: after, tableWrapper: before.tableWrapper,
      screenshots: [
        { path: matrixShot, viewport: '390x844', state: 'matrix inside its own horizontal scroll container' },
        { path: drawerShot, viewport: '390x844', state: 'evidence drawer inside the viewport' },
      ],
    }
  } catch (error) {
    await app.context.close()
    throw error
  }
}

/* ------------------------------------------------------------------ scenario 10 */

async function selectionLimitScenario(browser, harness) {
  const app = await openApp(browser, harness, {
    search: () => ok([LIVE_A, LIVE_B, LIVE_C, LIVE_D, LIVE_E, LIVE_NO_ABSTRACT]),
    compare: body => compareResponse(body, singleLegalCell('在推理分支上搜索并保留有希望的分支')),
  })
  const { page } = app
  try {
    await forms(page).input.waitFor()
    await submitSearch(page, 'limit probe')
    await expectPapers(page, [LIVE_A, LIVE_B, LIVE_C, LIVE_D, LIVE_E, LIVE_NO_ABSTRACT], 'library before selecting')
    assert(await compareButton(page).isDisabled(), 'no selection means no compare')

    await selectPapers(page, [LIVE_A, LIVE_B, LIVE_C, LIVE_D])
    await until(async () => ({ ok: await compareButton(page).isEnabled() }), 'four papers selected')

    // The fifth paper is refused while all four selections stay visible and checked.
    assert(await checkboxFor(page, LIVE_E).isDisabled(), 'a fifth paper must not be selectable')
    await matrixRegion(page).getByText(MAX_SELECTED_TEXT, { exact: true }).waitFor()
    for (const paper of [LIVE_A, LIVE_B, LIVE_C, LIVE_D]) {
      assert(await checkboxFor(page, paper).isChecked(), `selected paper ${paper.id} stays checked`)
      assert(await checkboxFor(page, paper).isEnabled(), `selected paper ${paper.id} stays enabled so it can be removed`)
      assert(await matrixRegion(page).getByText(paper.title, { exact: false }).first().isVisible(),
        `selected paper ${paper.id} is not hidden by the maximum guard`)
    }

    await startCompare(page)
    await receipt(page).getByText(/比较完成/).waitFor()
    assert(app.trace.compareCalls[0].body.papers.length === 4, 'exactly four papers were sent')

    // Freeing one slot re-enables the others.
    await checkboxFor(page, LIVE_D).uncheck()
    await until(async () => ({ ok: await checkboxFor(page, LIVE_E).isEnabled() }), 'the fifth paper is selectable again')
    await checkBox(page, LIVE_E)
    assert(await checkboxFor(page, LIVE_D).isDisabled(), 'the maximum moved to the new fourth selection')
    assert(app.trace.compareCalls.length === 1, 'changing the selection sends nothing by itself')

    const shot = join(harness.evidenceDir, 'desktop-1440x1000-selection-limit.png')
    await page.screenshot({ path: shot, fullPage: true })
    const receipts = await app.finish()
    return {
      ...receipts,
      sentPaperCount: app.trace.compareCalls[0].body.papers.length,
      screenshots: [{ path: shot, viewport: '1440x1000', state: 'four selected papers, the fifth disabled with the maximum note' }],
    }
  } catch (error) {
    await app.context.close()
    throw error
  }
}

/* ------------------------------------------------------------------ scenario 11 */

/**
 * F1 negative control: the privacy notice is non-modal, so the user can change selection while it
 * is open. Confirming with only 1 paper selected must NOT fire a compare request (2–4 guard).
 * Also: confirming with a cached selection must NOT fire (cache-hit guard).
 */
async function noticeGuardScenario(browser, harness) {
  const app = await openApp(browser, harness, {
    search: () => ok([LIVE_A, LIVE_B, LIVE_C]),
    compare: body => compareResponse(body, CELLS_LEGAL_AND_FABRICATED),
  })
  const { page } = app
  try {
    await forms(page).input.waitFor()
    await submitSearch(page, 'notice guard probe')
    await expectPapers(page, [LIVE_A, LIVE_B, LIVE_C], 'library for notice guard')
    await selectPapers(page, [LIVE_A, LIVE_B])
    // Open the notice via the compare button.
    await compareButton(page).click()
    await expectUntilVisible(notice(page), 'privacy notice opened')
    assert(app.trace.compareCalls.length === 0, 'opening the notice must not fire a request')

    // While the notice is open, deselect one paper → only 1 remains.
    await checkboxFor(page, LIVE_B).click()
    await sleep(100)
    // Confirm must be blocked: selection is now invalid (1 paper).
    await notice(page).getByRole('button', { name: '确认发送并比较' }).click()
    await sleep(300)
    assert(app.trace.compareCalls.length === 0,
      `confirming with 1 paper must not fire, saw ${app.trace.compareCalls.length} compare calls`)

    // Re-select to get back to 2, then do a successful compare to populate the cache.
    await checkBox(page, LIVE_B)
    await notice(page).getByRole('button', { name: '确认发送并比较' }).click()
    await receipt(page).getByText(/比较完成/).waitFor()
    assert(app.trace.compareCalls.length === 1, 'the valid confirm fired exactly one request')

    // Now change selection to a different pair, compare it, then switch back to the cached pair.
    await checkboxFor(page, LIVE_A).click()
    await checkBox(page, LIVE_C)
    await startCompare(page)
    await receipt(page).getByText(/比较完成/).waitFor()
    const callsBeforeCacheHit = app.trace.compareCalls.length

    // Switch back to the original cached pair [A, B].
    await checkboxFor(page, LIVE_C).click()
    await checkBox(page, LIVE_A)
    // The notice should not reappear (privacy already accepted). Click compare → cache hit.
    await compareButton(page).click()
    await sleep(300)
    assert(app.trace.compareCalls.length === callsBeforeCacheHit,
      `cached selection must not fire a new request, saw ${app.trace.compareCalls.length} vs ${callsBeforeCacheHit}`)

    const receipts = await app.finish()
    return { ...receipts, noticeGuard: 'selection-invalid and cache-hit both blocked at confirm' }
  } catch (error) {
    await app.context.close()
    throw error
  }
}

/* ------------------------------------------------------------------ scenario 12 (Task 11 N1/N2) */

/**
 * N1 negative control + N2: restore a live project whose matrixCache already holds the [A, B] key
 * (privacyAccepted is false because consent is per page session). Open the notice on the uncached
 * pair [A, C], then move the selection onto the cached pair while the notice stays open and click
 * 确认发送并比较. The cache hit must fire zero compare requests AND close the notice (N2: the
 * early-return branch used to leave it open).
 */
async function cacheHitNoticeScenario(browser, harness) {
  const papers = [LIVE_A, LIVE_B, LIVE_C].map(paper => ({ ...paper, key: paperKey(paper) }))
  const cachedPair = papers.slice(0, 2)
  // An all-未知 cache entry is enough: the leg is about the hit, not the cell contents. The display
  // path re-validates it (F6), so the seed only has to pass the store's shape check.
  const cachedMatrix = {
    columns: DEFAULT_COLUMNS,
    rows: cachedPair.map(paper => ({
      id: paper.id, title: paper.title,
      cells: Object.fromEntries(DEFAULT_COLUMNS.map(column => [column.key, { value: '未知', evidence: '' }])),
    })),
    filled: 0, total: cachedPair.length * DEFAULT_COLUMNS.length, unknown: cachedPair.length * DEFAULT_COLUMNS.length,
  }
  const seed = {
    schemaVersion: 1, id: 'p-cache-notice', title: '缓存提示课题', query: 'cache notice probe', mode: 'live',
    papers, seenKeys: papers.map(paper => paper.key), columns: DEFAULT_COLUMNS,
    matrixCache: { [matrixCacheKey(cachedPair, DEFAULT_COLUMNS)]: cachedMatrix },
    createdAt: '2026-11-01T00:00:00.000Z', updatedAt: '2026-11-01T00:00:00.000Z',
    lastCheckedAt: null, lastCheckFailedSources: [],
  }
  const app = await openApp(browser, harness, {
    search: () => { throw new Error('the restored project must never auto-search') },
    compare: body => compareResponse(body, CELLS_LEGAL_AND_FABRICATED),
    initScripts: [seedSampleInit(JSON.stringify([seed]))],
  })
  const { page } = app
  try {
    await forms(page).input.waitFor()
    await expectPapers(page, papers, 'the restored library')
    assert(app.trace.searchCalls.length === 0, 'restoring must not search')

    // Reopening restores [A, B], so replace B before opening the uncached [A, C] notice.
    assert(await checkboxFor(page, LIVE_A).isChecked() && await checkboxFor(page, LIVE_B).isChecked(), 'the cached pair is restored on reopen')
    await checkboxFor(page, LIVE_B).uncheck()
    await checkBox(page, LIVE_C)
    await compareButton(page).click()
    await expectUntilVisible(notice(page), 'privacy notice on the uncached pair')
    assert(app.trace.compareCalls.length === 0, 'opening the notice sends nothing')

    // While the notice stays open, move the selection onto the cached pair [A, B].
    await checkboxFor(page, LIVE_C).click()
    await checkBox(page, LIVE_B)
    await until(async () => ({ ok: (await table(page).count()) === 1 }), 'the cached matrix displays')
    const cachedReceipt = await receipt(page).innerText()
    assert(/缓存/.test(cachedReceipt), `the displayed matrix must be marked cached, got ${JSON.stringify(cachedReceipt)}`)
    await expectUntilVisible(notice(page), 'the notice is still open over the cached pair')
    const openShot = join(harness.evidenceDir, 'desktop-1440x1000-cache-hit-notice-open.png')
    await page.screenshot({ path: openShot, fullPage: true })

    // Confirm: zero requests (cache hit) and the notice must close (N2).
    await notice(page).getByRole('button', { name: '确认发送并比较' }).click()
    await sleep(300)
    assert(app.trace.compareCalls.length === 0,
      `N1: the cached confirm must fire zero compare requests, saw ${app.trace.compareCalls.length}`)
    await expectAbsent(notice(page), 'N2: the cache-hit confirm must close the notice')
    const stored = await readStoredProject(page)
    assert(Object.keys(stored.matrixCache).length === 1, 'the cache-hit confirm writes no new cache slot')
    const closedShot = join(harness.evidenceDir, 'desktop-1440x1000-cache-hit-notice-closed.png')
    await page.screenshot({ path: closedShot, fullPage: true })

    const receipts = await app.finish()
    return {
      ...receipts, cachedReceipt,
      screenshots: [
        { path: openShot, viewport: '1440x1000', state: 'notice open over an already-cached selection' },
        { path: closedShot, viewport: '1440x1000', state: 'after the cached confirm: zero requests, notice closed' },
      ],
    }
  } catch (error) {
    await app.context.close()
    throw error
  }
}

async function reopenLastComparisonScenario(browser, harness) {
  const app = await openApp(browser, harness, {
    search: () => ok([LIVE_A, LIVE_B, LIVE_C]),
    compare: body => compareResponse(body, {
      ...CELLS_LEGAL_AND_FABRICATED,
      'live-a': {
        ...CELLS_LEGAL_AND_FABRICATED['live-a'],
        review_data: ['推理任务的测试数据', 'the reported success rate rises by 15 points on Game of 24'],
      },
    }),
  })
  const { page } = app
  try {
    await submitSearch(page, 'reopen comparison probe')
    await expectPapers(page, [LIVE_A, LIVE_B, LIVE_C], 'library for the two comparisons')
    await selectPapers(page, [LIVE_A, LIVE_B])
    await startCompare(page)
    await receipt(page).getByText(/本次比较完成/).waitFor()
    await checkboxFor(page, LIVE_B).uncheck()
    await checkBox(page, LIVE_C)
    await matrixRegion(page).getByRole('button', { name: '审读视角' }).click()
    await startCompare(page)
    await receipt(page).getByText(/本次比较完成/).waitFor()
    assert(app.trace.compareCalls.length === 2, 'two distinct comparisons must precede the reopen')

    await page.setViewportSize({ width: 390, height: 844 })
    await page.reload({ waitUntil: 'domcontentloaded' })
    await expectPapers(page, [LIVE_A, LIVE_B, LIVE_C], 'restored library')
    assert(await table(page).count() === 1, 'last completed matrix is not visible after reopening')
    assert((await receipt(page).innerText()).includes('来自本机缓存'), 'the restored result must be marked as cached')
    assert(await checkboxFor(page, LIVE_A).isChecked() && await checkboxFor(page, LIVE_C).isChecked(), 'the latest pair must be restored')
    assert(!(await checkboxFor(page, LIVE_B).isChecked()), 'a paper from an earlier comparison was restored')
    assert(await table(page).getByRole('columnheader', { name: '测试数据' }).count() === 1, 'restore must keep the review columns')
    const trigger = table(page).getByRole('button', { name: /查看证据.*测试数据/ })
    await trigger.click()
    await expectUntilVisible(drawer(page), 'cached review column evidence')
    assert((await drawer(page).locator('mark').innerText()) === 'the reported success rate rises by 15 points on Game of 24', 'reopened evidence must show the correct abstract span')
    const viewport = await page.evaluate(() => ({ width: innerWidth, scroll: document.documentElement.scrollWidth }))
    assert(viewport.width === 390 && viewport.scroll === viewport.width, 'reopened evidence must fit the narrow viewport')
    const shot = join(harness.evidenceDir, 'mobile-390x844-reopened-evidence.png')
    await page.screenshot({ path: shot })
    assert(app.trace.searchCalls.length === 1 && app.trace.compareCalls.length === 2, 'reopening must not resend a request')
    return { ...await app.finish(), viewport, screenshots: [{ path: shot, viewport: '390x844', state: 'last cached review evidence' }] }
  } catch (error) {
    await app.context.close()
    throw error
  }
}

/* ------------------------------------------------------------------ runner */

const SCENARIOS = [
  ['sample frozen matrix: zero compare calls, legal evidence drawer', sampleMatrixScenario],
  ['empty-abstract paper stays listed but unselectable', noAbstractSelectionScenario],
  ['live compare: privacy notice, legal drawer, fabricated cells unknown, Escape focus', liveCompareEvidenceScenario],
  ['two rapid submissions: only the current requestId commits', staleRequestIdScenario],
  ['repeat selection/columns served from cache with zero new requests', cacheHitScenario],
  ['reopening restores the latest compatible comparison and its evidence', reopenLastComparisonScenario],
  ['export: matrix CSV equals the UI, Blob URLs revoked', exportScenario],
  ['custom columns: two maximum, empty/duplicate refused, 40 chars', columnLimitScenario],
  ['failed compare: stable alert, selection kept, no automatic retry', compareFailureScenario],
  ['mobile 390px: matrix and drawer usable without page overflow', mobileScenario],
  ['selection guards: 2-4 papers, maximum hides nothing', selectionLimitScenario],
  ['notice guard: confirm with invalid selection or cached pair fires nothing', noticeGuardScenario],
  ['N1/N2: cache-hit confirm with the notice open fires nothing and closes the notice', cacheHitNoticeScenario],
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
      + evidence.failures.map(failureItem => `- ${failureItem.name}`).join('\n'))
  }
}

if (isDirectRun(import.meta.url)) {
  withHarness(run, { outputDir: evidenceDir }).catch(error => {
    console.error(`\nmatrix e2e FAILED\n${error instanceof Error ? error.stack ?? error.message : String(error)}`)
    process.exitCode = 1
  })
}
