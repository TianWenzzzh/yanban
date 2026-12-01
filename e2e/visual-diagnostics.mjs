import { readFile } from 'node:fs/promises'
import { dirname, join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

import { DEFAULT_COLUMNS } from '../functions/core/project.ts'
import { matrixCacheKey, validateMatrixPayload } from '../functions/core/matrix.ts'
import { paperKey } from '../functions/core/paper.ts'
import { activateTool, assert, capture, captureElement, isDirectRun, openLibraryDetails, withHarness, writeEvidence } from './harness.mjs'

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..')
const outputDir = resolve(root, 'artifacts', process.env.VISUAL_DIAGNOSTICS || '2026-11-24-visual-diagnostics')
const searchRoute = /\/functions\/v1\/app\/search(?:\?.*)?$/
const compareRoute = /\/functions\/v1\/app\/compare(?:\?.*)?$/
const papers = [
  {
    id: 'visual-a', title: 'Tree of Thoughts with Audited Evidence',
    abstract: 'We search over reasoning branches and keep the promising ones; the reported success rate rises by 15 points on Game of 24.',
    authors: ['A. Author'], year: 2023, doi: null, url: 'https://example.test/visual-a', source: 'arxiv', status: 'unread', exclusionReason: '',
  },
  {
    id: 'visual-b', title: 'Verbal Feedback for Language Agents',
    abstract: 'Agents store reflections in episodic memory and retry; the pass rate reaches 91 percent on HumanEval.',
    authors: ['B. Author'], year: 2023, doi: null, url: 'https://example.test/visual-b', source: 'crossref', status: 'unread', exclusionReason: '',
  },
  {
    id: 'visual-c', title: 'Toolformer and Self-Supervised API Learning',
    abstract: 'A model learns to call APIs from self-supervised demonstrations and reports an accuracy of 71 percent.',
    authors: ['C. Author'], year: 2023, doi: null, url: 'https://example.test/visual-c', source: 'arxiv', status: 'unread', exclusionReason: '',
  },
]

function response(body) {
  return { status: 200, contentType: 'application/json; charset=utf-8', body: JSON.stringify(body) }
}

async function sampleSeed() {
  const snapshot = JSON.parse(await readFile(join(root, 'src/demo/papers.json'), 'utf8'))
  const payload = JSON.parse(await readFile(join(root, 'src/demo/sample-matrix.json'), 'utf8'))
  const seeded = snapshot.papers.map(paper => ({ ...paper, key: paperKey(paper), source: 'sample', status: 'unread', exclusionReason: '' }))
  const matrix = validateMatrixPayload(payload, seeded, DEFAULT_COLUMNS)
  return JSON.stringify([{
    schemaVersion: 1, id: 'sample-reasoning-and-tools', title: '冻结示例：推理、反思与工具使用',
    query: 'reasoning agents and tool use', mode: 'sample', papers: seeded, seenKeys: seeded.map(paper => paper.key), columns: DEFAULT_COLUMNS,
    matrixCache: { [matrixCacheKey(seeded, DEFAULT_COLUMNS)]: matrix },
    createdAt: snapshot.fetchedAt, updatedAt: snapshot.fetchedAt, lastCheckedAt: null, lastCheckFailedSources: [],
  }])
}

async function newPage(browser, harness, { seed, viewport = { width: 1440, height: 900 } } = {}) {
  const context = await browser.newContext({ viewport, locale: 'zh-CN' })
  context.setDefaultTimeout(8000)
  if (seed) await context.addInitScript({ content: `localStorage.setItem('yanban.projects.v1', ${JSON.stringify(seed)})` })
  await context.route('**/*', route => {
    const url = new URL(route.request().url())
    if (url.hostname === '127.0.0.1' && String(url.port) === String(harness.port)) return route.continue()
    return route.abort('blockedbyclient')
  })
  await context.route(searchRoute, route => route.fulfill(response({ papers, failedSources: [] })))
  await context.route(compareRoute, async route => {
    const body = JSON.parse(route.request().postData() ?? '{}')
    const compareIndex = context.compareDiagnosticIndex ?? 0
    context.compareDiagnosticIndex = compareIndex + 1
    const rows = body.papers.map((paper, index) => ({
      id: paper.id, title: paper.title,
      cells: Object.fromEntries(body.columns.map(column => [column.key,
        index === 0 && column.key === 'method'
          ? { value: compareIndex === 0 ? '推理分支搜索：Game of 24 上的 15 点' : '在推理分支上搜索并保留有希望的分支', evidence: 'We search over reasoning branches and keep the promising ones; the reported success rate rises by 15 points on Game of 24.' }
          : { value: '未知', evidence: '' }])),
    }))
    const total = rows.length * body.columns.length
    await route.fulfill(response({ requestId: body.requestId, matrix: { columns: body.columns, rows, filled: 1, total, unknown: total - 1 }, quotaRemaining: 58 }))
  })
  const page = await context.newPage()
  await page.goto(harness.baseUrl)
  return { context, page }
}

const rect = locator => locator.evaluate(element => {
  const r = element.getBoundingClientRect()
  return { x: r.x, y: r.y, width: r.width, height: r.height, right: r.right, bottom: r.bottom }
})
const overlap = (a, b) => ({ width: Math.max(0, Math.min(a.right, b.right) - Math.max(a.x, b.x)), height: Math.max(0, Math.min(a.bottom, b.bottom) - Math.max(a.y, b.y)) })

async function drawerProbe(browser, harness, seed) {
  const { context, page } = await newPage(browser, harness, { seed, viewport: { width: 390, height: 844 } })
  try {
    await page.getByRole('button', { name: '展开工具：切换课题工具栏' }).click()
    await page.waitForFunction(() => document.querySelector('.shell__tools')?.getAttribute('data-open') === 'true')
    await activateTool(page, 'matrix')
    await page.locator('.matrix__table').waitFor()
    await page.getByRole('button', { name: /^查看证据：《/ }).first().click()
    const drawer = page.getByRole('dialog', { name: '证据原文' })
    await drawer.waitFor()
    const measure = () => page.evaluate(() => {
      const dialog = document.querySelector('.drawer')
      const header = dialog.querySelector('.drawer__head').getBoundingClientRect()
      const close = dialog.querySelector('.drawer__head button').getBoundingClientRect()
      const audit = dialog.querySelector('.drawer__audit').getBoundingClientRect()
      const tools = dialog.querySelector('.drawer__tools').getBoundingClientRect()
      const box = dialog.getBoundingClientRect()
      return {
        clientHeight: dialog.clientHeight, scrollHeight: dialog.scrollHeight, scrollTop: dialog.scrollTop,
        overflowY: getComputedStyle(dialog).overflowY,
        header: { top: header.top, bottom: header.bottom }, close: { top: close.top, bottom: close.bottom },
        audit: { top: audit.top, bottom: audit.bottom }, tools: { top: tools.top, bottom: tools.bottom },
        viewport: { top: box.top, bottom: box.bottom },
      }
    })
    const top = await measure()
    await drawer.evaluate(element => { element.scrollTop = element.scrollHeight })
    const bottom = await measure()
    await drawer.evaluate(element => { element.scrollTop = 0 })
    await page.locator('.drawer__audit').scrollIntoViewIfNeeded()
    const audit = await measure()
    await capture(page, join(outputDir, 'D4-drawer-audit-390.png'))
    await drawer.evaluate(element => { element.scrollTop = 0 })
    await capture(page, join(outputDir, 'D1-drawer-top-390.png'))
    return {
      top, bottom, audit,
      bottomToolsReachable: bottom.tools.top >= bottom.viewport.top && bottom.tools.bottom <= bottom.viewport.bottom + 0.5,
      auditVisible: audit.audit.top >= audit.viewport.top && audit.audit.bottom <= audit.viewport.bottom + 0.5,
      headerVisibleAtAudit: audit.header.bottom > audit.viewport.top && audit.header.top < audit.viewport.bottom,
    }
  } finally { await context.close() }
}

async function selectPapers(page) {
  const region = page.getByRole('region', { name: '比较矩阵' })
  for (const paper of papers) {
    const checkbox = region.getByRole('checkbox', { name: paper.title })
    const deadline = Date.now() + 8000
    while (!(await checkbox.isChecked().catch(() => false))) {
      if (Date.now() > deadline) throw new Error(`selection did not stick for ${paper.id}`)
      if (await checkbox.isEnabled().catch(() => false)) await checkbox.click({ timeout: 1500 }).catch(() => undefined)
      await page.waitForTimeout(60)
    }
  }
  return region
}

async function toastProbe(browser, harness) {
  const { context, page } = await newPage(browser, harness)
  try {
    await page.fill('#topic-query', 'reasoning agents')
    await page.getByRole('button', { name: '发送', exact: true }).click()
    await openLibraryDetails(page)
    await page.locator('.paper__title a').first().waitFor()
    await activateTool(page, 'matrix')
    const region = await selectPapers(page)
    await region.getByRole('button', { name: '开始比较', exact: true }).click()
    await region.getByRole('button', { name: '确认发送并比较' }).click()
    await region.getByRole('status').filter({ hasText: '本次比较完成' }).waitFor()
    await activateTool(page, 'trace')
    if (await page.locator('.trace__toggle').getAttribute('aria-expanded') !== 'true') await page.locator('.trace__toggle').click()
    const download = page.waitForEvent('download')
    await page.keyboard.press('Control+e')
    await download
    await activateTool(page, 'matrix')
    const secondPaper = region.getByRole('checkbox', { name: papers[0].title })
    await secondPaper.uncheck()
    await region.getByRole('table').waitFor({ state: 'hidden' })
    await region.getByRole('button', { name: '开始比较', exact: true }).click()
    const secondNotice = region.getByRole('alertdialog').getByRole('button', { name: '确认发送并比较' })
    await secondNotice.waitFor({ state: 'visible', timeout: 3000 }).catch(() => undefined)
    if (await secondNotice.isVisible().catch(() => false)) await secondNotice.click()
    await region.getByRole('status').filter({ hasText: '本次比较完成' }).waitFor()
    await page.locator('#topic-query').focus()
    await page.keyboard.press('Control+j')
    await activateTool(page, 'trace')
    await page.locator('.trace').getByText('复查完成').waitFor()
    await page.setViewportSize({ width: 390, height: 844 })
    await page.getByRole('button', { name: '展开工具：切换课题工具栏' }).click()
    await page.waitForFunction(() => document.querySelector('.shell__tools')?.getAttribute('data-open') === 'true')
    const toast = page.locator('.toasts')
    await toast.waitFor()
    const trace = page.locator('.trace')
    await trace.scrollIntoViewIfNeeded()
    const items = trace.locator('.trace__item')
    const last = items.last()
    const before = { toast: await rect(toast), last: await rect(last), trace: await rect(trace), text: await last.innerText() }
    await trace.evaluate(element => { element.scrollTop = element.scrollHeight })
    const after = { toast: await rect(toast), last: await rect(last), trace: await rect(trace), scrollTop: await trace.evaluate(element => element.scrollTop) }
    await captureElement(page, trace, join(outputDir, 'D2-toast-trace-390.png'))
    return { before: { ...before, overlap: overlap(before.toast, before.last) }, after: { ...after, overlap: overlap(after.toast, after.last) } }
  } finally { await context.close() }
}

async function emptyProbe(browser, harness) {
  const { context, page } = await newPage(browser, harness)
  try {
    await page.locator('#topic-query').waitFor()
    // The library empty state now lives inside the Agent answer after an empty search; the
    // pre-search page renders no thread at all. One routed empty search surfaces it.
    await page.route(searchRoute, route => route.fulfill(response({ papers: [], failedSources: [] })))
    await page.fill('#topic-query', 'empty state probe')
    await page.getByRole('button', { name: '发送', exact: true }).click()
    await openLibraryDetails(page)
    const empty = page.locator('.empty-state')
    await empty.scrollIntoViewIfNeeded()
    await page.waitForFunction(() => {
      const node = document.querySelector('.empty-state')
      return node !== null && getComputedStyle(node).opacity === '1'
    })
    const result = {
      text: await empty.innerText(), rect: await rect(empty), opacity: await empty.evaluate(element => getComputedStyle(element).opacity),
      cta: await empty.getByRole('button', { name: '从文献库空态打开示例课题' }).count(),
      searchRequests: await page.evaluate(() => performance.getEntriesByType('resource').filter(entry => entry.name.includes('/search')).length),
    }
    await captureElement(page, empty, join(outputDir, 'D3-empty-state.png'))
    await page.setViewportSize({ width: 390, height: 844 })
    const capsule = page.getByRole('button', { name: '试检索：phishing detection TLS' })
    await capsule.scrollIntoViewIfNeeded()
    result.capsuleGeometry = await capsule.evaluate(element => {
      const box = element.getBoundingClientRect()
      const range = document.createRange()
      range.selectNodeContents(element)
      const text = range.getBoundingClientRect()
      return { button: box.toJSON(), text: text.toJSON(), textFits: text.left >= box.left - 0.5 && text.right <= box.right + 0.5 }
    })
    await captureElement(page, capsule, join(outputDir, 'D3-mobile-capsule.png'))
    return result
  } finally { await context.close() }
}

async function matrixProbe(browser, harness, seed) {
  const { context, page } = await newPage(browser, harness, { seed, viewport: { width: 390, height: 844 } })
  try {
    await page.getByRole('button', { name: '展开工具：切换课题工具栏' }).click()
    await page.waitForFunction(() => document.querySelector('.shell__tools')?.getAttribute('data-open') === 'true')
    await activateTool(page, 'matrix')
    const table = page.locator('.matrix__table')
    await table.waitFor()
    await table.scrollIntoViewIfNeeded()
    const scroll = page.locator('.matrix__scroll')
    const start = await page.evaluate(() => {
      const container = document.querySelector('.matrix__scroll')
      const last = container.querySelector('thead th:last-child').getBoundingClientRect()
      const box = container.getBoundingClientRect()
      return { clientWidth: container.clientWidth, scrollWidth: container.scrollWidth, scrollLeft: container.scrollLeft, lastRight: last.right, viewportRight: box.right }
    })
    await scroll.evaluate(element => { element.scrollLeft = element.scrollWidth })
    const end = await page.evaluate(() => {
      const container = document.querySelector('.matrix__scroll')
      const last = container.querySelector('thead th:last-child').getBoundingClientRect()
      const box = container.getBoundingClientRect()
      return { scrollLeft: container.scrollLeft, lastLeft: last.left, lastRight: last.right, viewportLeft: box.left, viewportRight: box.right }
    })
    await activateTool(page, 'contrast')
    const contrast = page.locator('.contrast')
    await contrast.scrollIntoViewIfNeeded()
    const contrastGeometry = await contrast.evaluate(element => ({
      clientWidth: element.clientWidth, scrollWidth: element.scrollWidth,
      grid: getComputedStyle(element.querySelector('.contrast__cols')).gridTemplateColumns,
      rect: element.getBoundingClientRect().toJSON(),
    }))
    await capture(page, join(outputDir, 'D5-matrix-and-contrast-390.png'), { fullPage: true })
    return { start, end, lastColumnFullyReachable: end.lastLeft >= end.viewportLeft - 0.5 && end.lastRight <= end.viewportRight + 0.5, contrastGeometry }
  } finally { await context.close() }
}

async function evidenceTextProbe(browser, harness) {
  const { context, page } = await newPage(browser, harness)
  try {
    await page.fill('#topic-query', 'reasoning agents')
    await page.getByRole('button', { name: '发送', exact: true }).click()
    await openLibraryDetails(page)
    await page.locator('.paper__title a').first().waitFor()
    await activateTool(page, 'matrix')
    const region = await selectPapers(page)
    await region.getByRole('button', { name: '开始比较', exact: true }).click()
    await region.getByRole('button', { name: '确认发送并比较' }).click()
    await region.getByRole('status').filter({ hasText: '本次比较完成' }).waitFor()
    const expected = '推理分支搜索：Game of 24 上的 15 点'
    const evidence = 'We search over reasoning branches and keep the promising ones; the reported success rate rises by 15 points on Game of 24.'
    const cell = region.locator('.matrix__cell').filter({ hasText: expected })
    const cellText = (await cell.innerText()).trim()
    const ariaLabel = await cell.getAttribute('aria-label')
    await cell.click()
    const drawer = page.getByRole('dialog', { name: '证据原文' })
    await drawer.waitFor()
    const result = { cellText, ariaLabel, mark: (await drawer.locator('mark').innerText()).trim() }
    await captureElement(page, drawer, join(outputDir, 'D7-evidence-text.png'))
    return result
  } finally { await context.close() }
}

async function run(browser, harness) {
  const seed = await sampleSeed()
  const report = {
    D1: await drawerProbe(browser, harness, seed),
    D2: await toastProbe(browser, harness),
    D3: await emptyProbe(browser, harness),
    D5: await matrixProbe(browser, harness, seed),
    D7: await evidenceTextProbe(browser, harness),
    limits: 'DOM geometry does not prove visual quality; screenshots require separate Read review. No real model or external source was called.',
  }
  assert(report.D1.bottomToolsReachable && report.D1.auditVisible, 'mobile drawer must expose audit and bottom tools')
  assert(report.D2.before.overlap.height <= 0.5 && report.D2.after.overlap.height <= 0.5, 'mobile toast overlaps the trace')
  assert(report.D3.opacity === '1' && report.D3.cta === 1 && report.D3.searchRequests === 1, 'empty state did not settle from the single routed empty search')
  assert(report.D3.capsuleGeometry.textFits, 'mobile search capsule clips its text')
  assert(report.D5.lastColumnFullyReachable, 'last matrix column is not fully reachable')
  assert(report.D7.cellText === '推理分支搜索：Game of 24 上的 15 点', 'matrix cell changed the expected text')
  assert(report.D7.ariaLabel?.endsWith(report.D7.cellText), 'matrix accessible name changed the expected text')
  assert(report.D7.mark === 'We search over reasoning branches and keep the promising ones; the reported success rate rises by 15 points on Game of 24.', 'evidence highlight changed the verbatim span')
  await writeEvidence('visual-diagnostics.json', report, outputDir)
  console.log(JSON.stringify(report, null, 2))
}

if (isDirectRun(import.meta.url)) await withHarness(run, { outputDir })
