import { assert, capture, isDirectRun, waitForEntranceAnimations, withHarness, writeEvidence } from './harness.mjs'
import { dirname, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..')
let evidenceDir = resolve(root, 'artifacts', process.env.SHELL_POLISH_EVIDENCE || '2026-11-28-shell-polish-red')

async function openApp(browser, harness, { viewport = { width: 1440, height: 900 }, deviceScaleFactor = 1 } = {}) {
  const context = await browser.newContext({ viewport, deviceScaleFactor, locale: 'zh-CN' })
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
  await page.goto(`${harness.baseUrl}/`, { waitUntil: 'domcontentloaded' })
  return { context, page, trace }
}

async function namingScenario(browser, harness) {
  const { context, page, trace } = await openApp(browser, harness)
  try {
    const trigger = page.getByRole('button', { name: /展开工具：切换课题工具栏/ })
    assert(await trigger.count() === 1, 'the overview trigger must be renamed 展开工具')
    assert((await trigger.innerText()).trim() === '展开工具', 'trigger label must read 展开工具')
    await trigger.click()
    await page.locator('.tool-panel').waitFor()
    assert((await page.getByRole('button', { name: /收起工具：切换课题工具栏/ }).innerText()).trim() === '收起工具', 'expanded label must read 收起工具')
    return { name: 'polish: trigger renamed 展开工具/收起工具', status: 'PASS', ...trace }
  } finally { await context.close() }
}

async function copyScenario(browser, harness) {
  const { context, page, trace } = await openApp(browser, harness)
  try {
    const pipeline = (await page.locator('.composer__pipeline').innerText()).trim()
    assert(pipeline.length <= 40, `pipeline copy must be terse, got ${pipeline.length} chars: ${pipeline}`)
    const footText = await page.locator('.foot').innerText()
    assert(footText.includes('零模型') && footText.includes('仅存本机'), 'zero-model and storage disclosures must live in the footer')
    assert(!pipeline.includes('零模型'), 'pipeline tail disclosure must move to the footer')
    const hints = await page.locator('.ask__hints').innerText()
    assert(!hints.includes('检索词会送往'), 'verbose privacy paragraph must be gone from the composer')
    assert(!hints.includes('输入课题后点击发送'), 'verbose instruction line must be gone from the composer')
    const note = (await page.locator('.ask__hints-note').innerText()).trim()
    assert(note.length <= 24, `hints note must be terse, got: ${note}`)
    assert(await page.locator('.ask__hint').count() >= 4, 'preset and probe chips must stay')
    return { name: 'polish: composer copy trimmed without losing disclosures', status: 'PASS', ...trace }
  } finally { await context.close() }
}

async function anchorScenario(browser, harness) {
  const { context, page, trace } = await openApp(browser, harness)
  try {
    const box = await page.locator('.composer').boundingBox()
    const height = await page.evaluate(() => innerHeight)
    assert(box !== null && box.y + box.height >= height - 140, `composer must sit at the bottom of the center column: ${JSON.stringify(box)} of ${height}`)
    await waitForEntranceAnimations(page)
    const painted = await page.evaluate(() => {
      const chain = []
      for (let el = document.querySelector('.composer'); el; el = el.parentElement) chain.push(getComputedStyle(el).opacity)
      return {
        chain,
        riseRunning: document.getAnimations().filter(animation => animation.playState === 'running'
          && (animation.animationName === 'rise' || animation.animationName === 'agent-stream')).length,
      }
    })
    assert(painted.chain.every(opacity => Number(opacity) === 1) && painted.riseRunning === 0,
      `the composer must be painted, not just laid out, in the captured frame: ${JSON.stringify(painted)}`)
    const thread = await page.evaluate(() => {
      const node = document.querySelector('.conversation__thread')
      return { overflow: getComputedStyle(node).overflowY, flex: getComputedStyle(node).flexGrow }
    })
    assert(thread.overflow === 'auto' || thread.overflow === 'scroll', 'the thread must own the scrolling')
    assert(thread.flex === '1', 'the thread must fill the space above the composer')
    await capture(page, resolve(evidenceDir, 'composer-anchored.png'))
    return { name: 'polish: composer anchored bottom, no empty desert', status: 'PASS', ...trace }
  } finally { await context.close() }
}

async function leftCompactScenario(browser, harness) {
  const { context, page, trace } = await openApp(browser, harness)
  try {
    const nav = page.locator('.shell__nav')
    assert(await nav.getByRole('button', { name: '新建课题', exact: true }).count() === 1, 'new-project must stay reachable as an icon button')
    assert((await nav.getByRole('button', { name: '新建课题', exact: true }).innerText()).trim() === '', 'new-project must be icon-only')
    assert(await nav.locator('.shell__fine').count() === 0, 'the long disclaimer must leave the nav')
    const noteText = (await nav.locator('.task-history__note').innerText()).trim()
    assert(noteText.length <= 26 && noteText.includes('导出备份'), `the history note must be one terse line keeping the backup warning: ${noteText}`)
    const gear = nav.getByRole('button', { name: '设置', exact: true })
    assert(await gear.count() === 1, 'a gear menu trigger must exist')
    const gearBox = await gear.boundingBox()
    assert(gearBox !== null && gearBox.width <= 48, `gear must be a small icon button: ${JSON.stringify(gearBox)}`)
    const theme = nav.getByRole('button', { name: /切换暗色模式|切换浅色模式/ })
    const themeBox = await theme.boundingBox()
    assert(themeBox !== null && themeBox.width <= 48, 'theme toggle must be a small icon button')
    await gear.click()
    const menu = page.getByRole('menu')
    await menu.waitFor()
    for (const name of ['设置', '命令面板', '透明页']) {
      assert(await menu.getByRole('menuitem', { name: new RegExp(name) }).count() >= 1, `menu must offer ${name}`)
    }
    await menu.getByRole('menuitem', { name: /^设置/ }).click()
    await page.getByRole('dialog', { name: '设置' }).waitFor()
    assert(await page.getByRole('dialog', { name: '设置' }).locator('.shell__fine, .settings-dialog__security').count() >= 1, 'the privacy/quota disclosure must live in settings')
    await waitForEntranceAnimations(page)
    await capture(page, resolve(evidenceDir, 'settings-menu.png'))
    return { name: 'polish: compact left block and Qoder-style icon row plus settings menu', status: 'PASS', ...trace }
  } finally { await context.close() }
}

async function resizeScenario(browser, harness) {
  const { context, page, trace } = await openApp(browser, harness)
  try {
    const separators = page.locator('.shell [role="separator"]')
    assert(await separators.count() === 2, 'both rails must expose a drag separator')
    const navBefore = await page.locator('.shell__nav').boundingBox()
    const left = separators.nth(0)
    const lb = await left.boundingBox()
    await page.mouse.move(lb.x + lb.width / 2, lb.y + 200)
    await page.mouse.down()
    await page.mouse.move(lb.x + lb.width / 2 + 60, lb.y + 200, { steps: 6 })
    await page.mouse.up()
    const navAfter = await page.locator('.shell__nav').boundingBox()
    assert(Math.abs((navAfter.width - navBefore.width) - 60) <= 4, `left drag must widen the nav by ~60px: ${navBefore.width} -> ${navAfter.width}`)
    await page.getByRole('button', { name: /展开工具：切换课题工具栏/ }).click()
    await page.locator('.tool-panel').waitFor()
    const toolsBefore = await page.locator('.shell__tools').boundingBox()
    const right = separators.nth(1)
    const rb = await right.boundingBox()
    await page.mouse.move(rb.x + rb.width / 2, rb.y + 200)
    await page.mouse.down()
    await page.mouse.move(rb.x + rb.width / 2 - 60, rb.y + 200, { steps: 6 })
    await page.mouse.up()
    const toolsAfter = await page.locator('.shell__tools').boundingBox()
    assert(Math.abs((toolsAfter.width - toolsBefore.width) - 60) <= 4, `dragging the right divider left must widen the tools rail by ~60px: ${toolsBefore.width} -> ${toolsAfter.width}`)
    await page.setViewportSize({ width: 1920, height: 1000 })
    const maxW = await page.evaluate(() => Math.max(560, Math.floor(window.innerWidth / 3)))
    const rb2 = await separators.nth(1).boundingBox()
    await page.mouse.move(rb2.x + rb2.width / 2, rb2.y + 200)
    await page.mouse.down()
    await page.mouse.move(60, rb2.y + 200, { steps: 12 })
    await page.mouse.up()
    const toolsMax = await page.locator('.shell__tools').boundingBox()
    assert(Math.abs(toolsMax.width - maxW) <= 4, `tools rail must extend to max(560, screen/3)=${maxW}: ${toolsMax.width}`)
    await left.focus()
    const beforeKey = await page.locator('.shell__nav').boundingBox()
    await page.keyboard.press('ArrowRight')
    const afterKey = await page.locator('.shell__nav').boundingBox()
    assert(afterKey.width > beforeKey.width, 'keyboard must resize the nav too')
    const stored = await page.evaluate(() => sessionStorage.getItem('yanban-nav-w'))
    assert(stored !== null, 'nav width must persist for the session')
    await page.reload({ waitUntil: 'domcontentloaded' })
    const restored = await page.locator('.shell__nav').boundingBox()
    assert(Math.abs(restored.width - afterKey.width) <= 2, 'reload must restore the dragged width')
    return { name: 'polish: both rails drag-resize with keyboard and persistence', status: 'PASS', ...trace }
  } finally { await context.close() }
}

async function resizeGripScenario(browser, harness) {
  const { context, page, trace } = await openApp(browser, harness, { viewport: { width: 1409, height: 752 }, deviceScaleFactor: 1.75 })
  try {
    await page.getByRole('button', { name: /展开工具：切换课题工具栏/ }).click()
    await page.locator('.tool-panel').waitFor()
    const right = page.locator('.shell__resizer--right')
    for (const offset of [-14, 14]) {
      const box = await right.boundingBox()
      const x = box.x + box.width / 2 + offset
      const hit = await page.evaluate(({ x, y }) => document.elementFromPoint(x, y)?.className, { x, y: box.y + 200 })
      assert(hit === 'shell__resizer shell__resizer--right', `the divider must be grabbable ${offset}px beside its visible track at high DPI: ${hit}`)
      const before = (await page.locator('.shell__tools').boundingBox()).width
      await page.mouse.move(x, box.y + 200)
      await page.mouse.down()
      await page.mouse.move(x - 40, box.y + 200, { steps: 8 })
      await page.mouse.up()
      const after = (await page.locator('.shell__tools').boundingBox()).width
      assert(Math.abs(after - before - 40) <= 2, `dragging from ${offset}px beside the track must widen the rail by 40px: ${before} -> ${after}`)
    }
    const grip = await right.evaluate(el => {
      const style = getComputedStyle(el, '::after')
      return { content: style.content, width: style.width, background: style.backgroundColor }
    })
    assert(grip.content !== 'none' && parseFloat(grip.width) >= 3, `a visible grip must advertise the drag target: ${JSON.stringify(grip)}`)
    assert(grip.background !== 'rgba(0, 0, 0, 0)' && grip.background !== 'transparent', `the grip must carry a visible tint: ${JSON.stringify(grip)}`)
    assert((await right.getAttribute('title')).includes('1/3'), 'the divider must explain its one-third maximum')
    await waitForEntranceAnimations(page)
    await capture(page, resolve(evidenceDir, 'resize-grip-high-dpi.png'))
    return { name: 'polish: high-DPI divider has a visible grip and forgiving two-sided hit area', status: 'PASS', ...trace }
  } finally { await context.close() }
}

async function focusReturnScenario(browser, harness) {
  const { context, page, trace } = await openApp(browser, harness)
  try {
    await page.getByRole('button', { name: '设置', exact: true }).click()
    const menu = page.getByRole('menu', { name: '设置菜单' })
    await menu.waitFor()
    await menu.getByRole('menuitem', { name: /^设置/ }).click()
    const dialog = page.getByRole('dialog', { name: '设置' })
    await dialog.waitFor()
    await page.keyboard.press('Escape')
    await dialog.waitFor({ state: 'hidden' })
    const anchor = await page.evaluate(() => document.activeElement ? document.activeElement.getAttribute('aria-label') : null)
    assert(anchor === '设置', `closing settings opened by pointer must return focus to the gear, got: ${anchor}`)
    return { name: 'polish: pointer-opened settings returns focus to the gear', status: 'PASS', ...trace }
  } finally { await context.close() }
}

async function mobileScenario(browser, harness) {
  const { context, page, trace } = await openApp(browser, harness, { viewport: { width: 390, height: 844 } })
  try {
    const mobileSeparators = page.locator('.shell [role="separator"]')
    assert(await mobileSeparators.count() === 2, 'separators stay in the DOM')
    assert(await mobileSeparators.nth(0).isVisible() === false && await mobileSeparators.nth(1).isVisible() === false, 'separators must hide on mobile')
    const mainBox = await page.locator('.shell__main').boundingBox()
    assert(mainBox !== null && mainBox.width >= 388, `mobile main must own the full viewport width, got: ${JSON.stringify(mainBox)}`)
    await page.getByRole('button', { name: '打开导航', exact: true }).click()
    const nav = page.locator('.shell__nav')
    assert(await nav.getByRole('button', { name: '设置', exact: true }).count() === 1, 'mobile nav keeps the gear')
    await nav.getByRole('button', { name: '关闭导航', exact: true }).click()
    await page.getByRole('button', { name: /打开示例课题/ }).click()
    const summary = page.locator('.message--agent details summary').first()
    await summary.waitFor()
    const threadHeight = await page.locator('.conversation__thread').evaluate(el => el.clientHeight)
    assert(threadHeight >= 240, `the thread must keep readable height above the anchored composer, got: ${threadHeight}`)
    await summary.click()
    assert(await page.locator('.message--agent details').first().evaluate(el => el.open) === true, 'the library summary must be pointer-clickable on mobile')
    const box = await page.locator('.composer').boundingBox()
    assert(box !== null && box.y + box.height <= 844 + 1, 'mobile composer stays in viewport')
    await waitForEntranceAnimations(page)
    await capture(page, resolve(evidenceDir, 'mobile-usable.png'))
    return { name: 'polish: mobile keeps compact nav and anchored composer', status: 'PASS', ...trace }
  } finally { await context.close() }
}

const scenarios = [namingScenario, copyScenario, anchorScenario, leftCompactScenario, focusReturnScenario, resizeScenario, resizeGripScenario, mobileScenario]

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
  if (failures.length > 0) throw new Error(`${failures.length} shell polish scenario(s) failed:\n${failures.map(f => f.error).join('\n')}`)
  return evidence
}

if (isDirectRun(import.meta.url)) {
  await withHarness(run, { outputDir: evidenceDir }).then(() => { process.exitCode = 0 }).catch(error => { console.error(error); process.exitCode = 1 })
}
