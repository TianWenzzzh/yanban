/**
 * Browser harness for StudyHack e2e scenarios.
 *
 * Owns exactly two resources and releases both in `finally`:
 *  - one `vite preview` child process serving the real `dist` build (PID recorded, killed by PID only),
 *  - one local Microsoft Edge instance driven through `playwright-core` (no browser download).
 *
 * Scenarios export `run(browser, harness)`; executing a scenario file directly wraps it in
 * `withHarness`, importing it from an aggregate entry point does not start anything twice.
 */
import { spawn } from 'node:child_process'
import { existsSync } from 'node:fs'
import { mkdir, writeFile } from 'node:fs/promises'
import { createServer } from 'node:net'
import { once } from 'node:events'
import { dirname, join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

import { chromium } from 'playwright-core'

const harnessDir = dirname(fileURLToPath(import.meta.url))
const projectRoot = resolve(harnessDir, '..')
const evidenceDir = join(projectRoot, 'artifacts', '2026-11-06-task-8-library')

const VITE_BIN = join(projectRoot, 'node_modules', 'vite', 'bin', 'vite.js')
const EDGE_CANDIDATES = [
  'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',
  'C:/Program Files/Microsoft/Edge/Application/msedge.exe',
]

const PREVIEW_READY_TIMEOUT_MS = 30_000
const KILL_GRACE_MS = 5_000

function describeChildLogs(logs) {
  const text = logs.join('')
  return text.trim() === '' ? '<no output>' : text.trim()
}

/** Picks a port the OS just released; `--strictPort` makes preview fail loudly instead of drifting. */
async function reservePort() {
  const probe = createServer()
  probe.listen(0, '127.0.0.1')
  await once(probe, 'listening')
  const address = probe.address()
  await new Promise(done => probe.close(done))
  return address.port
}

async function waitForPreview(port, logs) {
  const deadline = Date.now() + PREVIEW_READY_TIMEOUT_MS
  let lastError = 'unknown'
  while (Date.now() < deadline) {
    try {
      const response = await fetch(`http://127.0.0.1:${port}/`, { cache: 'no-store' })
      if (response.ok) return
      lastError = `HTTP ${response.status}`
    } catch (error) {
      lastError = error instanceof Error ? error.message : String(error)
    }
    await new Promise(done => setTimeout(done, 100))
  }
  throw new Error(
    `preview did not become ready on 127.0.0.1:${port} (${lastError})\nchild output:\n${describeChildLogs(logs)}`,
  )
}

async function startPreview() {
  if (!existsSync(VITE_BIN)) throw new Error(`vite binary missing at ${VITE_BIN}`)
  const port = await reservePort()
  const logs = []
  const child = spawn(
    process.execPath,
    [VITE_BIN, 'preview', '--host', '127.0.0.1', '--port', String(port), '--strictPort'],
    { cwd: projectRoot, stdio: ['ignore', 'pipe', 'pipe'], windowsHide: true },
  )
  child.stdout.setEncoding('utf8')
  child.stderr.setEncoding('utf8')
  child.stdout.on('data', chunk => logs.push(String(chunk)))
  child.stderr.on('data', chunk => logs.push(String(chunk)))
  let exited = false
  child.once('exit', () => { exited = true })

  const ready = waitForPreview(port, logs)
  const earlyExit = new Promise((_resolve, reject) => {
    child.once('exit', (code, signal) => {
      reject(new Error(`preview exited early (code=${code} signal=${signal})\nchild output:\n${describeChildLogs(logs)}`))
    })
  })
  try {
    await Promise.race([ready, earlyExit])
  } catch (error) {
    if (!exited) await stopPreview(child)
    throw error
  }
  return { child, port, baseUrl: `http://127.0.0.1:${port}`, logs }
}

/** Terminates only the recorded PID (and its own children); never matches by image name. */
async function stopPreview(child) {
  if (child.exitCode !== null || child.signalCode !== null) return
  child.kill()
  const graceful = await Promise.race([
    once(child, 'exit').then(() => true),
    new Promise(done => setTimeout(() => done(false), KILL_GRACE_MS)),
  ])
  if (graceful) return
  const killer = spawn('taskkill.exe', ['/PID', String(child.pid), '/T', '/F'], {
    stdio: 'ignore',
    windowsHide: true,
  })
  await once(killer, 'exit')
}

function edgeExecutable() {
  const found = EDGE_CANDIDATES.find(candidate => existsSync(candidate))
  if (!found) throw new Error(`no local Edge executable found; probed:\n${EDGE_CANDIDATES.join('\n')}`)
  return found
}

async function launchEdge() {
  return chromium.launch({ headless: true, executablePath: edgeExecutable() })
}

/**
 * Boots preview + Edge, awaits `run(browser, { baseUrl, evidenceDir, preview })`, then always
 * closes the browser and kills only its own preview PID.
 */
export async function withHarness(run, { outputDir = evidenceDir } = {}) {
  await mkdir(outputDir, { recursive: true })
  const preview = await startPreview()
  let browser
  try {
    browser = await launchEdge()
    return await run(browser, { baseUrl: preview.baseUrl, port: preview.port, evidenceDir: outputDir, preview })
  } finally {
    if (browser) {
      try { await browser.close() } catch { /* already gone */ }
    }
    await stopPreview(preview.child)
  }
}

export function isDirectRun(metaUrl) {
  const entry = process.argv[1]
  if (!entry) return false
  try {
    return fileURLToPath(metaUrl).toLowerCase() === resolve(entry).toLowerCase()
  } catch {
    return false
  }
}

export async function writeEvidence(fileName, value, outputDir = evidenceDir) {
  await mkdir(outputDir, { recursive: true })
  const target = join(outputDir, fileName)
  await writeFile(target, typeof value === 'string' ? value : `${JSON.stringify(value, null, 2)}\n`, 'utf8')
  return target
}

export function assert(condition, message) {
  if (!condition) throw new Error(`assertion failed: ${message}`)
}
