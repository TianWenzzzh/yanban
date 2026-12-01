import { readFile } from 'node:fs/promises'
import { dirname, join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import { activateTool, assert, capture, isDirectRun, openLibraryDetails, openSettingsDialog, waitForEntranceAnimations, withHarness, writeEvidence } from './harness.mjs'

const evidenceDir = resolve(dirname(fileURLToPath(import.meta.url)), '..', 'artifacts', process.env.LAYOUT_EVIDENCE || '2026-11-24-layout-v5')

export async function run(browser, harness) {
  const scenarios = []
  const failures = []
  const check = async (name, fn) => {
    try { await fn(); scenarios.push({ name, status: 'PASS' }); console.log(`[layout-v5] PASS ${name}`) }
    catch (error) {
      const message = error instanceof Error ? error.message : String(error)
      failures.push({ name, error: message }); scenarios.push({ name, status: 'FAIL', error: message })
      console.log(`[layout-v5] FAIL ${name}: ${message}`)
    }
  }
  const page = await browser.newPage({ viewport: { width: 1440, height: 1000 }, locale: 'zh-CN' })
  const errors = []
  page.on('pageerror', error => errors.push(String(error)))
  await page.goto(harness.baseUrl, { waitUntil: 'domcontentloaded' })
  await page.getByRole('heading', { level: 1 }).waitFor()
  // The shell is scroll-locked and the inspector starts collapsed, so there are no `.reveal`
  // sections at default; settle the hero entrance instead of a full-page reveal sweep.
  await waitForEntranceAnimations(page)
  await capture(page, join(harness.evidenceDir, 'default-summary-cards.png'))

  await check('L1 left history, center conversation, right tools', async () => {
    for (const selector of ['.shell__nav', '.conversation', '.shell__tools']) {
      assert(await page.locator(selector).count() === 1, `missing ${selector}`)
    }
    const boxes = await page.evaluate(() => Object.fromEntries(['.shell__nav', '.conversation', '.shell__tools'].map(selector => {
      const box = document.querySelector(selector).getBoundingClientRect()
      return [selector, { left: box.left, right: box.right }]
    })))
    assert(boxes['.shell__nav'].right <= boxes['.conversation'].left, 'left rail must precede the conversation')
    assert(boxes['.conversation'].right <= boxes['.shell__tools'].left, 'tools must be right of the conversation')
  })

  await check('L2 task history lists real projects and settings entry', async () => {
    const history = page.getByRole('region', { name: '任务记录' })
    assert(await history.count() === 1, 'left rail needs a 任务记录 region')
    assert(await history.getByRole('button').count() >= 1, 'the current project must appear immediately')
    assert(await page.getByRole('button', { name: '设置', exact: true }).count() === 1, 'left rail needs 设置')
  })

  await check('L3 search results are an agent conversation answer', async () => {
    // The library lives inside the Agent answer's details; the conversation also carries a compact highlighted list.
    await page.route('**/functions/v1/app/search?*', route => route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ papers: [], failedSources: [] }) }))
    await page.getByRole('textbox', { name: '课题关键词' }).fill('layout probe')
    await page.getByRole('button', { name: '发送', exact: true }).click()
    await openLibraryDetails(page)
    const conversation = page.locator('.conversation')
    assert(await conversation.locator('#library').count() === 1, 'paper results must stay in the conversation')
    assert(await conversation.locator('.conversation__answer').count() >= 1, 'results need an agent-answer wrapper')
    assert(await conversation.locator('#matrix').count() === 0, 'matrix must not stack below the prompt')
    assert(await conversation.locator('#followup').count() === 0, 'follow-up must not stack below the prompt')
    await page.unroute('**/functions/v1/app/search?*')
  })

  await check('L4 export lives in the history block and opens an independent page', async () => {
    const composer = page.locator('.composer')
    assert(await composer.locator('#export').count() === 0, 'export must not sit under the composer')
    assert(await composer.locator('.topic-search').count() === 1, 'prompt must stay in the composer')
    const history = page.getByRole('region', { name: '任务记录' })
    const entry = page.locator('.shell__nav').getByRole('button', { name: '导出中心', exact: true })
    assert(await entry.count() === 1, 'a single export entry must live beside the history block')
    await entry.click()
    await page.getByRole('heading', { name: '导出中心', level: 1 }).waitFor()
    assert(await page.locator('.export-center__option').count() === 9, 'export center must offer nine selectable options (eight formats plus hashed project package)')
    await page.getByRole('button', { name: '返回工作台', exact: true }).click()
    await composer.waitFor()
  })

  await check('L5 right rail owns screening, follow-up and matrix; progress lives in the center strip', async () => {
    // Tool panels only exist while the inspector is expanded; open one so every module is in the DOM.
    await activateTool(page, 'screening')
    const tools = page.locator('.shell__tools')
    for (const selector of ['.screening', '#followup', '#matrix', '.matrix__columns', '.matrix__select']) {
      assert(await tools.locator(selector).count() === 1, `right rail is missing ${selector}`)
    }
    // The progress stepper left the rail: it now renders in the center flow strip (wide in the
    // empty state, compact above the thread), keeping the six-step flow visible without a rail tab.
    assert(await tools.locator('.stepper').count() === 0, 'the progress stepper must leave the right rail')
    const fresh = await browser.newPage({ viewport: { width: 1440, height: 1000 }, locale: 'zh-CN' })
    try {
      await fresh.goto(harness.baseUrl, { waitUntil: 'domcontentloaded' })
      const strip = fresh.locator('.conversation .flow-strip--wide')
      await strip.waitFor()
      assert(await strip.locator('.stepper').count() === 1, 'the empty-state center strip must carry the progress stepper')
      const steps = await strip.locator('.stepper__label').allInnerTexts()
      assert(JSON.stringify(steps) === JSON.stringify(['检索', '筛选', '比较', '证据', '导出', '追新']),
        `the stepper must keep its six flow steps, got ${JSON.stringify(steps)}`)
    } finally { await fresh.close() }
  })

  await check('C1 right tools default to a single-panel tab workspace', async () => {
    const tabs = page.locator('.tool-rail [role="tab"]')
    assert(await tabs.count() >= 5, `expected at least five tool tabs, got ${await tabs.count()}`)
    // The rail starts collapsed (no panel in the DOM); expanding one tool must yield exactly one
    // selected tab and one visible panel — never a stacked disclosure.
    await activateTool(page, 'screening')
    assert(await page.locator('.tool-rail [role="tab"][aria-selected="true"]').count() === 1, 'exactly one tab must be selected')
    const visible = await page.locator('.tool-workspace__section').evaluateAll(nodes => nodes.filter(node => !node.hidden).map(node => node.dataset.tool))
    assert(visible.length === 1, `only one independent panel may be visible: ${visible}`)
    assert(await page.locator('.shell__tools details.tool-disclosure').count() === 0, 'stacked disclosure cards must be gone')
    assert(await page.locator('.trace__toggle').getAttribute('aria-expanded') === 'false', 'trace must also start collapsed')
  })

  await check('C2 selecting one tool replaces the panel instead of stacking', async () => {
    await activateTool(page, 'matrix')
    assert(await page.locator('#matrix .matrix__select').isVisible(), 'matrix controls must be visible when its tab is selected')
    assert(await page.locator('.tool-workspace__section[data-tool="followup"]').isHidden(), 'follow-up panel must stay hidden while matrix is active')
    await activateTool(page, 'followup')
    assert(await page.locator('#followup').getByRole('button', { name: '检查新文献' }).isVisible(), 'follow-up must open independently')
    assert(await page.locator('.tool-workspace__section[data-tool="matrix"]').isHidden(), 'matrix panel must hide when follow-up is selected')
    await activateTool(page, 'screening')
  })

  await check('L6 unfinished task can be reopened with its query intact', async () => {
    await page.route('**/functions/v1/app/search?*', async route => {
      await new Promise(done => setTimeout(done, 5_000))
      await route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ papers: [], failedSources: [] }) }).catch(() => undefined)
    })
    await page.getByRole('button', { name: '新建课题' }).click()
    await page.getByRole('textbox', { name: '课题关键词' }).fill('unfinished task recovery')
    await page.getByRole('button', { name: '发送', exact: true }).click()
    await page.getByRole('button', { name: '新建课题' }).click()
    await page.locator('.task-history').getByRole('button').filter({ hasText: 'unfinished task recovery' }).click()
    assert(await page.getByRole('textbox', { name: '课题关键词' }).inputValue() === 'unfinished task recovery', 'restored task must retain its pending query')
    await page.unroute('**/functions/v1/app/search?*')
  })

  await check('L7 custom API key stays out of localStorage and can be cleared', async () => {
    await openSettingsDialog(page)
    await page.getByLabel('模型提供方').selectOption('deepseek')
    await page.getByLabel('模型名称').fill('deepseek-chat')
    await page.getByLabel('API Key').fill('e2e-not-a-real-credential')
    await page.getByRole('button', { name: '保存并启用' }).click()
    const storage = await page.evaluate(() => ({
      local: JSON.stringify(localStorage),
      sessionHasConfig: sessionStorage.getItem('yanban.byo.session') !== null,
    }))
    assert(!storage.local.includes('e2e-not-a-real-credential'), 'API key must never enter localStorage')
    assert(storage.sessionHasConfig, 'API config must be session-scoped')
    await openSettingsDialog(page)
    await page.getByRole('button', { name: '停用并清除' }).click()
    assert(await page.evaluate(() => sessionStorage.getItem('yanban.byo.session') === null), 'clear must remove the session credential')
  })

  await check('L8 custom API compare bypasses the site quota path and keeps evidence validation', async () => {
    const papers = [
      { id: 'byo-a', title: 'BYO Paper A', abstract: 'We use retrieval for evidence.', authors: ['A'], year: 2025, doi: '10.1/byo-a', url: 'https://example.test/byo-a', source: 'crossref', status: 'unread', exclusionReason: '' },
      { id: 'byo-b', title: 'BYO Paper B', abstract: 'We use tools for evidence.', authors: ['B'], year: 2024, doi: '10.1/byo-b', url: 'https://example.test/byo-b', source: 'openalex', status: 'unread', exclusionReason: '' },
    ]
    await page.route('**/functions/v1/app/search?*', route => route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ papers, failedSources: [] }) }))
    let siteCompareCalls = 0
    let providerCalls = 0
    await page.route('**/functions/v1/app/compare', route => { siteCompareCalls += 1; return route.abort() })
    await page.route('https://api.deepseek.com/chat/completions', route => {
      providerCalls += 1
      const items = papers.map((paper, index) => ({
        id: paper.id,
        method: { answer: index === 0 ? 'retrieval' : 'tools', evidence: index === 0 ? 'use retrieval' : 'use tools' },
        dataset: {}, metric: {}, limitation: {},
      }))
      return route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ choices: [{ message: { content: JSON.stringify(items) } }] }) })
    })
    await openSettingsDialog(page)
    await page.getByLabel('模型提供方').selectOption('deepseek')
    await page.getByLabel('API Key').fill('e2e-not-a-real-credential')
    await page.getByRole('button', { name: '保存并启用' }).click()
    await page.getByRole('textbox', { name: '课题关键词' }).fill('byo integration')
    await page.getByRole('button', { name: '发送', exact: true }).click()
    await openLibraryDetails(page)
    await page.locator('.paper__title a').first().waitFor()
    await activateTool(page, 'matrix')
    for (const title of papers.map(paper => paper.title)) {
      const checkbox = page.locator('.matrix__select').getByRole('checkbox', { name: `《${title}》` })
      const deadline = Date.now() + 5_000
      while (!(await checkbox.isChecked().catch(() => false))) {
        assert(Date.now() < deadline, `selecting ${title} never stuck`)
        await checkbox.click({ timeout: 1_000 }).catch(() => undefined)
        await page.waitForTimeout(60)
      }
    }
    await page.getByRole('button', { name: '开始比较', exact: true }).click()
    await page.getByRole('button', { name: '确认发送并比较' }).click()
    await page.locator('.shell__tools').getByText('本次比较完成：填入 2 / 8 格，未知 6 格').waitFor()
    assert(providerCalls === 1, `selected provider must receive exactly one mocked call, got ${providerCalls}`)
    assert(siteCompareCalls === 0, `site compare endpoint must not be called in BYO mode, got ${siteCompareCalls}`)
    await activateTool(page, 'overview')
    assert(await page.locator('.inspector__note').innerText() === '当前使用 DeepSeek 自定义 API · 不占本站比较配额 · Key 仅保留在当前标签页。', 'quota copy must describe the active BYO mode')
    await activateTool(page, 'matrix')
    assert(await page.locator('.matrix__table').getByText('摘要中未找到可核验依据').count() === 6, 'unsupported cells must remain unknown')
    await openSettingsDialog(page)
    await page.getByRole('button', { name: '停用并清除' }).click()
    await page.unroute('**/functions/v1/app/search?*')
    await page.unroute('**/functions/v1/app/compare')
    await page.unroute('https://api.deepseek.com/chat/completions')
  })

  await check('L12 literature mindmap reopens a collapsed desktop inspector and exports real SVG', async () => {
    const trigger = page.getByRole('button', { name: /课题工具栏/ })
    // The inspector defaults to collapsed; a prior scenario may have opened it, so collapse first.
    if (await page.locator('.shell').evaluate(node => node.classList.contains('shell--inspector'))) await trigger.click()
    assert(await page.locator('.shell').evaluate(node => !node.classList.contains('shell--inspector')), 'the desktop inspector must start collapsed')
    const mindmapTab = page.locator('.tool-rail [role="tab"][data-tool="mindmap"]')
    assert(await mindmapTab.getAttribute('aria-selected') === 'false', 'mindmap must start closed')
    // One rail click reopens the collapsed inspector straight onto the mindmap.
    await activateTool(page, 'mindmap')
    assert(await mindmapTab.getAttribute('aria-selected') === 'true', 'mindmap rail tab must report its open state')
    assert(await page.locator('.shell').evaluate(node => node.classList.contains('shell--inspector')), 'opening the mindmap must restore the collapsed desktop inspector')
    const card = page.locator('#mindmap')
    const svg = card.locator('.mindmap__canvas > svg')
    await svg.waitFor()
    const geometry = await card.locator('.mindmap__canvas').evaluate(canvas => ({
      clientWidth: canvas.clientWidth, scrollWidth: canvas.scrollWidth,
    }))
    assert(geometry.scrollWidth <= geometry.clientWidth + 1, `mindmap must fit the narrow tools rail without horizontal scrolling: ${JSON.stringify(geometry)}`)
    const text = await svg.textContent() ?? ''
    assert(text.includes('Crossref') && text.includes('OpenAlex'), 'mindmap must show the two real source branches')
    assert(text.includes('BYO Paper A') && text.includes('BYO Paper B'), 'mindmap leaves must use current paper titles')
    const downloadPromise = page.waitForEvent('download')
    await card.getByRole('button', { name: '导出导图 SVG' }).click()
    const download = await downloadPromise
    assert(download.suggestedFilename() === 'literature-mindmap.svg', 'SVG download must have a stable descriptive filename')
    const path = await download.path()
    assert(path !== null, 'browser must materialize the SVG download')
    const exported = await readFile(path, 'utf8')
    assert(exported.startsWith('<svg') && exported.includes('BYO Paper A'), 'exported file must be the rendered SVG, not a placeholder')
    await writeEvidence('literature-mindmap.svg', exported, harness.evidenceDir)
    await capture(page, join(harness.evidenceDir, 'desktop-mindmap.png'))
    // Selecting another tool hides the mindmap panel and clears its rail selection.
    await activateTool(page, 'storyline')
    assert(await page.locator('#mindmap').isHidden(), 'selecting another tool must hide the mindmap panel')
    assert(await mindmapTab.getAttribute('aria-selected') === 'false', 'mindmap navigation must report inactive once another tool is selected')
  })

  await check('L19 site rate limiting keeps its stable failure attribution', async () => {
    const papers = [
      { id: 'site-rate-a', title: 'Site Rate Paper A', abstract: 'A rate-limited comparison request.', authors: ['A'], year: 2026, doi: null, url: 'https://example.test/site-rate-a', source: 'crossref', status: 'unread', exclusionReason: '' },
      { id: 'site-rate-b', title: 'Site Rate Paper B', abstract: 'A stable failure attribution check.', authors: ['B'], year: 2026, doi: null, url: 'https://example.test/site-rate-b', source: 'openalex', status: 'unread', exclusionReason: '' },
    ]
    await page.route('**/functions/v1/app/search?*', route => route.fulfill({
      status: 200, contentType: 'application/json', body: JSON.stringify({ papers, failedSources: [] }),
    }))
    await page.route('**/functions/v1/app/compare', route => route.fulfill({
      status: 429, contentType: 'application/json; charset=utf-8', body: JSON.stringify({ error: 'rate_limited' }),
    }))
    await page.getByRole('button', { name: '新建课题' }).click()
    await page.getByRole('textbox', { name: '课题关键词' }).fill('site rate limiting')
    await page.getByRole('button', { name: '发送', exact: true }).click()
    await openLibraryDetails(page)
    await page.locator('.paper__title a').first().waitFor()
    const matrix = page.locator('#matrix')
    await activateTool(page, 'matrix')
    for (const title of papers.map(paper => paper.title)) {
      const checkbox = matrix.locator('.matrix__select').getByRole('checkbox', { name: `《${title}》` })
      const deadline = Date.now() + 5_000
      while (!(await checkbox.isChecked().catch(() => false))) {
        assert(Date.now() < deadline, `selecting ${title} never stuck`)
        await checkbox.click({ timeout: 1_000 }).catch(() => undefined)
        await page.waitForTimeout(60)
      }
    }
    await matrix.getByRole('button', { name: '开始比较', exact: true }).click()
    const attribution = matrix.locator('.failure-attribution')
    await attribution.waitFor()
    const text = await attribution.innerText()
    assert(text.includes('rate_limited') && text.includes('请求过于频繁'), `site rate limiting must retain its own attribution: ${text}`)
    assert(!text.includes('internal_error'), `site rate limiting must not be misreported as an internal failure: ${text}`)
    assert(!text.includes('今日不可重试'), `a per-minute rate limit must not be misreported as daily quota exhaustion: ${text}`)
    await page.unroute('**/functions/v1/app/search?*')
    await page.unroute('**/functions/v1/app/compare')
  })

  await check('L13 accent themes apply immediately and persist only in sessionStorage', async () => {
    await openSettingsDialog(page)
    const navy = page.getByRole('button', { name: '藏青', exact: true })
    await navy.click()
    assert(await navy.getAttribute('aria-pressed') === 'true', 'selected accent must be announced')
    const applied = await page.evaluate(() => ({
      accent: document.documentElement.dataset.accent,
      color: getComputedStyle(document.documentElement).getPropertyValue('--site-accent').trim(),
      session: sessionStorage.getItem('yanban-accent'),
      localKeys: Object.keys(localStorage),
    }))
    assert(applied.accent === 'navy' && applied.color === '#1f4e8c', 'accent selection must change the live CSS palette')
    assert(applied.session === 'navy', 'accent must be stored in the current tab session')
    assert(applied.localKeys.length === 1 && applied.localKeys[0] === 'yanban.projects.v1', 'theme must not add localStorage entries')
    await page.reload({ waitUntil: 'domcontentloaded' })
    assert(await page.evaluate(() => document.documentElement.dataset.accent) === 'navy', 'reload must reapply the saved accent before settings opens')
    await openSettingsDialog(page)
    assert(await page.getByRole('button', { name: '藏青', exact: true }).getAttribute('aria-pressed') === 'true', 'accent must survive reload in the same tab')
    await page.getByRole('button', { name: '关闭设置' }).click()
    await capture(page, join(harness.evidenceDir, 'desktop-navy-theme.png'))
  })

  await check('L14 settings returns focus after Escape and close', async () => {
    const trigger = page.getByRole('button', { name: '设置', exact: true })
    const menu = page.getByRole('menu')
    for (const closeMode of ['escape', 'button']) {
      await trigger.focus()
      // The gear opens a menu now. Enter keeps focus on the gear; activating 设置… must not
      // steal focus onto the menuitem that unmounts in the same commit, so the dialog's
      // showModal restoration anchor stays the gear (the settings trigger).
      await page.keyboard.press('Enter')
      await menu.waitFor()
      await menu.getByRole('menuitem', { name: /^设置/ }).evaluate(node => node.click())
      const dialog = page.getByRole('dialog', { name: '设置' })
      await dialog.waitFor()
      if (closeMode === 'escape') await page.keyboard.press('Escape')
      else await dialog.getByRole('button', { name: '关闭设置' }).click()
      await dialog.waitFor({ state: 'detached' })
      assert(await trigger.evaluate(node => document.activeElement === node), `settings must return focus to its trigger after ${closeMode}`)
    }
  })

  await check('L15 mindmap opens the real tools drawer at 1024px', async () => {
    await page.setViewportSize({ width: 1024, height: 900 })
    const tools = page.locator('.shell__tools')
    assert(await tools.getAttribute('data-open') === 'false', 'tools drawer must start closed')
    // Below 1280px the rail lives in a closed drawer; open it with the tools trigger, then
    // activate the mindmap icon (the old sidebar 文献导图 button no longer exists).
    await page.getByRole('button', { name: /课题工具栏/ }).click()
    assert(await tools.getAttribute('data-open') === 'true', 'the tools trigger must open the tools drawer below 1280px')
    await activateTool(page, 'mindmap')
    const card = page.locator('#mindmap')
    const canvas = card.locator('.mindmap__canvas')
    await canvas.waitFor()
    await page.waitForFunction(() => {
      const transform = getComputedStyle(document.querySelector('.shell__tools')).transform
      return transform === 'none' || transform === 'matrix(1, 0, 0, 1, 0, 0)'
    }, null, { timeout: 5_000 })
    const geometry = await canvas.evaluate(node => {
      const box = node.getBoundingClientRect()
      return { left: box.left, right: box.right, width: innerWidth }
    })
    assert(geometry.left >= 0 && geometry.right <= geometry.width + 1, `mindmap must be visibly inside the 1024px viewport: ${JSON.stringify(geometry)}`)
    await capture(page, join(harness.evidenceDir, 'tablet-mindmap-drawer.png'))
    await tools.getByRole('button', { name: '关闭工具', exact: true }).click()
    assert(await tools.getAttribute('data-open') === 'false', 'drawer close must remain usable')
  })

  await check('L16 mobile drawers keep focus visible and make closed panels inert', async () => {
    if (await page.locator('.shell__tools').getAttribute('data-open') === 'true') {
      await page.getByRole('button', { name: '关闭工具', exact: true }).click()
    }
    await page.setViewportSize({ width: 390, height: 844 })
    await page.waitForFunction(() => document.querySelector('.shell__nav')?.inert === true && document.querySelector('.shell__tools')?.inert === true)
    const menu = page.getByRole('button', { name: '打开导航', exact: true })
    const toolsTrigger = page.getByRole('button', { name: /课题工具栏/ })
    const nav = page.locator('.shell__nav')
    const tools = page.locator('.shell__tools')
    assert(await nav.evaluate(node => node.inert) === true, 'closed navigation must be inert at 390px')
    assert(await tools.evaluate(node => node.inert) === true, 'closed tools must be inert at 390px')
    await menu.click()
    assert(await nav.getByRole('button', { name: '关闭导航', exact: true }).evaluate(node => document.activeElement === node),
      'opening navigation must focus its visible close button')
    // The deduped nav no longer carries tool buttons: close it, open the tools drawer from the
    // topbar trigger, then activate the mindmap rail icon inside the drawer.
    await nav.getByRole('button', { name: '关闭导航', exact: true }).click()
    assert(await nav.getAttribute('data-open') === 'false', 'closing navigation must leave it shut')
    assert(await nav.evaluate(node => node.inert) === true, 'closed navigation must leave the tab order')
    await toolsTrigger.click()
    assert(await tools.getAttribute('data-open') === 'true', 'the tools trigger must open the tools drawer')
    assert(await tools.getByRole('button', { name: '关闭工具', exact: true }).evaluate(node => document.activeElement === node),
      'opening the tools drawer must focus its visible close button')
    await activateTool(page, 'mindmap')
    assert(await nav.getAttribute('data-open') === 'false', 'opening tools must leave navigation closed')
    assert(await nav.evaluate(node => node.inert) === true, 'closed navigation must stay inert while tools are open')
    await page.keyboard.press('Tab')
    assert(await page.evaluate(() => document.activeElement?.closest('.shell__nav') === null),
      'Tab must not enter the offscreen navigation')
    await page.keyboard.press('Escape')
    assert(await tools.getAttribute('data-open') === 'false', 'Escape must close the tools drawer')
    assert(await tools.evaluate(node => node.inert) === true, 'closed tools must leave the tab order')
    assert(await toolsTrigger.evaluate(node => document.activeElement === node), 'Escape must return focus to the visible tools trigger')
    await menu.click()
    await nav.getByRole('button', { name: '关闭导航', exact: true }).click()
    assert(await nav.evaluate(node => node.inert) === true, 'closed navigation must stay inert after its close button')
    assert(await menu.evaluate(node => document.activeElement === node), 'closing navigation must return focus to its visible trigger')
  })

  await check('L17 resizing an open tools drawer preserves the active field focus', async () => {
    await page.setViewportSize({ width: 1024, height: 900 })
    await page.getByRole('button', { name: /课题工具栏/ }).click()
    const tools = page.locator('.shell__tools')
    const matrix = tools.locator('#matrix')
    await activateTool(page, 'matrix')
    await matrix.getByRole('button', { name: '添加自定义列', exact: true }).click()
    const input = matrix.getByRole('textbox', { name: '自定义列名称' })
    await input.fill('跨断点焦点')
    assert(await input.evaluate(node => document.activeElement === node), 'custom column field must be focused before resizing')
    await page.setViewportSize({ width: 1300, height: 900 })
    assert(await input.evaluate(node => document.activeElement === node), 'resizing an open drawer to desktop must preserve field focus')
    await page.setViewportSize({ width: 1024, height: 900 })
    assert(await input.evaluate(node => document.activeElement === node), 'returning to an open tools drawer must not steal field focus')
    await page.setViewportSize({ width: 390, height: 844 })
    await page.waitForFunction(() => document.querySelector('.shell__nav')?.inert === true)
    assert(await tools.getAttribute('data-open') === 'true', 'resize must not close the active tools drawer')
    assert(await input.evaluate(node => document.activeElement === node), 'drawer mode changes must not steal focus from the active field')
    await capture(page, join(harness.evidenceDir, 'mobile-focus-preserved.png'))
    await tools.getByRole('button', { name: '关闭工具', exact: true }).click()
  })

  await check('L18 Escape closes only the settings dialog opened inside mobile navigation', async () => {
    await page.setViewportSize({ width: 390, height: 844 })
    const nav = page.locator('.shell__nav')
    await page.getByRole('button', { name: '打开导航', exact: true }).click()
    const settings = nav.getByRole('button', { name: '设置', exact: true })
    // Keyboard-open path (see L14): the gear stays the dialog's focus-restoration anchor.
    await settings.focus()
    await page.keyboard.press('Enter')
    await page.getByRole('menu').waitFor()
    await page.getByRole('menu').getByRole('menuitem', { name: /^设置/ }).evaluate(node => node.click())
    const dialog = page.getByRole('dialog', { name: '设置' })
    await dialog.waitFor()
    await page.keyboard.press('Escape')
    await dialog.waitFor({ state: 'detached' })
    assert(await nav.getAttribute('data-open') === 'true', 'one Escape must close the dialog without closing its parent navigation')
    assert(await settings.evaluate(node => document.activeElement === node), 'closing the dialog must restore focus to the visible navigation trigger')
    await capture(page, join(harness.evidenceDir, 'mobile-dialog-escape.png'))
    await page.keyboard.press('Escape')
    await page.waitForFunction(() => document.querySelector('.shell__nav')?.getAttribute('data-open') === 'false')
  })

  await check('L20 resizing a focused closed panel returns focus to its visible trigger', async () => {
    await page.setViewportSize({ width: 1440, height: 900 })
    await page.reload({ waitUntil: 'domcontentloaded' })
    await page.locator('.composer').waitFor()
    await page.waitForFunction(() => matchMedia('(max-width: 1279px)').matches === false)
    const nav = page.locator('.shell__nav')
    const tools = page.locator('.shell__tools')
    const menu = page.getByRole('button', { name: '打开导航', exact: true })
    const toolsTrigger = page.getByRole('button', { name: /课题工具栏/ })
    const navSettings = nav.getByRole('button', { name: '设置', exact: true })
    await navSettings.focus()
    assert(await navSettings.evaluate(node => document.activeElement === node), 'navigation settings must hold focus before resizing')
    await page.setViewportSize({ width: 390, height: 844 })
    await page.waitForFunction(() => document.querySelector('.shell__nav')?.inert === true && document.activeElement === document.querySelector('.topbar__menu'))
    assert(await menu.evaluate(node => document.activeElement === node), 'a navigation panel closed by resize must return focus to its visible trigger')
    await page.setViewportSize({ width: 1440, height: 900 })
    await page.waitForFunction(() => document.querySelector('.shell__nav')?.inert === false && document.querySelector('.shell__tools')?.inert === false)
    const matrixTab = tools.locator('#tool-tab-matrix')
    await matrixTab.focus()
    assert(await matrixTab.evaluate(node => document.activeElement === node), 'tools tab must hold focus before resizing')
    await page.setViewportSize({ width: 390, height: 844 })
    await page.waitForFunction(() => document.querySelector('.shell__tools')?.inert === true && document.activeElement === document.querySelector('.topbar button[aria-label^="展开工具"], .topbar button[aria-label^="收起工具"]'))
    assert(await toolsTrigger.evaluate(node => document.activeElement === node), 'a tools panel closed by resize must return focus to its visible trigger')
  })

  await check('L9 mobile offers a closable tools drawer without overflow', async () => {
    await page.setViewportSize({ width: 390, height: 844 })
    const toggle = page.getByRole('button', { name: /课题工具栏/ })
    await toggle.click()
    const tools = page.locator('.shell__tools')
    await tools.getByRole('button', { name: '关闭工具' }).waitFor()
    assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), '390px page must not overflow')
    await tools.getByRole('button', { name: '关闭工具' }).click()
    await page.waitForFunction(() => {
      const drawer = document.querySelector('.shell__tools')
      return drawer?.getAttribute('data-open') === 'false' && drawer.getBoundingClientRect().left >= document.documentElement.clientWidth
    })
  })

  await check('L21 a hidden desktop mindmap reopens in one click', async () => {
    await page.setViewportSize({ width: 1440, height: 900 })
    await page.waitForFunction(() => matchMedia('(max-width: 1279px)').matches === false)
    const mindmapTab = page.locator('.tool-rail [role="tab"][data-tool="mindmap"]')
    const trigger = page.getByRole('button', { name: /课题工具栏/ })
    // Make mindmap the active tool with the inspector expanded.
    await activateTool(page, 'mindmap')
    assert(await mindmapTab.getAttribute('aria-selected') === 'true', 'test precondition: mindmap rail tab must be selected while expanded')
    // Hide the container. The active tool stays mindmap (persisted in sessionStorage) even though
    // the collapsed rail reports no selection — aria-selected is gated on the expanded state.
    await trigger.click()
    assert(await page.locator('.shell').evaluate(node => !node.classList.contains('shell--inspector')),
      'test precondition: inspector must be hidden')
    assert(await page.evaluate(() => sessionStorage.getItem('yanban-tool')) === 'mindmap',
      'test precondition: mindmap must remain the active tool while its container is hidden')
    // One rail click reopens the hidden inspector straight onto the mindmap.
    await mindmapTab.click()
    assert(await page.locator('.shell').evaluate(node => node.classList.contains('shell--inspector')),
      'one mindmap click must reveal a hidden inspector')
    assert(await page.locator('#mindmap').isVisible(),
      'one mindmap click must make the mindmap panel visible')
  })

  await check('L22 resizing an open mobile tools drawer to desktop keeps its field visible and focused', async () => {
    const state = () => page.evaluate(() => ({
      width: document.documentElement.clientWidth,
      mobileNav: matchMedia('(max-width: 900px)').matches,
      mobileTools: matchMedia('(max-width: 1279px)').matches,
      shell: document.querySelector('.shell')?.className,
      toolsOpen: document.querySelector('.shell__tools')?.getAttribute('data-open'),
      toolsInert: document.querySelector('.shell__tools')?.inert,
      navInert: document.querySelector('.shell__nav')?.inert,
      drawerLeft: document.querySelector('.shell__tools')?.getBoundingClientRect().left,
      pressed: document.querySelector('.topbar button[aria-label^="展开工具"]')?.getAttribute('aria-pressed'),
      active: document.activeElement?.getAttribute('aria-label') ?? document.activeElement?.tagName,
    }))
    const wait = async (predicate, label) => {
      try { await page.waitForFunction(predicate, null, { timeout: 5000 }) }
      catch { throw new Error(`${label}: ${JSON.stringify(await state())}`) }
    }
    const trigger = page.getByRole('button', { name: /课题工具栏/ })
    if (await page.locator('.shell').evaluate(node => node.classList.contains('shell--inspector'))) await trigger.click()
    assert(await page.locator('.shell').evaluate(node => !node.classList.contains('shell--inspector')), 'test precondition: desktop inspector must be hidden')
    assert(await page.locator('.shell__tools').getAttribute('data-open') === 'false', 'hiding the desktop inspector must also close the latent mobile drawer')
    await page.setViewportSize({ width: 390, height: 844 })
    await wait(() => matchMedia('(max-width: 900px)').matches && document.querySelector('.shell__nav')?.inert === true, 'L22 mobile navigation did not commit')
    if (await page.locator('.shell__tools').getAttribute('data-open') === 'true') {
      await wait(() => document.querySelector('.shell__tools')?.getBoundingClientRect().left < document.documentElement.clientWidth, 'L22 inherited drawer stayed offscreen')
      await page.locator('.shell__tools').getByRole('button', { name: '关闭工具', exact: true }).click()
    }
    await wait(() => document.querySelector('.shell__tools')?.inert === true, 'L22 tools did not close')
    await trigger.click()
    const tools = page.locator('.shell__tools')
    const matrix = tools.locator('#matrix')
    await tools.locator('#tool-tab-matrix').focus()
    await page.keyboard.press('Enter')
    await matrix.waitFor({ state: 'visible' })
    const addColumn = matrix.getByRole('button', { name: '添加自定义列', exact: true })
    await addColumn.focus()
    await page.keyboard.press('Enter')
    const input = matrix.getByRole('textbox', { name: '自定义列名称' })
    await input.fill('跨断点不丢失')
    assert(await input.evaluate(node => document.activeElement === node), 'field must hold focus before resizing')
    await page.setViewportSize({ width: 1300, height: 900 })
    await wait(() => matchMedia('(max-width: 1279px)').matches === false
      && document.querySelector('.shell')?.classList.contains('shell--inspector')
      && document.querySelector('.topbar button[aria-label^="展开工具"], .topbar button[aria-label^="收起工具"]')?.getAttribute('aria-pressed') === 'true', 'L22 desktop tools did not become visible')
    assert(await input.isVisible(), 'resizing to desktop must not hide the focused tools panel')
    assert(await input.evaluate(node => document.activeElement === node), 'resizing to desktop must preserve field focus')
  })

  await check('L23 all 12 theme/accent combinations restore before the first painted shell', async () => {
    await page.addInitScript(() => {
      window.__themeFirstFrame = null
      const sample = () => {
        if (window.__themeFirstFrame === null && document.querySelector('.shell')) {
          const style = getComputedStyle(document.documentElement)
          window.__themeFirstFrame = {
            theme: document.documentElement.dataset.theme,
            accent: document.documentElement.dataset.accent,
            bg: style.getPropertyValue('--site-bg').trim(),
            localKeys: Object.keys(localStorage),
          }
        }
        if (window.__themeFirstFrame === null) requestAnimationFrame(sample)
      }
      requestAnimationFrame(sample)
    })
    const accents = ['default', 'mint', 'navy', 'gold', 'aurora', 'ink']
    const backgrounds = {}
    for (const theme of ['light', 'dark']) {
      for (const accent of accents) {
        await page.evaluate(({ theme: nextTheme, accent: nextAccent }) => {
          sessionStorage.setItem('yanban-theme', nextTheme)
          sessionStorage.setItem('yanban-accent', nextAccent)
        }, { theme, accent })
        await page.reload({ waitUntil: 'domcontentloaded' })
        await page.waitForFunction(() => window.__themeFirstFrame !== null)
        const frame = await page.evaluate(() => window.__themeFirstFrame)
        assert(frame.theme === theme && frame.accent === accent,
          `first painted shell must restore ${theme}/${accent}: ${JSON.stringify(frame)}`)
        assert(frame.localKeys.length === 1 && frame.localKeys[0] === 'yanban.projects.v1',
          `theme reload must not add localStorage keys: ${JSON.stringify(frame)}`)
        backgrounds[`${theme}/${accent}`] = frame.bg
        if (theme === 'dark' && accent === 'navy') {
          await capture(page, join(harness.evidenceDir, 'first-paint-dark-navy.png'))
        }
        if (theme === 'light' && accent === 'default') {
          await capture(page, join(harness.evidenceDir, 'first-paint-light-default.png'))
        }
      }
    }
    for (const accent of accents) {
      assert(backgrounds[`light/${accent}`] !== backgrounds[`dark/${accent}`],
        `${accent} must keep an independent light/dark background palette`)
    }
  })

  await check('L10 mobile expanded trace keeps its body and every step visible', async () => {
    const tracePage = await browser.newPage({ viewport: { width: 390, height: 844 }, locale: 'zh-CN' })
    tracePage.on('pageerror', error => errors.push(String(error)))
    const papers = [
      { id: 'trace-a', title: 'Trace reasoning branches', abstract: 'We audit reasoning branches.', authors: ['A'], year: 2026, doi: null, url: 'https://example.test/trace-a', source: 'arxiv', status: 'unread', exclusionReason: '' },
      { id: 'trace-b', title: 'Trace verbal feedback', abstract: 'Agents retry with verbal feedback.', authors: ['B'], year: 2026, doi: null, url: 'https://example.test/trace-b', source: 'arxiv', status: 'unread', exclusionReason: '' },
    ]
    await tracePage.route('**/functions/v1/app/search?*', route => route.fulfill({
      status: 200, contentType: 'application/json',
      body: JSON.stringify({ papers, failedSources: [] }),
    }))
    await tracePage.route('**/functions/v1/app/compare*', route => route.abort('blockedbyclient'))
    try {
      await tracePage.goto(harness.baseUrl, { waitUntil: 'domcontentloaded' })
      await tracePage.getByRole('heading', { level: 1 }).waitFor()
      await waitForEntranceAnimations(tracePage)
      await tracePage.getByRole('textbox', { name: '课题关键词' }).fill('trace visibility')
      await tracePage.getByRole('button', { name: '发送', exact: true }).click()
      await tracePage.evaluate(() => new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done))))
      // The trace steps only need the search to have rendered. At 390px the tall bottom-anchored
      // composer squeezes the conversation thread, so the library summary is not click-through;
      // wait for the papers to attach instead of opening the intercepted disclosure.
      await tracePage.locator('.message--agent .paper__title a').first().waitFor({ state: 'attached' })
      await tracePage.getByRole('button', { name: '展开工具：切换课题工具栏' }).click()
      await activateTool(tracePage, 'trace')
      await tracePage.locator('.trace__toggle').click()
      await tracePage.locator('.trace__body').waitFor()
      await tracePage.locator('.trace__body').scrollIntoViewIfNeeded()
      await tracePage.evaluate(() => new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done))))
      const geometry = await tracePage.evaluate(() => {
        const box = node => {
          const rect = node.getBoundingClientRect()
          return { top: rect.top, bottom: rect.bottom, height: rect.height }
        }
        const trace = document.querySelector('.trace')
        const toggle = document.querySelector('.trace__toggle')
        const body = document.querySelector('.trace__body')
        return {
          trace: box(trace), toggle: box(toggle), body: box(body),
          meters: box(document.querySelector('.trace__meters')),
          items: [...document.querySelectorAll('.trace__item')].map(box),
          expanded: toggle.getAttribute('aria-expanded'),
          viewportHeight: innerHeight,
          pageScrollWidth: document.documentElement.scrollWidth,
          viewportWidth: innerWidth,
        }
      })
      assert(geometry.expanded === 'true', 'trace must be expanded through its real toggle')
      assert(geometry.trace.height + 1 >= geometry.toggle.height + geometry.body.height,
        `expanded trace is flex-shrunk and clips its body: ${JSON.stringify(geometry)}`)
      assert(geometry.items.length === 2, `both search steps must exist, got ${geometry.items.length}`)
      for (const [index, item] of geometry.items.entries()) {
        assert(item.top >= -1 && item.bottom <= geometry.viewportHeight + 1,
          `trace step ${index + 1} is outside the viewport: ${JSON.stringify(geometry)}`)
      }
      assert(geometry.meters.top >= -1 && geometry.meters.bottom <= geometry.viewportHeight + 1,
        `trace meters are outside the viewport: ${JSON.stringify(geometry)}`)
      assert(geometry.pageScrollWidth <= geometry.viewportWidth,
        `expanded trace widens the page: ${JSON.stringify(geometry)}`)
      await capture(tracePage, join(harness.evidenceDir, 'mobile-trace-expanded.png'))
    } finally {
      await tracePage.close()
    }
  })

  await check('L11 no runtime errors', async () => {
    assert(errors.length === 0, JSON.stringify(errors))
  })
  await page.close()
  await writeEvidence('browser-evidence.json', { suite: 'layout-v5', scenarios, failures }, harness.evidenceDir)
  console.log(`[layout-v5] ${scenarios.length - failures.length}/${scenarios.length} passed`)
  if (failures.length > 0) throw new Error(`layout-v5 failures: ${failures.map(item => item.name).join(', ')}`)
}

if (isDirectRun(import.meta.url)) {
  withHarness(run, { outputDir: evidenceDir }).catch(error => {
    console.error(error instanceof Error ? error.stack : String(error))
    process.exitCode = 1
  })
}
