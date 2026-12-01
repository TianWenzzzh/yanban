import { readFile, mkdir } from 'node:fs/promises'
import { createRequire } from 'node:module'
import { dirname, join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

import { DEFAULT_COLUMNS } from '../functions/core/project.ts'
import { matrixCacheKey, validateMatrixPayload } from '../functions/core/matrix.ts'
import { paperKey } from '../functions/core/paper.ts'

import { assert, captureElement, isDirectRun, openExportCenter, openToolCards, withHarness, writeEvidence } from './harness.mjs'

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..')
let evidenceDir = resolve(root, 'artifacts', process.env.WRITING_EVIDENCE || '2026-11-28-writing-ui-red')
const SEARCH_ROUTE = /\/functions\/v1\/app\/search(?:\?.*)?$/
const COMPARE_ROUTE = /\/functions\/v1\/app\/compare(?:\?.*)?$/
const CLAIM = '伪造缓存答案 99%'

async function seed({ corrupt = false } = {}) {
  const papers = JSON.parse(await readFile(join(root, 'src/demo/papers.json'), 'utf8')).papers.map(paper => ({
    ...paper, key: paperKey(paper), source: 'sample', status: 'unread', exclusionReason: '',
  }))
  const payload = JSON.parse(await readFile(join(root, 'src/demo/sample-matrix.json'), 'utf8'))
  const matrix = validateMatrixPayload(payload, papers, DEFAULT_COLUMNS)
  if (corrupt) {
    const first = matrix.rows[0]
    first.cells.method = { value: CLAIM, evidence: papers[0].abstract }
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

const exportAccounting = { content: `
  window.__writingExports = { created: [], revoked: [], clicks: [] }
  const create = URL.createObjectURL.bind(URL)
  URL.createObjectURL = blob => { const url = create(blob); window.__writingExports.created.push(url); return url }
  const revoke = URL.revokeObjectURL.bind(URL)
  URL.revokeObjectURL = url => { window.__writingExports.revoked.push(url); revoke(url) }
  const click = HTMLAnchorElement.prototype.click
  HTMLAnchorElement.prototype.click = function () {
    if (this.download) window.__writingExports.clicks.push({ href: this.href, name: this.download })
    return click.call(this)
  }
` }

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
  await context.route(SEARCH_ROUTE, route => { trace.searchCalls += 1; return route.abort('blockedbyclient') })
  await context.route(COMPARE_ROUTE, route => { trace.compareCalls += 1; return route.abort('blockedbyclient') })
  await context.addInitScript(await seed(options))
  if (options.trackExports) await context.addInitScript(exportAccounting)
  await page.goto(`${harness.baseUrl}/`, { waitUntil: 'domcontentloaded' })
  if (options.viewport?.width === 390) await page.getByRole('button', { name: /展开工具：切换课题工具栏/ }).click()
  await openToolCards(page, 'writing')
  return { context, page, trace }
}

async function download(page, name) {
  const [file] = await Promise.all([
    page.waitForEvent('download', { timeout: 6_000 }),
    page.getByRole('button', { name, exact: true }).click(),
  ])
  const path = join(evidenceDir, `download-${file.suggestedFilename()}`)
  await mkdir(evidenceDir, { recursive: true })
  await file.saveAs(path)
  return { name: file.suggestedFilename(), text: await readFile(path, 'utf8'), path }
}

async function guideReadings(page) {
  return page.locator('#writing').evaluate(node => ({
    steps: [...node.querySelectorAll('.writing__step')].map(step => ({
      title: step.querySelector('.writing__step-title')?.textContent?.trim(),
      status: step.querySelector('.writing__step-status')?.textContent?.trim(),
    })),
    counts: [...node.querySelectorAll('.writing__count')].map(item => ({
      label: item.querySelector('dt')?.textContent?.trim(), value: item.querySelector('dd')?.textContent?.trim(),
    })),
    text: node.textContent,
  }))
}

async function navigatorScenario(browser, harness) {
  const { context, page, trace } = await openApp(browser, harness)
  try {
    const reading = await guideReadings(page)
    assert(reading.steps.length === 6, `writing guide must show six steps, got ${reading.steps.length}`)
    assert(reading.steps.map(step => step.status).join(',') === '就绪,就绪,就绪,下一步,就绪,待你完成', `unexpected step states: ${JSON.stringify(reading.steps)}`)
    assert(reading.counts.map(item => `${item.label}=${item.value}`).join(',') === '已比较=3 篇,已核验=8 格,未知=4 格', `unexpected counts: ${JSON.stringify(reading.counts)}`)
    assert(reading.text.includes('检索主题不等于研究问题'), 'the guide must not equate a search query with a research question')
    assert(reading.text.includes('人工成文'), 'human authorship must remain visible')
    assert(trace.searchCalls === 0 && trace.compareCalls === 0, 'opening the guide must be deterministic and issue no source/model calls')
    assert(trace.blocked.length === 0 && trace.requestFailures.length === 0, 'the sample writing guide must not contact external hosts')
    await captureElement(page, page.locator('#writing'), join(evidenceDir, 'writing-desktop.png'))
    await writeEvidence('navigator.json', { ...reading, ...trace }, evidenceDir)
    return { name: 'writing guide: sample counts and human boundary', status: 'PASS', ...trace }
  } finally { await context.close() }
}

async function exportScenario(browser, harness) {
  const { context, page, trace } = await openApp(browser, harness, { corrupt: true, trackExports: true })
  try {
    const reading = await guideReadings(page)
    assert(reading.counts.map(item => `${item.label}=${item.value}`).join(',') === '已比较=3 篇,已核验=7 格,未知=5 格', `cached fake counts must not enter the guide: ${JSON.stringify(reading.counts)}`)
    await openExportCenter(page)
    const markdown = await download(page, '导出写作工作稿 Markdown')
    const latex = await download(page, '导出 LaTeX 摘要证据表')
    assert(markdown.name.endsWith('-writing.md') && latex.name.endsWith('-evidence.tex'), `unexpected writing filenames: ${markdown.name}, ${latex.name}`)
    for (const text of [markdown.text, latex.text]) {
      assert(!text.includes(CLAIM), 'unsupported cached claims must be downgraded in both exports')
      assert(text.includes('未知'), 'unsupported cached claims must remain unknown')
    }
    assert(markdown.text.includes('不编译') && latex.text.includes('未编译'), 'each export must disclose that LaTeX is not compiled')
    assert(markdown.text.includes('### 待你撰写') && markdown.text.includes('### 可复现记录（待你填写）'), 'the worksheet must preserve human writing and reproducibility prompts')
    assert(latex.text.includes('\\documentclass{ctexart}') && latex.text.includes('\\begin{longtable}'), 'the TeX export must contain a real abstract evidence table')
    assert((latex.text.match(/\\end\{document\}/g) ?? []).length === 1, 'the TeX export must contain exactly one document terminator')
    assert((latex.text.match(/摘要引句：/g) ?? []).length === 7, 'the corrupt-sample TeX export must keep exactly seven revalidated quotes')
    const accounting = await page.evaluate(() => window.__writingExports)
    assert(accounting.clicks.length === 2, `two writing downloads expected, got ${accounting.clicks.length}`)
    assert(accounting.created.length === 2 && accounting.revoked.length === 2, 'every writing download must create and revoke one object URL')
    assert(accounting.clicks.every((click, index) => click.href === accounting.created[index] && accounting.revoked.includes(click.href)), 'writing downloads must use and release their own Blob URLs')
    assert(trace.searchCalls === 0 && trace.compareCalls === 0 && trace.blocked.length === 0, 'writing exports must be offline and zero-model')
    await captureElement(page, page.locator('.export-center'), join(evidenceDir, 'writing-exports.png'))
    await writeEvidence('exports.json', { markdown: markdown.name, latex: latex.name, accounting, ...trace }, evidenceDir)
    return { name: 'writing exports: cached claims unknown, files local', status: 'PASS', ...trace }
  } finally { await context.close() }
}

async function mobileScenario(browser, harness) {
  const { context, page, trace } = await openApp(browser, harness, { viewport: { width: 390, height: 844 } })
  try {
    const reading = await guideReadings(page)
    assert(reading.steps.length === 6, `writing guide must show six steps, got ${reading.steps.length}`)
    await captureElement(page, page.locator('#writing'), join(evidenceDir, 'writing-mobile.png'))
    const overflow = await page.evaluate(() => ({ width: document.documentElement.clientWidth, scrollWidth: document.documentElement.scrollWidth }))
    assert(overflow.scrollWidth === overflow.width, `writing surface must not overflow at 390px: ${JSON.stringify(overflow)}`)
    assert(await page.locator('#writing').isVisible(), 'mobile writing guide must remain usable')
    assert(trace.searchCalls === 0 && trace.compareCalls === 0, 'mobile writing guide must not issue model or source calls')
    await writeEvidence('mobile.json', { overflow, ...trace }, evidenceDir)
    return { name: 'writing guide: 390px mobile drawer without overflow', status: 'PASS', ...trace }
  } finally { await context.close() }
}

const axePath = createRequire(import.meta.url).resolve('axe-core/axe.min.js')

async function accessibilityScenario(browser, harness) {
  const { context, page, trace } = await openApp(browser, harness)
  try {
    const { readFileSync } = createRequire(import.meta.url)('node:fs')
    await page.route('**/__axe__.js', route => route.fulfill({ status: 200, contentType: 'application/javascript', body: readFileSync(axePath) }))
    await page.addScriptTag({ url: `${harness.baseUrl}/__axe__.js` })
    const results = []
    for (const theme of ['light', 'dark']) {
      await page.evaluate(value => document.documentElement.setAttribute('data-theme', value), theme)
      const violations = await page.evaluate(async () => {
        const result = await window.axe.run(document.querySelector('#writing'), { resultTypes: ['violations'] })
        return result.violations.filter(item => item.impact === 'serious' || item.impact === 'critical')
          .map(item => ({ id: item.id, impact: item.impact, target: item.nodes[0]?.target ?? [] }))
      })
      results.push({ theme, violations })
    }
    const bad = results.flatMap(result => result.violations.map(item => ({ theme: result.theme, ...item })))
    assert(bad.length === 0, `writing guide axe serious/critical: ${JSON.stringify(bad)}`)
    await writeEvidence('accessibility.json', { results, ...trace }, evidenceDir)
    return { name: 'writing guide: axe light and dark', status: 'PASS', ...trace }
  } finally { await context.close() }
}

const scenarios = [navigatorScenario, exportScenario, mobileScenario, accessibilityScenario]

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
  if (failures.length > 0) throw new Error(`${failures.length} writing UI scenario(s) failed:\n${failures.map(f => f.error).join('\n')}`)
  return evidence
}

if (isDirectRun(import.meta.url)) {
  await withHarness(run, { outputDir: evidenceDir }).then(() => { process.exitCode = 0 }).catch(error => { console.error(error); process.exitCode = 1 })
}
