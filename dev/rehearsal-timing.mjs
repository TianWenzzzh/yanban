/**
 * Roadshow rehearsal timing harness (T18 / B3): run the three product main flows N times against a
 * real site and measure the SCREEN-FLOW wall clock of each step.
 *
 * Scope and honesty (read before quoting any number):
 *  - This measures the automated screen flow, NOT the human narrated talk. A human roadshow adds
 *    narration time on top; the recorded durations are therefore a LOWER BOUND on stage time.
 *  - The live compare consumes the site's public daily compare quota (1 compare per iteration).
 *  - It never logs prompts, keys, paper titles or evidence text: only durations, counts and status.
 *
 * Pre-registered criteria (written BEFORE the first run; changing them afterwards invalidates the run):
 *  C1 sample flow  : F1 total <= 30_000 ms
 *  C2 real flow    : F2 total <= 180_000 ms
 *  C3 roadshow len : F1+F2+F3 total <= 190_000 ms (3 min +/- 10 s)
 *  C4 stability    : all N iterations satisfy C1..C3 (no iteration may be dropped to reach a pass)
 *  C5 hygiene      : 0 console errors and 0 failed requests per iteration, including the F3 revisit page
 *  C6 restoration  : the comparison matrix is restored from this browser's local state on F3
 *  A run that misses any criterion is reported as MISS, with the readings; it is never averaged away.
 *
 * Usage: node dev/rehearsal-timing.mjs [baseUrl] [iterations]
 *        default baseUrl = the public site, iterations = 3
 */
import { chromium } from 'playwright-core'
import { existsSync, mkdirSync, readFileSync, statSync, writeFileSync } from 'node:fs'
import { join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import { pickComparePapers, readCompareSelectionDiagnostics, rehearsalIterationPassed, verifyPublicReleaseIdentity, waitUntilEnabled } from './rehearsal-flow.mjs'
import { activateTool, openExportCenter, openLibraryDetails, openToolCards } from '../e2e/harness.mjs'

const CRITERIA = {
  C1_sampleFlowMaxMs: 30_000,
  C2_realFlowMaxMs: 180_000,
  C3_roadshowTotalMaxMs: 190_000,
  C4_allIterationsPass: true,
  C5_consoleErrors: 0,
  C5_failedRequests: 0,
  C6_restoredFromLocal: true,
}

const root = resolve(fileURLToPath(new URL('..', import.meta.url)))
const base = (process.argv[2] || 'https://yanban-studyhack-4yv4jmtng37.qoder.zone/').replace(/\/*$/, '/')
const iterations = Number(process.argv[3] || 3)
const stamp = new Date().toISOString().replace(/[-:]/g, '').replace(/\.\d+Z/, 'Z')
const out = join(root, 'artifacts', `${stamp}-rehearsal`)
mkdirSync(out, { recursive: true })

const EDGE_CANDIDATES = [
  'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',
  'C:/Program Files/Microsoft/Edge/Application/msedge.exe',
]
const edge = EDGE_CANDIDATES.find(p => existsSync(p))
if (!edge) throw new Error(`no local Edge executable found; probed:\n${EDGE_CANDIDATES.join('\n')}`)

const now = () => Date.now()
const report = { base, iterations, criteria: CRITERIA, startedAt: new Date().toISOString(), runs: [] }
const releaseFingerprint = process.env.RELEASE_FINGERPRINT || 'artifacts/20261130T020200Z-deadline-release/release-fingerprint.json'
const fingerprint = JSON.parse(readFileSync(join(root, releaseFingerprint), 'utf8'))
try {
  report.releaseIdentity = await verifyPublicReleaseIdentity(base, fingerprint)
  report.releaseFingerprint = releaseFingerprint
  writeFileSync(join(out, 'release-identity.json'), JSON.stringify(report.releaseIdentity, null, 2), 'utf8')
} catch (error) {
  const failure = { status: 'FAIL', base, releaseFingerprint, error: String(error?.message || error) }
  writeFileSync(join(out, 'release-identity.json'), JSON.stringify(failure, null, 2), 'utf8')
  console.error(`RELEASE_IDENTITY_FAILED=${failure.error}`)
  process.exit(1)
}

const browser = await chromium.launch({ headless: process.env.HEADED !== '1', executablePath: edge })
try {
  for (let i = 1; i <= iterations; i++) {
    const context = await browser.newContext({ viewport: { width: 1440, height: 900 }, locale: 'zh-CN', acceptDownloads: true })
    const consoleErrors = []
    const failedRequests = []
    const page = await context.newPage()
    page.setDefaultTimeout(30000)
    page.on('console', m => { if (m.type() === 'error') consoleErrors.push(m.text().slice(0, 200)) })
    page.on('requestfailed', r => failedRequests.push({ url: r.url().slice(0, 160), error: r.failure()?.errorText }))

    const steps = []
    const mark = async (name, fn) => {
      const t0 = now()
      const value = await fn()
      const ms = now() - t0
      steps.push({ name, ms, ...(value ?? {}) })
      return value
    }
    const run = { iteration: i, consoleErrors, failedRequests }
    run.steps = steps

    try {
      await mark('open', async () => {
        await page.goto(base, { waitUntil: 'domcontentloaded', timeout: 60000 })
        await page.getByRole('heading', { level: 1 }).waitFor()
        return { h1: await page.getByRole('heading', { level: 1 }).innerText() }
      })

      // F1 sample flow: open the frozen sample and verify one non-unknown cell's evidence.
      const f1 = await mark('F1_sample', async () => {
        const t0 = now()
        const sample = page.getByRole('button', { name: '打开示例课题', exact: true }).first()
        await sample.click()
        await page.getByText('冻结示例', { exact: true }).first().waitFor({ timeout: 30000 })
        await openToolCards(page)
        const matrix = page.getByRole('region', { name: '比较矩阵' })
        const evidenceCell = matrix.getByRole('button', { name: /^查看证据：/ }).first()
        const hasEvidence = await evidenceCell.count()
        if (hasEvidence) {
          await evidenceCell.click()
          const drawer = page.getByRole('dialog', { name: '证据原文' })
          await drawer.waitFor({ timeout: 15000 })
          const quote = (await drawer.locator('mark').innerText()).trim()
          await page.getByRole('button', { name: '关闭证据' }).click()
          return { totalMs: now() - t0, evidenceCells: hasEvidence, quoteChars: quote.length }
        }
        return { totalMs: now() - t0, evidenceCells: 0, quoteChars: 0 }
      })

      // F2 real flow: search -> pick two papers -> compare -> evidence drawer -> export.
      const f2 = await mark('F2_real', async () => {
        const t0 = now()
        const detail = { compareStatus: null, filled: null, total: null, exportBytes: null }
        await page.getByRole('textbox', { name: '课题关键词' }).fill('reasoning agents and tool use')
        const searchPending = page.waitForResponse(r => r.url().includes('/functions/v1/app/search') && r.request().method() === 'GET', { timeout: 60000 })
        searchPending.catch(() => {})
        await page.getByRole('button', { name: '发送', exact: true }).click()
        await openLibraryDetails(page)
        const searchResponse = await searchPending
        await page.getByRole('article').first().waitFor()
        detail.papers = await page.getByRole('article').count()
        detail.searchStatus = searchResponse.status()

        const matrix = page.getByRole('region', { name: '比较矩阵' })
        await activateTool(page, 'matrix')
        const compareButton = matrix.getByRole('button', { name: '开始比较', exact: true })
        try {
          detail.picked = await pickComparePapers(matrix, 2)
          detail.selectionDiagnostics = await readCompareSelectionDiagnostics(page)
          await waitUntilEnabled(compareButton)
        } catch (error) {
          try {
            run.selectionDiagnostics = await readCompareSelectionDiagnostics(page)
          } catch (diagnosticError) {
            run.selectionDiagnostics = { unavailable: true, error: String(diagnosticError?.message || diagnosticError) }
          }
          throw error
        }
        const comparePending = page.waitForResponse(r => r.url().includes('/functions/v1/app/compare') && r.request().method() === 'POST', { timeout: 90000 })
        comparePending.catch(() => {})
        await compareButton.click()
        const notice = matrix.getByRole('alertdialog')
        if (await notice.count()) await notice.getByRole('button', { name: '确认发送并比较' }).click()
        const compareResponse = await comparePending
        detail.compareStatus = compareResponse.status()
        await matrix.getByRole('status').filter({ hasText: '本次比较完成' }).waitFor({ timeout: 90000 })
        const receipts = await matrix.getByRole('status').allInnerTexts()
        detail.receipt = receipts.find(t => t.includes('填入')) ?? null
        const m = /填入\s*(\d+)\s*\/\s*(\d+)\s*格/.exec(detail.receipt ?? '')
        if (m) { detail.filled = Number(m[1]); detail.total = Number(m[2]) }

        const evidenceCell = matrix.getByRole('button', { name: /^查看证据：/ }).first()
        if (await evidenceCell.count()) {
          await evidenceCell.click()
          const drawer = page.getByRole('dialog', { name: '证据原文' })
          await drawer.waitFor({ timeout: 15000 })
          detail.quoteChars = (await drawer.locator('mark').innerText()).trim().length
          await page.getByRole('button', { name: '关闭证据' }).click()
        }
        await openExportCenter(page)
        const downloadPending = page.waitForEvent('download')
        await page.getByRole('button', { name: '导出课题 Markdown', exact: true }).click()
        const download = await downloadPending
        const downloadPath = join(out, `rehearsal-${i}-${download.suggestedFilename()}`)
        await download.saveAs(downloadPath)
        detail.exportBytes = existsSync(downloadPath) ? (await import('node:fs')).statSync(downloadPath).size : null
        await page.getByRole('button', { name: '返回工作台', exact: true }).click()
        return { totalMs: now() - t0, ...detail }
      })

      // F3 revisit: reopen, local state restored, manual follow-up only.
      const f3 = await mark('F3_revisit', async () => {
        const t0 = now()
        const page2 = await context.newPage()
        page2.on('console', m => { if (m.type() === 'error') consoleErrors.push(m.text().slice(0, 200)) })
        page2.on('requestfailed', r => failedRequests.push({ url: r.url().slice(0, 160), error: r.failure()?.errorText }))
        await page2.goto(base, { waitUntil: 'domcontentloaded', timeout: 60000 })
        await page2.getByRole('heading', { level: 1 }).waitFor()
        await openLibraryDetails(page2)
        await openToolCards(page2)
        await page2.getByRole('article').first().waitFor({ timeout: 20000 }).catch(() => {})
        const restored = await page2.getByRole('region', { name: '比较矩阵' }).getByRole('status').allInnerTexts()
        const followPending = page2.waitForResponse(r => r.url().includes('/functions/v1/app/search') && r.request().method() === 'GET', { timeout: 60000 })
        followPending.catch(() => {})
        await page2.getByRole('button', { name: '检查新文献' }).click()
        await followPending
        await page2.getByRole('status').filter({ hasText: '检查完成' }).waitFor({ timeout: 60000 })
        const followStatus = await page2.getByRole('status').allInnerTexts()
        await page2.close()
        return {
          totalMs: now() - t0,
          restoredFromLocal: restored.some(t => t.includes('来自本机缓存的矩阵')),
          followStatus: followStatus.find(t => t.includes('检查完成')) ?? null,
        }
      })

      const totals = {
        F1_ms: f1.totalMs,
        F2_ms: f2.totalMs,
        F3_ms: f3.totalMs,
        roadshowTotal_ms: f1.totalMs + f2.totalMs + f3.totalMs,
      }
      const checks = {
        C1: totals.F1_ms <= CRITERIA.C1_sampleFlowMaxMs,
        C2: totals.F2_ms <= CRITERIA.C2_realFlowMaxMs,
        C3: totals.roadshowTotal_ms <= CRITERIA.C3_roadshowTotalMaxMs,
        C5: consoleErrors.length === CRITERIA.C5_consoleErrors && failedRequests.length === CRITERIA.C5_failedRequests,
        C6: f3.restoredFromLocal === CRITERIA.C6_restoredFromLocal,
      }
      run.totals = totals
      run.checks = checks
      run.pass = rehearsalIterationPassed({ checks, restoredFromLocal: f3.restoredFromLocal })
      run.compare = { filled: f2.filled, total: f2.total, status: f2.compareStatus, papers: f2.papers }
      report.runs.push(run)
      console.log(`iteration ${i}: F1=${totals.F1_ms}ms F2=${totals.F2_ms}ms F3=${totals.F3_ms}ms total=${totals.roadshowTotal_ms}ms checks=${JSON.stringify(checks)}`)
    } catch (error) {
      run.error = String(error?.message || error)
      run.pass = false
      report.runs.push(run)
      console.error(`iteration ${i} failed: ${run.error}`)
    } finally {
      await context.close()
    }
  }
} finally {
  await browser.close()
}

const passed = report.runs.filter(r => r.pass).length
report.summary = {
  iterations,
  passed,
  failed: iterations - passed,
  C4_allIterationsPass: passed === iterations,
  readings: report.runs.map(r => ({ iteration: r.iteration, ...(r.totals ?? {}), pass: r.pass, error: r.error ?? null })),
}
report.finishedAt = new Date().toISOString()
writeFileSync(join(out, 'rehearsal.json'), JSON.stringify(report, null, 2), 'utf8')
const lines = [
  `# 路演彩排计时（${stamp}）`,
  '',
  `目标站点：${base}`,
  `遍数：${iterations}；通过 ${passed} / 失败 ${iterations - passed}`,
  '',
  '| 遍 | F1 示例(ms) | F2 真实(ms) | F3 复访(ms) | 合计(ms) | 判定 |',
  '|---|---|---|---|---|---|',
  ...report.runs.map(r => `| ${r.iteration} | ${r.totals?.F1_ms ?? '-'} | ${r.totals?.F2_ms ?? '-'} | ${r.totals?.F3_ms ?? '-'} | ${r.totals?.roadshowTotal_ms ?? '-'} | ${r.pass ? 'PASS' : 'FAIL'} |`),
  '',
  `判据（跑前写死）：C1 F1≤${CRITERIA.C1_sampleFlowMaxMs}ms；C2 F2≤${CRITERIA.C2_realFlowMaxMs}ms；C3 合计≤${CRITERIA.C3_roadshowTotalMaxMs}ms；C4 ${iterations} 遍全过；C5 两页 console error 0 且失败请求 0；C6 F3 本机矩阵恢复=true。`,
  '',
  '⚠️ 口径：以上为**屏流自动墙钟**，不含人工口播时间 ⇒ 是舞台时长的**下界**，不等于人工秒表计时；人工彩排仍须用户本人执行并记录。',
  '',
]
writeFileSync(join(out, 'summary.md'), lines.join('\n'), 'utf8')
console.log(`REHEARSAL_RC=${report.summary.C4_allIterationsPass ? 0 : 1} passed=${passed}/${iterations} out=${out}`)
process.exitCode = report.summary.C4_allIterationsPass ? 0 : 1
