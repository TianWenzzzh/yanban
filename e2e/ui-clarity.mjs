import { assert, capture, isDirectRun, waitForEntranceAnimations, withHarness, writeEvidence } from './harness.mjs'
import { dirname, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..')
let evidenceDir = resolve(root, 'artifacts', process.env.UI_CLARITY_EVIDENCE || '2026-11-28-ui-clarity-red')

async function openApp(browser, harness, { viewport = { width: 1440, height: 900 }, hash = '' } = {}) {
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
  await page.goto(`${harness.baseUrl}/${hash}`, { waitUntil: 'domcontentloaded' })
  return { context, page, trace }
}

async function iconsScenario(browser, harness) {
  const { context, page, trace } = await openApp(browser, harness)
  try {
    await page.getByRole('button', { name: /展开工具：切换课题工具栏/ }).click()
    await page.locator('.tool-panel').waitFor()
    const icons = await page.evaluate(() => Array.from(document.querySelectorAll('.tool-rail [role="tab"]')).map(tab => ({
      key: tab.getAttribute('data-tool'),
      d: tab.querySelector('svg path')?.getAttribute('d') ?? null,
    })))
    assert(icons.length === 11, `rail must carry eleven tools after canvas moved to the reading window, got ${icons.length}`)
    assert(!icons.some(i => i.key === 'progress'), 'progress must leave the rail')
    assert(!icons.some(i => i.key === 'canvas'), 'canvas must leave the rail for the dedicated reading window')
    const ds = icons.map(i => i.d)
    assert(ds.every(d => d !== null), 'every rail tab must render an svg path')
    assert(new Set(ds).size === ds.length, `rail icons must be pairwise distinct: ${JSON.stringify(icons.filter((i, idx) => ds.indexOf(i.d) !== idx))}`)
    return { name: 'clarity: rail icons pairwise distinct without progress', status: 'PASS', ...trace }
  } finally { await context.close() }
}

async function evidenceBackScenario(browser, harness) {
  const { context, page, trace } = await openApp(browser, harness, { hash: '#/evidence' })
  try {
    const intro = await page.locator('.transparency__intro').innerText()
    assert(intro.includes('公开') && intro.includes('不挑'), `transparency page must explain its purpose in plain words: ${intro}`)
    const honesty = page.locator('section[aria-label="未知诚实度"]')
    assert(await honesty.count() === 1, 'transparency page must surface the measured unknown-honesty metrics')
    const honestyText = await honesty.innerText()
    assert(honestyText.includes('未知率') && honestyText.includes('证据区间可复算'), `honesty section must show unknown rate and recomputable span coverage: ${honestyText}`)
    await capture(page, resolve(evidenceDir, 'transparency-page.png'))
    const back = page.getByRole('button', { name: '返回工作台', exact: true })
    assert(await back.count() === 1, 'transparency page must offer a way back to the workbench')
    await back.click()
    await page.locator('.composer').waitFor()
    assert(await page.evaluate(() => window.location.hash) === '', 'back must return to the workbench route')
    return { name: 'clarity: transparency page explains itself and returns to workbench', status: 'PASS', ...trace }
  } finally { await context.close() }
}

async function versionScenario(browser, harness) {
  const { context, page, trace } = await openApp(browser, harness)
  try {
    assert(await page.locator('.topbar .badge--version').count() === 0, 'version badge must leave the topbar')
    assert(await page.locator('.topbar .badge--local').count() === 0, 'storage badge must leave the topbar')
    assert(await page.locator('.topbar .badge--mode').count() === 0, 'mode badge must live in the footer chip')
    const version = page.locator('.shell__nav .shell__version')
    assert(await version.count() === 1, 'version must sit in the left bottom utils row')
    assert(/v\d/.test(await version.innerText()), 'version text must keep the semver prefix')
    const box = await version.boundingBox()
    const height = await page.evaluate(() => innerHeight)
    assert(box !== null && box.y > height - 140, `version must sit at the left bottom: ${JSON.stringify(box)} of ${height}`)
    return { name: 'clarity: version moved to left bottom, topbar badges consolidated', status: 'PASS', ...trace }
  } finally { await context.close() }
}

async function footScenario(browser, harness) {
  const { context, page, trace } = await openApp(browser, harness)
  try {
    const foot = await page.locator('.foot').innerText()
    for (const piece of ['零模型', '仅存本机', '检索词仅发往本站 Function', 'Enter', '分开标识']) {
      assert(foot.includes(piece), `footer must carry the consolidated disclosure ${piece}: ${foot}`)
    }
    assert(await page.locator('.foot .badge--mode').count() === 1, 'footer must carry the live mode chip')
    assert((await page.locator('.foot .badge--mode').innerText()).includes('真实检索'), 'live project mode chip must read 真实检索')
    assert(await page.locator('.hero .tagline').count() === 0, 'hero tagline duplicates the footer and must go')
    const pipeline = (await page.locator('.composer__pipeline').innerText()).trim()
    assert(!pipeline.includes('零模型'), `pipeline tail disclosure moved to footer: ${pipeline}`)
    assert(await page.locator('.topic-search__hint').count() === 0, 'transport hint moved to footer')
    const status = (await page.locator('.topic-search [role="status"]').innerText()).trim()
    assert(status === '', `idle status line must stay empty until there is a real state: ${status}`)
    await page.getByRole('button', { name: /打开示例课题/ }).click()
    await page.locator('.message--agent').waitFor()
    assert((await page.locator('.foot .badge--mode').innerText()).includes('冻结示例'), 'mode chip must follow the project mode')
    const liveStatus = (await page.locator('.topic-search [role="status"]').textContent())?.trim() ?? ''
    assert(liveStatus !== '', 'a real receipt must still surface in the status region')
    return { name: 'clarity: repeated disclosures consolidated into the footer with live mode chip', status: 'PASS', ...trace }
  } finally { await context.close() }
}

async function progressScenario(browser, harness) {
  const { context, page, trace } = await openApp(browser, harness)
  try {
    const wide = page.locator('.flow-strip--wide')
    await wide.waitFor()
    await waitForEntranceAnimations(page)
    const wideBox = await wide.boundingBox()
    const composerBox = await page.locator('.composer').boundingBox()
    const hero = page.locator('.hero')
    const stepper = wide.locator('.stepper')
    assert(await hero.count() === 1 && await stepper.count() === 1, 'empty state must show one hero and one six-step progress strip')
    assert(await wide.locator('.hero').count() === 0, 'progress card must not contain or merge with the hero')
    const heroBox = await hero.boundingBox()
    const stepperBox = await stepper.boundingBox()
    assert(wideBox !== null && composerBox !== null && heroBox !== null && stepperBox !== null, 'progress card, composer, hero and stepper must be measurable')
    assert(wideBox.y + wideBox.height <= composerBox.y + 1, `wide progress strip must sit in the empty center region: ${JSON.stringify(wideBox)}`)
    assert(wideBox.y >= heroBox.y + heroBox.height - 1 && wideBox.y <= heroBox.y + heroBox.height + 8, `hero must stay separate and close above the progress card: ${JSON.stringify({ heroBox, wideBox })}`)
    assert(stepperBox.y >= wideBox.y && stepperBox.y + stepperBox.height <= wideBox.y + wideBox.height + 1, `progress steps must remain inside their card: ${JSON.stringify({ wideBox, stepperBox })}`)
    assert(wideBox.height >= 48, `wide strip must read as a progress card: ${JSON.stringify(wideBox)}`)
    await capture(page, resolve(evidenceDir, 'progress-wide.png'))
    assert(await page.locator('.tool-rail [data-tool="progress"]').count() === 0, 'progress must not remain a rail tab')
    await page.getByRole('button', { name: /打开示例课题/ }).click()
    await page.locator('.message--agent').waitFor()
    assert(await page.locator('.flow-strip--wide').count() === 0, 'wide strip must leave once the conversation starts')
    assert(await page.locator('.flow-strip--compact').count() === 0, 'agent-style conversation carries no compact progress strip')
    assert(await page.locator('.conversation .hero').count() === 0, 'agent-style conversation drops the hero so messages flow from the top')
    const liveThreadBox = await page.locator('.conversation__thread').boundingBox()
    const liveComposerBox = await page.locator('.composer').boundingBox()
    const liveMessagesBox = await page.locator('.conversation__messages').boundingBox()
    assert(liveThreadBox !== null && liveComposerBox !== null && liveMessagesBox !== null, 'thread, composer and message stream must be measurable')
    assert(liveMessagesBox.y >= liveThreadBox.y - 1 && liveMessagesBox.y <= liveThreadBox.y + 16, `message stream must start at the top of the thread: ${JSON.stringify({ liveMessagesBox, liveThreadBox })}`)
    assert(liveThreadBox.y + liveThreadBox.height <= liveComposerBox.y + 1, `composer must stay pinned below the scrolling thread: ${JSON.stringify({ liveThreadBox, liveComposerBox })}`)
    await capture(page, resolve(evidenceDir, 'progress-compact.png'))
    return { name: 'clarity: empty hero then agent-style top-flow conversation', status: 'PASS', ...trace }
  } finally { await context.close() }
}

async function mobileProgressScenario(browser, harness) {
  const { context, page, trace } = await openApp(browser, harness, { viewport: { width: 390, height: 844 } })
  try {
    const wide = page.locator('.flow-strip--wide')
    await wide.waitFor()
    await waitForEntranceAnimations(page)
    const wideHero = await page.locator('.hero').boundingBox()
    const wideBox = await wide.boundingBox()
    const wideStepper = await wide.locator('.stepper').boundingBox()
    assert(await wide.locator('.hero').count() === 0, 'mobile progress card must not contain or merge with the hero')
    assert(wideHero !== null && wideBox !== null && wideStepper !== null, 'mobile hero, progress card and steps must be measurable')
    assert(wideBox.y >= wideHero.y + wideHero.height - 1 && wideBox.y <= wideHero.y + wideHero.height + 8, `mobile hero must stay separate and close above progress: ${JSON.stringify({ wideHero, wideBox })}`)
    assert(wideStepper.y >= wideBox.y && wideStepper.y + wideStepper.height <= wideBox.y + wideBox.height + 1, `mobile progress steps must remain inside their card: ${JSON.stringify({ wideBox, wideStepper })}`)
    assert(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth), 'mobile empty state must not overflow horizontally')
    await capture(page, resolve(evidenceDir, 'progress-wide-mobile.png'))

    await page.getByRole('button', { name: /打开示例课题/ }).click()
    await page.locator('.message--agent').waitFor()
    assert(await page.locator('.flow-strip--compact').count() === 0, 'mobile agent-style conversation carries no compact strip')
    assert(await page.locator('.conversation .hero').count() === 0, 'mobile agent-style conversation drops the hero')
    const threadBox = await page.locator('.conversation__thread').boundingBox()
    const composerBox = await page.locator('.composer').boundingBox()
    const messagesBox = await page.locator('.conversation__messages').boundingBox()
    assert(threadBox !== null && composerBox !== null && messagesBox !== null, 'mobile conversation layout must be measurable')
    assert(messagesBox.y >= threadBox.y - 1 && messagesBox.y <= threadBox.y + 16, `mobile message stream must start at the top: ${JSON.stringify({ messagesBox, threadBox })}`)
    assert(threadBox.y + threadBox.height <= composerBox.y + 1, `mobile thread and composer must stack without overlap: ${JSON.stringify({ threadBox, composerBox })}`)
    assert(composerBox.y + composerBox.height <= 845, `mobile composer must remain reachable: ${JSON.stringify(composerBox)}`)
    assert(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth), 'mobile conversation must not overflow horizontally')
    const typeMetrics = await page.evaluate(() => {
      const px = el => parseFloat(getComputedStyle(el).fontSize)
      const user = document.querySelector('.message--user')
      const recommendation = document.querySelector('.message__recommendation')
      const texts = [...document.querySelectorAll('.conversation p, .conversation li, .conversation summary, .conversation .message')]
        .filter(el => el.textContent.trim() !== '' && el.getClientRects().length > 0)
      const buttons = [...document.querySelectorAll('.message button')].filter(el => el.getClientRects().length > 0)
      return {
        user: user ? px(user) : null,
        recommendation: recommendation ? px(recommendation) : null,
        minText: texts.length ? Math.min(...texts.map(px)) : null,
        minButton: buttons.length ? Math.min(...buttons.map(el => el.getBoundingClientRect().height)) : null,
      }
    })
    assert(typeMetrics.user !== null && typeMetrics.user >= 14, `mobile chat body must adapt to >=14px: ${typeMetrics.user}`)
    assert(typeMetrics.recommendation !== null && typeMetrics.recommendation >= 14, `mobile agent text must adapt to >=14px: ${typeMetrics.recommendation}`)
    assert(typeMetrics.minText !== null && typeMetrics.minText >= 11, `mobile text floor must stay >=11px: ${typeMetrics.minText}`)
    assert(typeMetrics.minButton !== null && typeMetrics.minButton >= 44, `mobile message touch targets must stay >=44px: ${typeMetrics.minButton}`)
    await capture(page, resolve(evidenceDir, 'progress-compact-mobile.png'))
    return { name: 'clarity: mobile agent-style top-flow conversation without overflow', status: 'PASS', viewport: { width: 390, height: 844 }, ...trace }
  } finally { await context.close() }
}

const scenarios = [iconsScenario, evidenceBackScenario, versionScenario, footScenario, progressScenario, mobileProgressScenario]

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
  if (failures.length > 0) throw new Error(`${failures.length} ui clarity scenario(s) failed:\n${failures.map(f => f.error).join('\n')}`)
  return evidence
}

if (isDirectRun(import.meta.url)) {
  await withHarness(run, { outputDir: evidenceDir }).then(() => { process.exitCode = 0 }).catch(error => { console.error(error); process.exitCode = 1 })
}