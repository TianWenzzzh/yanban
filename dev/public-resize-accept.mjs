import { chromium } from 'playwright-core'
import { createHash } from 'node:crypto'
import { mkdir, readFile, readdir, writeFile } from 'node:fs/promises'
import { dirname, join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import { verifyPublicHtml } from './public-html-core.mjs'

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..')
const url = process.argv[2]
if (!url) { console.error('usage: node dev/public-resize-accept.mjs <url>'); process.exit(2) }
const stamp = new Date().toISOString().replace(/[-:]/g, '').replace(/\.\d+Z/, 'Z')
const out = join(root, 'artifacts', `${stamp}-public-resize`)
await mkdir(out, { recursive: true })
const checks = []
const consoleErrors = []
const requestFailures = []
const check = (name, passed, details) => checks.push({ name, passed: Boolean(passed), details })

async function distFiles(directory = 'dist') {
  const found = []
  for (const entry of await readdir(join(root, directory), { withFileTypes: true })) {
    const relative = `${directory}/${entry.name}`
    if (entry.isDirectory()) found.push(...await distFiles(relative))
    else found.push(relative)
  }
  return found.sort()
}

async function fingerprint() {
  const localHtml = await readFile(join(root, 'dist/index.html'), 'utf8')
  const response = await fetch(new URL('/', url), { cache: 'no-store' })
  const publicHtml = await response.text()
  const html = verifyPublicHtml(localHtml, publicHtml)
  const files = []
  for (const path of await distFiles()) {
    if (path === 'dist/index.html') continue
    const local = await readFile(join(root, path))
    const publicPath = path.slice('dist/'.length).split('/').map(encodeURIComponent).join('/')
    const assetResponse = await fetch(new URL(`/${publicPath}`, url), { cache: 'no-store' })
    const remote = Buffer.from(await assetResponse.arrayBuffer())
    const localSha = createHash('sha256').update(local).digest('hex')
    const publicSha = createHash('sha256').update(remote).digest('hex')
    files.push({ path: publicPath, httpStatus: assetResponse.status, bytes: remote.length, identical: assetResponse.ok && remote.equals(local), localSha256: localSha, publicSha256: publicSha })
  }
  const mismatches = files.filter(file => !file.identical)
  const result = { url, checkedAt: new Date().toISOString(), html, distFileCount: files.length + 1, nonHtmlFileCount: files.length, mismatches, files }
  await writeFile(join(out, 'public-fingerprint.json'), JSON.stringify(result, null, 2))
  check('public HTML differs only by verified platform watermark', response.ok && html.ok, { httpStatus: response.status, platformInjection: html.platformInjection })
  check('all public non-HTML assets match local dist byte-for-byte', mismatches.length === 0, { checked: files.length, mismatches })
}

async function openTools(page) {
  await page.goto(url, { waitUntil: 'domcontentloaded' })
  await page.getByRole('button', { name: /展开工具：切换课题工具栏/ }).click()
  await page.locator('.tool-panel').waitFor()
}

function observe(page) {
  page.on('console', message => { if (message.type() === 'error') consoleErrors.push(message.text()) })
  page.on('pageerror', error => consoleErrors.push(String(error)))
  page.on('requestfailed', request => requestFailures.push({ url: request.url(), error: request.failure()?.errorText ?? 'unknown' }))
}

async function gripScenario(browser, offset) {
  const context = await browser.newContext({ viewport: { width: 1409, height: 752 }, deviceScaleFactor: 1.75, locale: 'zh-CN' })
  try {
    const page = await context.newPage()
    observe(page)
    await openTools(page)
    const divider = page.locator('.shell__resizer--right')
    const box = await divider.boundingBox()
    if (!box) throw new Error('right divider has no bounding box')
    const x = box.x + box.width / 2 + offset
    const y = box.y + 200
    const hit = await page.evaluate(({ x, y }) => document.elementFromPoint(x, y)?.getAttribute('class'), { x, y })
    const before = (await page.locator('.shell__tools').boundingBox()).width
    await page.mouse.move(x, y)
    await page.mouse.down()
    await page.mouse.move(x - 40, y, { steps: 8 })
    await page.mouse.up()
    const after = (await page.locator('.shell__tools').boundingBox()).width
    const grip = await divider.evaluate(element => {
      const style = getComputedStyle(element, '::after')
      return { content: style.content, width: style.width, background: style.backgroundColor }
    })
    const info = await page.evaluate(() => ({
      innerWidth: window.innerWidth,
      devicePixelRatio: window.devicePixelRatio,
      screenWidth: window.screen.width,
      expectedMax: Math.max(560, Math.floor(window.innerWidth / 3)),
      title: document.querySelector('.shell__resizer--right')?.getAttribute('title'),
      ariaMax: document.querySelector('.shell__resizer--right')?.getAttribute('aria-valuemax'),
    }))
    const label = offset < 0 ? 'left' : 'right'
    await page.screenshot({ path: join(out, `high-dpi-${label}.png`), animations: 'disabled' })
    check(`high-DPI ${label} hit area receives pointer`, hit === 'shell__resizer shell__resizer--right', { offset, hit })
    check(`high-DPI ${label} drag widens rail by 40px`, Math.abs(after - before - 40) <= 2, { before, after })
    check('visible drag grip is painted', grip.content !== 'none' && parseFloat(grip.width) >= 3 && grip.background !== 'rgba(0, 0, 0, 0)' && grip.background !== 'transparent', grip)
    check('divider advertises one-third maximum', info.title?.includes('1/3') && Number(info.ariaMax) === info.expectedMax, info)
    return { offset, before, after, hit, grip, ...info, screenshot: `high-dpi-${label}.png` }
  } finally { await context.close() }
}

async function maximumScenario(browser, width) {
  const context = await browser.newContext({ viewport: { width, height: 1000 }, locale: 'zh-CN' })
  try {
    const page = await context.newPage()
    observe(page)
    await openTools(page)
    const divider = page.locator('.shell__resizer--right')
    const box = await divider.boundingBox()
    if (!box) throw new Error('right divider has no bounding box')
    const before = (await page.locator('.shell__tools').boundingBox()).width
    const y = box.y + 200
    await page.mouse.move(box.x + box.width / 2, y)
    await page.mouse.down()
    await page.mouse.move(20, y, { steps: 15 })
    await page.mouse.up()
    const after = (await page.locator('.shell__tools').boundingBox()).width
    const info = await page.evaluate(() => ({ innerWidth: window.innerWidth, third: Math.floor(window.innerWidth / 3), expectedMax: Math.max(560, Math.floor(window.innerWidth / 3)) }))
    await page.screenshot({ path: join(out, `maximum-${width}.png`), animations: 'disabled' })
    check(`${width}px viewport reaches expected maximum`, Math.abs(after - info.expectedMax) <= 2, { before, after, ...info })
    if (info.third > 560) check(`${width}px viewport reaches physical one-third width`, after >= info.third - 2, { after, third: info.third })
    return { viewport: width, before, after, ...info, screenshot: `maximum-${width}.png` }
  } finally { await context.close() }
}

const evidence = { url, startedAt: new Date().toISOString(), actionId: 'adc91f1e-eabf-4536-ba2b-9dbe3a45a1fe', checks, consoleErrors, requestFailures, grip: [], maximum: [] }
try {
  await fingerprint()
  const browser = await chromium.launch({ headless: false, executablePath: 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe' })
  try {
    evidence.grip.push(await gripScenario(browser, -14), await gripScenario(browser, 14))
    evidence.maximum.push(await maximumScenario(browser, 1920), await maximumScenario(browser, 2560))
  } finally { await browser.close() }
  check('no console errors or page errors', consoleErrors.length === 0, consoleErrors)
  check('no failed requests', requestFailures.length === 0, requestFailures)
  evidence.finishedAt = new Date().toISOString()
  evidence.status = checks.every(item => item.passed) ? 'PASS' : 'FAIL'
  await writeFile(join(out, 'evidence.json'), JSON.stringify(evidence, null, 2))
  console.log(`PUBLIC_RESIZE_STATUS=${evidence.status}`)
  console.log(`CHECKS=${checks.filter(item => item.passed).length}/${checks.length}`)
  console.log(`CONSOLE_ERRORS=${consoleErrors.length} REQUEST_FAILURES=${requestFailures.length}`)
  console.log(`OUT=${out.replace(/\\/g, '/')}`)
  if (evidence.status !== 'PASS') process.exitCode = 1
} catch (error) {
  evidence.finishedAt = new Date().toISOString()
  evidence.status = 'FAIL'
  evidence.error = String(error)
  await writeFile(join(out, 'evidence.json'), JSON.stringify(evidence, null, 2))
  console.log('PUBLIC_RESIZE_STATUS=FAIL')
  console.log(`OUT=${out.replace(/\\/g, '/')}`)
  process.exitCode = 1
}
