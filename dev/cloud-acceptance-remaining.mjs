import { existsSync } from 'node:fs'
import { mkdir, readFile, writeFile } from 'node:fs/promises'
import { join, resolve, dirname } from 'node:path'
import { fileURLToPath } from 'node:url'
import { chromium } from 'playwright-core'
import { activateTool, createProject, openExportCenter, openLibraryDetails, waitForEntranceAnimations } from '../e2e/harness.mjs'

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..')
const BASE = 'https://yanban-studyhack-4yv4jmtng37.qoder.zone'
const EDGE = [
  'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',
  'C:/Program Files/Microsoft/Edge/Application/msedge.exe',
].find(p => existsSync(p))
if (!EDGE) throw new Error('no local Edge executable')
const stamp = new Date().toISOString().replace(/[-:]/g, '').replace(/\.\d{3}Z$/, 'Z')
const out = join(root, 'artifacts', 'cloud', stamp)
await mkdir(out, { recursive: true })
const browser = await chromium.launch({ headless: process.env.HEADED !== '1', executablePath: EDGE })
const context = await browser.newContext({ viewport: { width: 1440, height: 900 }, locale: 'zh-CN', acceptDownloads: true })
const page = await context.newPage()
page.setDefaultTimeout(20000)
const evidence = { base: BASE, stamp, steps: [], console: [], requestFailures: [], functionCalls: [] }
page.on('requestfailed', request => evidence.requestFailures.push({ url: request.url(), error: request.failure()?.errorText ?? 'unknown' }))
page.on('pageerror', error => evidence.console.push({ type: 'pageerror', text: String(error) }))
page.on('console', message => { if (['error', 'warning'].includes(message.type())) evidence.console.push({ type: message.type(), text: message.text() }) })
page.on('response', async response => {
  if (!response.url().includes('/functions/v1/')) return
  let body = null
  try { body = await response.json() } catch { /* non-JSON */ }
  evidence.functionCalls.push({ url: response.url(), status: response.status(), body })
})
const step = (name, data) => { evidence.steps.push({ name, ...data }); console.log('STEP', name, JSON.stringify(data).slice(0, 500)) }
const shot = name => page.screenshot({ path: join(out, name + '.png') })
const matrixRegion = () => page.getByRole('region', { name: '比较矩阵' })
const downloadText = async label => {
  const [download] = await Promise.all([page.waitForEvent('download'), page.getByRole('button', { name: label, exact: true }).click()])
  return { filename: download.suggestedFilename(), text: await readFile(await download.path(), 'utf8') }
}

try {
  await page.goto(BASE, { waitUntil: 'domcontentloaded', timeout: 60000 })
  await page.getByRole('heading', { level: 1 }).waitFor()
  await waitForEntranceAnimations(page)
  await createProject(page)
  await page.getByRole('textbox', { name: '课题关键词' }).fill('reasoning agents and tool use')
  await page.getByRole('button', { name: '发送', exact: true }).click()
  await openLibraryDetails(page)
  await page.waitForTimeout(20000)
  const articles = await page.getByRole('article').count()
  const alerts = await page.getByRole('alert').allInnerTexts()
  if (articles < 2 || alerts.length > 0) throw new Error(`live search failed: articles=${articles}, alerts=${JSON.stringify(alerts)}`)
  step('live-search', { articles, alerts })

  await activateTool(page, 'matrix')
  const boxes = matrixRegion().getByRole('checkbox')
  let picked = 0
  for (let i = 0; i < await boxes.count() && picked < 4; i++) {
    const box = boxes.nth(i)
    if (!(await box.isEnabled())) continue
    for (let attempt = 0; attempt < 3; attempt++) {
      await box.click()
      if (await box.isChecked()) break
      await page.waitForTimeout(200)
    }
    if (await box.isChecked()) picked++
  }
  if (picked < 2) throw new Error(`only ${picked} comparable papers selected`)
  await page.getByRole('button', { name: '开始比较', exact: true }).click()
  const notice = matrixRegion().getByRole('alertdialog')
  if (await notice.count() > 0) await notice.getByRole('button', { name: '确认发送并比较' }).click()
  await page.waitForTimeout(50000)
  const matrixStatus = (await matrixRegion().getByRole('status').allInnerTexts()).join('\n')
  const matrixAlerts = await matrixRegion().getByRole('alert').allInnerTexts()
  if (matrixAlerts.length > 0 || !/未知/.test(matrixStatus)) throw new Error(`compare failed: ${JSON.stringify({ matrixStatus, matrixAlerts })}`)
  await shot('20-live-compare')
  step('live-compare', { picked, matrixStatus, matrixAlerts })

  await openExportCenter(page)
  const csv = await downloadText('导出比较矩阵 CSV')
  const pkg = await downloadText('导出项目包 JSON')
  await writeFile(join(out, 'real-matrix.csv'), csv.text, 'utf8')
  await writeFile(join(out, 'real-project-package.json'), pkg.text, 'utf8')
  const parsedPackage = JSON.parse(pkg.text)
  const matrix = Object.values(parsedPackage.payload?.project?.matrixCache ?? {})[0]
  if (!csv.filename.endsWith('.csv') || !pkg.filename.endsWith('-package.json')) throw new Error('unexpected export filenames')
  if (parsedPackage.kind !== 'yanban-project-package' || typeof parsedPackage.sha256 !== 'string' || !matrix) throw new Error('project package lacks hashed matrix')
  const unknownInMatrix = matrix.rows.flatMap(row => Object.values(row.cells)).filter(cell => cell.value === '未知').length
  const unknownInCsv = (csv.text.match(/未知/g) ?? []).length
  if (unknownInCsv !== unknownInMatrix || unknownInMatrix < 1) throw new Error(`export unknown mismatch: csv=${unknownInCsv}, matrix=${unknownInMatrix}`)
  if (!csv.text.includes('论文') || csv.text.trim().split(/\r?\n/).length !== matrix.rows.length + 1) throw new Error('matrix CSV row coverage mismatch')
  await shot('21-real-export')
  step('real-result-export', { csvFilename: csv.filename, packageFilename: pkg.filename, rows: matrix.rows.length, unknownInMatrix, unknownInCsv, packageSha256: parsedPackage.sha256 })
  await page.getByRole('button', { name: '返回工作台', exact: true }).click()
  await page.locator('.composer').waitFor()

  await openLibraryDetails(page)
  const firstArticle = page.getByRole('article').first()
  const excludedTitle = await firstArticle.locator('.paper__title a').innerText()
  await firstArticle.getByRole('combobox').selectOption('excluded')
  await firstArticle.getByRole('textbox', { name: new RegExp(`排除理由.*${excludedTitle.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}`) }).fill('公网验收：排除后追新')
  await firstArticle.getByRole('button', { name: '保存排除理由', exact: true }).click()
  await shot('22-excluded-paper')

  await activateTool(page, 'followup')
  const follow = page.getByRole('region', { name: '追新' })
  await follow.getByRole('button', { name: '检查新文献', exact: true }).click()
  await page.waitForTimeout(20000)
  const followStatus = await follow.getByRole('status').allInnerTexts()
  const diff = await follow.locator('[aria-label="追新分组"]').innerText()
  const freshTitles = await follow.getByRole('list', { name: '新文献列表' }).getByRole('link').allInnerTexts()
  const sourceDisclosure = await follow.locator('.follow-up__sources').allInnerTexts()
  if (!/已排除 [1-9]\d*/.test(diff) || freshTitles.includes(excludedTitle)) throw new Error(`exclusion/retrieval check failed: ${JSON.stringify({ excludedTitle, diff, freshTitles })}`)
  await shot('23-followup-after-exclusion')
  step('exclusion-then-retrieval', { excludedTitle, followStatus, diff, freshCount: freshTitles.length, excludedNotFresh: !freshTitles.includes(excludedTitle), sourceDisclosure })
  if (evidence.console.length > 0 || evidence.requestFailures.length > 0) throw new Error(`browser diagnostics not clean: ${JSON.stringify({ console: evidence.console, requestFailures: evidence.requestFailures })}`)
  await writeFile(join(out, 'evidence.json'), JSON.stringify(evidence, null, 2))
  console.log('EVIDENCE_DIR', out)
  console.log('REMAINING_PUBLIC_ACCEPTANCE_PASS')
} catch (error) {
  evidence.error = String(error && error.stack || error)
  await writeFile(join(out, 'evidence.json'), JSON.stringify(evidence, null, 2))
  console.log('EVIDENCE_DIR', out)
  console.log('REMAINING_PUBLIC_ACCEPTANCE_ERROR', evidence.error)
  process.exitCode = 1
} finally {
  await browser.close()
}
