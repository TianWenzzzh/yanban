import { chromium } from 'playwright-core'
import { readFile, mkdir } from 'node:fs/promises'
import { join, resolve, dirname } from 'node:path'
import { fileURLToPath } from 'node:url'
import { DEFAULT_COLUMNS } from '../functions/core/project.ts'
import { matrixCacheKey, validateMatrixPayload } from '../functions/core/matrix.ts'
import { paperKey } from '../functions/core/paper.ts'

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..')
const URL = process.argv[2]
if (!URL) { console.error('usage: node dev/public-accept-evolution.mjs <url>'); process.exit(2) }
const stamp = new Date().toISOString().replace(/[-:]/g, '').replace(/\.\d+Z/, 'Z')
const out = join(root, 'artifacts', `${stamp}-public-evolution`)
await mkdir(out, { recursive: true })

const snapshot = JSON.parse(await readFile(join(root, 'src/demo/papers.json'), 'utf8'))
const payload = JSON.parse(await readFile(join(root, 'src/demo/sample-matrix.json'), 'utf8'))
const papers = snapshot.papers.map(p => ({ ...p, key: paperKey(p), source: 'sample', status: 'unread', exclusionReason: '' }))
const matrix = validateMatrixPayload(payload, papers, DEFAULT_COLUMNS)
const project = {
  schemaVersion: 1, id: 'sample-reasoning-and-tools', title: '冻结示例：推理、反思与工具使用',
  query: 'reasoning agents and tool use', mode: 'sample', papers,
  seenKeys: papers.map(p => p.key), columns: DEFAULT_COLUMNS,
  matrixCache: { [matrixCacheKey(papers, DEFAULT_COLUMNS)]: matrix },
  createdAt: snapshot.fetchedAt, updatedAt: snapshot.fetchedAt,
  lastCheckedAt: null, lastCheckFailedSources: [],
}
const raw = JSON.stringify([project])

const browser = await chromium.launch({ headless: false, executablePath: 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe' })
try {
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 } })
  await ctx.addInitScript({ content: `window.localStorage.setItem('yanban.projects.v1', ${JSON.stringify(raw)})` })
  const page = await ctx.newPage()
  const errors = []
  page.on('pageerror', e => errors.push(String(e)))
  await page.goto(URL, { waitUntil: 'networkidle' })
  await page.locator('.message--agent').waitFor()
  await page.waitForTimeout(400)
  await page.screenshot({ path: join(out, 'public-conversation-desktop.png'), fullPage: true })
  const convHasHero = await page.locator('.conversation .hero').count()
  const convHasStrip = await page.locator('.conversation .flow-strip').count()
  console.log('CONV_HERO=' + convHasHero + ' CONV_STRIP=' + convHasStrip)
  const compactTitles = page.locator('.message__paper-title')
  console.log('COMPACT_TITLES=' + await compactTitles.count())
  console.log('COMPACT_COMPOSER=' + await page.locator('.composer--compact').count())
  await compactTitles.first().click()
  await page.locator('.tool-workspace__section[data-tool="canvas"] .canvas').waitFor()
  await page.waitForTimeout(300)
  await page.screenshot({ path: join(out, 'public-canvas-desktop.png'), fullPage: true })
  console.log('CANVAS_FONT_BUTTONS=' + await page.locator('.canvas__font button').count())
  console.log('CANVAS_TRANSLATE=' + await page.locator('.canvas__translate').count())
  await page.locator('.tool-rail [role="tab"][data-tool="assistant"]').click()
  await page.locator('.assistant').waitFor()
  await page.waitForTimeout(400)
  const text = await page.locator('.assistant').innerText()
  await page.locator('.assistant').scrollIntoViewIfNeeded()
  await page.screenshot({ path: join(out, 'public-assistant-desktop.png'), fullPage: true })
  console.log('ASSISTANT_CHARS=' + text.length)
  console.log('HAS_SURVEY=' + text.includes('综述证据句'))
  console.log('HAS_WORKSPACE=' + text.includes('本地工作区'))
  console.log('HAS_GENERATE=' + text.includes('配置模型 Key'))
  console.log('HAS_MULTIMODAL=' + text.includes('多模态'))
  console.log('HAS_UPLOAD=' + await page.locator('.assistant__upload').count())
  console.log('PAGE_ERRORS=' + errors.length)
  console.log('OUT=' + out.replace(/\\/g, '/'))
  await ctx.close()
} finally {
  await browser.close()
}