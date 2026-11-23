/**
 * Single-service / single-browser aggregate e2e entry for StudyHack.
 *
 * Reuses the shipped harness (R13-1): one `withHarness` boots one OS-reserved-port `vite preview`
 * of the real dist plus one local Edge instance, and releases both in `finally`. We never spawn our
 * own preview, never hardcode a port, and never use channel:'msedge' (which would download a browser).
 *
 * Per R13-2 each suite writes same-named evidence files, so every suite gets its own subdirectory:
 * `mod.run(browser, { ...harness, evidenceDir: join(harness.evidenceDir, suiteName) })`. Suite files
 * are consumed unchanged (only their `run` export); all third-party requests stay intercepted by each
 * scenario's own route fixtures.
 *
 * Task 15 (R15-2/R15-3): inside the SAME harness callback we also call `capture(browser, harness)`
 * (frozen screenshot set) and aggregate the per-suite scenario evidence into FIVE orchestrator
 * assertions. Every assertion is WIRED INTO overallRc — any suite FAIL, any assertion FAIL, or a
 * capture FAIL forces overallRc=1 (not merely collected/printed).
 *
 * Usage: node e2e/run-all.mjs [outputDir]   (default: artifacts/<UTC>-e2e)
 * Writes run-all-summary.json with per-suite PASS counts + the five assertions; exits 1 on any failure.
 */
import { mkdir, readFile } from 'node:fs/promises'
import { dirname, join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

import { withHarness, writeEvidence } from './harness.mjs'
import { capture } from './capture.mjs'

const projectRoot = resolve(dirname(fileURLToPath(import.meta.url)), '..')

const SUITES = [
  { name: 'library', file: './library.mjs' },
  { name: 'matrix', file: './matrix.mjs' },
  { name: 'follow-up', file: './follow-up.mjs' },
  { name: 'states', file: './states.mjs' },
  { name: 'accessibility', file: './accessibility.mjs' },
  { name: 'p0-polish', file: './p0-polish.mjs' },
  { name: 'oss-ui', file: './oss-ui.mjs' },
  { name: 'agent-flow', file: './agent-flow.mjs' },
  { name: 't16-surfaces', file: './t16-surfaces.mjs' },
  { name: 'citations', file: './citations.mjs' },
]

function utcStamp(date = new Date()) {
  const p = n => String(n).padStart(2, '0')
  return `${date.getUTCFullYear()}${p(date.getUTCMonth() + 1)}${p(date.getUTCDate())}T${p(date.getUTCHours())}${p(date.getUTCMinutes())}${p(date.getUTCSeconds())}Z`
}

const outputDir = process.argv[2] ? resolve(process.argv[2]) : join(projectRoot, 'artifacts', `${utcStamp()}-e2e`)

/* ------------------------------------------------------------------ evidence normalization
 * GOTCHA (verified 现读): the suites do NOT share one evidence shape. `library` writes searchCalls as
 * an ARRAY of URL strings and omits compareCalls; matrix/follow-up/states/accessibility write both as
 * NUMBERS. Normalize to counts so we never sum an array numerically nor read .length off a number. */
const searchCount = sc => Array.isArray(sc.searchCalls) ? sc.searchCalls.length : (typeof sc.searchCalls === 'number' ? sc.searchCalls : 0)
const compareCount = sc => Array.isArray(sc.compareCalls) ? sc.compareCalls.length : (typeof sc.compareCalls === 'number' ? sc.compareCalls : 0)
const arr = value => Array.isArray(value) ? value : []

function flatten(aggregated) {
  const out = []
  for (const [suite, evidence] of Object.entries(aggregated)) {
    for (const sc of arr(evidence?.scenarios)) out.push({ suite, ...sc })
  }
  return out
}

/* ------------------------------------------------------------------ CSV parser (real parse, not existence)
 * The export wraps every field in double quotes and doubles inner quotes (functions/core/export.ts
 * csvCell). Fields may contain commas, doubled quotes and newlines, so a split(',') is wrong. */
function parseCsv(text) {
  const rows = []
  let row = []
  let field = ''
  let inQuotes = false
  for (let i = 0; i < text.length; i += 1) {
    const ch = text[i]
    if (inQuotes) {
      if (ch === '"') {
        if (text[i + 1] === '"') { field += '"'; i += 1 } else inQuotes = false
      } else field += ch
    } else if (ch === '"') inQuotes = true
    else if (ch === ',') { row.push(field); field = '' }
    else if (ch === '\n') { row.push(field); rows.push(row); row = []; field = '' }
    else if (ch === '\r') { /* ignore CR (CRLF) */ }
    else field += ch
  }
  // flush the last field/row (the export has no trailing newline)
  if (field.length > 0 || row.length > 0) { row.push(field); rows.push(row) }
  return rows
}

/** Reads the three export artefacts the matrix suite wrote — run-all's OWN read path for assertion 3. */
async function readExportInputs(matrixDir) {
  const read = async name => { try { return await readFile(join(matrixDir, name), 'utf8') } catch { return null } }
  return {
    dir: matrixDir,
    matrixCsv: await read('export-matrix.csv'),
    papersCsv: await read('export-papers.csv'),
    md: await read('export-project.md'),
  }
}

/* ------------------------------------------------------------------ the five orchestrator assertions
 * Baselines are derived from the read-only suites' OWN source assertions (cited), not copied from a
 * prior run: library golden search===1 (library.mjs:296/303, reload at :318); follow-up diff search===3
 * (follow-up.mjs:291, reload no-replay :316); M1 reload search===1 (follow-up.mjs:809); states 429
 * search===2 no-retry (states.mjs:384); matrix failed-compare compare===1 no-retry (matrix.mjs:1059). */
const RELOAD_BASELINES = [
  { suite: 'library', match: /golden path/, search: 1 },
  { suite: 'follow-up', match: /reload without replay/, search: 3 },
  { suite: 'follow-up', match: /survives a reload/, search: 1 },
]
const FAILURE_BASELINES = [
  { suite: 'states', match: /search 429/, search: 2, compare: 0, requestFailures: 0 },
  { suite: 'matrix', match: /failed compare/, search: 1, compare: 1, requestFailures: 0 },
]

function runAssertions(aggregated, exportInputs) {
  const scenarios = flatten(aggregated)
  const assertions = []

  // (1) refresh zero-replay: reload scenarios keep the source-declared search count and never compare.
  {
    const detail = []
    const violations = []
    for (const base of RELOAD_BASELINES) {
      const sc = scenarios.find(s => s.suite === base.suite && base.match.test(s.name))
      if (!sc) { violations.push(`${base.suite} reload scenario missing (${base.match})`); continue }
      const got = { suite: sc.suite, name: sc.name, search: searchCount(sc), expectedSearch: base.search, compare: compareCount(sc) }
      detail.push(got)
      if (got.search !== base.search) violations.push(`${sc.suite}/${sc.name}: reload search ${got.search} != ${base.search} (replay)`)
      if (got.compare !== 0) violations.push(`${sc.suite}/${sc.name}: reload compare ${got.compare} != 0`)
    }
    assertions.push({ id: 1, name: 'refresh zero-replay', status: violations.length ? 'FAIL' : 'PASS', detail, violations })
  }

  // (2) sample zero-model: every sample scenario issues zero compare calls.
  {
    const samples = scenarios.filter(s => /sample|示例/i.test(s.name))
    const detail = samples.map(sc => ({ suite: sc.suite, name: sc.name, compare: compareCount(sc) }))
    const violations = []
    if (samples.length === 0) violations.push('no sample scenarios found to verify')
    for (const sc of samples) if (compareCount(sc) !== 0) violations.push(`${sc.suite}/${sc.name}: sample compare ${compareCount(sc)} != 0`)
    assertions.push({ id: 2, name: 'sample zero-model', status: violations.length ? 'FAIL' : 'PASS', detail, violations })
  }

  // (3) exports parse: the three files truly parse with real, cross-consistent content.
  {
    const violations = []
    const detail = {}
    const matrixRows = exportInputs.matrixCsv === null ? null : parseCsv(exportInputs.matrixCsv)
    const papersRows = exportInputs.papersCsv === null ? null : parseCsv(exportInputs.papersCsv)
    const md = exportInputs.md
    if (matrixRows === null) violations.push('export-matrix.csv missing/unreadable')
    else {
      detail.matrix = { rows: matrixRows.length, cols: matrixRows[0]?.length ?? 0, header: matrixRows[0] }
      if (matrixRows.length < 2) violations.push(`matrix CSV has ${matrixRows.length} rows (need header + data)`)
      if (matrixRows[0]?.[0] !== '论文') violations.push(`matrix CSV header[0] != 论文: ${JSON.stringify(matrixRows[0]?.[0])}`)
      if ((matrixRows[0]?.length ?? 0) < 2) violations.push('matrix CSV has < 2 columns')
      if (matrixRows.some(r => r.length !== matrixRows[0].length)) violations.push('matrix CSV ragged column count')
    }
    if (papersRows === null) violations.push('export-papers.csv missing/unreadable')
    else {
      detail.papers = { rows: papersRows.length, cols: papersRows[0]?.length ?? 0, header: papersRows[0] }
      if (papersRows.length < 2) violations.push(`papers CSV has ${papersRows.length} rows (need header + data)`)
      if (papersRows[0]?.[0] !== 'ID') violations.push(`papers CSV header[0] != ID: ${JSON.stringify(papersRows[0]?.[0])}`)
      for (const need of ['标题', '摘要']) if (!papersRows[0]?.includes(need)) violations.push(`papers CSV header missing ${need}`)
      if (papersRows.some(r => r.length !== papersRows[0].length)) violations.push('papers CSV ragged column count')
    }
    if (typeof md !== 'string' || md.trim().length === 0) violations.push('export-project.md missing/empty')
    else {
      const title = /^# (.*)$/m.exec(md)?.[1] ?? ''
      const headings = (md.match(/^## /gm) ?? []).length
      detail.md = { bytes: md.length, title, paperHeadings: headings }
      if (title.trim().length === 0) violations.push('markdown H1 project title is empty')
      if (headings < 1) violations.push('markdown has no paper headings')
      // cross-parse: every exported paper title must appear as a markdown section heading
      if (papersRows) for (const r of papersRows.slice(1)) {
        const t = r[1]
        if (t && !md.includes(`## ${t}`)) violations.push(`markdown missing paper section for ${JSON.stringify(t)}`)
      }
    }
    assertions.push({ id: 3, name: 'exports parse', status: violations.length ? 'FAIL' : 'PASS', detail, violations })
  }

  // (4) console no unexplained errors: aggregate consoleMessages/declaredResourceErrors/requestFailures.
  {
    const violations = []
    let unexplainedConsole = 0
    let unexplainedFailures = 0
    for (const sc of scenarios) {
      const declared = arr(sc.declaredResourceErrors)
      for (const m of arr(sc.consoleMessages)) {
        const explained = m.type === 'error' && declared.some(d => d.type === m.type && d.text === m.text)
        if (m.type === 'pageerror' || (m.type === 'error' && !explained)) {
          unexplainedConsole += 1
          violations.push(`${sc.suite}/${sc.name}: unexplained console ${m.type}: ${String(m.text).slice(0, 120)}`)
        }
      }
      for (const f of arr(sc.requestFailures)) {
        const cancel = f.error === 'net::ERR_ABORTED' && /\/functions\/v1\/app\/(search|compare)/.test(f.url)
        if (!cancel) { unexplainedFailures += 1; violations.push(`${sc.suite}/${sc.name}: unexplained requestFailure ${f.error} ${f.url}`) }
      }
    }
    assertions.push({ id: 4, name: 'console no unexplained errors', status: violations.length ? 'FAIL' : 'PASS', detail: { scenarios: scenarios.length, unexplainedConsole, unexplainedFailures }, violations })
  }

  // (5) failure paths no hidden retry: canonical no-retry failure scenarios keep declared counts.
  {
    const detail = []
    const violations = []
    for (const base of FAILURE_BASELINES) {
      const sc = scenarios.find(s => s.suite === base.suite && base.match.test(s.name))
      if (!sc) { violations.push(`${base.suite} failure scenario missing (${base.match})`); continue }
      const got = { suite: sc.suite, name: sc.name, search: searchCount(sc), compare: compareCount(sc), requestFailures: arr(sc.requestFailures).length, expected: { search: base.search, compare: base.compare, requestFailures: base.requestFailures } }
      detail.push(got)
      if (got.search !== base.search) violations.push(`${sc.suite}/${sc.name}: failure search ${got.search} != ${base.search} (hidden retry)`)
      if (got.compare !== base.compare) violations.push(`${sc.suite}/${sc.name}: failure compare ${got.compare} != ${base.compare} (hidden retry)`)
      if (got.requestFailures !== base.requestFailures) violations.push(`${sc.suite}/${sc.name}: failure requestFailures ${got.requestFailures} != ${base.requestFailures}`)
    }
    assertions.push({ id: 5, name: 'failure paths no hidden retry', status: violations.length ? 'FAIL' : 'PASS', detail, violations })
  }

  return assertions
}

async function main() {
  const run = await withHarness(async (browser, harness) => {
    const results = []
    const aggregated = {}
    for (const suite of SUITES) {
      const sub = join(harness.evidenceDir, suite.name)
      await mkdir(sub, { recursive: true })
      const mod = await import(suite.file)
      const started = Date.now()
      let status = 'PASS'
      let error = null
      try {
        await mod.run(browser, { ...harness, evidenceDir: sub })
      } catch (caught) {
        status = 'FAIL'
        error = caught instanceof Error ? caught.message : String(caught)
      }
      let passed = 0
      let total = 0
      let evidence = null
      try {
        evidence = JSON.parse(await readFile(join(sub, 'browser-evidence.json'), 'utf8'))
        passed = evidence.scenarios.length
        total = evidence.scenarios.length + evidence.failures.length
      } catch { /* suite did not produce evidence (e.g. crashed before writing) */ }
      aggregated[suite.name] = evidence
      const durationMs = Date.now() - started
      results.push({ name: suite.name, status, passed, total, durationMs, error, evidenceDir: sub })
      console.log(`[run-all] ${suite.name}: ${status} ${passed}/${total} in ${(durationMs / 1000).toFixed(1)}s`)
    }

    // Assertion 3 reads the export artefacts from the matrix suite subdir (run-all's own read path).
    const exportInputs = await readExportInputs(join(harness.evidenceDir, 'matrix'))

    // R15-2: frozen screenshot capture in the SAME harness/browser (never a second service).
    let captureResult
    try {
      captureResult = await capture(browser, harness)
      console.log(`[run-all] capture: ${captureResult.status} ${captureResult.count} faces -> ${captureResult.captureDir}`)
    } catch (caught) {
      captureResult = { status: 'FAIL', error: caught instanceof Error ? caught.message : String(caught) }
      console.log(`[run-all] capture: FAIL ${captureResult.error}`)
    }

    // === NEGATIVE-CONTROL PLANT INSERTION POINT (temporary; removed after the planted run) ===

    const assertions = runAssertions(aggregated, exportInputs)
    for (const a of assertions) {
      console.log(`[run-all] assertion ${a.id} (${a.name}): ${a.status}${a.violations.length ? ` — ${a.violations.join('; ')}` : ''}`)
    }
    return { results, assertions, captureResult }
  }, { outputDir })

  const { results: suites, assertions, captureResult } = run
  // R15-3: every assertion is wired into overallRc, alongside suite status and capture status.
  const suiteFail = suites.some(suite => suite.status === 'FAIL')
  const assertionFail = assertions.some(a => a.status === 'FAIL')
  const captureFail = captureResult.status === 'FAIL'
  const overallRc = (suiteFail || assertionFail || captureFail) ? 1 : 0
  const totalPassed = suites.reduce((sum, suite) => sum + suite.passed, 0)
  const totalScenarios = suites.reduce((sum, suite) => sum + suite.total, 0)
  const summary = {
    generatedAt: new Date().toISOString(),
    outputDir,
    overallRc,
    totalPassed,
    totalScenarios,
    suites,
    assertions,
    capture: captureResult,
  }
  await writeEvidence('run-all-summary.json', summary, outputDir)
  console.log(`\n[run-all] overall rc=${overallRc}; scenarios ${totalPassed}/${totalScenarios} passed across ${suites.length} suites; assertions ${assertions.filter(a => a.status === 'PASS').length}/${assertions.length} PASS; capture ${captureResult.status}`)
  console.log(`[run-all] summary: ${join(outputDir, 'run-all-summary.json')}`)
  process.exitCode = overallRc
}

main().catch(error => {
  console.error(`\nrun-all FAILED\n${error instanceof Error ? error.stack ?? error.message : String(error)}`)
  process.exitCode = 1
})