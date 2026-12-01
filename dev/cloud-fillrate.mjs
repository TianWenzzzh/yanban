/**
 * Live fill-rate sampling for the deployed compare prompt (2 rounds, same 2 real papers).
 * Run: HEADED=1 node dev/cloud-fillrate.mjs   (or via host node REPL child_process)
 */
import { existsSync } from 'node:fs'
import { mkdir, writeFile } from 'node:fs/promises'
import { join, resolve, dirname } from 'node:path'
import { fileURLToPath } from 'node:url'
import { chromium } from 'playwright-core'
import { captureCompareRound, pickComparePapers } from './rehearsal-flow.mjs'
import { openLibraryDetails, openToolCards } from '../e2e/harness.mjs'

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..')
const BASE = 'https://yanban-studyhack-4yv4jmtng37.qoder.zone'
const QUERY = 'reasoning agents and tool use'
const EDGE = [
  'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',
  'C:/Program Files/Microsoft/Edge/Application/msedge.exe',
].find(p => existsSync(p))
const stamp = new Date().toISOString().replace(/[-:]/g, '').replace(/\.\d+Z/, 'Z')
const roundCount = Number(process.env.ROUNDS ?? 2)
if (!Number.isInteger(roundCount) || roundCount < 1 || roundCount > 2) throw new Error('ROUNDS must be 1 or 2')
const out = join(root, 'artifacts', `g1-arm-b-r2-${stamp}`)
await mkdir(out, { recursive: true })

const evidence = {
  base: BASE,
  stamp,
  query: QUERY,
  headed: process.env.HEADED === '1',
  rounds: [],
  functionCalls: [],
  console: [],
  failedRequests: [],
}
let browser
try {
  browser = await chromium.launch({ headless: process.env.HEADED !== '1', executablePath: EDGE })
  const context = await browser.newContext({ viewport: { width: 1440, height: 900 }, locale: 'zh-CN' })
  const page = await context.newPage()
  page.setDefaultTimeout(30000)
  page.on('console', message => evidence.console.push({ type: message.type(), text: message.text() }))
  page.on('requestfailed', request => evidence.failedRequests.push({ url: request.url(), error: request.failure()?.errorText }))

  const healthResponse = await context.request.get(BASE + '/functions/v1/app/health')
  const health = await healthResponse.json().catch(() => null)
  evidence.health = { status: healthResponse.status(), body: health }
  if (healthResponse.status() !== 200 || health?.compareKey !== 'present') throw new Error('compare Secret presence check failed')

  await page.goto(BASE, { waitUntil: 'domcontentloaded', timeout: 60000 })
  await page.getByRole('heading', { level: 1 }).waitFor()
  await openToolCards(page)
  await page.getByRole('textbox', { name: '课题关键词' }).fill(QUERY)
  const searchPending = page.waitForResponse(
    response => response.url().includes('/functions/v1/app/search') && response.request().method() === 'GET',
    { timeout: 75000 },
  )
  searchPending.catch(() => {})
  await page.getByRole('button', { name: '发送', exact: true }).click()
  await openLibraryDetails(page)
  const searchResponse = await searchPending
  const search = await searchResponse.json().catch(() => null)
  evidence.search = { status: searchResponse.status(), body: search }
  if (searchResponse.status() !== 200 || !Array.isArray(search?.papers)) throw new Error('search response failed')
  await page.getByRole('article').first().waitFor({ timeout: 75000 })

  const region = page.getByRole('region', { name: '比较矩阵' })
  evidence.picked = await pickComparePapers(region, 2)
  evidence.emptyAbstracts = search.papers.filter(paper => !paper.abstract?.trim()).length

  for (let round = 1; round <= roundCount; round++) {
    const result = await captureCompareRound(page, region, round)
    const { filled, total, unknown } = result.matrix
    if (![filled, total, unknown].every(Number.isInteger)) throw new Error(`round ${round} missing filled/total/unknown`)
    const record = { ...result, filled, total, unknown }
    evidence.rounds.push(record)
    evidence.functionCalls.push({
      kind: 'compare',
      round,
      startedAt: result.startedAt,
      finishedAt: result.finishedAt,
      status: result.status,
      requestId: result.requestId,
    })
    await page.screenshot({ path: join(out, `round-${round}.png`) })
    console.log('ROUND', round, JSON.stringify({ requestId: result.requestId, filled, total, unknown, receipts: result.receipts, startedAt: result.startedAt, finishedAt: result.finishedAt }))
    if (round < 2) await page.waitForTimeout(1500)
  }

  evidence.ok = true
  evidence.calls = { compareRequests: evidence.rounds.length, modelCalls: null, modelCallSource: 'cloud function logs' }
  await writeFile(join(out, 'fillrate.json'), JSON.stringify(evidence, null, 2))
  console.log('EVIDENCE_DIR', out)
} catch (error) {
  evidence.ok = false
  evidence.error = { name: error?.name ?? 'Error', message: error?.message ?? String(error) }
  evidence.calls = { compareRequests: evidence.rounds.length, modelCalls: null, modelCallSource: 'cloud function logs' }
  await writeFile(join(out, 'fillrate.json'), JSON.stringify(evidence, null, 2))
  console.log('EVIDENCE_DIR', out)
  throw error
} finally {
  await browser?.close()
}
