/**
 * One-key verification backbone for StudyHack (R13-4).
 *
 * Runs test -> typecheck -> build -> checkDist -> run-all IN ORDER, capturing each step's REAL exit
 * code via spawnSync(process.execPath, [...]) (never a tail/pipe rc). Any rc != 0 stops immediately.
 * Records every step {command, rc, durationMs} plus the overall rc into
 * artifacts/YYYYMMDDTHHMMSSZ-verify/manifest.json (UTC taken now), and exits with the overall rc
 * (= first failing step's rc, or 0 when all green). Per-step stdout/stderr is saved alongside.
 *
 * Usage: npm run verify  (== node scripts/verify.mjs)
 */
import { spawnSync } from 'node:child_process'
import { createHash } from 'node:crypto'
import { existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs'
import { dirname, join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

const projectRoot = resolve(dirname(fileURLToPath(import.meta.url)), '..')

/* Reviewer F4: `npm run verify` is the release gate, so an instrument switch left in the parent shell
 * must not be able to disarm it. The negative-control driver sets its switches per suite explicitly,
 * therefore clearing them here only removes accidents -- and the cleared list is recorded in the
 * manifest so the evidence says what was neutralised. */
const instrumentEnv = { ...process.env }
const instrumentSwitchesCleared = []
for (const key of Object.keys(instrumentEnv)) {
  if (key.startsWith('YANBAN_CAPTURE_NO_') || key === 'YANBAN_CAPTURE_INERT_OK') {
    instrumentSwitchesCleared.push(key)
    delete instrumentEnv[key]
  }
}

function utcStamp(date = new Date()) {
  const p = n => String(n).padStart(2, '0')
  return `${date.getUTCFullYear()}${p(date.getUTCMonth() + 1)}${p(date.getUTCDate())}T${p(date.getUTCHours())}${p(date.getUTCMinutes())}${p(date.getUTCSeconds())}Z`
}

const stamp = utcStamp()
const verifyDir = join(projectRoot, 'artifacts', `${stamp}-verify`)
const e2eDir = join(projectRoot, 'artifacts', `${stamp}-e2e`)
mkdirSync(verifyDir, { recursive: true })

// The Deno contract gate needs a Deno runtime. On Windows `spawnSync('deno')` cannot run the
// npm shim, so resolve the real executable: DENO_BIN -> pinned platform package -> PATH.
// If none is found the step still fails (never skipped): a missing runtime must not look green.
function resolveDenoExecutable() {
  if (process.env.DENO_BIN) return process.env.DENO_BIN
  const platformPackages = [
    ['win32', 'x64', 'deno.exe'],
    ['win32', 'arm64', 'deno.exe'],
    ['linux', 'x64', 'deno'],
    ['darwin', 'arm64', 'deno'],
    ['darwin', 'x64', 'deno'],
  ]
  for (const [os, arch, bin] of platformPackages) {
    const candidate = join(projectRoot, 'node_modules', '@deno', `${os}-${arch}`, bin)
    if (existsSync(candidate)) return candidate
  }
  return 'deno'
}

const STEPS = [
  { name: 'test', args: [join('node_modules', 'vitest', 'vitest.mjs'), 'run'] },
  { name: 'deno-contract', cmd: resolveDenoExecutable(), args: ['test', join('functions', 'shared', 'contracts', 'source-errors.test.ts')] },
  { name: 'typecheck', args: [join('node_modules', 'typescript', 'bin', 'tsc'), '--noEmit'] },
  { name: 'build', args: [join('scripts', 'build.mjs')] },
  { name: 'checkDist', args: [join('scripts', 'verify-dist.mjs')] },
  { name: 'run-all', args: [join('e2e', 'run-all.mjs'), e2eDir] },
]

const startedAt = new Date().toISOString()
const steps = []
let overallRc = 0

for (const step of STEPS) {
  const exe = step.cmd ?? process.execPath
  const command = `${step.cmd ?? 'node'} ${step.args.join(' ')}`
  console.log(`\n=== [verify] ${step.name}: ${command} ===`)
  const started = Date.now()
  const result = spawnSync(exe, step.args, {
    cwd: projectRoot,
    encoding: 'utf8',
    windowsHide: true,
    maxBuffer: 64 * 1024 * 1024,
    env: instrumentEnv,
  })
  const durationMs = Date.now() - started
  const rc = typeof result.status === 'number' ? result.status : 1
  const stdout = result.stdout ?? ''
  const stderr = result.stderr ?? ''
  if (stdout) process.stdout.write(stdout)
  if (stderr) process.stderr.write(stderr)
  if (result.error) console.error(`[verify] spawn error: ${result.error.message}`)
  writeFileSync(join(verifyDir, `${step.name}.log`), `command: ${command}\nrc: ${rc}\ndurationMs: ${durationMs}\n\n--- stdout ---\n${stdout}\n--- stderr ---\n${stderr}`, 'utf8')
  steps.push({ name: step.name, command, rc, durationMs })
  console.log(`=== [verify] ${step.name} rc=${rc} (${(durationMs / 1000).toFixed(1)}s) ===`)
  if (rc !== 0) {
    overallRc = rc
    console.error(`\n[verify] STOP: step "${step.name}" failed with rc=${rc}`)
    break
  }
}

// Attach per-suite e2e PASS counts when run-all produced its summary.
let e2e = null
const summaryPath = join(e2eDir, 'run-all-summary.json')
if (existsSync(summaryPath)) {
  try {
    const summary = JSON.parse(readFileSync(summaryPath, 'utf8'))
    e2e = {
      outputDir: e2eDir,
      overallRc: summary.overallRc,
      totalPassed: summary.totalPassed,
      totalScenarios: summary.totalScenarios,
      suites: summary.suites,
      // machine-read instrument state (reviewer F4/F15); freeze refuses a run that reports bypass
      instrument: summary.instrument ?? null,
    }
  } catch (error) {
    e2e = { outputDir: e2eDir, parseError: error instanceof Error ? error.message : String(error) }
  }
}

/* Reviewer F14: the instrument itself was never pinned anywhere, so "measured" claims could not be
 * reproduced from the repository (13 suites are still untracked and HEAD has no capture()). Record the
 * exact bytes the green run was produced with. */
const INSTRUMENT_FILES = ['e2e/harness.mjs', 'e2e/run-all.mjs', 'e2e/capture.mjs', 'scripts/verify.mjs']
const instrumentFingerprints = Object.fromEntries(INSTRUMENT_FILES.map(rel => {
  const path = join(projectRoot, rel)
  return [rel, existsSync(path)
    ? createHash('sha256').update(readFileSync(path)).digest('hex')
    : 'MISSING']
}))

const manifest = {
  stamp,
  startedAt,
  finishedAt: new Date().toISOString(),
  overallRc,
  steps,
  e2e,
  instrument: {
    fingerprints: instrumentFingerprints,
    switchesClearedFromParentEnv: instrumentSwitchesCleared,
  },
}
const manifestPath = join(verifyDir, 'manifest.json')
writeFileSync(manifestPath, `${JSON.stringify(manifest, null, 2)}\n`, 'utf8')
console.log(`\n[verify] overall rc=${overallRc}; manifest: ${manifestPath}`)
process.exit(overallRc)