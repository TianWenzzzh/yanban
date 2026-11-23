/** Acceptance for the UI comparison artifact: serve locally, drive every control, export, mobile. */
import { createServer } from 'node:http'
import { readFileSync, existsSync, mkdirSync, writeFileSync } from 'node:fs'
import { join, extname, resolve, dirname } from 'node:path'
import { fileURLToPath } from 'node:url'
import { chromium } from 'playwright-core'

const dir = resolve(dirname(fileURLToPath(import.meta.url)), '..', 'artifacts', 'ui-comparison-20261113')
const out = join(dir, 'acceptance')
mkdirSync(out, { recursive: true })
const MIME = { '.html': 'text/html; charset=utf-8', '.png': 'image/png', '.jpg': 'image/jpeg', '.json': 'application/json' }
const server = createServer((req, res) => {
  const p = join(dir, decodeURIComponent(new URL(req.url, 'http://x').pathname).replace(/^\/+/, '') || 'index.html')
  if (!existsSync(p) || !p.startsWith(dir)) { res.writeHead(404); res.end(); return }
  res.writeHead(200, { 'content-type': MIME[extname(p)] ?? 'application/octet-stream' })
  res.end(readFileSync(p))
})
await new Promise(r => server.listen(53999, '127.0.0.1', r))
const EDGE = ['C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe', 'C:/Program Files/Microsoft/Edge/Application/msedge.exe'].find(existsSync)
const browser = await chromium.launch({ headless: true, executablePath: EDGE })
const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 }, acceptDownloads: true, locale: 'zh-CN' })
const page = await ctx.newPage()
const errors = []
page.on('console', m => { if (m.type() === 'error') errors.push(m.text()) })
page.on('pageerror', e => errors.push(String(e)))
page.on('requestfailed', r => errors.push('REQFAIL ' + r.url()))
const ev = { steps: [] }
const step = (n, d) => { ev.steps.push({ n, ...d }); console.log('STEP', n, JSON.stringify(d).slice(0, 200)) }
const setRange = (id, v) => page.evaluate(([i, val]) => {
  const el = document.getElementById(i); el.value = String(val); el.dispatchEvent(new Event('input', { bubbles: true }))
}, [id, v])
try {
  await page.goto('http://127.0.0.1:53999/', { waitUntil: 'load' })
  await page.waitForFunction(() => Array.from(document.images).every(i => i.complete && i.naturalWidth > 0))
  step('load', { images: await page.evaluate(() => document.images.length) })
  await page.screenshot({ path: join(out, '01-side-light.png') })
  await page.selectOption('#modeSel', 'slider')
  await setRange('splitRange', 32)
  await page.waitForTimeout(300)
  await page.screenshot({ path: join(out, '02-slider.png') })
  step('slider', { split: await page.evaluate(() => document.getElementById('splitVal').textContent) })
  await page.selectOption('#modeSel', 'single')
  await page.selectOption('#singleSel', 'right')
  await page.waitForTimeout(200)
  await page.screenshot({ path: join(out, '03-single-new.png') })
  await page.selectOption('#modeSel', 'side')
  await setRange('zoomRange', 130)
  await page.check('#guidesChk')
  await page.waitForTimeout(200)
  await page.screenshot({ path: join(out, '04-zoom-guides.png') })
  await page.uncheck('#guidesChk')
  await setRange('zoomRange', 100)
  await page.click('#themeBtn')
  await page.waitForTimeout(200)
  await page.screenshot({ path: join(out, '05-side-dark.png') })
  step('theme', { theme: await page.evaluate(() => document.documentElement.dataset.theme) })
  await page.click('#tab-ref')
  await page.selectOption('#pairSel', 'ref-report')
  await page.waitForTimeout(300)
  await page.screenshot({ path: join(out, '06-ref-report-dark.png') })
  step('ref-pair', { title: await page.evaluate(() => document.getElementById('pairTitle').textContent) })
  const [download] = await Promise.all([page.waitForEvent('download'), page.click('#exportBtn')])
  const dl = join(out, download.suggestedFilename())
  await download.saveAs(dl)
  step('export', { file: download.suggestedFilename(), bytes: existsSync(dl) ? readFileSync(dl).length : 0 })
  await page.click('#nextBtn'); await page.click('#prevBtn'); await page.click('#randBtn'); await page.click('#resetBtn')
  step('controls-cycle', { status: await page.evaluate(() => document.getElementById('status').textContent) })
  await page.click('#themeBtn')
  await page.click('#tab-site')
  await page.setViewportSize({ width: 390, height: 844 })
  await page.waitForTimeout(400)
  const probe = await page.evaluate(() => ({ sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth }))
  await page.screenshot({ path: join(out, '07-mobile.png'), fullPage: false })
  step('mobile', probe)
  ev.errors = errors
  ev.overflow = probe.sw !== probe.cw
  writeFileSync(join(out, 'evidence.json'), JSON.stringify(ev, null, 2))
  console.log('CONSOLE_ERRORS', errors.length, JSON.stringify(errors.slice(0, 5)))
  console.log('ACCEPTANCE_DONE')
} catch (e) {
  ev.error = String(e && e.stack || e)
  writeFileSync(join(out, 'evidence.json'), JSON.stringify(ev, null, 2))
  console.log('ACCEPTANCE_ERROR', ev.error)
  process.exitCode = 1
} finally {
  await browser.close()
  server.close()
}