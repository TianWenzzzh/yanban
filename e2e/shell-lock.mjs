import { readFile } from 'node:fs/promises'
import { dirname, join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

import { assert, capture, isDirectRun, openLibraryDetails, withHarness, writeEvidence } from './harness.mjs'

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..')
let evidenceDir = resolve(root, 'artifacts', process.env.SHELL_LOCK_EVIDENCE || '2026-11-28-shell-lock-red')
const SEARCH_ROUTE = /\/functions\/v1\/app\/search(?:\?.*)?$/
const TOOL_KEYS = ['screening', 'matrix', 'followup', 'writing', 'trace', 'dashboard', 'storyline', 'mindmap', 'contrast', 'overview', 'assistant']

function paper(id) {
  return {
    id, title: `Scroll Probe ${id}`, abstract: `We study scrolling behaviour ${id} with a reasonably long abstract so the library list grows tall enough to scroll inside its own container.`,
    authors: ['A. Author'], year: 2026, doi: null, url: `https://example.test/${id}`, source: 'arxiv', status: 'unread', exclusionReason: '', key: `title:${id}`,
  }
}

async function openApp(browser, harness, { viewport = { width: 1440, height: 900 }, papers = null } = {}) {
  const context = await browser.newContext({ viewport, locale: 'zh-CN' })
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
  await context.route(SEARCH_ROUTE, route => route.fulfill({
    status: 200, contentType: 'application/json',
    body: JSON.stringify({ papers: papers ?? [], failedSources: [] }),
  }))
  await page.goto(`${harness.baseUrl}/`, { waitUntil: 'domcontentloaded' })
  return { context, page, trace }
}

const railTab = (page, key) => page.locator(`.tool-rail [role="tab"][data-tool="${key}"]`)

async function pageLockScenario(browser, harness) {
  const { context, page, trace } = await openApp(browser, harness)
  try {
    const lock = await page.evaluate(() => ({
      htmlOverflow: getComputedStyle(document.documentElement).overflowY,
      bodyOverflow: getComputedStyle(document.body).overflowY,
      scrollHeight: document.documentElement.scrollHeight,
      innerHeight: innerHeight,
      scrollY: window.scrollY,
    }))
    assert(lock.htmlOverflow === 'hidden' && lock.bodyOverflow === 'hidden', `page must be scroll-locked like Qoder: ${JSON.stringify(lock)}`)
    assert(lock.scrollHeight <= lock.innerHeight + 1, `document must not exceed the viewport: ${JSON.stringify(lock)}`)
    await page.mouse.move(700, 450)
    await page.mouse.wheel(0, 800)
    await page.waitForTimeout(150)
    assert(await page.evaluate(() => window.scrollY) === 0, 'mouse wheel must not scroll the whole page')
    const composer = await page.locator('.composer').boundingBox()
    assert(composer !== null && composer.y + composer.height <= lock.innerHeight + 1, `composer must stay inside the viewport without scrolling: ${JSON.stringify(composer)}`)
    await writeEvidence('page-lock.json', { lock, composer, ...trace }, evidenceDir)
    return { name: 'shell lock: page cannot scroll, composer stays in viewport', status: 'PASS', ...trace }
  } finally { await context.close() }
}

async function collapsedRailScenario(browser, harness) {
  const { context, page, trace } = await openApp(browser, harness)
  try {
    assert(await page.locator('.tool-rail [role="tab"]').count() === TOOL_KEYS.length, 'the collapsed rail must expose every tool as an icon tab')
    assert(await railTab(page, 'matrix').isVisible(), 'rail icons must be visible while collapsed')
    assert(await page.locator('.tool-panel').count() === 0, 'no tool panel may be open by default')
    const railBox = await page.locator('.tool-rail').boundingBox()
    assert(railBox !== null && railBox.width <= 80, `collapsed rail must be a slim icon strip: ${JSON.stringify(railBox)}`)
    await capture(page, join(evidenceDir, 'collapsed-rail.png'))
    await railTab(page, 'matrix').click()
    await page.locator('.tool-panel').waitFor()
    assert(await page.locator('.tool-panel .tool-workspace__section:not([hidden])').count() === 1, 'expanding must show exactly one panel')
    assert(await page.locator('#matrix').isVisible(), 'the clicked icon must open its own panel')
    await railTab(page, 'matrix').click()
    assert(await page.locator('.tool-panel').count() === 0, 'clicking the active icon again must collapse the panel')
    await railTab(page, 'writing').click()
    assert(await page.locator('#writing').isVisible(), 'another icon must switch the single panel')
    await capture(page, join(evidenceDir, 'expanded-panel.png'))
    return { name: 'shell lock: right rail defaults to a collapsed icon strip and toggles one panel', status: 'PASS', ...trace }
  } finally { await context.close() }
}

async function leftDedupeScenario(browser, harness) {
  const { context, page, trace } = await openApp(browser, harness)
  try {
    const nav = page.locator('.shell__nav')
    for (const name of ['比较矩阵', '追新文献', '课题看板', '故事线', '文献导图', '对照演示']) {
      assert(await nav.getByRole('button', { name, exact: true }).count() === 0, `left nav must not duplicate the right-rail tool: ${name}`)
    }
    assert(await nav.getByRole('link', { name: '透明页', exact: true }).count() === 1, 'left nav keeps the high-level transparency route')
    assert(await nav.getByRole('link', { name: '文献库', exact: true }).count() === 1, 'left nav keeps the library jump')
    assert(await nav.getByRole('button', { name: '导出中心', exact: true }).count() === 1, 'left nav keeps the export center entry')
    assert(await nav.getByRole('button', { name: '设置', exact: true }).count() === 1, 'left nav keeps settings')
    return { name: 'shell lock: left nav keeps only high-level extensions', status: 'PASS', ...trace }
  } finally { await context.close() }
}

async function innerScrollScenario(browser, harness) {
  const { context, page, trace } = await openApp(browser, harness, { papers: Array.from({ length: 14 }, (_, index) => paper(`p${index}`)) })
  try {
    await page.getByRole('textbox', { name: '课题关键词' }).fill('scroll probe')
    await page.getByRole('button', { name: '发送', exact: true }).click()
    await openLibraryDetails(page)
    await page.locator('.paper__title a').first().waitFor()
    const before = await page.evaluate(() => ({
      conversationScroll: document.querySelector('.conversation__thread').scrollTop,
      conversationOverflow: getComputedStyle(document.querySelector('.conversation__thread')).overflowY,
      tall: document.querySelector('.conversation__thread').scrollHeight > document.querySelector('.conversation__thread').clientHeight,
      pageY: window.scrollY,
    }))
    assert(before.conversationOverflow === 'auto' || before.conversationOverflow === 'scroll', `the thread must own its scrolling: ${JSON.stringify(before)}`)
    assert(before.tall, 'fourteen papers must make the thread internally scrollable')
    const box = await page.locator('.conversation__thread').boundingBox()
    await page.mouse.move(box.x + box.width / 2, box.y + box.height / 2)
    await page.mouse.wheel(0, 600)
    await page.waitForTimeout(150)
    const after = await page.evaluate(() => ({
      conversationScroll: document.querySelector('.conversation__thread').scrollTop,
      pageY: window.scrollY,
    }))
    assert(after.conversationScroll > before.conversationScroll, 'wheel inside the thread must scroll the thread')
    assert(after.pageY === 0, 'wheel inside the conversation must not move the page')
    await writeEvidence('inner-scroll.json', { before, after, ...trace }, evidenceDir)
    return { name: 'shell lock: only inner modules scroll', status: 'PASS', ...trace }
  } finally { await context.close() }
}

async function mobileScenario(browser, harness) {
  const { context, page, trace } = await openApp(browser, harness, { viewport: { width: 390, height: 844 } })
  try {
    const lock = await page.evaluate(() => ({
      htmlOverflow: getComputedStyle(document.documentElement).overflowY,
      scrollHeight: document.documentElement.scrollHeight,
      innerHeight: innerHeight,
    }))
    assert(lock.htmlOverflow === 'hidden' && lock.scrollHeight <= lock.innerHeight + 1, `mobile page must be locked too: ${JSON.stringify(lock)}`)
    assert(await page.locator('.shell__tools').getAttribute('data-open') === 'false', 'mobile tools drawer must start closed')
    await page.getByRole('button', { name: '展开工具：切换课题工具栏' }).click()
    await page.waitForFunction(() => document.querySelector('.shell__tools')?.getAttribute('data-open') === 'true')
    assert(await railTab(page, 'screening').isVisible(), 'mobile drawer must expose the icon rail')
    await railTab(page, 'followup').click()
    await page.locator('.tool-panel').waitFor()
    assert(await page.locator('#followup').isVisible(), 'mobile icon must open its panel')
    const overflow = await page.evaluate(() => ({ width: document.documentElement.clientWidth, scrollWidth: document.documentElement.scrollWidth }))
    assert(overflow.scrollWidth === overflow.width, `mobile must not overflow horizontally: ${JSON.stringify(overflow)}`)
    const composer = await page.locator('.composer').boundingBox()
    assert(composer !== null && composer.y + composer.height <= 844 + 1, 'mobile composer must stay in viewport')
    await capture(page, join(evidenceDir, 'mobile-rail-panel.png'))
    return { name: 'shell lock: mobile drawer rail plus single panel, page locked', status: 'PASS', ...trace }
  } finally { await context.close() }
}

const scenarios = [pageLockScenario, collapsedRailScenario, leftDedupeScenario, innerScrollScenario, mobileScenario]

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
  if (failures.length > 0) throw new Error(`${failures.length} shell lock scenario(s) failed:\n${failures.map(f => f.error).join('\n')}`)
  return evidence
}

if (isDirectRun(import.meta.url)) {
  await withHarness(run, { outputDir: evidenceDir }).then(() => { process.exitCode = 0 }).catch(error => { console.error(error); process.exitCode = 1 })
}
