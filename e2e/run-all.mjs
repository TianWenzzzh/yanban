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
import { createHash } from 'node:crypto'
import { existsSync, readFileSync, readdirSync } from 'node:fs'
import { mkdir, readFile } from 'node:fs/promises'
import { basename, dirname, join, relative, resolve, sep } from 'node:path'
import { fileURLToPath } from 'node:url'

import { DECOR_ANIMATION_NAMES, withHarness, writeEvidence } from './harness.mjs'
import { capture } from './capture.mjs'

const projectRoot = resolve(dirname(fileURLToPath(import.meta.url)), '..')

const SUITES = [
  { name: 'library', file: './library.mjs' },
  { name: 'matrix', file: './matrix.mjs' },
  { name: 'writing', file: './writing.mjs' },
  { name: 'tool-workspace', file: './tool-workspace.mjs' },
  { name: 'export-center', file: './export-center.mjs' },
  { name: 'shell-lock', file: './shell-lock.mjs' },
  { name: 'shell-polish', file: './shell-polish.mjs' },
  { name: 'ui-clarity', file: './ui-clarity.mjs' },
  { name: 'ui-polish', file: './ui-polish.mjs' },
  { name: 'eval-card', file: './eval-card.mjs' },
  { name: 'follow-up', file: './follow-up.mjs' },
  { name: 'states', file: './states.mjs' },
  { name: 'accessibility', file: './accessibility.mjs' },
  { name: 'p0-polish', file: './p0-polish.mjs' },
  { name: 'oss-ui', file: './oss-ui.mjs' },
  { name: 'agent-flow', file: './agent-flow.mjs' },
  { name: 't16-surfaces', file: './t16-surfaces.mjs' },
  { name: 'citations', file: './citations.mjs' },
  { name: 'csp', file: './csp.mjs' },
  { name: 'shell-ia', file: './shell-ia.mjs' },
  { name: 'layout-v5', file: './layout-v5.mjs' },
  { name: 'conversation', file: './conversation.mjs' },
]

function utcStamp(date = new Date()) {
  const p = n => String(n).padStart(2, '0')
  return `${date.getUTCFullYear()}${p(date.getUTCMonth() + 1)}${p(date.getUTCDate())}T${p(date.getUTCHours())}${p(date.getUTCMinutes())}${p(date.getUTCSeconds())}Z`
}

const outputDir = process.argv[2] ? resolve(process.argv[2]) : join(projectRoot, 'artifacts', `${utcStamp()}-e2e`)

/* Hygiene guard v2 (reviewer F3/F15). The previous version searched for the literal `page.screenshot`
 * token and therefore matched none of the 20 real raw sites, whose receivers were named `trace` /
 * `derivedPage` / `toolsPage` / `longPage` or went through a locator chain. It now walks recursively and
 * matches any receiver; the harness additionally hides the method at runtime, so a suite cannot bypass
 * this gate by running standalone. `harness.mjs` is the only exemption because it owns the trap and the
 * raw access. The counts land in run-all-summary.json so prose never quotes a hand-copied number. */
const SCREENSHOT_GATE_EXEMPT = ['harness.mjs']
const screenshotAudit = (() => {
  const files = []
  const walk = dir => {
    for (const entry of readdirSync(dir, { withFileTypes: true })) {
      const full = join(dir, entry.name)
      if (entry.isDirectory()) walk(full)
      else if (entry.name.endsWith('.mjs')) files.push(full)
    }
  }
  walk(join(projectRoot, 'e2e'))
  const rawSites = []
  const perFile = []
  for (const file of files) {
    const name = basename(file)
    const text = readFileSync(file, 'utf8')
    const instrumented = (text.match(/await\s+capture(?:Element|Frame)?\(/g) ?? []).length
    const hits = SCREENSHOT_GATE_EXEMPT.includes(name) ? [] : text.match(/\.\s*screenshot\s*\(/g) ?? []
    if (hits.length > 0) rawSites.push(`${name}:${hits.length}`)
    if (instrumented > 0 || hits.length > 0) perFile.push({ file: name, instrumented, raw: hits.length })
  }
  const instrumentCallSites = perFile.reduce((sum, entry) => sum + entry.instrumented, 0)
  return { filesScanned: files.length, gateExempt: SCREENSHOT_GATE_EXEMPT, rawSites, instrumentCallSites, perFile }
})()
if (screenshotAudit.rawSites.length > 0) {
  throw new Error(`e2e hygiene: raw screenshot() call sites ${screenshotAudit.rawSites.join(', ')} — use capture()/captureElement() from harness.mjs`)
}

/* Byte-identical frames across suites (reviewer F8): three frames in one earlier round were the same
 * bytes while each scenario claimed a different state. Duplicate bytes can be legitimate, so they are
 * allowed only when declared with a reason in e2e/duplicate-frames.json; an undeclared group fails,
 * because a frame mix-up looks exactly like that. */
const DUPLICATE_POLICY_FILE = join(projectRoot, 'e2e', 'duplicate-frames.json')

function collectPngs(dir) {
  const out = []
  const walk = current => {
    for (const entry of readdirSync(current, { withFileTypes: true })) {
      const full = join(current, entry.name)
      if (entry.isDirectory()) walk(full)
      else if (entry.name.endsWith('.png')) out.push(full)
    }
  }
  walk(dir)
  return out
}

function auditDuplicateFrames(dir) {
  const byHash = new Map()
  for (const file of collectPngs(dir)) {
    const sha = createHash('sha256').update(readFileSync(file)).digest('hex')
    const rel = relative(dir, file).split(sep).join('/')
    if (!byHash.has(sha)) byHash.set(sha, [])
    byHash.get(sha).push(rel)
  }
  const groups = [...byHash.entries()]
    .filter(([, frames]) => frames.length > 1)
    .map(([sha, frames]) => ({ sha: sha.slice(0, 12), frames: frames.sort() }))
  const policy = existsSync(DUPLICATE_POLICY_FILE)
    ? JSON.parse(readFileSync(DUPLICATE_POLICY_FILE, 'utf8'))
    : { declarations: [] }
  const declared = new Set(policy.declarations.flatMap(entry => entry.frames))
  const allFrames = new Set([...byHash.values()].flat())
  const undeclared = groups.filter(group => !group.frames.every(frame => declared.has(frame)))
  return {
    totalPng: byHash.size,
    duplicateGroups: groups.length,
    declaredFrames: declared.size,
    // a declared frame that is no longer byte-identical means the whitelist went stale: not a failure,
    // but it has to be visible here instead of rotting silently inside the policy file
    staleDeclarations: [...declared].filter(frame => !allFrames.has(frame)),
    undeclared: undeclared.map(group => group.frames.join(' == ')),
    groups,
  }
}

/* Instrument bypass provenance (reviewer F4): a green run must be able to prove the waits were armed,
 * and a run with a switch set must not be usable as a release gate. */
const instrumentEnv = Object.fromEntries(Object.keys(process.env)
  .filter(key => key.startsWith('YANBAN_'))
  .sort()
  .map(key => [key, process.env[key]]))
const instrumentBypassed = Object.keys(instrumentEnv)
  .some(key => key.startsWith('YANBAN_CAPTURE_NO_') || key === 'YANBAN_CAPTURE_INERT_OK')
if (instrumentBypassed) {
  console.log(`[run-all] WARNING: instrument switches set (${JSON.stringify(instrumentEnv)}) — this run is a negative control, not a release gate`)
}

/* Animation registry gate (reviewer F12): the capture instrument may only ignore *named* decorative
 * animations, so every animation declared in CSS must be registered as either must-settle or decorative. */
const SETTLED_ANIMATION_NAMES = ['rise', 'agent-stream']
const animationRegistry = (() => {
  const cssFiles = []
  const walk = dir => {
    for (const entry of readdirSync(dir, { withFileTypes: true })) {
      const full = join(dir, entry.name)
      if (entry.isDirectory()) walk(full)
      else if (entry.name.endsWith('.css')) cssFiles.push(full)
    }
  }
  walk(join(projectRoot, 'src'))
  const declared = new Set()
  const endless = new Set()
  for (const file of cssFiles) {
    const text = readFileSync(file, 'utf8')
    for (const match of text.matchAll(/animation:\s*([A-Za-z0-9_-]+)[^;]*/g)) {
      declared.add(match[1])
      if (/\binfinite\b/.test(match[0])) endless.add(match[1])
    }
  }
  declared.delete('none')
  const unregistered = [...declared].filter(name =>
    !SETTLED_ANIMATION_NAMES.includes(name) && !DECOR_ANIMATION_NAMES.includes(name))
  const endlessUndecorated = [...endless].filter(name => !DECOR_ANIMATION_NAMES.includes(name))
  return { cssFiles: cssFiles.length, declared: [...declared], endless: [...endless], unregistered, endlessUndecorated }
})()
if (animationRegistry.unregistered.length > 0 || animationRegistry.endlessUndecorated.length > 0) {
  throw new Error(`animation registry: unregistered ${animationRegistry.unregistered.join(',') || '-'}; endless-but-not-decorative ${animationRegistry.endlessUndecorated.join(',') || '-'} (register in harness DECOR_ANIMATION_NAMES or must-settle list)`)
}

/* ------------------------------------------------------------------ evidence normalization
 * GOTCHA (verified 现读): the suites do NOT share one evidence shape. `library` writes searchCalls as
 * an ARRAY of URL strings and omits compareCalls; matrix/follow-up/states/accessibility write both as
 * NUMBERS. Normalize to counts so we never sum an array numerically nor read .length off a number. */
const searchCount = sc => Array.isArray(sc.searchCalls) ? sc.searchCalls.length : (typeof sc.searchCalls === 'number' ? sc.searchCalls : 0)
const compareCount = sc => Array.isArray(sc.compareCalls) ? sc.compareCalls.length : (typeof sc.compareCalls === 'number' ? sc.compareCalls : 0)
const arr = value => Array.isArray(value) ? value : []

export function summarizeEvidence(evidence) {
  const scenarios = arr(evidence?.scenarios)
  const failures = arr(evidence?.failures)
  const failureNames = new Set(failures.map(failure => failure.name))
  const scenarioNames = new Set(scenarios.map(scenario => scenario.name))
  const passed = scenarios.filter(scenario =>
    scenario.status === 'PASS' && !failureNames.has(scenario.name)).length
  return {
    passed,
    total: scenarios.length + failures.filter(failure => !scenarioNames.has(failure.name)).length,
  }
}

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
      let evidenceMissing = false
      try {
        evidence = JSON.parse(await readFile(join(sub, 'browser-evidence.json'), 'utf8'))
        const counts = summarizeEvidence(evidence)
        passed = counts.passed
        total = counts.total
      } catch { evidenceMissing = true }
      if (evidenceMissing || total === 0 || passed !== total) {
        status = 'FAIL'
        error = error ?? (evidenceMissing ? 'browser-evidence.json missing/unreadable' : `evidence incomplete: ${passed}/${total}`)
      }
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
  const frameAudit = auditDuplicateFrames(outputDir)
  const frames = captureResult.frames ?? []
  const inertFrames = frames.filter(frame => frame.instrumentInert === true).map(frame => frame.path)
  const fullPageNoOps = frames.filter(frame => frame.fullPage === true && frame.fullPageEffective === false)
    .map(frame => frame.path)
  // R15-3: every assertion is wired into overallRc, alongside suite status and capture status.
  const suiteFail = suites.some(suite => suite.status === 'FAIL')
  const assertionFail = assertions.some(a => a.status === 'FAIL')
  const captureFail = captureResult.status === 'FAIL'
  const frameFail = frameAudit.undeclared.length > 0 || inertFrames.length > 0 || instrumentBypassed
  const overallRc = (suiteFail || assertionFail || captureFail || frameFail) ? 1 : 0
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
    // machine-read instrument state; docs cite this instead of copying numbers (reviewer F4/F15)
    instrument: {
      env: instrumentEnv,
      bypassed: instrumentBypassed,
      screenshotAudit,
      animationRegistry,
      framesCaptured: frames.length,
      // honest scope: these per-frame readings cover the capture suite (the published 40-frame pack);
      // suite frames stay inside each suite's own evidence directory
      framesScope: 'capture suite only',
      inertFrames,
      fullPageNoOps,
      frameAudit: { ...frameAudit, groups: frameAudit.groups.filter(group => group.frames.length > 1) },
    },
  }
  await writeEvidence('run-all-summary.json', summary, outputDir)
  console.log(`\n[run-all] overall rc=${overallRc}; scenarios ${totalPassed}/${totalScenarios} passed across ${suites.length} suites; assertions ${assertions.filter(a => a.status === 'PASS').length}/${assertions.length} PASS; capture ${captureResult.status}`)
  console.log(`[run-all] instrument: bypass=${instrumentBypassed} frames=${frames.length} inert=${inertFrames.length} fullPageNoOp=${fullPageNoOps.length} dupGroups=${frameAudit.duplicateGroups} dupUndeclared=${frameAudit.undeclared.length} dupStale=${frameAudit.staleDeclarations.length} captureSites=${screenshotAudit.instrumentCallSites} rawSites=${screenshotAudit.rawSites.length} animations=${animationRegistry.declared.join(',')}`)
  console.log(`[run-all] summary: ${join(outputDir, 'run-all-summary.json')}`)
  process.exitCode = overallRc
}

main().catch(error => {
  console.error(`\nrun-all FAILED\n${error instanceof Error ? error.stack ?? error.message : String(error)}`)
  process.exitCode = 1
})