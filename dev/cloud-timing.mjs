/**
 * End-to-end wall-clock timing of the sample leg and revisit leg in a REAL headed browser
 * (anonymous context). Agent-operated, NOT a human stopwatch — labelled as such in evidence.
 * Human stopwatch readings come from the 🛑F student sessions.
 * Run: HEADED=1 node dev/cloud-timing.mjs
 */
import { existsSync } from 'node:fs'
import { mkdir, writeFile } from 'node:fs/promises'
import { join, resolve, dirname } from 'node:path'
import { fileURLToPath } from 'node:url'
import { chromium } from 'playwright-core'
import { openLibraryDetails, openToolCards } from '../e2e/harness.mjs'

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..')
const BASE = 'https://yanban-studyhack-4yv4jmtng37.qoder.zone'
const EDGE = [
  'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',
  'C:/Program Files/Microsoft/Edge/Application/msedge.exe',
].find(p => existsSync(p))
const stamp = new Date().toISOString().replace(/[-:]/g, '').replace(/\.\d+Z/, 'Z')
const out = join(root, 'artifacts', 'cloud', stamp + '-timing')
await mkdir(out, { recursive: true })

const browser = await chromium.launch({ headless: process.env.HEADED !== '1', executablePath: EDGE })
const page = await (await browser.newContext({ viewport: { width: 1440, height: 900 }, locale: 'zh-CN' })).newPage()
page.setDefaultTimeout(30000)
const T = {}
const mark = k => { T[k] = Date.now() }

try {
  mark('t0_start')
  await page.goto(BASE, { waitUntil: 'domcontentloaded', timeout: 60000 })
  await page.getByRole('heading', { level: 1 }).waitFor()
  mark('t1_loaded')
  await page.getByRole('button', { name: '打开示例课题', exact: true }).click()
  await openToolCards(page)
  await openLibraryDetails(page)
  await page.getByRole('article').first().waitFor()
  mark('t2_sample_papers')
  await page.getByRole('region', { name: '比较矩阵' }).getByRole('button', { name: /^查看证据：/ }).first().click()
  await page.getByRole('dialog', { name: '证据原文' }).waitFor()
  mark('t3_evidence_open')
  await page.getByRole('button', { name: '关闭证据' }).click()
  mark('t4_evidence_closed')

  // revisit leg: live project search, then reload and manual follow-up
  await page.getByRole('button', { name: '新建课题' }).click()
  await page.getByRole('textbox', { name: '课题关键词' }).fill('reasoning agents and tool use')
  await page.getByRole('button', { name: '发送', exact: true }).click()
  await openLibraryDetails(page)
  await page.getByRole('article').first().waitFor()
  mark('t5_live_search_done')

  // real leg: select 2-4 -> compare -> evidence -> citation explorer (the 3-min roadshow core)
  const matrixRegion = () => page.getByRole('region', { name: '比较矩阵' })
  const boxes = matrixRegion().getByRole('checkbox')
  const n = await boxes.count()
  let picked = 0
  for (let i = 0; i < n && picked < 4; i++) {
    const b = boxes.nth(i)
    if (!(await b.isEnabled())) continue
    for (let attempt = 0; attempt < 3; attempt++) {
      await b.click()
      if (await b.isChecked()) break
      await page.waitForTimeout(200)
    }
    if (await b.isChecked()) picked++
  }
  mark('t5b_selected')
  await page.getByRole('button', { name: '开始比较', exact: true }).click()
  const notice = matrixRegion().getByRole('alertdialog')
  if (await notice.count() > 0) await notice.getByRole('button', { name: '确认发送并比较' }).click()
  await page.waitForFunction(() => document.body.innerText.includes('本次比较完成') || document.body.innerText.includes('比较未成功'), null, { timeout: 60000 })
  mark('t5c_compare_done')
  await matrixRegion().getByRole('button', { name: /^查看证据：/ }).first().click()
  await page.getByRole('dialog', { name: '证据原文' }).waitFor()
  mark('t5d_evidence_open')
  await page.getByRole('button', { name: '关闭证据' }).click()
  const explore = page.getByRole('button', { name: /探索《.*》的相关文献/ })
  if (await explore.count() > 0) {
    await explore.first().click()
    await page.waitForFunction(() => {
      if (document.querySelector('.citations__list')) return true
      const s = document.querySelector('.citations__status')
      return !!s && !(s.textContent ?? '').includes('正在探索')
    }, null, { timeout: 30000 })
  }
  mark('t5e_citations_done')
  await page.screenshot({ path: join(out, 'rehearsal-real-leg.png'), fullPage: false })

  await page.reload({ waitUntil: 'domcontentloaded' })
  await page.getByRole('heading', { level: 1 }).waitFor()
  await page.getByRole('article').first().waitFor()
  mark('t6_revisit_restored')
  const follow = page.getByRole('button', { name: '检查新文献' })
  await follow.click()
  await page.waitForFunction(() => document.body.innerText.includes('检查完成') || document.body.innerText.includes('检索未成功'), null, { timeout: 30000 })
  mark('t7_followup_done')

  const durations = {
    sample_leg_total_ms: T.t4_evidence_closed - T.t0_start,
    sample_leg_interaction_ms: T.t4_evidence_closed - T.t1_loaded,
    sample_open_to_papers_ms: T.t2_sample_papers - T.t1_loaded,
    evidence_open_close_ms: T.t4_evidence_closed - T.t2_sample_papers,
    revisit_restore_ms: T.t6_revisit_restored - T.t5_live_search_done,
    followup_ms: T.t7_followup_done - T.t6_revisit_restored,
    real_select_ms: T.t5b_selected - T.t5_live_search_done,
    real_compare_ms: T.t5c_compare_done - T.t5b_selected,
    real_evidence_ms: T.t5d_evidence_open - T.t5c_compare_done,
    real_citations_ms: T.t5e_citations_done - T.t5d_evidence_open,
    real_leg_total_ms: T.t5e_citations_done - T.t5_live_search_done,
  }
  const evidence = { base: BASE, stamp, operator: 'agent-headed-real-window (NOT human stopwatch)', marks: T, durations }
  await writeFile(join(out, 'timing.json'), JSON.stringify(evidence, null, 2))
  console.log('TIMING', JSON.stringify(durations))
  console.log('EVIDENCE_DIR', out)
} finally {
  await browser.close()
}