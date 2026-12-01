import { readFile } from 'node:fs/promises'
import { createRequire } from 'node:module'
import { dirname, join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

import { DEFAULT_COLUMNS } from '../functions/core/project.ts'
import { matrixCacheKey, validateMatrixPayload } from '../functions/core/matrix.ts'
import { paperKey } from '../functions/core/paper.ts'

import { assert, captureElement, isDirectRun, withHarness, writeEvidence } from './harness.mjs'

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..')
let evidenceDir = resolve(root, 'artifacts', process.env.TOOL_WORKSPACE_EVIDENCE || '2026-11-28-tool-workspace-red')
const axePath = createRequire(import.meta.url).resolve('axe-core/axe.min.js')
const KEYS = ['screening', 'matrix', 'followup', 'writing', 'trace', 'dashboard', 'storyline', 'mindmap', 'contrast', 'overview', 'assistant']

async function seed({ corrupt = false } = {}) {
  const papers = JSON.parse(await readFile(join(root, 'src/demo/papers.json'), 'utf8')).papers.map(paper => ({
    ...paper, key: paperKey(paper), source: 'sample', status: 'unread', exclusionReason: '',
  }))
  const matrix = validateMatrixPayload(JSON.parse(await readFile(join(root, 'src/demo/sample-matrix.json'), 'utf8')), papers, DEFAULT_COLUMNS)
  if (corrupt) {
    const first = matrix.rows[0]
    first.cells.method = { value: '伪造缓存答案 99%', evidence: papers[0].abstract }
    matrix.filled = 999
    matrix.total = 999
    matrix.unknown = 0
  }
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

async function openApp(browser, harness, options = {}) {
  const context = await browser.newContext({
    viewport: options.viewport ?? { width: 1440, height: 1000 }, locale: 'zh-CN',
    colorScheme: options.colorScheme ?? 'light', acceptDownloads: true,
  })
  context.setDefaultTimeout(6_000)
  const page = await context.newPage()
  const trace = { searchCalls: 0, compareCalls: 0, blocked: [], requestFailures: [], consoleMessages: [] }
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
  if (options.seed !== false) await context.addInitScript(await seed(options))
  await page.goto(`${harness.baseUrl}/`, { waitUntil: 'domcontentloaded' })
  if (options.viewport?.width === 390) await page.getByRole('button', { name: /展开工具：切换课题工具栏/ }).click()
  return { context, page, trace }
}

const tab = (page, key) => page.locator(`.tool-rail [role="tab"][data-tool="${key}"]`)
const panel = (page, key) => page.locator(`.tool-workspace__section[data-tool="${key}"]`)

async function visiblePanels(page) {
  return page.locator('.tool-workspace__section').evaluateAll(nodes =>
    nodes.filter(node => !node.hidden && getComputedStyle(node).display !== 'none').map(node => node.dataset.tool))
}

async function singlePanelScenario(browser, harness) {
  const { context, page, trace } = await openApp(browser, harness)
  try {
    assert(await page.locator('.tool-rail [role="tab"]').count() === KEYS.length, `expected ${KEYS.length} rail icons`)
    assert(await page.locator('.tool-panel').count() === 0, 'the rail must start collapsed')
    await tab(page, 'matrix').click()
    await page.locator('.tool-panel').waitFor()
    assert((await visiblePanels(page)).join(',') === 'matrix', `exactly one panel must show: ${await visiblePanels(page)}`)
    assert(await tab(page, 'matrix').getAttribute('aria-selected') === 'true', 'selected icon must carry aria-selected')
    assert(await page.locator('[role="dialog"]').count() === 0, 'opening a panel must not create a popup')
    await tab(page, 'followup').click()
    assert((await visiblePanels(page)).join(',') === 'followup', 'switching icons must replace the panel')
    assert(await panel(page, 'matrix').isHidden(), 'previous panel must hide')
    await tab(page, 'followup').click()
    assert(await page.locator('.tool-panel').count() === 0, 'clicking the active icon must collapse')
    await captureElement(page, page.locator('.tool-rail'), join(evidenceDir, 'workspace-rail.png'))
    await writeEvidence('single-panel.json', { ...trace }, evidenceDir)
    return { name: 'tool workspace: collapsed icon rail toggles one independent panel', status: 'PASS', ...trace }
  } finally { await context.close() }
}

async function keyboardScenario(browser, harness) {
  const { context, page, trace } = await openApp(browser, harness)
  try {
    await tab(page, 'screening').focus()
    await page.keyboard.press('ArrowDown')
    assert(await tab(page, 'matrix').getAttribute('aria-selected') === 'true', 'ArrowDown must move selection')
    assert((await visiblePanels(page)).join(',') === 'matrix', 'keyboard selection must open the panel')
    await page.keyboard.press('End')
    assert(await tab(page, 'overview').getAttribute('aria-selected') === 'true', 'End must jump to the last icon')
    await page.keyboard.press('Home')
    assert(await tab(page, 'screening').getAttribute('aria-selected') === 'true', 'Home must jump to the first icon')
    const tabindexes = await page.locator('.tool-rail [role="tab"]').evaluateAll(nodes => nodes.map(node => node.tabIndex))
    assert(tabindexes.filter(index => index === 0).length === 1, `roving tabindex must leave one tab stop: ${tabindexes}`)
    return { name: 'tool workspace: roving tabindex and arrow navigation on the rail', status: 'PASS', ...trace }
  } finally { await context.close() }
}

async function persistenceScenario(browser, harness) {
  const { context, page, trace } = await openApp(browser, harness)
  try {
    await tab(page, 'followup').click()
    await page.locator('.tool-panel').waitFor()
    await page.reload({ waitUntil: 'domcontentloaded' })
    assert(await page.evaluate(() => sessionStorage.getItem('yanban-tool')) === 'followup', 'active tool must survive reload')
    assert(await page.locator('.tool-panel').count() === 0, 'reload must return to the collapsed default')
    assert(await tab(page, 'followup').evaluate(node => node.tabIndex) === 0, 'the remembered tool must keep the rail tab stop')
    await tab(page, 'followup').click()
    assert((await visiblePanels(page)).join(',') === 'followup', 'one click must reopen the remembered panel')
    return { name: 'tool workspace: remembered tool, collapsed default after reload', status: 'PASS', ...trace }
  } finally { await context.close() }
}

async function emptyStateScenario(browser, harness) {
  const { context, page, trace } = await openApp(browser, harness, { seed: false })
  try {
    await tab(page, 'storyline').click()
    const text = await panel(page, 'storyline').innerText()
    assert(text.includes('先完成一次比较'), `storyline without a matrix must state its empty state: ${text}`)
    await tab(page, 'mindmap').click()
    assert(await panel(page, 'mindmap').isVisible(), 'mindmap panel must open independently')
    return { name: 'tool workspace: honest empty states inside panels', status: 'PASS', ...trace }
  } finally { await context.close() }
}

async function mobileScenario(browser, harness) {
  const { context, page, trace } = await openApp(browser, harness, { viewport: { width: 390, height: 844 } })
  try {
    await tab(page, 'followup').click()
    assert((await visiblePanels(page)).join(',') === 'followup', 'mobile drawer must show a single panel')
    const overflow = await page.evaluate(() => ({ width: document.documentElement.clientWidth, scrollWidth: document.documentElement.scrollWidth }))
    assert(overflow.scrollWidth === overflow.width, `rail plus panel must not overflow at 390px: ${JSON.stringify(overflow)}`)
    await captureElement(page, page.locator('.tool-workspace'), join(evidenceDir, 'workspace-mobile.png'))
    await writeEvidence('mobile.json', { overflow, ...trace }, evidenceDir)
    return { name: 'tool workspace: 390px drawer rail plus single panel without overflow', status: 'PASS', ...trace }
  } finally { await context.close() }
}

async function axeScenario(browser, harness) {
  const { context, page, trace } = await openApp(browser, harness)
  try {
    await tab(page, 'matrix').click()
    await page.locator('.tool-panel').waitFor()
    const { readFileSync } = createRequire(import.meta.url)('node:fs')
    await page.route('**/__axe__.js', route => route.fulfill({ status: 200, contentType: 'application/javascript', body: readFileSync(axePath) }))
    await page.addScriptTag({ url: `${harness.baseUrl}/__axe__.js` })
    const results = []
    for (const theme of ['light', 'dark']) {
      await page.evaluate(value => document.documentElement.setAttribute('data-theme', value), theme)
      await page.waitForFunction(
        value => getComputedStyle(document.querySelector('.tool-rail__tab')).color === value,
        theme === 'dark' ? 'rgb(159, 180, 166)' : 'rgb(93, 107, 98)',
      )
      const violations = await page.evaluate(async () => {
        const result = await window.axe.run(document.querySelector('.tool-workspace'), { resultTypes: ['violations'] })
        return result.violations.filter(item => item.impact === 'serious' || item.impact === 'critical')
          .map(item => ({ id: item.id, impact: item.impact, target: item.nodes[0]?.target ?? [] }))
      })
      results.push({ theme, violations })
    }
    const bad = results.flatMap(result => result.violations.map(item => ({ theme: result.theme, ...item })))
    assert(bad.length === 0, `tool workspace axe serious/critical: ${JSON.stringify(bad)}`)
    await writeEvidence('accessibility.json', { results, ...trace }, evidenceDir)
    return { name: 'tool workspace: axe light and dark', status: 'PASS', ...trace }
  } finally { await context.close() }
}

const scenarios = [singlePanelScenario, keyboardScenario, persistenceScenario, emptyStateScenario, mobileScenario, axeScenario]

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
  if (failures.length > 0) throw new Error(`${failures.length} tool workspace scenario(s) failed:\n${failures.map(f => f.error).join('\n')}`)
  return evidence
}

if (isDirectRun(import.meta.url)) {
  await withHarness(run, { outputDir: evidenceDir }).then(() => { process.exitCode = 0 }).catch(error => { console.error(error); process.exitCode = 1 })
}
