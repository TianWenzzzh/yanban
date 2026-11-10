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
 * Usage: node e2e/run-all.mjs [outputDir]   (default: artifacts/<UTC>-e2e)
 * Writes run-all-summary.json with per-suite PASS counts; exits 1 if any suite fails.
 */
import { mkdir, readFile } from 'node:fs/promises'
import { dirname, join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

import { withHarness, writeEvidence } from './harness.mjs'

const projectRoot = resolve(dirname(fileURLToPath(import.meta.url)), '..')

const SUITES = [
  { name: 'library', file: './library.mjs' },
  { name: 'matrix', file: './matrix.mjs' },
  { name: 'follow-up', file: './follow-up.mjs' },
  { name: 'states', file: './states.mjs' },
  { name: 'accessibility', file: './accessibility.mjs' },
]

function utcStamp(date = new Date()) {
  const p = n => String(n).padStart(2, '0')
  return `${date.getUTCFullYear()}${p(date.getUTCMonth() + 1)}${p(date.getUTCDate())}T${p(date.getUTCHours())}${p(date.getUTCMinutes())}${p(date.getUTCSeconds())}Z`
}

const outputDir = process.argv[2] ? resolve(process.argv[2]) : join(projectRoot, 'artifacts', `${utcStamp()}-e2e`)

async function main() {
  const suites = await withHarness(async (browser, harness) => {
    const results = []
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
      try {
        const evidence = JSON.parse(await readFile(join(sub, 'browser-evidence.json'), 'utf8'))
        passed = evidence.scenarios.length
        total = evidence.scenarios.length + evidence.failures.length
      } catch { /* suite did not produce evidence (e.g. crashed before writing) */ }
      const durationMs = Date.now() - started
      results.push({ name: suite.name, status, passed, total, durationMs, error, evidenceDir: sub })
      console.log(`[run-all] ${suite.name}: ${status} ${passed}/${total} in ${(durationMs / 1000).toFixed(1)}s`)
    }
    return results
  }, { outputDir })

  const overallRc = suites.some(suite => suite.status === 'FAIL') ? 1 : 0
  const totalPassed = suites.reduce((sum, suite) => sum + suite.passed, 0)
  const totalScenarios = suites.reduce((sum, suite) => sum + suite.total, 0)
  const summary = {
    generatedAt: new Date().toISOString(),
    outputDir,
    overallRc,
    totalPassed,
    totalScenarios,
    suites,
  }
  await writeEvidence('run-all-summary.json', summary, outputDir)
  console.log(`\n[run-all] overall rc=${overallRc}; scenarios ${totalPassed}/${totalScenarios} passed across ${suites.length} suites`)
  console.log(`[run-all] summary: ${join(outputDir, 'run-all-summary.json')}`)
  process.exitCode = overallRc
}

main().catch(error => {
  console.error(`\nrun-all FAILED\n${error instanceof Error ? error.stack ?? error.message : String(error)}`)
  process.exitCode = 1
})