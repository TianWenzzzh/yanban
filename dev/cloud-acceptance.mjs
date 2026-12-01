/**
 * Unauthenticated cloud acceptance for the published StudyHack site (phase 1: no model calls).
 * Fresh browser context = anonymous visitor. Records health/search/refresh/follow-up, console,
 * network destinations and the presence/absence of a user-reachable sample entry.
 * Run: node dev/cloud-acceptance.mjs
 */
import { existsSync } from 'node:fs'
import { mkdir, writeFile } from 'node:fs/promises'
import { join, resolve, dirname } from 'node:path'
import { fileURLToPath } from 'node:url'
import { chromium } from 'playwright-core'
import { openLibraryDetails } from '../e2e/harness.mjs'

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..')
const BASE = 'https://yanban-studyhack-4yv4jmtng37.qoder.zone'
const EDGE = [
  'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',
  'C:/Program Files/Microsoft/Edge/Application/msedge.exe',
].find(p => existsSync(p))
if (!EDGE) throw new Error('no local Edge executable')

const stamp = new Date().toISOString().replace(/[-:]/g, '').replace(/\.\d+Z/, 'Z')
const out = join(root, 'artifacts', 'cloud', stamp)
await mkdir(out, { recursive: true })

const browser = await chromium.launch({ headless: process.env.HEADED !== '1', executablePath: EDGE })
const context = await browser.newContext({ viewport: { width: 1440, height: 900 }, locale: 'zh-CN' })
const page = await context.newPage()
const consoleMsgs = []
const failedRequests = []
const functionCalls = []
page.on('console', m => consoleMsgs.push({ type: m.type(), text: m.text() }))
page.on('requestfailed', r => failedRequests.push({ url: r.url(), error: r.failure()?.errorText }))
page.on('response', async r => {
  if (!r.url().includes('/functions/v1/')) return
  let body = null
  try { body = await r.json() } catch { /* non-JSON */ }
  functionCalls.push({ url: r.url(), status: r.status(), body })
})

const evidence = { base: BASE, stamp, steps: [] }
const step = (name, data) => { evidence.steps.push({ name, ...data }); console.log('STEP', name, JSON.stringify(data).slice(0, 300)) }

try {
  await page.goto(BASE, { waitUntil: 'domcontentloaded', timeout: 60000 })
  await page.getByRole('heading', { level: 1 }).waitFor({ timeout: 30000 })
  await page.screenshot({ path: join(out, '01-hero-anon.png') })
  step('hero-anon', { h1: await page.getByRole('heading', { level: 1 }).innerText() })

  const health = await context.request.get(BASE + '/functions/v1/app/health')
  step('health', { status: health.status(), body: await health.json().catch(() => null) })
  for (const p of ['/health', '/functions/v1/app/search?q=agents', '/functions/v1/app/']) {
    const r = await context.request.get(BASE + p)
    step('probe ' + p, { status: r.status(), body: (await r.text()).slice(0, 200) })
  }

  const sampleButtons = await page.getByRole('button', { name: /示例/ }).count()
  const sampleLinks = await page.getByRole('link', { name: /示例/ }).count()
  step('sample-entry-probe', { sampleButtons, sampleLinks })

  await page.getByRole('textbox', { name: '课题关键词' }).fill('reasoning agents and tool use')
  await page.getByRole('button', { name: '发送', exact: true }).click()
  await openLibraryDetails(page)
  await page.waitForTimeout(15000)
  const articles = await page.getByRole('article').count()
  const alertTexts = await page.getByRole('alert').allInnerTexts()
  const statusTexts = await page.getByRole('status').allInnerTexts()
  await page.screenshot({ path: join(out, '02-search-anon.png'), fullPage: false })
  step('search-anon', { articles, alertTexts, statusTexts })

  await page.reload({ waitUntil: 'domcontentloaded' })
  await page.getByRole('heading', { level: 1 }).waitFor({ timeout: 30000 })
  await openLibraryDetails(page)
  await page.waitForTimeout(3000)
  const articlesAfterReload = await page.getByRole('article').count()
  await page.screenshot({ path: join(out, '03-refresh-anon.png') })
  step('refresh-anon', { articlesAfterReload })

  const followButton = page.getByRole('button', { name: '检查新文献' })
  if (await followButton.isEnabled()) {
    await followButton.click()
    await page.waitForTimeout(15000)
    await page.screenshot({ path: join(out, '04-followup-anon.png') })
    step('followup-anon', { statusTexts: await page.getByRole('status').allInnerTexts() })
  } else {
    step('followup-anon', { skipped: 'button disabled' })
  }

  const destinations = [...new Set(functionCalls.map(c => new URL(c.url).pathname))]
  evidence.functionCalls = functionCalls
  evidence.console = consoleMsgs
  evidence.failedRequests = failedRequests
  evidence.destinations = destinations
  await writeFile(join(out, 'evidence.json'), JSON.stringify(evidence, null, 2))
  console.log('EVIDENCE_DIR', out)
  console.log('ACCEPTANCE_PHASE1_DONE')
} finally {
  await browser.close()
}