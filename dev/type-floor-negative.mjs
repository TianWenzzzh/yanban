import { chromium } from 'playwright-core'
import { readFile, mkdir, writeFile } from 'node:fs/promises'
import { join, resolve, dirname } from 'node:path'
import { fileURLToPath } from 'node:url'
import { DEFAULT_COLUMNS } from '../functions/core/project.ts'
import { matrixCacheKey, validateMatrixPayload } from '../functions/core/matrix.ts'
import { paperKey } from '../functions/core/paper.ts'

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..')
const URL = process.argv[2] || 'https://yanban-studyhack-4yv4jmtng37.qoder.zone'
const stamp = new Date().toISOString().replace(/[-:]/g, '').replace(/\.\d+Z/, 'Z')
const out = join(root, 'artifacts', `${stamp}-type-floor-negative`)
await mkdir(out, { recursive: true })

const snapshot = JSON.parse(await readFile(join(root, 'src/demo/papers.json'), 'utf8'))
const payload = JSON.parse(await readFile(join(root, 'src/demo/sample-matrix.json'), 'utf8'))
const papers = snapshot.papers.map(p => ({ ...p, key: paperKey(p), source: 'sample', status: 'unread', exclusionReason: '' }))
const matrix = validateMatrixPayload(payload, papers, DEFAULT_COLUMNS)
const project = {
  schemaVersion: 1, id: 'sample-reasoning-and-tools', title: '冻结示例', query: 'reasoning agents and tool use',
  mode: 'sample', papers, seenKeys: papers.map(p => p.key), columns: DEFAULT_COLUMNS,
  matrixCache: { [matrixCacheKey(papers, DEFAULT_COLUMNS)]: matrix },
  createdAt: snapshot.fetchedAt, updatedAt: snapshot.fetchedAt, lastCheckedAt: null, lastCheckFailedSources: [],
}
const raw = JSON.stringify([project])

const measure = page => page.evaluate(() => {
  const px = el => parseFloat(getComputedStyle(el).fontSize)
  const user = document.querySelector('.message--user')
  const texts = [...document.querySelectorAll('.conversation p, .conversation li, .conversation summary, .conversation .message')]
    .filter(el => el.textContent.trim() !== '' && el.getClientRects().length > 0)
  return { user: user ? px(user) : null, minText: texts.length ? Math.min(...texts.map(px)) : null }
})

const browser = await chromium.launch({ headless: true, executablePath: 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe' })
const result = { baseline: null, mutant: null, restored: null, negativeFired: false, restoredOk: false }
try {
  const ctx = await browser.newContext({ viewport: { width: 390, height: 844 } })
  await ctx.addInitScript({ content: `window.localStorage.setItem('yanban.projects.v1', ${JSON.stringify(raw)})` })
  const page = await ctx.newPage()
  await page.goto(URL, { waitUntil: 'networkidle' })
  await page.locator('.message--user').waitFor()
  await page.waitForTimeout(600)
  result.baseline = await measure(page)
  // Inject a regression: chat body shrinks below the 14px floor.
  await page.addStyleTag({ content: '.message--user{font-size:12px !important}' })
  await page.waitForTimeout(100)
  result.mutant = await measure(page)
  result.negativeFired = result.mutant.user !== null && result.mutant.user < 14
  // Remove the regression (restore the real stylesheet rule).
  await page.evaluate(() => { [...document.querySelectorAll('style')].forEach(s => { if (s.textContent.includes('font-size:12px')) s.remove() }) })
  await page.waitForTimeout(100)
  result.restored = await measure(page)
  result.restoredOk = result.restored.user !== null && result.restored.user >= 14
  await ctx.close()
} finally {
  await browser.close()
}
const pass = result.negativeFired && result.restoredOk && result.baseline.user >= 14
await writeFile(join(out, 'result.json'), JSON.stringify(result, null, 2))
console.log('BASELINE=' + JSON.stringify(result.baseline))
console.log('MUTANT=' + JSON.stringify(result.mutant) + ' negativeFired=' + result.negativeFired)
console.log('RESTORED=' + JSON.stringify(result.restored) + ' restoredOk=' + result.restoredOk)
console.log('TYPE_FLOOR_NEGATIVE_RC=' + (pass ? 0 : 1))
process.exitCode = pass ? 0 : 1