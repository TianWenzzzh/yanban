/**
 * Unauthenticated cloud acceptance phase 2 (headed real Edge, anonymous context).
 * Covers: sample entry click + evidence drawer + independent export, real search,
 * UI compare, refresh persistence, manual follow-up, then 3 concurrent compares.
 * Run: HEADED=1 node dev/cloud-acceptance2.mjs
 */
import { existsSync } from 'node:fs'
import { mkdir, readFile, writeFile } from 'node:fs/promises'
import { join, resolve, dirname } from 'node:path'
import { fileURLToPath } from 'node:url'
import { chromium } from 'playwright-core'
import { activateTool, createProject, openExportCenter, openLibraryDetails, openToolCards, waitForEntranceAnimations } from '../e2e/harness.mjs'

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
const context = await browser.newContext({ viewport: { width: 1440, height: 900 }, locale: 'zh-CN', acceptDownloads: true })
const page = await context.newPage()
page.setDefaultTimeout(20000)
const consoleMsgs = []
const requestFailures = []
const functionCalls = []
page.on('requestfailed', request => requestFailures.push({ url: request.url(), error: request.failure()?.errorText ?? 'unknown' }))
page.on('pageerror', error => consoleMsgs.push({ type: 'pageerror', text: String(error) }))
page.on('console', m => { if (m.type() === 'error' || m.type() === 'warning') consoleMsgs.push({ type: m.type(), text: m.text() }) })
page.on('response', async r => {
  if (!r.url().includes('/functions/v1/')) return
  let body = null
  try { body = await r.json() } catch { /* non-JSON */ }
  functionCalls.push({ url: r.url(), status: r.status(), body })
})
const evidence = { base: BASE, stamp, steps: [] }
const step = (name, data) => { evidence.steps.push({ name, ...data }); console.log('STEP', name, JSON.stringify(data).slice(0, 400)) }
const shot = async name => { await page.screenshot({ path: join(out, name + '.png') }) }
const matrixRegion = () => page.getByRole('region', { name: '比较矩阵' })

try {
  await page.goto(BASE, { waitUntil: 'domcontentloaded', timeout: 60000 })
  await page.getByRole('heading', { level: 1 }).waitFor()
  await waitForEntranceAnimations(page)
  const health = await page.evaluate(async () => {
    const r = await fetch('/functions/v1/app/health')
    return { status: r.status, body: await r.json() }
  })
  step('health', health)

  // 1) sample main flow by real click
  await page.getByRole('button', { name: '打开示例课题', exact: true }).click()
  await openToolCards(page)
  await openLibraryDetails(page)
  await page.getByRole('article').first().waitFor()
  const sampleArticles = await page.getByRole('article').count()
  const sampleBadge = await page.locator('.badge--mode').innerText()
  await activateTool(page, 'matrix')
  const sampleMatrix = await matrixRegion().getByRole('status').innerText()
  await shot('10-sample')
  const evidenceCell = matrixRegion().getByRole('button', { name: /^查看证据：/ }).first()
  await evidenceCell.click()
  await page.getByRole('dialog', { name: '证据原文' }).waitFor()
  const drawerText = (await page.getByRole('dialog', { name: '证据原文' }).innerText()).slice(0, 200)
  const drawerHasAudit = (await page.getByRole('dialog', { name: '证据原文' }).innerText()).includes('数字与专名核对')
  await shot('11-sample-evidence')
  await page.getByRole('button', { name: '关闭证据' }).click()
  step('sample-flow', { sampleArticles, sampleBadge, sampleMatrix, drawerText, drawerHasAudit })
  if (!drawerHasAudit) throw new Error('evidence drawer must show the token audit panel (数字与专名核对)')

  // 2) independent export center from the history entry, then back to the workbench
  await openExportCenter(page)
  const [download] = await Promise.all([
    page.waitForEvent('download'),
    page.getByRole('button', { name: '导出写作工作稿 Markdown', exact: true }).click(),
  ])
  const worksheet = await readFile(await download.path(), 'utf8')
  if (!download.suggestedFilename().endsWith('-writing.md') || !worksheet.includes('### 待你撰写') || !worksheet.includes('不编译')) {
    throw new Error('export center must produce the human-boundary writing worksheet')
  }
  await shot('11b-export-center')
  await page.getByRole('button', { name: '返回工作台', exact: true }).click()
  await page.locator('.composer').waitFor()
  step('export-flow', { filename: download.suggestedFilename(), humanBoundary: true })

  // 3) real search in a fresh live project
  await createProject(page)
  await page.getByRole('textbox', { name: '课题关键词' }).fill('reasoning agents and tool use')
  await page.getByRole('button', { name: '发送', exact: true }).click()
  await openLibraryDetails(page)
  await page.waitForTimeout(20000)
  const liveArticles = await page.getByRole('article').count()
  const liveAlerts = await page.getByRole('alert').allInnerTexts()
  if (liveArticles < 2 || liveAlerts.length > 0) throw new Error(`live search did not produce a usable library: articles=${liveArticles}, alerts=${JSON.stringify(liveAlerts)}`)
  // R2 policy裁决读数：回填生效时空摘要数应显著低于基线 8/12；若 OpenAlex 需 key 则回填 fail-closed，空摘要数维持基线。
  const emptyAbstracts = await page.locator('.paper__abstract', { hasText: '暂无摘要。' }).count()
  await shot('12-live-search')
  step('live-search', { liveArticles, liveAlerts, emptyAbstracts })

  // 2b) T17 W1 citation explorer against real OpenAlex via the same-origin Function (zero model).
  const exploreButtons = page.getByRole('button', { name: /探索《.*》的相关文献/ })
  let citationResult = { skipped: 'no openalex paper exposes the explorer' }
  if (await exploreButtons.count() > 0) {
    await exploreButtons.first().click()
    // Wait for a TERMINAL explorer state: the ranked list, or a status that is no longer "loading".
    await page.waitForFunction(() => {
      if (document.querySelector('.citations__list')) return true
      const s = document.querySelector('.citations__status')
      return !!s && !(s.textContent ?? '').includes('正在探索')
    }, null, { timeout: 30000 })
    const rows = await page.locator('.citations__item').count()
    const firstMeta = rows > 0 ? await page.locator('.citations__meta').first().innerText() : null
    const statusText = rows === 0 ? await page.locator('.citations__status').innerText() : null
    await shot('12b-citations')
    citationResult = { rows, firstMeta, statusText }
  }
  step('citations-explorer', citationResult)

  // 3) UI compare (consumes one quota slot)
  await activateTool(page, 'matrix')
  let compareResult = { skipped: true }
  if (liveArticles >= 2) {
    const pick = async () => {
      const boxes = matrixRegion().getByRole('checkbox')
      const n = await boxes.count()
      let picked = 0
      for (let i = 0; i < n && picked < 4; i++) {
        const b = boxes.nth(i)
        if (!(await b.isEnabled())) continue
        // Scroll-spy re-renders can drop a click that lands on a replaced node; retry until checked.
        for (let attempt = 0; attempt < 3; attempt++) {
          await b.click()
          if (await b.isChecked()) break
          await page.waitForTimeout(200)
        }
        if (await b.isChecked()) picked++
      }
      return picked
    }
    let picked = await pick()
    if (picked < 2) {
      await page.getByRole('textbox', { name: '课题关键词' }).fill('phishing detection TLS certificates')
      await page.getByRole('button', { name: '发送', exact: true }).click()
      await openLibraryDetails(page)
      await page.getByRole('article').first().waitFor()
      picked = await pick()
    }
    await page.getByRole('button', { name: '开始比较', exact: true }).click()
    const notice = matrixRegion().getByRole('alertdialog')
    if (await notice.count() > 0) await notice.getByRole('button', { name: '确认发送并比较' }).click()
    await page.waitForTimeout(50000)
    const receipt = await matrixRegion().getByRole('status').allInnerTexts()
    const alerts = await matrixRegion().getByRole('alert').allInnerTexts()
    await shot('13-live-compare')
    compareResult = { picked, receipt, alerts }
  }
  if (compareResult.skipped || compareResult.picked < 2 || compareResult.alerts.length > 0) {
    throw new Error(`live compare did not complete cleanly: ${JSON.stringify(compareResult)}`)
  }
  step('live-compare', compareResult)

  // 4) refresh persistence
  await page.reload({ waitUntil: 'domcontentloaded' })
  await page.locator('.composer').waitFor()
  await openLibraryDetails(page)
  await page.waitForTimeout(3000)
  step('refresh', { articles: await page.getByRole('article').count() })
  await shot('14-refresh')

  // 5) manual follow-up
  await activateTool(page, 'followup')
  const follow = page.getByRole('region', { name: '追新' }).getByRole('button', { name: '检查新文献', exact: true })
  if (await follow.isEnabled()) {
    await follow.click()
    await page.waitForTimeout(20000)
    step('follow-up', { status: await page.getByRole('status').allInnerTexts() })
    await shot('15-followup')
  } else step('follow-up', { skipped: 'disabled' })

  // 6) three concurrent compares verify independent slot claims without exhausting the daily budget
  const concurrent = await page.evaluate(async () => {
    const body = {
      requestId: crypto.randomUUID(),
      papers: [
        { id: 'p1', title: 'ReAct', abstract: 'We explore the use of LLMs to generate both reasoning traces and task-specific actions in an interleaved manner.' },
        { id: 'p2', title: 'Reflexion', abstract: 'Reflexion agents verbally reflect on task feedback signals.' },
      ],
      columns: [{ key: 'method', label: '方法' }],
    }
    const results = await Promise.all([0, 1, 2].map(async () => {
      const r = await fetch('/functions/v1/app/compare', {
        method: 'POST', headers: { 'content-type': 'application/json' },
        body: JSON.stringify({ ...body, requestId: crypto.randomUUID() }),
      })
      return { status: r.status, body: await r.json().catch(() => null) }
    }))
    return results
  })
  if (concurrent.length !== 3 || concurrent.some(result => result.status !== 200 || result.body?.matrix?.total !== 2)) {
    throw new Error(`concurrent compares did not all complete cleanly: ${JSON.stringify(concurrent)}`)
  }
  step('concurrent-compares', { results: concurrent })
  await shot('16-after-concurrent')

  evidence.functionCalls = functionCalls
  evidence.console = consoleMsgs
  evidence.requestFailures = requestFailures
  await writeFile(join(out, 'evidence.json'), JSON.stringify(evidence, null, 2))
  console.log('EVIDENCE_DIR', out)
  console.log('ACCEPTANCE_PHASE2_DONE')
} catch (error) {
  evidence.error = String(error && error.stack || error)
  await writeFile(join(out, 'evidence.json'), JSON.stringify(evidence, null, 2))
  console.log('EVIDENCE_DIR', out)
  console.log('ACCEPTANCE_PHASE2_ERROR', evidence.error)
  process.exitCode = 1
} finally {
  await browser.close()
}