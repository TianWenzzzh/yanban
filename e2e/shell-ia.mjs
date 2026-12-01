/**
 * Shell information architecture: one prompt entry in the main column, two grouped sections in
 * the sidebar (对话/扩展), and a quiet button hierarchy.
 *
 * The user's own review of the published site: the entry controls ("当前课题 / 课题关键词 / 检索 /
 * 推理 agents") read as unrelated buttons, the original product sections had no home, and every
 * button looked the same. This suite pins the new structure so a later tweak cannot quietly put
 * the old stack back.
 *
 * Runs against the real `dist` build served by `vite preview` in local Edge (e2e/harness.mjs).
 * No real literature source, model, database or cloud Function is contacted.
 */
import { dirname, join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

import { activateTool, assert, isDirectRun, withHarness, writeEvidence } from './harness.mjs'

const evidenceDir = resolve(
  dirname(fileURLToPath(import.meta.url)), '..', 'artifacts',
  process.env.SHELL_EVIDENCE || '2026-11-24-shell-ia',
)

const GROUPS = ['对话', '扩展']
const TOOL_KEYS = ['screening', 'matrix', 'followup', 'writing', 'trace', 'dashboard', 'storyline', 'mindmap', 'contrast', 'overview', 'assistant']

export async function run(browser, harness) {
  const scenarios = []
  const failures = []
  const check = async (name, fn) => {
    try {
      await fn()
      scenarios.push({ name, status: 'PASS' })
      console.log(`[shell] PASS ${name}`)
    } catch (error) {
      const message = error instanceof Error ? error.message : String(error)
      failures.push({ name, error: message })
      scenarios.push({ name, status: 'FAIL', error: message })
      console.log(`[shell] FAIL ${name}: ${message}`)
    }
  }

  const page = await browser.newPage({ viewport: { width: 1440, height: 1000 }, locale: 'zh-CN' })
  const consoleErrors = []
  page.on('console', message => { if (message.type() === 'error') consoleErrors.push(message.text()) })
  page.on('pageerror', error => consoleErrors.push(String(error)))
  await page.goto(harness.baseUrl, { waitUntil: 'domcontentloaded' })
  await page.getByRole('heading', { level: 1 }).waitFor({ timeout: 30_000 })

  await check('S1 the sidebar carries the two navigation groups', async () => {
    const nav = page.locator('.shell__nav')
    const titles = await nav.locator('.shell__group-title').allInnerTexts()
    for (const group of GROUPS) {
      assert(titles.includes(group), `sidebar is missing the "${group}" section, got ${JSON.stringify(titles)}`)
    }
  })

  await check('S2 the project switcher lives in the sidebar, not in the main column', async () => {
    const inSidebar = await page.locator('.shell__nav').getByRole('combobox', { name: '当前课题' }).count()
    const inMain = await page.locator('main.workbench').getByRole('combobox', { name: '当前课题' }).count()
    assert(inSidebar === 1, `the current-project selector must live in the sidebar, found ${inSidebar}`)
    assert(inMain === 0, `the main column must not repeat the project selector, found ${inMain}`)
  })

  await check('S3 the main column has exactly one search input', async () => {
    const inputs = await page.locator('main.workbench').getByRole('textbox').count()
    assert(inputs === 1, `the main column must expose one prompt input, found ${inputs}`)
    const named = await page.locator('main.workbench').getByRole('textbox', { name: '课题关键词' }).count()
    assert(named === 1, `the prompt input must keep the accessible name 课题关键词, found ${named}`)
  })

  await check('S4 the prompt box and its hints read as one entry, not a form stack', async () => {
    const box = page.locator('.composer')
    assert(await box.count() === 1, 'the main column must have exactly one prompt composer')
    const search = await box.getByRole('button', { name: '发送', exact: true }).count()
    assert(search === 1, 'the composer must carry one primary 发送 action')
    const hints = await page.locator('.ask__hints').count()
    assert(hints === 1, 'the examples and hints must live in one labelled hint row')
    const hintText = await page.locator('.ask__hints').innerText()
    assert(hintText.includes('提示'), `the hint row must say what it is, got ${JSON.stringify(hintText.slice(0, 80))}`)
  })

  await check('S5 the sample presets stay reachable from the hint row', async () => {
    const hints = page.locator('.ask__hints')
    for (const label of ['推理 agents', '跨学科迁移', '撤稿警示']) {
      assert(await hints.getByRole('button', { name: label, exact: true }).count() === 1,
        `the frozen preset "${label}" must stay reachable in the hint row`)
    }
    assert(await page.getByRole('button', { name: '打开示例课题', exact: true }).count() === 1,
      'exactly one 打开示例课题 entry must exist')
  })

  await check('S6 only the primary action is filled; the rest stay quiet', async () => {
    const styles = await page.evaluate(() => {
      const primary = document.querySelector('.composer .btn--primary')
      const secondary = document.querySelector('.ask__hints button')
      const read = element => element === null ? null : {
        background: getComputedStyle(element).backgroundColor,
        color: getComputedStyle(element).color,
      }
      return { primary: read(primary), secondary: read(secondary) }
    })
    assert(styles.primary !== null, 'the composer primary action must carry the btn--primary class')
    assert(styles.secondary !== null, 'the hint row must contain buttons')
    assert(styles.primary.background !== styles.secondary.background,
      `primary and secondary actions must look different, both are ${JSON.stringify(styles.primary)}`)
  })

  await check('S7 the sidebar groups expose real targets', async () => {
    const items = await page.locator('.shell__group').evaluateAll(groups => groups.map(group => ({
      title: group.querySelector('.shell__group-title')?.textContent ?? '',
      targets: group.querySelectorAll('a, button').length,
    })))
    for (const group of items) {
      assert(group.targets >= 1, `section "${group.title}" has no clickable target`)
    }
  })

  await check('S8 mobile 390px keeps one entry, no overflow and reachable navigation', async () => {
    await page.setViewportSize({ width: 390, height: 844 })
    const metrics = await page.evaluate(() => ({
      width: innerWidth,
      scroll: document.documentElement.scrollWidth,
      inputs: document.querySelectorAll('main.workbench textarea').length,
    }))
    assert(metrics.scroll <= metrics.width, `the page overflows at 390px (${metrics.scroll}>${metrics.width})`)
    assert(metrics.inputs === 1, `mobile must still show one prompt input, found ${metrics.inputs}`)
    const menu = page.getByRole('button', { name: '打开导航' })
    assert(await menu.count() === 1, 'mobile must expose a navigation toggle')
    await menu.click()
    await page.waitForFunction(() => {
      const nav = document.querySelector('.shell__nav')
      return nav !== null && nav.getBoundingClientRect().left >= -1
    }, undefined, { timeout: 5_000 })
    const nav = page.locator('.shell__nav')
    const titles = await nav.locator('.shell__group-title').allInnerTexts()
    for (const group of GROUPS) {
      assert(titles.includes(group), `the mobile drawer is missing "${group}"`)
    }
    const drawerBox = await nav.boundingBox()
    assert(drawerBox !== null && drawerBox.x >= -1, `the drawer must slide into the viewport, got ${JSON.stringify(drawerBox)}`)
    const close = nav.getByRole('button', { name: '关闭导航' })
    assert(await close.count() === 1, 'the drawer must expose a visible close button')
    await close.click()
    await page.waitForFunction(() => {
      const el = document.querySelector('.shell__nav')
      return el !== null && el.getBoundingClientRect().right <= 1
    }, undefined, { timeout: 5_000 })
    const topbarLabel = await page.locator('.topbar__menu').innerText()
    assert(topbarLabel === '打开导航', `after closing, the menu must read 打开导航, got ${topbarLabel}`)
    await page.setViewportSize({ width: 1440, height: 1000 })
  })

  await check('S9 the right rail is a single-panel tab workspace, not a disclosure stack', async () => {
    // The rail is always present but collapsed by default; expand one tool so the single-panel
    // invariant (one selected tab, one visible tabpanel, the rest hidden) is observable.
    await activateTool(page, 'screening')
    const tablist = page.locator('.tool-rail[role="tablist"]')
    assert(await tablist.count() === 1, 'the right rail must expose one tool tablist')
    const tabs = page.locator('.tool-rail [role="tab"]')
    assert(await tabs.count() === TOOL_KEYS.length, `the tablist must carry ${TOOL_KEYS.length} tool tabs, found ${await tabs.count()}`)
    const selected = await tabs.evaluateAll(nodes =>
      nodes.filter(node => node.getAttribute('aria-selected') === 'true').map(node => node.dataset.tool))
    assert(selected.length === 1, `exactly one tab may be aria-selected, got ${JSON.stringify(selected)}`)
    const panels = await page.locator('.tool-workspace__section[role="tabpanel"]').evaluateAll(nodes => ({
      visible: nodes.filter(node => !node.hidden && getComputedStyle(node).display !== 'none').map(node => node.dataset.tool),
      hidden: nodes.filter(node => node.hidden).length,
      total: nodes.length,
    }))
    assert(panels.total === TOOL_KEYS.length, `every tool must own a tabpanel, found ${panels.total}`)
    assert(panels.visible.length === 1 && panels.visible[0] === selected[0],
      `only the selected tab's panel may be visible, got ${JSON.stringify(panels)}`)
    assert(panels.hidden === TOOL_KEYS.length - 1, `inactive panels must stay hidden, got ${panels.hidden}`)
    assert(await page.locator('.shell__tools details.tool-disclosure').count() === 0,
      'the stacked disclosure cards must be gone')
  })

  await check('S10 no console errors during the structural pass', async () => {
    assert(consoleErrors.length === 0, `console errors: ${JSON.stringify(consoleErrors)}`)
  })

  await page.close()
  await writeEvidence('browser-evidence.json', { suite: 'shell-ia', scenarios, failures }, harness.evidenceDir)
  console.log(`[shell] ${scenarios.length - failures.length}/${scenarios.length} passed`)
  if (failures.length > 0) throw new Error(`shell-ia failures: ${failures.map(f => f.name).join(', ')}`)
}

if (isDirectRun(import.meta.url)) {
  withHarness(run, { outputDir: evidenceDir }).catch(error => {
    console.error(`shell e2e FAILED\n${error instanceof Error ? error.stack ?? error.message : String(error)}`)
    process.exitCode = 1
  })
}
