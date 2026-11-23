/**
 * Unauthenticated cloud acceptance phase 2 (headed real Edge, anonymous context).
 * Covers: sample entry click + evidence drawer, real search, UI compare (1 quota slot),
 * refresh persistence, manual follow-up, then 3 concurrent compares (negative control).
 * Run: HEADED=1 node dev/cloud-acceptance2.mjs
 */
import { existsSync } from 'node:fs'
import { mkdir, writeFile } from 'node:fs/promises'
import { join, resolve, dirname } from 'node:path'
import { fileURLToPath } from 'node:url'
import { chromium } from 'playwright-core'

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
page.setDefaultTimeout(20000)
const consoleMsgs = []
const functionCalls = []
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
  const health = await page.evaluate(async () => {
    const r = await fetch('/functions/v1/app/health')
    return { status: r.status, body: await r.json() }
  })
  step('health', health)

  // 1) sample main flow by real click
  await page.getByRole('button', { name: '打开示例课题', exact: true }).click()
  await page.getByRole('article').first().waitFor()
  const sampleArticles = await page.getByRole('article').count()
  const sampleBadge = await page.locator('.badge--mode').innerText()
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

  // 2) real search in a fresh live project
  await page.getByRole('button', { name: '新建课题' }).click()
  await page.getByRole('textbox', { name: '课题关键词' }).fill('reasoning agents and tool use')
  await page.getByRole('button', { name: '检索', exact: true }).click()
  await page.waitForTimeout(20000)
  const liveArticles = await page.getByRole('article').count()
  const liveAlerts = await page.getByRole('alert').allInnerTexts()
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
      await page.getByRole('button', { name: '检索', exact: true }).click()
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
  step('live-compare', compareResult)

  // 4) refresh persistence
  await page.reload({ waitUntil: 'domcontentloaded' })
  await page.getByRole('heading', { level: 1 }).waitFor()
  await page.waitForTimeout(3000)
  step('refresh', { articles: await page.getByRole('article').count() })
  await shot('14-refresh')

  // 5) manual follow-up
  const follow = page.getByRole('button', { name: '检查新文献' })
  if (await follow.isEnabled()) {
    await follow.click()
    await page.waitForTimeout(20000)
    step('follow-up', { status: await page.getByRole('status').allInnerTexts() })
    await shot('15-followup')
  } else step('follow-up', { skipped: 'disabled' })

  // 6) three concurrent compares (negative control; one slot left)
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
  step('concurrent-compares', concurrent)
  await shot('16-after-concurrent')

  evidence.functionCalls = functionCalls
  evidence.console = consoleMsgs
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