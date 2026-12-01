import { readFile } from 'node:fs/promises'
import { Buffer } from 'node:buffer'
import { dirname, join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

import { DEFAULT_COLUMNS } from '../functions/core/project.ts'
import { matrixCacheKey, validateMatrixPayload } from '../functions/core/matrix.ts'
import { paperKey } from '../functions/core/paper.ts'

import { assert, capture, isDirectRun, withHarness, writeEvidence } from './harness.mjs'

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..')
let evidenceDir = resolve(root, 'artifacts', process.env.EXPORT_CENTER_EVIDENCE || '2026-11-28-export-center-red')

async function seedSample() {
  const papers = JSON.parse(await readFile(join(root, 'src/demo/papers.json'), 'utf8')).papers.map(paper => ({
    ...paper, key: paperKey(paper), source: 'sample', status: 'unread', exclusionReason: '',
  }))
  const matrix = validateMatrixPayload(JSON.parse(await readFile(join(root, 'src/demo/sample-matrix.json'), 'utf8')), papers, DEFAULT_COLUMNS)
  const project = {
    schemaVersion: 1, id: 'sample-reasoning-and-tools', title: '冻结示例：推理、反思与工具使用',
    query: 'reasoning agents and tool use', mode: 'sample', papers,
    seenKeys: papers.map(paper => paper.key), columns: DEFAULT_COLUMNS,
    matrixCache: { [matrixCacheKey(papers, DEFAULT_COLUMNS)]: matrix },
    createdAt: '2026-11-06T00:00:00.000Z', updatedAt: '2026-11-06T00:00:00.000Z',
    lastCheckedAt: null, lastCheckFailedSources: [],
  }
  return { content: `window.localStorage.setItem('yanban.projects.v1', ${JSON.stringify(JSON.stringify([project]))})` }
}

async function openApp(browser, harness, { seed = true, viewport = { width: 1440, height: 1000 } } = {}) {
  const context = await browser.newContext({ viewport, locale: 'zh-CN', acceptDownloads: true })
  context.setDefaultTimeout(6_000)
  const page = await context.newPage()
  const trace = { blocked: [], requestFailures: [], consoleMessages: [] }
  page.on('request', request => { if (!request.url().startsWith(harness.baseUrl)) trace.blocked.push(request.url()) })
  page.on('requestfailed', request => trace.requestFailures.push({ url: request.url(), error: request.failure()?.errorText ?? 'unknown' }))
  page.on('console', message => {
    if (message.type() === 'error' || message.type() === 'warning') trace.consoleMessages.push({ type: message.type(), text: message.text() })
  })
  page.on('pageerror', error => trace.consoleMessages.push({ type: 'pageerror', text: String(error) }))
  await context.route('**/*', route => {
    const url = new URL(route.request().url())
    if (url.hostname === '127.0.0.1' && String(url.port) === String(harness.port)) return route.continue()
    trace.blocked.push(route.request().url())
    return route.abort('blockedbyclient')
  })
  if (seed) await context.addInitScript(await seedSample())
  await page.goto(`${harness.baseUrl}/`, { waitUntil: 'domcontentloaded' })
  return { context, page, trace }
}

const entry = page => page.locator('.shell__nav').getByRole('button', { name: '导出中心', exact: true })

async function entryScenario(browser, harness) {
  const { context, page, trace } = await openApp(browser, harness)
  try {
    assert(await page.locator('.composer #export').count() === 0, 'export must no longer sit under the composer')
    assert(await page.locator('.composer').getByRole('button', { name: '导出当前文献 CSV' }).count() === 0, 'composer must not carry export buttons')
    const history = page.getByRole('region', { name: '任务记录' })
    assert(await history.count() === 1, 'history region must exist')
    assert(await entry(page).count() === 1, 'a single export entry must live in the history block')
    await entry(page).click()
    await page.waitForFunction(() => window.location.hash === '#/export')
    await page.getByRole('heading', { name: '导出中心', level: 1 }).waitFor()
    assert(await page.locator('.composer').count() === 0, 'export center must be an independent page, not the workbench composer')
    await capture(page, join(evidenceDir, 'export-center.png'))
    await writeEvidence('entry.json', { hash: await page.evaluate(() => window.location.hash), ...trace }, evidenceDir)
    return { name: 'export center: single history-block entry opens an independent page', status: 'PASS', ...trace }
  } finally { await context.close() }
}

async function optionsScenario(browser, harness) {
  const { context, page, trace } = await openApp(browser, harness)
  try {
    await entry(page).click()
    await page.getByRole('heading', { name: '导出中心', level: 1 }).waitFor()
    for (const name of ['导出当前文献 CSV', '导出 BibTeX', '导出 RIS', '导出批注 JSON', '导出项目包 JSON', '导出比较矩阵 CSV', '导出课题 Markdown', '导出写作工作稿 Markdown', '导出 LaTeX 摘要证据表']) {
      assert(await page.getByRole('button', { name, exact: true }).count() === 1, `export option missing: ${name}`)
    }
    assert(await page.getByRole('button', { name: '导出比较矩阵 CSV', exact: true }).isEnabled(), 'sample matrix must enable the matrix export')
    const [download] = await Promise.all([
      page.waitForEvent('download'),
      page.getByRole('button', { name: '导出写作工作稿 Markdown', exact: true }).click(),
    ])
    assert(download.suggestedFilename().endsWith('-writing.md'), 'writing worksheet download must keep its name')
    const path = await download.path()
    const text = await readFile(path, 'utf8')
    assert(text.includes('### 待你撰写') && text.includes('不编译'), 'downloaded worksheet must keep its human boundary')
    await page.getByRole('button', { name: '返回工作台', exact: true }).click()
    await page.waitForFunction(() => window.location.hash !== '#/export')
    await page.locator('.composer').waitFor()
    return { name: 'export center: nine selectable options, real download, back to workbench', status: 'PASS', ...trace }
  } finally { await context.close() }
}

async function emptyScenario(browser, harness) {
  const { context, page, trace } = await openApp(browser, harness, { seed: false })
  try {
    await entry(page).click()
    await page.getByRole('heading', { name: '导出中心', level: 1 }).waitFor()
    assert(await page.getByRole('button', { name: '导出比较矩阵 CSV', exact: true }).isDisabled(), 'matrix export must stay disabled without a matrix')
    assert(await page.getByRole('button', { name: '导出 LaTeX 摘要证据表', exact: true }).isDisabled(), 'TeX export must stay disabled without a matrix')
    assert(await page.getByRole('button', { name: '导出课题 Markdown', exact: true }).isEnabled(), 'project markdown must remain available')
    return { name: 'export center: honest disabled states without a matrix', status: 'PASS', ...trace }
  } finally { await context.close() }
}

async function shortcutScenario(browser, harness) {
  const { context, page, trace } = await openApp(browser, harness)
  try {
    await page.locator('.composer').waitFor()
    const [download] = await Promise.all([
      page.waitForEvent('download'),
      page.keyboard.press('Control+e'),
    ])
    assert(download.suggestedFilename().endsWith('.md'), 'Ctrl+E must still export the project markdown from the workbench')
    await page.keyboard.press('Control+k')
    await page.getByRole('dialog', { name: '命令面板' }).waitFor()
    await page.getByRole('option', { name: /导出课题 Markdown/ }).click()
    await page.waitForFunction(() => window.location.hash === '#/export')
    return { name: 'export center: Ctrl+E and palette entry still reach exports', status: 'PASS', ...trace }
  } finally { await context.close() }
}

async function mobileScenario(browser, harness) {
  const { context, page, trace } = await openApp(browser, harness, { viewport: { width: 390, height: 844 } })
  try {
    await page.getByRole('button', { name: '打开导航', exact: true }).click()
    await entry(page).click()
    await page.getByRole('heading', { name: '导出中心', level: 1 }).waitFor()
    const overflow = await page.evaluate(() => ({ width: document.documentElement.clientWidth, scrollWidth: document.documentElement.scrollWidth }))
    assert(overflow.scrollWidth === overflow.width, `export center must not overflow at 390px: ${JSON.stringify(overflow)}`)
    await capture(page, join(evidenceDir, 'export-center-mobile.png'))
    return { name: 'export center: 390px independent page without overflow', status: 'PASS', ...trace }
  } finally { await context.close() }
}

async function packageScenario(browser, harness) {
  const { context, page, trace } = await openApp(browser, harness)
  try {
    await entry(page).click()
    await page.getByRole('heading', { name: '导出中心', level: 1 }).waitFor()
    const [download] = await Promise.all([
      page.waitForEvent('download'),
      page.getByRole('button', { name: '导出项目包 JSON', exact: true }).click(),
    ])
    assert(download.suggestedFilename().endsWith('-package.json'), 'package download must keep its name')
    const text = await readFile(await download.path(), 'utf8')
    const pkg = JSON.parse(text)
    assert(pkg.kind === 'yanban-project-package' && typeof pkg.sha256 === 'string', 'package must carry kind and sha256')
    await page.evaluate(() => window.localStorage.removeItem('yanban.projects.v1'))
    const fileInput = page.locator('.export-center input[type="file"]')
    await fileInput.setInputFiles({ name: 'package.json', mimeType: 'application/json', buffer: Buffer.from(text) })
    await page.getByRole('button', { name: '返回工作台', exact: true }).click()
    await page.locator('.composer').waitFor()
    assert((await page.locator('.topbar').innerText()).includes('冻结示例'), 'imported package must restore the project into the workbench')
    await entry(page).click()
    await page.getByRole('heading', { name: '导出中心', level: 1 }).waitFor()
    const bad = JSON.parse(text)
    bad.payload.project.title = 'evil'
    await page.locator('.export-center input[type="file"]').setInputFiles({ name: 'bad.json', mimeType: 'application/json', buffer: Buffer.from(JSON.stringify(bad)) })
    const err = page.locator('.export-center__import-error')
    await err.waitFor()
    assert(/hash|校验/.test(await err.innerText()), 'tampered package must be rejected with a visible reason')
    return { name: 'export center: hashed project package round-trip and tamper rejection', status: 'PASS', ...trace }
  } finally { await context.close() }
}

const scenarios = [entryScenario, optionsScenario, emptyScenario, shortcutScenario, mobileScenario, packageScenario]

export async function run(browser, harness) {
  evidenceDir = harness.evidenceDir
  const scenariosOut = []
  const failures = []
  for (const scenario of scenarios) {
    try {
      const result = await scenario(browser, harness)
      scenariosOut.push(result)
      console.log(`PASS  ${result.name}`)
    } catch (error) {
      failures.push({ name: scenario.name, error: String(error?.stack ?? error) })
      console.log(`FAIL  ${scenario.name}`)
    }
  }
  const evidence = { scenarios: scenariosOut, failures }
  await writeEvidence('browser-evidence.json', evidence, evidenceDir)
  if (failures.length > 0) throw new Error(`${failures.length} export center scenario(s) failed:\n${failures.map(f => f.error).join('\n')}`)
  return evidence
}

if (isDirectRun(import.meta.url)) {
  await withHarness(run, { outputDir: evidenceDir }).then(() => { process.exitCode = 0 }).catch(error => { console.error(error); process.exitCode = 1 })
}
