/**
 * D2 golden-path demo recording (headed real Edge, anonymous context; cloud sources are real).
 * Records one continuous video of the scored flow and emits subtitle cues with wall-clock offsets.
 * Run: HEADED=1 node dev/demo-record.mjs   (headless is blocked by platform bot protection)
 */
import { existsSync, readFileSync } from 'node:fs'
import { mkdir, writeFile } from 'node:fs/promises'
import { join, resolve, dirname } from 'node:path'
import { fileURLToPath } from 'node:url'
import { chromium } from 'playwright-core'
import { openLibraryDetails, openToolCards } from '../e2e/harness.mjs'
import { captureCompareRound, demoFlowPassed, verifyPublicReleaseIdentity } from './rehearsal-flow.mjs'

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..')
const BASE = 'https://yanban-studyhack-4yv4jmtng37.qoder.zone'
const EDGE = [
  'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',
  'C:/Program Files/Microsoft/Edge/Application/msedge.exe',
].find(p => existsSync(p))
if (!EDGE) throw new Error('no local Edge executable')
if (process.env.HEADED !== '1') throw new Error('run with HEADED=1 (headless anonymous is bot-blocked)')

const stamp = new Date().toISOString().replace(/[-:]/g, '').replace(/\.\d+Z/, 'Z')
const out = join(root, 'artifacts', `demo-video-${stamp}`)
await mkdir(out, { recursive: true })

const browser = await chromium.launch({ headless: false, executablePath: EDGE })
const context = await browser.newContext({
  viewport: { width: 1280, height: 720 },
  locale: 'zh-CN',
  recordVideo: { dir: out, size: { width: 1280, height: 720 } },
})
const page = await context.newPage()
await page.emulateMedia({ reducedMotion: 'reduce' })
page.setDefaultTimeout(75000)
const t0 = Date.now()
const cues = []
const cue = (text) => cues.push({ atMs: Date.now() - t0, text })
const evidence = { compareStatus: null, receipts: [], exportSaved: false, followUpStatus: null, releaseIdentity: null }
let flowError = null
const pause = (ms) => page.waitForTimeout(ms)
// D2 acceptance targets 85–95s; dwell factor stretches reading time without changing the flow.
const dwell = (ms) => pause(Math.round(ms * 2.8))
const sleep = pause

try {
  const fingerprintRel = process.env.RELEASE_FINGERPRINT
  if (!fingerprintRel) throw new Error('RELEASE_FINGERPRINT must point to the current release fingerprint JSON (relative to repo root)')
  const fingerprint = JSON.parse(readFileSync(join(root, fingerprintRel), 'utf8'))
  evidence.releaseIdentity = await verifyPublicReleaseIdentity(BASE, fingerprint)
  cue('研伴 · 课题跟踪工作台：真实文献检索、逐格证据、未知留空、状态仅存本机')
  await page.goto(BASE, { waitUntil: 'domcontentloaded', timeout: 60000 })
  await page.getByRole('heading', { level: 1 }).waitFor()
  await dwell(3000)

  cue('30 秒示例：冻结快照，不发起检索或比较')
  await page.locator('#topic').getByRole('button', { name: '打开示例课题' }).click()
  await openToolCards(page)
  await openLibraryDetails(page)
  await page.locator('.matrix__table').waitFor()
  await dwell(2000)

  cue('逐格证据：结论必须能在摘要连续原文中找到依据')
  await page.locator('.matrix__cell').first().click()
  await page.getByRole('dialog', { name: '证据原文' }).waitFor()
  await dwell(1800)
  await page.locator('.drawer__audit').scrollIntoViewIfNeeded()
  cue('数字与专名核对：三态标注，出处句与主张句脱节会被拦下')
  await dwell(1800)
  await page.getByRole('button', { name: '关闭证据' }).click()

  cue('故事线：原文环节组装，不写因果连接词；未知留空')
  await page.getByRole('button', { name: '故事线' }).click()
  await openToolCards(page)
  await page.locator('.storyline').waitFor()
  await page.locator('.storyline').scrollIntoViewIfNeeded()
  await dwell(2000)
  cue('对照演示（构造示例）：裸模型丢条件/补数字 vs 研伴留原文/标未知')
  await page.getByRole('button', { name: '对照演示' }).click()
  await openToolCards(page)
  await page.locator('.contrast').waitFor()
  await page.locator('.contrast').scrollIntoViewIfNeeded()
  await dwell(2200)
  await page.getByRole('button', { name: '对照演示' }).click()
  await page.getByRole('button', { name: '故事线' }).click()

  cue('真实检索：Crossref / OpenAlex / arXiv 三源，摘要缺失自动回填')
  await page.getByRole('button', { name: '新建课题' }).click()
  await page.getByRole('textbox', { name: '课题关键词' }).fill('reasoning agents and tool use')
  await page.getByRole('button', { name: '发送', exact: true }).click()
  await openLibraryDetails(page)
  await page.getByRole('article').first().waitFor({ timeout: 75000 })
  await dwell(2000)

  cue('写排除理由：这篇为什么不进比较，理由会留在本机')
  const lastArticle = page.getByRole('article').last()
  await lastArticle.locator('select[id^="status-"]').selectOption('excluded')
  await page.locator('input[id^="reason-"]').fill('仅作背景，不直接回答本轮工具使用比较问题')
  await page.getByRole('button', { name: '保存排除理由', exact: true }).click()
  await page.locator('#paper-filter').selectOption('excluded')
  await page.locator('input[id^="reason-"]').scrollIntoViewIfNeeded()
  await dwell(2200)
  await page.locator('#paper-filter').selectOption('all')

  cue('选 2–4 篇有摘要的论文比较；发送前隐私确认')
  const region = page.getByRole('region', { name: '比较矩阵' })
  const boxes = region.getByRole('checkbox')
  const n = await boxes.count()
  let picked = 0
  for (let i = 0; i < n && picked < 2; i++) {
    const b = boxes.nth(i)
    if (!(await b.isEnabled())) continue
    for (let attempt = 0; attempt < 5 && !(await b.isChecked()); attempt++) { await b.click().catch(() => undefined); await sleep(150) }
    if (await b.isChecked()) picked++
  }
  const compare = await captureCompareRound(page, region, 1, { timeoutMs: 75000 })
  evidence.compareStatus = compare.status
  evidence.receipts = compare.receipts
  cue('比较完成：填格与未知如实分档，未知＝摘要中无连续原文依据')
  await dwell(2200)

  cue('证据抽屉：事实卡默认复制逐字句（条件＋原文）')
  await page.locator('.matrix__cell').first().click()
  await page.getByRole('dialog', { name: '证据原文' }).waitFor()
  await dwell(1800)
  await page.getByRole('button', { name: '关闭证据' }).click()

  cue('导出在本地生成：文献 CSV / 矩阵 CSV / 课题 Markdown')
  const dl = page.waitForEvent('download', { timeout: 15000 }).catch(() => null)
  await page.getByRole('button', { name: '导出课题 Markdown' }).first().click()
  const download = await dl
  if (!download) throw new Error('Markdown export did not start')
  const exportPath = join(out, download.suggestedFilename())
  await download.saveAs(exportPath)
  evidence.exportSaved = existsSync(exportPath)
  if (!evidence.exportSaved) throw new Error('Markdown export was not saved')
  await dwell(1200)

  cue('追新仅手动触发：只报告相对已见集合的新文献')
  await page.getByRole('button', { name: '检查新文献' }).click()
  await page.getByRole('status').filter({ hasText: '检查完成' }).waitFor({ timeout: 75000 })
  const followStatuses = await page.getByRole('status').allInnerTexts()
  evidence.followUpStatus = followStatuses.find(text => text.includes('检查完成')) ?? null
  await dwell(1800)

  cue('状态仅存这台浏览器；示例与真实始终分标')
  await page.evaluate(() => window.scrollTo(0, 0))
  await dwell(2000)
} catch (error) {
  flowError = String(error?.message || error)
  console.error(`DEMO_FLOW_ERROR=${flowError}`)
} finally {
  await context.close()
  await browser.close()
}
const passed = flowError === null && demoFlowPassed(evidence)
await writeFile(join(out, 'cues.json'), JSON.stringify({ base: BASE, stamp, cues }, null, 2))
await writeFile(join(out, 'verdict.json'), JSON.stringify({ stamp, passed, error: flowError, evidence }, null, 2))
console.log('CUES=' + cues.length)
console.log('VIDEO_DIR=' + out)
console.log(`DEMO_RC=${passed ? 0 : 2}`)
process.exitCode = passed ? 0 : 2
