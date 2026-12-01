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
  return chromium.launch({ headless: process.env.HEADED !== '1', executablePath: edgeExecutable() })
}

/* Raw screenshot access. Playwright does not export the Page class, so the pristine methods are taken
 * from each instance the harness creates and stashed here before the suite sees a forbidden page. */
const rawPageShot = new WeakMap()
const rawLocatorShot = new WeakMap()

function shotAccess(page) {
  return rawPageShot.get(page) ?? ((options) => page.screenshot(options))
}

function locatorShotAccess(locator) {
  return rawLocatorShot.get(locator) ?? ((options) => locator.screenshot(options))
}

/**
 * Runtime hygiene trap (reviewer F3): a static grep for the literal `page.screenshot(` found 20 of 24
 * call sites because the receiver was named `trace` / `derivedPage` / `toolsPage` / `longPage` or the
 * call went through a locator. Hiding the method on every page/locator the suites receive covers all
 * receivers and aliases, and the check runs on the real path (a suite started directly still trips it).
 */
function trapLocator(locator) {
  if (locator && typeof locator.screenshot === 'function' && !rawLocatorShot.has(locator)) {
    rawLocatorShot.set(locator, locator.screenshot.bind(locator))
    locator.screenshot = () => {
      throw new Error('e2e hygiene: locator.screenshot() is disabled for evidence frames; use captureElement() from harness.mjs')
    }
  }
  return locator
}

function trapPage(page) {
  // browser.newPage() internally calls newContext().newPage(), so the same page can reach the trap twice.
  // Stashing must happen once, otherwise the second pass would store the thrower as the "original".
  if (!rawPageShot.has(page)) rawPageShot.set(page, page.screenshot.bind(page))
  page.screenshot = () => {
    throw new Error('e2e hygiene: page.screenshot() is disabled for evidence frames; use capture() from harness.mjs')
  }
  for (const factory of ['locator', 'getByRole', 'getByText', 'getByLabel', 'getByTestId', 'getByAltText', 'getByPlaceholder', 'getByTitle']) {
    const original = typeof page[factory] === 'function' ? page[factory].bind(page) : null
    if (!original) continue
    page[factory] = (...args) => wrapLocatorChain(original(...args))
  }
  return page
}

function wrapLocatorChain(locator) {
  if (!locator || locator.__yanbanTrapped === true) return locator
  Object.defineProperty(locator, '__yanbanTrapped', { value: true, enumerable: false })
  trapLocator(locator)
  for (const step of ['first', 'last', 'nth', 'filter', 'and', 'or', 'locator', 'getByRole', 'getByText']) {
    const original = typeof locator[step] === 'function' ? locator[step].bind(locator) : null
    if (!original) continue
    locator[step] = (...args) => wrapLocatorChain(original(...args))
  }
  return locator
}

function trapBrowser(browser) {
  const released = []
  const newPage = browser.newPage.bind(browser)
  browser.newPage = async (...args) => trapPage(await newPage(...args))
  const newContext = browser.newContext.bind(browser)
  browser.newContext = async (...args) => {
    const context = await newContext(...args)
    const contextNewPage = context.newPage.bind(context)
    context.newPage = async (...args) => trapPage(await contextNewPage(...args))
    released.push(() => { context.newPage = contextNewPage })
    return context
  }
  return () => {
    browser.newPage = newPage
    browser.newContext = newContext
    for (const restore of released) restore()
  }
}

export async function withHarness(run, { outputDir = evidenceDir } = {}) {
  await mkdir(outputDir, { recursive: true })
  const preview = await startPreview()
  let browser
  let releaseTrap = () => {}
  try {
    browser = await launchEdge()
    releaseTrap = trapBrowser(browser)
    return await run(browser, { baseUrl: preview.baseUrl, port: preview.port, evidenceDir: outputDir, preview })
  } finally {
    releaseTrap()
    if (browser) {
      try { await browser.close() } catch { /* already gone */ }
    }
    await stopPreview(preview.child)
  }
}

/* Decorative animations are the only ones allowed to still be running at shutter time. The list is by
 * NAME, not by "any infinite": a new never-ending animation must be registered here and survives the
 * CSS scan gate in run-all, otherwise the frame fails closed (reviewer F12). */
export const DECOR_ANIMATION_NAMES = ['sk-pulse']
const SETTLE_TIMEOUT_MS = 6_000

/**
 * One definition of "quiet", shared by the wait, the pre-shutter assertion and the failure report
 * (reviewer F13). Runs in the page: it reports what is still moving, plus the readings that say whether
 * the instrument can even see motion -- on a suppressed-motion page every wait is vacuously true, so
 * that has to be recorded instead of inherited as a green light (reviewer F1).
 */
function quietProbe(decorNames) {
  const decor = new Set(decorNames)
  const label = animation => {
    const node = animation.effect?.target
    const who = node ? `${node.tagName.toLowerCase()}${node.id ? `#${node.id}` : ''}` : '?'
    return `${animation.animationName ?? animation.transitionProperty ?? animation.constructor.name}@${who}`
  }
  return {
    running: document.getAnimations()
      .filter(animation => animation.playState === 'running' && !decor.has(animation.animationName ?? ''))
      .map(label).slice(0, 8),
    reducedMotion: window.matchMedia('(prefers-reduced-motion: reduce)').matches,
    siteMotion: getComputedStyle(document.documentElement).getPropertyValue('--site-motion').trim(),
    // Only skeletons that could land in the pixels count: the tool workspace keeps inactive panels in
    // the DOM under [hidden], and counting those made a fully painted frame look unloaded.
    skeletons: [...document.querySelectorAll('.skeleton')]
      .filter(node => !node.closest('[hidden]') && node.getClientRects().length > 0).length,
    docScrolls: document.documentElement.scrollHeight > innerHeight,
  }
}

async function readQuiet(page) {
  return page.evaluate(quietProbe, DECOR_ANIMATION_NAMES)
}

/** Two samples one frame apart: a transition created after the first read cannot slip through (F2). */
async function readQuietTwice(page) {
  const first = await readQuiet(page)
  await page.evaluate(() => new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done))))
  const second = await readQuiet(page)
  return { first, second, running: [...new Set([...first.running, ...second.running])].slice(0, 8) }
}

export async function waitForQuiet(page) {
  try {
    await page.waitForFunction(quietProbe, DECOR_ANIMATION_NAMES, { timeout: SETTLE_TIMEOUT_MS })
  } catch (error) {
    const scene = await readQuiet(page)
    throw new Error(`${error.message}; still moving at timeout: ${JSON.stringify(scene)}`)
  }
}

/**
 * Wait, then sample across one frame. A class commit that lands after the wait can create a transition
 * just before the shutter (measured: `border-*-color@article` on the 文献库 face), so the wait gets a
 * bounded number of re-arms. The judgement never re-arms: the returned sample must be quiet for the
 * frame to be written, and `rearm` records how often it took.
 */
async function settleQuiet(page, { bypassWait = false, attempts = 3 } = {}) {
  // The re-arms ARE waiting, so the negative control must skip them too. Sampling once with no sleeps
  // keeps `YANBAN_CAPTURE_NO_SETTLE=1` a real switch-off instead of a hidden 600ms wait.
  if (bypassWait) return { ...(await readQuietTwice(page)), rearm: 0 }
  let sample = null
  for (let index = 0; index < attempts; index += 1) {
    await waitForQuiet(page)
    sample = await readQuietTwice(page)
    if (sample.running.length === 0) return { ...sample, rearm: index }
    await page.waitForTimeout(200)
  }
  return { ...sample, rearm: attempts - 1 }
}

/** Measure only: what the entrance looks like right now, no waiting, no throwing. */
async function readEntranceState(page) {
  return page.evaluate(() => {
    const hero = document.querySelector('.hero')
    return {
      heroOpacity: hero ? getComputedStyle(hero).opacity : null,
      riseRunning: document.getAnimations().filter(animation =>
        (animation.animationName === 'rise' || animation.animationName === 'agent-stream') && animation.playState === 'running').length,
    }
  })
}

/** Judge only. Called unconditionally, so a switch that removes the waiting cannot remove the check. */
function assertEntranceSettled(state) {
  assert((state.heroOpacity === null || state.heroOpacity === '1') && state.riseRunning === 0,
    `application entrance did not settle: ${JSON.stringify(state)}`)
  return state
}

export async function waitForEntranceAnimations(page) {
  try {
    await page.waitForFunction(() => {
      const hero = document.querySelector('.hero')
      return (hero === null || getComputedStyle(hero).opacity === '1')
        && !document.getAnimations().some(animation =>
          (animation.animationName === 'rise' || animation.animationName === 'agent-stream') && animation.playState === 'running')
    }, null, { timeout: SETTLE_TIMEOUT_MS })
  } catch (error) {
    const scene = await page.evaluate(() => ({
      heroOpacity: document.querySelector('.hero') ? getComputedStyle(document.querySelector('.hero')).opacity : null,
      entranceRunning: document.getAnimations().filter(animation =>
        (animation.animationName === 'rise' || animation.animationName === 'agent-stream') && animation.playState === 'running')
        .map(animation => `${animation.animationName}@${animation.effect?.target?.tagName ?? '?'}`),
    }))
    throw new Error(`${error.message}; entrance still moving: ${JSON.stringify(scene)}`)
  }
  return assertEntranceSettled(await readEntranceState(page))
}

/**
 * Every evidence frame must show a settled picture, not a mid-animation one: the entrance helpers only
 * cover `rise`/`agent-stream`, while drawers and panels also run CSS transitions.
 *
 * Measurement and judgement stay separate -- the reading is always taken and always asserted; the
 * `YANBAN_CAPTURE_NO_*` switches only remove the *waiting*, which is what makes the negative control
 * turn red instead of deleting the check (reviewer F5). A frame whose instrument cannot see motion is
 * refused unless the caller declares `staticByDesign` (reviewer F1).
 */
export async function capture(page, path, {
  fullPage = false, reveal = null, revealMustMatch = null, frame = null,
  staticByDesign = false, skeletonExpected = false,
} = {}) {
  const bypass = {
    settle: process.env.YANBAN_CAPTURE_NO_SETTLE === '1',
    reveal: process.env.YANBAN_CAPTURE_NO_REVEAL === '1',
  }
  if (bypass.settle) {
    // F5: switching the waits off must not switch the judgement off -- read and assert anyway.
    assertEntranceSettled(await readEntranceState(page))
  } else {
    await waitForEntranceAnimations(page)
    await waitForQuiet(page)
  }
  let revealReading = null
  if (reveal != null && !bypass.reveal) {
    const target = typeof reveal?.scrollIntoViewIfNeeded === 'function' ? reveal : page.locator(reveal)
    const matches = await target.count()
    assert(matches === 1, `reveal target is not unique (${matches} matches) at ${path}`)
    const before = await target.boundingBox()
    await target.scrollIntoViewIfNeeded()
    await page.evaluate(() => new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done))))
    const box = await target.boundingBox()
    const height = await page.evaluate(() => innerHeight)
    const identity = await target.evaluate(node => ({
      tag: node.tagName.toLowerCase(),
      id: node.id || null,
      className: typeof node.className === 'string' ? node.className : null,
      text: (node.textContent ?? '').trim().slice(0, 60),
      opacity: Number(getComputedStyle(node).opacity).toFixed(2),
    }))
    // The target must be the element the scenario claims, not merely the first node of a class (F10).
    if (revealMustMatch != null) {
      const haystack = `${identity.id ?? ''} ${identity.className ?? ''} ${identity.text ?? ''}`
      const pattern = revealMustMatch instanceof RegExp ? revealMustMatch
        : new RegExp(String(revealMustMatch).replace(/[.*+?^${}()|[\]\\]/g, '\\$&'))
      assert(pattern.test(haystack), `reveal target does not carry the declared identity ${pattern} (got ${JSON.stringify(identity)}) at ${path}`)
    }
    const covered = box === null ? 0
      : (Math.min(box.y + box.height, height) - Math.max(box.y, 0)) / Math.min(box.height, height)
    revealReading = {
      identity, box, height,
      covered: Number(covered.toFixed(3)),
      moved: before !== null && box !== null && Math.abs(before.y - box.y) > 1,
    }
    // Coverage of the body, and a tall target may legitimately have its top scrolled past (F9).
    assert(box !== null && revealReading.covered >= 0.9,
      `reveal target not covered by the frame: ${JSON.stringify(revealReading)} at ${path}`)
    assert(identity.opacity === '1.00',
      `reveal target is not painted (opacity ${identity.opacity}) at ${path}`)
  }
  const quiet = await settleQuiet(page, { bypassWait: bypass.settle })
  assert(quiet.running.length === 0,
    `captured mid-animation after ${quiet.rearm} re-arm(s): ${JSON.stringify({ first: quiet.first.running, second: quiet.second.running })} at ${path}`)
  const instrumentBlind = quiet.first.reducedMotion === true || quiet.first.siteMotion === '0'
  assert(!instrumentBlind || staticByDesign || process.env.YANBAN_CAPTURE_INERT_OK === '1',
    `instrument cannot see motion (reducedMotion=${quiet.first.reducedMotion} siteMotion=${JSON.stringify(quiet.first.siteMotion)}) but the frame is not declared staticByDesign: ${path}`)
  if (!skeletonExpected) {
    assert(quiet.first.skeletons === 0, `frame captured with skeletons on screen (${quiet.first.skeletons}) at ${path}`)
  }
  await shotAccess(page)({ path, fullPage })
  return {
    path,
    fullPage,
    // measured, not claimed: the shell is 100vh, so fullPage usually cannot extend the shot (F9c)
    fullPageEffective: fullPage === true && quiet.first.docScrolls,
    settled: !bypass.settle,
    instrumentBlind,
    instrumentInert: instrumentBlind || staticByDesign === true,
    staticByDesign: staticByDesign === true,
    skeletons: quiet.first.skeletons,
    rearm: quiet.rearm,
    motion: { reducedMotion: quiet.first.reducedMotion, siteMotion: quiet.first.siteMotion },
    reveal: revealReading,
    ...(frame ? { frame } : {}),
  }
}

/**
 * Element-level evidence frame: same settle/wait/assert discipline as capture(), so the 20 raw
 * `locator.screenshot()` sites can be converted instead of staying outside the instrument (reviewer F3).
 */
export async function captureElement(page, locator, path, { staticByDesign = false, skeletonExpected = false, frame = null } = {}) {
  const bypass = { settle: process.env.YANBAN_CAPTURE_NO_SETTLE === '1' }
  if (bypass.settle) {
    // F5: switching the waits off must not switch the judgement off -- read and assert anyway.
    assertEntranceSettled(await readEntranceState(page))
  } else {
    await waitForEntranceAnimations(page)
    await waitForQuiet(page)
  }
  const matches = await locator.count()
  assert(matches === 1, `element capture target is not unique (${matches} matches) at ${path}`)
  const box = await locator.boundingBox()
  assert(box !== null && box.width > 0 && box.height > 0, `element capture target has no box: ${JSON.stringify(box)} at ${path}`)
  const quiet = await settleQuiet(page, { bypassWait: bypass.settle })
  assert(quiet.running.length === 0,
    `captured mid-animation after ${quiet.rearm} re-arm(s): ${JSON.stringify({ first: quiet.first.running, second: quiet.second.running })} at ${path}`)
  const instrumentBlind = quiet.first.reducedMotion === true || quiet.first.siteMotion === '0'
  assert(!instrumentBlind || staticByDesign || process.env.YANBAN_CAPTURE_INERT_OK === '1',
    `instrument cannot see motion (reducedMotion=${quiet.first.reducedMotion} siteMotion=${JSON.stringify(quiet.first.siteMotion)}) but the frame is not declared staticByDesign: ${path}`)
  if (!skeletonExpected) {
    assert(quiet.first.skeletons === 0, `frame captured with skeletons on screen (${quiet.first.skeletons}) at ${path}`)
  }
  await locatorShotAccess(locator)({ path })
  return {
    path,
    fullPage: false,
    element: true,
    box,
    settled: !bypass.settle,
    instrumentBlind,
    instrumentInert: instrumentBlind || staticByDesign === true,
    staticByDesign: staticByDesign === true,
    skeletons: quiet.first.skeletons,
    rearm: quiet.rearm,
    motion: { reducedMotion: quiet.first.reducedMotion, siteMotion: quiet.first.siteMotion },
    ...(frame ? { frame } : {}),
  }
}

export async function prepareFullPageCapture(page) {
  // Reviewer F5: this segment gets its own switch so the negative control can prove it carries weight;
  // the readings and the assertions below stay unconditional either way.
  const bypass = process.env.YANBAN_CAPTURE_NO_FULLPAGE_SETTLE === '1'
  const sections = page.locator('.reveal')
  const count = await sections.count()
  assert(count > 0, 'full-page capture requires at least one reveal section')
  let entrance = null
  if (!bypass) {
    for (let index = 0; index < count; index += 1) await sections.nth(index).scrollIntoViewIfNeeded()
    try {
      await page.waitForFunction(() => {
        const nodes = [...document.querySelectorAll('.reveal')]
        return nodes.length > 0 && nodes.every(node =>
          node.classList.contains('is-in') && getComputedStyle(node).opacity === '1')
      }, null, { timeout: SETTLE_TIMEOUT_MS })
    } catch (error) {
      const scene = await page.evaluate(() => [...document.querySelectorAll('.reveal')].map(node => ({
        id: node.id, isIn: node.classList.contains('is-in'), opacity: getComputedStyle(node).opacity,
      })))
      throw new Error(`${error.message}; unsettled reveal sections: ${JSON.stringify(scene)}`)
    }
    await page.evaluate(() => window.scrollTo(0, 0))
    entrance = await waitForEntranceAnimations(page)
  }
  const reveals = await page.evaluate(() => [...document.querySelectorAll('.reveal')].map(node => ({
    id: node.id,
    opacity: getComputedStyle(node).opacity,
    revealed: node.classList.contains('is-in'),
  })))
  assert(reveals.every(item => item.revealed && item.opacity === '1'),
    `full-page capture has unsettled reveal sections: ${JSON.stringify(reveals)}`)
  // Park the automation pointer first: a click leaves the cursor over the button, and its hover
  // transition (background-color/background-position) is exactly what would be caught mid-flight.
  await page.mouse.move(-10, -10)
  const quiet = await settleQuiet(page, { bypassWait: bypass })
  assert(quiet.running.length === 0,
    `full-page capture is mid-animation after ${quiet.rearm} re-arm(s): ${JSON.stringify(quiet.running)}`)
  return { entrance, reveals, docScrolls: quiet.first.docScrolls, rearm: quiet.rearm }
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

export async function activateTool(page, key) {
  const tools = page.locator('.shell__tools')
  if (await page.evaluate(() => window.matchMedia('(max-width: 1279px)').matches)) {
    if (await tools.getAttribute('data-open') !== 'true') {
      await page.getByRole('button', { name: '展开工具：切换课题工具栏' }).click()
    }
    await page.locator('.shell__tools[data-open="true"]').waitFor({ timeout: 15_000 })
  }
  const tab = page.locator(`.tool-rail [role="tab"][data-tool="${key}"]`)
  await tab.scrollIntoViewIfNeeded()
  if (await tab.getAttribute('aria-selected') !== 'true') await tab.click({ timeout: 15_000 })
  await page.locator(`.tool-workspace__section[data-tool="${key}"]`).waitFor({ state: 'visible', timeout: 15_000 })
}

/** Legacy precondition name: the rail is now a single-panel tab workspace, so "open cards" means activate one tool.
 *  progress left the rail (it is the center flow strip now); screening is the default active tool. */
export async function openToolCards(page, key = 'screening') {
  return activateTool(page, key)
}

/** The export module lives on its own route, entered from the history block's single button. */
export async function openExportCenter(page) {
  if (await page.evaluate(() => window.location.hash) === '#/export') return
  if (await page.evaluate(() => innerWidth === 390) && await page.locator('.shell__nav').getAttribute('data-open') !== 'true') {
    await page.getByRole('button', { name: '打开导航', exact: true }).click()
  }
  await page.locator('.shell__nav').getByRole('button', { name: '导出中心', exact: true }).click()
  await page.getByRole('heading', { name: '导出中心', level: 1 }).waitFor()
}

/** The switcher's 新建课题 control is icon-only now; its aria-label is unchanged. */
export async function createProject(page) {
  const nav = page.locator('.shell__nav')
  if (await page.evaluate(() => innerWidth === 390) && await nav.getAttribute('data-open') !== 'true') {
    await page.getByRole('button', { name: '打开导航', exact: true }).click()
  }
  await nav.getByRole('button', { name: '新建课题', exact: true }).click()
}

/** The gear icon opens a Qoder-style menu; the dialog lives behind its 设置… menuitem. */
export async function openSettingsDialog(page) {
  const nav = page.locator('.shell__nav')
  if (await page.evaluate(() => innerWidth === 390) && await nav.getAttribute('data-open') !== 'true') {
    await page.getByRole('button', { name: '打开导航', exact: true }).click()
  }
  await nav.getByRole('button', { name: '设置', exact: true }).click()
  await page.getByRole('menu').getByRole('menuitem', { name: /^设置/ }).click()
  await page.getByRole('dialog', { name: '设置' }).waitFor()
}

export async function openUtilsMenu(page) {
  const nav = page.locator('.shell__nav')
  if (await page.evaluate(() => innerWidth === 390) && await nav.getAttribute('data-open') !== 'true') {
    await page.getByRole('button', { name: '打开导航', exact: true }).click()
  }
  const gear = nav.getByRole('button', { name: '设置', exact: true })
  if (await gear.getAttribute('aria-expanded') !== 'true') await gear.click()
  await page.getByRole('menu').waitFor()
  return page.getByRole('menu')
}

export async function closeExportCenter(page) {
  if (await page.evaluate(() => window.location.hash) !== '#/export') return
  await page.getByRole('button', { name: '返回工作台', exact: true }).click()
  await page.locator('.composer').waitFor()
}

/**
 * The conversation shows a compact highlighted literature list (titles open the reading canvas)
 * plus the full PaperLibrary inside a native <details> (closed by default) for management. Legacy
 * suites read papers through role locators, which skip closed-details content, so they must open
 * the disclosure as an operation precondition. No-op while the project has no conversation.
 */
export async function openLibraryDetails(page) {
  const details = page.locator('.message--agent details.message__library')
  try {
    await details.waitFor({ state: 'attached', timeout: 2_500 })
  } catch {
    return
  }
  if (await details.getAttribute('open') === null) {
    const summary = details.locator('summary')
    try {
      await summary.click({ timeout: 2_000 })
    } catch {
      await summary.focus()
      await summary.press('Enter')
    }
  }
}

export function assert(condition, message) {
  if (!condition) throw new Error(`assertion failed: ${message}`)
}
