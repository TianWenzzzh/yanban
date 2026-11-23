/** Read-only layout reconnaissance of the legacy live workbench (no task submission, no mutations). */
import { existsSync, mkdirSync, writeFileSync } from 'node:fs'
import { join, resolve, dirname } from 'node:path'
import { fileURLToPath } from 'node:url'
import { chromium } from 'playwright-core'

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..')
const out = join(root, 'artifacts', 'ui-analysis-20261113')
mkdirSync(out, { recursive: true })
const BASE = 'http://47.114.38.125:8041/'
const EDGE = ['C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe', 'C:/Program Files/Microsoft/Edge/Application/msedge.exe'].find(existsSync)
const browser = await chromium.launch({ headless: true, executablePath: EDGE })
const ctx = await browser.newContext({ viewport: { width: 1600, height: 1000 }, locale: 'zh-CN' })
const page = await ctx.newPage()
const errors = []
page.on('pageerror', e => errors.push(String(e)))
const inventory = { base: BASE, views: [] }

async function snap(name) {
  await page.waitForTimeout(600)
  await page.screenshot({ path: join(out, name + '.png') })
  const data = await page.evaluate(() => {
    const pick = el => {
      if (!el) return null
      const r = el.getBoundingClientRect()
      const s = getComputedStyle(el)
      return { x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height), bg: s.backgroundColor, color: s.color, radius: s.borderRadius, font: s.fontFamily.slice(0, 60), fs: s.fontSize }
    }
    const texts = sel => Array.from(document.querySelectorAll(sel)).map(e => (e.textContent || '').trim().replace(/\s+/g, ' ').slice(0, 40)).filter(Boolean)
    const aside = document.querySelector('aside') || document.querySelector('nav') || document.querySelector('[class*="sidebar"]')
    const main = document.querySelector('main') || document.querySelector('[class*="content"]')
    const header = document.querySelector('header') || document.querySelector('[class*="topbar"]')
    return {
      title: document.title,
      aside: pick(aside), main: pick(main), header: pick(header),
      navTexts: texts('aside a, aside button, nav a, nav button').slice(0, 20),
      h1: texts('h1').slice(0, 3), h2: texts('h2').slice(0, 8),
      buttons: texts('button').slice(0, 30),
      bodyBg: getComputedStyle(document.body).backgroundColor,
      scrollW: document.documentElement.scrollWidth, clientW: document.documentElement.clientWidth,
    }
  })
  inventory.views.push({ name, ...data })
  console.log('VIEW', name, JSON.stringify(data).slice(0, 400))
}

try {
  await page.goto(BASE, { waitUntil: 'networkidle', timeout: 45000 })
  await snap('live-01-home-light')
  // theme toggle (client-side only)
  const themeBtn = page.getByRole('button', { name: /暗色模式|深色模式/ }).first()
  if (await themeBtn.count()) { await themeBtn.click(); await snap('live-02-home-dark') }
  // view switches (read-only navigation)
  for (const [label, file] of [['任务记录', 'live-03-tasks'], ['数据概览', 'live-04-overview'], ['协议演示', 'live-05-protocol']]) {
    const b = page.getByRole('button', { name: new RegExp(label) }).first()
    const a = page.getByRole('link', { name: new RegExp(label) }).first()
    const target = (await b.count()) ? b : a
    if (await target.count()) { await target.click(); await snap(file) }
  }
  // back home + mobile
  const home = page.getByRole('button', { name: /新任务/ }).first()
  if (await home.count()) await home.click()
  await page.setViewportSize({ width: 390, height: 844 })
  await snap('live-06-mobile')
  inventory.errors = errors
  writeFileSync(join(out, 'inventory.json'), JSON.stringify(inventory, null, 2))
  console.log('ANALYSIS_DONE errors=' + errors.length)
} catch (e) {
  inventory.error = String(e && e.stack || e)
  writeFileSync(join(out, 'inventory.json'), JSON.stringify(inventory, null, 2))
  console.log('ANALYSIS_ERROR', inventory.error)
  process.exitCode = 1
} finally {
  await browser.close()
}