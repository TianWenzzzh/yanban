import { assert, capture, isDirectRun, withHarness, writeEvidence } from './harness.mjs'
import { dirname, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..')
let evidenceDir = resolve(root, 'artifacts', process.env.UI_POLISH_EVIDENCE || '2026-11-29-ui-polish-red')

async function openApp(browser, harness, { viewport = { width: 1440, height: 900 } } = {}) {
  const context = await browser.newContext({ viewport, locale: 'zh-CN' })
  context.setDefaultTimeout(6_000)
  const page = await context.newPage()
  const trace = { blocked: [], requestFailures: [], consoleMessages: [] }
  page.on('request', request => { if (!request.url().startsWith(harness.baseUrl)) trace.blocked.push(request.url()) })
  page.on('requestfailed', request => trace.requestFailures.push({ url: request.url(), error: request.failure()?.errorText ?? 'unknown' }))
  page.on('console', message => { if (message.type() === 'error' || message.type() === 'warning') trace.consoleMessages.push({ type: message.type(), text: message.text() }) })
  page.on('pageerror', error => trace.consoleMessages.push({ type: 'pageerror', text: String(error) }))
  await context.route('**/*', route => {
    const url = new URL(route.request().url())
    if (url.hostname === '127.0.0.1' && String(url.port) === String(harness.port)) return route.continue()
    trace.blocked.push(route.request().url())
    return route.abort('blockedbyclient')
  })
  await page.goto(`${harness.baseUrl}/`, { waitUntil: 'domcontentloaded' })
  await page.locator('.composer').waitFor()
  return { context, page, trace }
}

const transparent = bg => bg === 'rgba(0, 0, 0, 0)' || bg === 'transparent' || /^oklab\(0 0 0 \/ 0\)$/.test(bg)

async function railScenario(browser, harness) {
  const { context, page, trace } = await openApp(browser, harness)
  try {
    await page.getByRole('button', { name: /展开工具/ }).click()
    await page.locator('.tool-panel').waitFor()
    await page.locator('.tool-rail [data-tool="matrix"]').click()
    await page.locator('.matrix__select').waitFor()
    await page.mouse.move(5, 5)
    await page.waitForTimeout(250)
    const rail = await page.evaluate(() => Array.from(document.querySelectorAll('.tool-rail [role="tab"]')).map(tab => ({
      key: tab.getAttribute('data-tool'),
      selected: tab.getAttribute('aria-selected') === 'true',
      bg: getComputedStyle(tab).backgroundColor,
    })))
    assert(rail.filter(tab => tab.selected).length === 1, 'exactly one rail tab may be selected')
    const active = rail.find(tab => tab.selected)
    assert(!transparent(active.bg), `the selected rail tab must carry a visible active tint: ${active.bg}`)
    const stray = rail.filter(tab => !tab.selected && !transparent(tab.bg))
    assert(stray.length === 0, `non-selected rail tabs must stay untinted: ${JSON.stringify(stray)}`)
    await capture(page, resolve(evidenceDir, 'rail-active.png'))
    return { name: 'polish: rail active state is unique and visible', status: 'PASS', ...trace }
  } finally { await context.close() }
}

async function panelScenario(browser, harness) {
  const { context, page, trace } = await openApp(browser, harness, { viewport: { width: 1600, height: 900 } })
  try {
    await page.getByRole('button', { name: /展开工具/ }).click()
    await page.locator('.tool-panel').waitFor()
    await page.locator('.tool-rail [data-tool="matrix"]').click()
    await page.locator('.matrix__select').waitFor()
    await page.mouse.move(5, 5)
    await page.waitForTimeout(250)
    const geo = await page.evaluate(() => {
      const panel = document.querySelector('.tool-panel')
      const cs = getComputedStyle(panel)
      const select = document.querySelector('.matrix__select')
      const pr = panel.getBoundingClientRect()
      const sr = select.getBoundingClientRect()
      return { panelW: pr.width, contentRight: pr.right - parseFloat(cs.paddingRight), selectRight: sr.right, gutter: cs.scrollbarGutter }
    })
    assert(geo.panelW >= 380, `open tool panel must give the form room (>=380px), got ${geo.panelW}`)
    assert(geo.selectRight <= geo.contentRight + 1, `matrix picker must stay inside panel padding: ${JSON.stringify(geo)}`)
    assert(geo.gutter === 'stable', `panel must reserve scrollbar gutter to avoid layout jump: ${geo.gutter}`)
    await capture(page, resolve(evidenceDir, 'panel-fit.png'))
    return { name: 'polish: tool panel width and picker fit without clipping', status: 'PASS', ...trace }
  } finally { await context.close() }
}

async function statusScenario(browser, harness) {
  const { context, page, trace } = await openApp(browser, harness)
  try {
    const hint = await page.locator('.ask__hint').first().evaluate(el => el.getBoundingClientRect().height)
    assert(hint >= 26 && hint <= 30, `hint chips must sit on a uniform 28px rhythm: ${hint}`)
    await context.route('**/functions/v1/app/search*', route => route.fulfill({
      status: 200, contentType: 'application/json',
      body: JSON.stringify({ requestId: '00000000-0000-4000-8000-000000000001', papers: [], failedSources: [], failureDetails: [] }),
    }))
    await page.locator('.composer textarea, .composer input[type="text"]').first().fill('reasoning agents')
    await page.getByRole('button', { name: '发送', exact: true }).click()
    const status = page.locator('.composer [role="status"]')
    await status.waitFor({ state: 'attached' })
    await page.waitForFunction(() => (document.querySelector('.composer [role="status"]')?.textContent ?? '').includes('检索完成'))
    const style = await status.evaluate(el => ({ weight: getComputedStyle(el).fontWeight, color: getComputedStyle(el).color, size: getComputedStyle(el).fontSize }))
    assert(Number(style.weight) <= 500, `cache/receipt status line must not shout (weight<=500): ${JSON.stringify(style)}`)
    const switcher = await page.evaluate(() => {
      const add = document.querySelector('.switcher__icon:not(.switcher__delete)')
      const del = document.querySelector('.switcher__delete')
      const a = getComputedStyle(add); const d = getComputedStyle(del)
      return { addW: add.getBoundingClientRect().width, delW: del.getBoundingClientRect().width, sameBorder: a.borderTopColor === d.borderTopColor }
    })
    assert(switcher.addW <= 36 && switcher.delW <= 36, `switcher actions must be compact icon buttons: ${JSON.stringify(switcher)}`)
    assert(switcher.sameBorder, 'delete icon must not carry a permanent danger border; danger only on hover')
    await capture(page, resolve(evidenceDir, 'composer-status.png'))
    return { name: 'polish: muted receipt line, uniform chips, compact neutral switcher icons', status: 'PASS', ...trace }
  } finally { await context.close() }
}

const scenarios = [railScenario, panelScenario, statusScenario]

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
  if (failures.length > 0) throw new Error(`${failures.length} ui polish scenario(s) failed:\n${failures.map(f => f.error).join('\n')}`)
  return evidence
}

if (isDirectRun(import.meta.url)) {
  await withHarness(run, { outputDir: evidenceDir }).then(() => { process.exitCode = 0 }).catch(error => { console.error(error); process.exitCode = 1 })
}