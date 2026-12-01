import { dirname, join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import { activateTool, assert, capture, closeExportCenter, createProject, isDirectRun, openExportCenter, openLibraryDetails, waitForEntranceAnimations, withHarness, writeEvidence } from './harness.mjs'

const evidenceDir = resolve(
  dirname(fileURLToPath(import.meta.url)), '..', 'artifacts',
  process.env.CONVERSATION_EVIDENCE || '2026-11-25-conversation',
)

const CONVERSATION_PAPER = {
  id: 'conversation-paper', title: 'Conversation research methods',
  abstract: 'A fixture abstract for deterministic conversation interface verification.',
  authors: ['Test Author'], year: 2026, doi: null,
  url: 'https://example.test/conversation-paper', source: 'crossref',
  status: 'unread', exclusionReason: '', key: '',
}
const SECOND_CONVERSATION_PAPER = {
  ...CONVERSATION_PAPER,
  id: 'conversation-paper-2', title: 'Conversation evidence synthesis',
  abstract: 'A second fixture abstract for deterministic matrix source verification.',
  url: 'https://example.test/conversation-paper-2',
}

// I3: six eligible papers so the recommender truncates to four. The query terms occur only in the
// first four titles/abstracts, so the recommended set is unambiguous without re-ranking in the test.
const REPLACEMENT_QUERY = 'replacement cohort'
const REPLACEMENT_PAPERS = ['one', 'two', 'three', 'four'].map(name => ({
  ...CONVERSATION_PAPER,
  id: `replacement-paper-${name}`, title: `Replacement cohort study ${name}`,
  abstract: `A replacement cohort fixture abstract for deterministic selection verification ${name}.`,
  url: `https://example.test/replacement-paper-${name}`,
}))
const DISTRACTOR_PAPERS = ['five', 'six'].map(name => ({
  ...CONVERSATION_PAPER,
  id: `distractor-paper-${name}`, title: `Unrelated survey ${name}`,
  abstract: `A distractor abstract without the query terms ${name}.`,
  url: `https://example.test/distractor-paper-${name}`,
}))
// M2: exactly two cells carry a continuous verbatim abstract span; every other cell stays 未知.
const ADOPT_CELL_EVIDENCE = {
  'conversation-paper': { answer: '确定性会话界面验证', evidence: 'deterministic conversation interface verification' },
  'conversation-paper-2': { answer: '确定性矩阵来源验证', evidence: 'deterministic matrix source verification' },
}

/** Reads the checked selection as paper keys, and the keys of the named titles, from the live DOM. */
async function selectionKeys(page, titles) {
  return page.evaluate(names => {
    const keyOf = input => input.id.replace(/^select-/, '')
    const options = [...document.querySelectorAll('.matrix__option')]
    const checked = options.filter(option => option.querySelector('input')?.checked).map(option => keyOf(option.querySelector('input')))
    const expected = names.map(name => {
      const option = options.find(node => node.textContent.includes(`《${name}》`))
      const input = option?.querySelector('input')
      return input === undefined || input === null ? null : keyOf(input)
    })
    return { checked, expected }
  }, titles)
}

// The right rail is now a slim vertical icon rail (`.tool-rail`): the matrix lives in the tabpanel
// `.tool-workspace__section[data-tool="matrix"]` (id=matrix), visible only while its rail tab is selected.
const matrixTab = page => page.locator('.tool-rail [role="tab"][data-tool="matrix"]')
const matrixPanel = page => page.locator('.tool-workspace__section[data-tool="matrix"]')

/** Asserts the app itself activated the matrix panel (selected tab + visible panel), without clicking. */
async function assertMatrixOpen(page, message) {
  assert(await matrixTab(page).getAttribute('aria-selected') === 'true', message)
  await matrixPanel(page).waitFor({ state: 'visible' })
}

export async function run(browser, harness) {
  const scenarios = []
  const failures = []
  const check = async (name, fn) => {
    try {
      await fn()
      scenarios.push({ name, status: 'PASS' })
      console.log(`[conversation] PASS ${name}`)
    } catch (error) {
      const message = error instanceof Error ? error.message : String(error)
      scenarios.push({ name, status: 'FAIL', error: message })
      failures.push({ name, error: message })
      console.log(`[conversation] FAIL ${name}: ${message}`)
    }
  }

  const page = await browser.newPage({ viewport: { width: 1440, height: 1000 }, locale: 'zh-CN' })
  const consoleErrors = []
  let searchCalls = 0
  page.on('console', message => { if (message.type() === 'error') consoleErrors.push(message.text()) })
  page.on('pageerror', error => consoleErrors.push(String(error)))
  await page.route('**/functions/v1/app/search?*', route => {
    searchCalls += 1
    return route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({ papers: [], failedSources: [] }),
    })
  })
  await page.goto(harness.baseUrl, { waitUntil: 'domcontentloaded' })
  await page.getByRole('heading', { level: 1 }).waitFor()

  const input = page.getByRole('textbox', { name: '课题关键词', exact: true })
  const send = page.getByRole('button', { name: '发送', exact: true })

  await check('C1 发送一次且空白输入禁用', async () => {
    assert(await send.count() === 1, 'composer 必须有一个「发送」按钮')
    assert(await send.isDisabled(), '空输入时发送必须禁用')
    await input.fill('composer click')
    assert(!(await send.isDisabled()), '非空输入时发送必须可用')
    const before = searchCalls
    const response = page.waitForResponse('**/functions/v1/app/search?*')
    await send.click()
    await response
    assert(searchCalls === before + 1, `点击发送应只检索一次，实际 ${searchCalls - before} 次`)
    await input.fill('   ')
    assert(await send.isDisabled(), '纯空白输入时发送必须禁用')
  })

  await check('C2 Enter 提交', async () => {
    const before = searchCalls
    await input.fill('composer enter')
    const response = page.waitForResponse('**/functions/v1/app/search?*')
    await input.press('Enter')
    await response
    assert(searchCalls === before + 1, `Enter 应只检索一次，实际 ${searchCalls - before} 次`)
  })

  await check('C3 Shift+Enter 换行而不提交', async () => {
    const before = searchCalls
    await input.fill('line one')
    await input.press('Shift+Enter')
    await input.pressSequentially('line two')
    assert(await input.inputValue() === 'line one\nline two', 'Shift+Enter 必须在 textarea 中插入换行')
    assert(searchCalls === before, 'Shift+Enter 不得发起检索')
    const response = page.waitForResponse('**/functions/v1/app/search?*')
    await input.press('Enter')
    await response
    assert(searchCalls === before + 1, '换行后的 Enter 必须提交一次')
  })

  await check('C4 IME composition 期间 Enter 不提交，结束后可提交', async () => {
    const before = searchCalls
    await input.fill('ime composition')
    await input.dispatchEvent('compositionstart')
    await input.evaluate(el => {
      el.dispatchEvent(new KeyboardEvent('keydown', {
        key: 'Enter', bubbles: true, cancelable: true, isComposing: true,
      }))
    })
    await page.waitForTimeout(100)
    assert(searchCalls === before, `composition 期间 Enter 不得检索，实际新增 ${searchCalls - before} 次`)
    await input.dispatchEvent('compositionend')
    const response = page.waitForResponse('**/functions/v1/app/search?*')
    await input.press('Enter')
    await response
    assert(searchCalls === before + 1, 'compositionend 后的 Enter 必须提交一次')
  })

  await check('C5 导出离开 composer，导出中心保留 Markdown 下载', async () => {
    const composer = page.locator('.composer')
    assert(await composer.getByRole('button', { name: '导出课题 Markdown', exact: true }).count() === 0,
      '导出模块必须已移出 composer')
    await openExportCenter(page)
    const downloaded = page.waitForEvent('download')
    await page.locator('.export-center').getByRole('button', { name: '导出课题 Markdown', exact: true }).click()
    const download = await downloaded
    assert(download.suggestedFilename().endsWith('.md'), `Markdown 下载回调异常：${download.suggestedFilename()}`)
    await closeExportCenter(page)
  })

  await check('C6 侧栏导出中心入口进入 #/export 并返回工作台', async () => {
    const nav = page.locator('.shell__nav')
    assert(await nav.getByRole('region', { name: '任务记录', exact: true }).count() === 1, '侧栏必须有任务记录区')
    const entry = nav.getByRole('button', { name: '导出中心', exact: true })
    assert(await entry.count() === 1, '侧栏必须有唯一的导出中心按钮')
    assert(await nav.locator('section.task-history + button.shell__export-entry').count() === 1,
      '导出中心按钮必须紧邻任务记录区')
    await entry.click()
    assert(await page.evaluate(() => window.location.hash) === '#/export', '导出中心入口必须进入 #/export')
    await page.getByRole('heading', { name: '导出中心', level: 1 }).waitFor()
    const center = page.locator('.export-center')
    assert(await center.locator('article.export-center__option').count() === 9, '导出中心必须有九个导出选项（八格式＋哈希项目包）')
    assert(await center.getByRole('button', { name: '导出课题 Markdown', exact: true }).count() === 1,
      '导出中心必须保留唯一的课题 Markdown 导出')
    await page.getByRole('button', { name: '返回工作台', exact: true }).click()
    await page.locator('.composer').waitFor()
    assert(await page.evaluate(() => window.location.hash) !== '#/export', '返回工作台必须离开 #/export')
  })

  await check('C7 composer 位于会话流之后', async () => {
    assert(await page.locator('.conversation__thread').count() === 1, '缺少 .conversation__thread')
    const composerBottom = await page.locator('.composer').evaluate(el => el.getBoundingClientRect().bottom)
    const threadBottom = await page.locator('.conversation__thread').evaluate(el => el.getBoundingClientRect().bottom)
    assert(composerBottom >= threadBottom, `composer 必须在 thread 之后（${composerBottom} < ${threadBottom}）`)
  })

  await capture(page, join(harness.evidenceDir, 'desktop.png'), { fullPage: true })

  await check('C8 390px 无横向溢出', async () => {
    await page.setViewportSize({ width: 390, height: 844 })
    await page.waitForFunction(() => {
      const nav = document.querySelector('.shell__nav')
      const tools = document.querySelector('.shell__tools')
      const navBox = nav?.getBoundingClientRect()
      const toolsBox = tools?.getBoundingClientRect()
      const viewportWidth = document.documentElement.clientWidth
      return matchMedia('(max-width: 900px)').matches && matchMedia('(max-width: 1279px)').matches
        && navBox !== undefined && toolsBox !== undefined
        && nav.getAttribute('data-open') === 'false' && tools.getAttribute('data-open') === 'false'
        && navBox.right <= 1 && toolsBox.left >= viewportWidth - 1
    })
    const metrics = await page.evaluate(() => ({ width: document.documentElement.clientWidth, scroll: document.documentElement.scrollWidth }))
    assert(metrics.scroll <= metrics.width, `390px 页面横向溢出（${metrics.scroll}>${metrics.width}）`)
    assert(await input.evaluate(el => el.tagName) === 'TEXTAREA', '课题关键词输入必须是 textarea')
    await capture(page, join(harness.evidenceDir, 'mobile-390.png'), { fullPage: true })
  })

  await check('C9 无浏览器运行错误', async () => {
    assert(consoleErrors.length === 0, `console errors: ${JSON.stringify(consoleErrors)}`)
  })

  await page.close()

  const derivedPage = await browser.newPage({ viewport: { width: 1440, height: 1000 }, locale: 'zh-CN' })
  const derivedErrors = []
  let compareCalls = 0
  let releaseLoading
  const loadingGate = new Promise(resolve => { releaseLoading = resolve })
  let releaseSampleLoading
  const sampleLoadingGate = new Promise(resolve => { releaseSampleLoading = resolve })
  let releasePendingLoading
  const pendingLoadingGate = new Promise(resolve => { releasePendingLoading = resolve })
  derivedPage.on('console', message => { if (message.type() === 'error') derivedErrors.push(message.text()) })
  derivedPage.on('pageerror', error => derivedErrors.push(String(error)))
  await derivedPage.route('**/functions/v1/app/search?*', async route => {
    searchCalls += 1
    const query = new URL(route.request().url()).searchParams.get('q')
    if (query === 'conversation failure' || query === 'sample failure attempt') {
      return route.fulfill({
        status: 200, contentType: 'application/json', body: JSON.stringify({ error: 'internal_error' }),
      })
    }
    if (query === 'conversation loading') await loadingGate
    if (query === 'sample loading attempt') await sampleLoadingGate
    if (query === 'pending restore attempt') await pendingLoadingGate
    const papers = query === 'sample loading attempt' || query === 'matrix source attempt'
      ? [CONVERSATION_PAPER, SECOND_CONVERSATION_PAPER]
      : [CONVERSATION_PAPER]
    return route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({ papers, failedSources: [] }),
    })
  })
  await derivedPage.route('**/functions/v1/app/compare*', route => {
    compareCalls += 1
    const request = JSON.parse(route.request().postData() ?? '{}')
    const rows = (request.papers ?? []).map(paper => ({
      id: paper.id, title: paper.title,
      cells: Object.fromEntries((request.columns ?? []).map(column => [column.key, { value: '未知', evidence: '' }])),
    }))
    const total = rows.length * (request.columns ?? []).length
    return route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({
        requestId: request.requestId,
        matrix: { columns: request.columns ?? [], rows, filled: 0, total, unknown: total },
        quotaRemaining: 59,
      }),
    })
  })
  await derivedPage.goto(harness.baseUrl, { waitUntil: 'domcontentloaded' })
  await derivedPage.getByRole('heading', { level: 1 }).waitFor()
  const derivedInput = derivedPage.getByRole('textbox', { name: '课题关键词', exact: true })
  const derivedSend = derivedPage.getByRole('button', { name: '发送', exact: true })
  const derivedStatus = derivedPage.locator('.topic-search [role="status"]')

  await check('C10 空状态不渲染消息或平铺文献库', async () => {
    assert(await derivedPage.locator('.message').count() === 0, '空状态不得虚构用户或 Agent 消息')
    assert(await derivedPage.locator('#library').count() === 0, '空状态不得平铺文献库')
  })

  await check('C11 真实课题进入用户消息且文献库位于 Agent 原生 details', async () => {
    const response = derivedPage.waitForResponse('**/functions/v1/app/search?*')
    await derivedInput.fill('conversation research')
    await derivedSend.click()
    await response
    await derivedStatus.filter({ hasText: '检索完成' }).waitFor({ state: 'attached' })
    const user = derivedPage.locator('.message--user')
    assert(await user.count() === 1, '提交后必须有一条用户消息')
    assert(await user.innerText() === 'conversation research', '用户消息必须保留真实课题原文')
    const userSender = derivedPage.locator('.message-row--user .message__sender')
    assert(await userSender.count() === 1, '用户消息必须有可见 sender 名称')
    assert(await userSender.innerText() === '你', '用户 sender 必须标明「你」')
    const agent = derivedPage.locator('.message--agent')
    assert(await agent.count() === 1, '提交后必须有一条 Agent 回答')
    assert((await agent.innerText()).includes('检索完成'), 'Agent 必须显示真实检索完成状态')
    assert(await derivedPage.locator('.conversation > #library').count() === 0, '文献库不得直接平铺在会话下方')
    assert(await agent.locator('details').count() === 1, '对话保留可折叠完整文献库 details')
    const papers = agent.locator('.message__papers')
    assert(await papers.count() === 1, 'Agent 回答必须含紧凑高亮文献列表')
    assert(await papers.locator('.message__paper-title').count() >= 1, '高亮列表必须有可点击标题')
    assert(await agent.locator('details.message__library > summary').count() === 1, '必须有可折叠文献详情入口')
    await papers.locator('.message__paper-title').first().click()
    await derivedPage.waitForURL(/#\/read\//, { timeout: 10000 })
    await derivedPage.locator('.reading .canvas').waitFor({ state: 'visible' })
    assert(await derivedPage.locator('.canvas__title').count() === 1, '点击标题必须进入专用阅读窗显示论文')
    assert(await derivedPage.locator('.canvas__font button').count() === 2, '阅读窗必须有字号加减')
    assert(await derivedPage.getByRole('button', { name: '智能解读' }).count() === 1, '阅读窗必须有智能解读入口')
    assert(await derivedPage.locator('#canvas-question').count() === 1, '阅读窗必须有问这篇论文输入')
    assert(await derivedPage.locator('[aria-label="评判卡"]').count() === 0, '阅读窗不得展示评判卡来源/未验证行')
    assert(await derivedPage.locator('.tool-workspace__section[data-tool="canvas"]').count() === 0, '画布不得再留在侧边栏')
    const readingBox = derivedPage.locator('.reading')
    const boxStyle = await readingBox.evaluate(el => ({ overflowY: getComputedStyle(el).overflowY, h: el.clientHeight, vh: window.innerHeight }))
    assert(boxStyle.overflowY === 'auto', `阅读窗必须内部滚动（overflow-y:auto），got ${boxStyle.overflowY}`)
    assert(boxStyle.h === boxStyle.vh, `阅读窗必须固定视口高度以在整页锁滚下内部滚动：${JSON.stringify(boxStyle)}`)
    const scrolled = await readingBox.evaluate(el => {
      const spacer = document.createElement('div')
      spacer.style.height = '1500px'
      el.appendChild(spacer)
      el.scrollTop = el.scrollHeight
      const top = el.scrollTop
      spacer.remove()
      el.scrollTop = 0
      return top
    })
    assert(scrolled > 0, `阅读窗必须能向下滚动浏览剩余内容，scrollTop=${scrolled}`)
    const abstract = derivedPage.locator('.canvas__abstract')
    const fontBefore = parseFloat(await abstract.evaluate(el => getComputedStyle(el).fontSize))
    await derivedPage.getByRole('button', { name: '增大字号' }).click()
    const fontAfter = parseFloat(await abstract.evaluate(el => getComputedStyle(el).fontSize))
    assert(fontAfter > fontBefore, `字号＋必须增大摘要字号：${fontBefore} -> ${fontAfter}`)
    await derivedPage.getByRole('button', { name: '中文翻译' }).click()
    await derivedPage.locator('.canvas__error').waitFor({ state: 'visible' })
    assert((await derivedPage.locator('.canvas__error').innerText()).includes('模型渠道'),
      '未配置渠道时翻译必须诚实提示，不得伪造译文')
    await derivedPage.getByRole('button', { name: '返回工作台', exact: true }).click()
    await derivedPage.waitForFunction(() => !window.location.hash.startsWith('#/read'), null, { timeout: 10000 })
    await openLibraryDetails(derivedPage)
    const lib = derivedPage.locator('#library')
    assert(await lib.getByRole('heading', { name: '文献库', exact: true }).count() === 1,
      '对话文献库必须复用 PaperLibrary')
    assert(await lib.getByRole('combobox', { name: '论文筛选', exact: true }).count() === 1,
      '对话文献库必须保留论文筛选')
    await waitForEntranceAnimations(derivedPage)
    await capture(derivedPage, join(harness.evidenceDir, 'conversation-expanded.png'), { fullPage: true })
  })

  await check('C12 Agent 显示真实检索进度而不提前宣称完成', async () => {
    const response = derivedPage.waitForResponse('**/functions/v1/app/search?*')
    await derivedInput.fill('conversation loading')
    await derivedSend.click()
    try {
      const agent = derivedPage.locator('.message--agent')
      assert(await agent.count() === 1, '检索中必须已有 Agent 回答')
      assert(await derivedPage.locator('.message--user').innerText() === 'conversation loading',
        'loading 用户消息必须显示当前 attempt query')
      const text = await agent.innerText()
      assert(text.includes('正在检索三源文献'), `Agent 必须显示三源检索进度，实际：${text}`)
      assert(!text.includes('检索完成'), '检索中不得提前显示完成')
      const details = agent.locator('details')
      assert(await details.count() === 1, 'loading 时保留可折叠文献详情')
      await openLibraryDetails(derivedPage)
      const lib = derivedPage.locator('#library')
      assert(await lib.locator('.paper__title').filter({ hasText: 'Conversation research methods' }).count() === 1,
        'loading 时必须保留旧论文')
      const sourceNote = lib.locator('.library__note')
      assert(await sourceNote.count() === 1, 'loading 旧论文必须带缓存来源说明')
      const noteText = await sourceNote.innerText()
      assert(noteText.includes('缓存') && noteText.includes('上次成功：conversation research'),
        `loading 缓存说明必须明确旧 project.query，实际：${noteText}`)
    } finally {
      releaseLoading()
    }
    await response
    await derivedStatus.filter({ hasText: '检索完成' }).waitFor({ state: 'attached' })
  })

  await check('C13 Agent 保留失败、归因、重试与已有缓存', async () => {
    const response = derivedPage.waitForResponse('**/functions/v1/app/search?*')
    await derivedInput.fill('conversation failure')
    await derivedSend.click()
    await response
    await derivedPage.locator('.message--agent').getByRole('alert').waitFor()
    const agent = derivedPage.locator('.message--agent')
    assert(await agent.count() === 1, '失败后必须仍有一条 Agent 回答')
    const text = await agent.innerText()
    assert(text.includes('检索服务暂时不可用'), 'Agent 必须显示可读检索错误')
    assert(text.includes('缓存结果'), '失败且已有结果时必须明确标识缓存')
    assert(await agent.locator('.failure-attribution').count() === 1, '失败归因必须进入 Agent 回答')
    assert(await agent.getByRole('button', { name: '重试', exact: true }).count() === 1,
      '重试动作必须进入 Agent 回答')
    assert(await agent.locator('details').count() === 1, '失败回答保留可折叠文献详情')
    await openLibraryDetails(derivedPage)
    assert(await derivedPage.locator('#library .paper__title').count() >= 1, '失败不得移除已有文献')
  })

  await check('C14 刷新后从缓存重建当前会话', async () => {
    const response = derivedPage.waitForResponse('**/functions/v1/app/search?*')
    await derivedInput.fill('conversation restore')
    await derivedSend.click()
    await response
    await derivedStatus.filter({ hasText: '检索完成' }).waitFor({ state: 'attached' })
    await derivedPage.waitForFunction(() => {
      const stored = JSON.parse(window.localStorage.getItem('yanban.projects.v1') ?? '[]')
      return stored[0]?.query === 'conversation restore' && stored[0]?.pendingQuery === undefined
    })
    await derivedPage.reload({ waitUntil: 'domcontentloaded' })
    await derivedInput.waitFor()
    const user = derivedPage.locator('.message--user')
    assert(await user.count() === 1 && await user.innerText() === 'conversation restore',
      '刷新后必须恢复真实用户课题')
    const agent = derivedPage.locator('.message--agent')
    assert(await agent.count() === 1, '刷新后必须恢复 Agent 回答')
    assert((await agent.innerText()).includes('已从本机缓存恢复'), '恢复回答必须明确标识本机缓存')
    assert(await agent.locator('.message__papers').count() === 1, '恢复回答必须保留紧凑高亮文献列表')
  })

  await check('C15 刷新与切题均零请求重放', async () => {
    const before = { search: searchCalls, compare: compareCalls }
    const restoredId = await derivedPage.evaluate(() => JSON.parse(window.localStorage.getItem('yanban.projects.v1') ?? '[]')[0]?.id)
    const switcher = derivedPage.getByRole('combobox', { name: '当前课题', exact: true })
    await createProject(derivedPage)
    await switcher.selectOption(restoredId)
    await derivedPage.reload({ waitUntil: 'domcontentloaded' })
    await derivedInput.waitFor()
    await derivedPage.waitForTimeout(100)
    assert(searchCalls === before.search, `恢复过程重放了检索：${before.search} -> ${searchCalls}`)
    assert(compareCalls === before.compare, `恢复过程重放了比较：${before.compare} -> ${compareCalls}`)
    assert(await switcher.inputValue() !== '', '切题后必须仍有当前课题')
  })

  await check('C17 冻结示例的 Agent 矩阵摘要标明快照来源', async () => {
    await createProject(derivedPage)
    await derivedPage.getByRole('button', { name: '打开示例课题', exact: true }).click()
    const summary = derivedPage.locator('.message--agent .message__matrix')
    assert(await summary.count() === 1, '冻结示例必须在 Agent 中显示矩阵摘要')
    assert((await summary.innerText()).includes('冻结示例矩阵'), '冻结示例矩阵不得只显示裸计数')
    assert(await derivedPage.locator('.message--agent').getByRole('button', { name: '采用推荐并比较', exact: true }).count() === 0,
      '冻结示例不得渲染采用推荐动作：示例永不发起比较')
  })

  await check('C18 从冻结示例检索时 loading 显示当前 attempt query', async () => {
    const response = derivedPage.waitForResponse('**/functions/v1/app/search?*')
    await derivedInput.fill('sample loading attempt')
    await derivedSend.click()
    try {
      await derivedPage.locator('.message__status').filter({ hasText: '正在检索三源文献' }).waitFor()
      assert(await derivedPage.locator('.message--user').innerText() === 'sample loading attempt',
        '示例发起检索的 loading 用户消息不得保留示例 query')
      const samplePending = await derivedPage.evaluate(() => JSON.parse(window.localStorage.getItem('yanban.projects.v1') ?? '[]')
        .find(project => project.mode === 'sample')?.pendingQuery)
      assert(samplePending === undefined, '真实检索不得向冻结示例写入 pendingQuery')
    } finally {
      releaseSampleLoading()
    }
    await response
    await derivedStatus.filter({ hasText: '检索完成' }).waitFor({ state: 'attached' })
  })

  await check('C19 从冻结示例检索失败后显示当前 attempt query', async () => {
    await createProject(derivedPage)
    await derivedPage.getByRole('button', { name: '打开示例课题', exact: true }).click()
    const response = derivedPage.waitForResponse('**/functions/v1/app/search?*')
    await derivedInput.fill('sample failure attempt')
    await derivedSend.click()
    await response
    await derivedPage.getByRole('alert').waitFor()
    assert(await derivedPage.locator('.message--user').innerText() === 'sample failure attempt',
      '示例发起检索的 failure 用户消息不得保留示例 query')
  })

  await check('C20 刷新恢复 pending 时明确未完成且零重放', async () => {
    const switcher = derivedPage.getByRole('combobox', { name: '当前课题', exact: true })
    const pendingId = await derivedPage.evaluate(() => JSON.parse(window.localStorage.getItem('yanban.projects.v1') ?? '[]')
      .find(project => project.mode === 'live' && project.query === 'sample loading attempt')?.id)
    assert(typeof pendingId === 'string', '缺少带旧缓存的真实课题夹具')
    await switcher.selectOption(pendingId)
    await derivedInput.fill('pending restore attempt')
    await derivedSend.click()
    await derivedPage.waitForFunction(() => JSON.parse(window.localStorage.getItem('yanban.projects.v1') ?? '[]')[0]?.pendingQuery === 'pending restore attempt')
    const before = { search: searchCalls, compare: compareCalls }
    try {
      await derivedPage.reload({ waitUntil: 'domcontentloaded' })
    } finally {
      releasePendingLoading()
    }
    await derivedInput.waitFor()
    assert(searchCalls === before.search, `pending 刷新重放了检索：${before.search} -> ${searchCalls}`)
    assert(compareCalls === before.compare, `pending 刷新重放了比较：${before.compare} -> ${compareCalls}`)
    assert(await derivedPage.locator('.message--user').innerText() === 'pending restore attempt',
      'pending 刷新必须恢复未完成 query')
    const text = await derivedPage.locator('.message--agent').innerText()
    assert(text.includes('上次检索未完成，未自动重试'), `pending 刷新不得宣称已有缓存结果：${text}`)
    assert(text.includes('sample loading attempt'), 'pending 有旧论文时必须明确旧 project.query')
  })

  await check('C21 切题返回 pending 时保留旧来源标识且零重放', async () => {
    const pendingId = await derivedPage.evaluate(() => JSON.parse(window.localStorage.getItem('yanban.projects.v1') ?? '[]')[0]?.id)
    const before = { search: searchCalls, compare: compareCalls }
    const switcher = derivedPage.getByRole('combobox', { name: '当前课题', exact: true })
    await createProject(derivedPage)
    await switcher.selectOption(pendingId)
    assert(searchCalls === before.search, `pending 切题重放了检索：${before.search} -> ${searchCalls}`)
    assert(compareCalls === before.compare, `pending 切题重放了比较：${before.compare} -> ${compareCalls}`)
    const text = await derivedPage.locator('.message--agent').innerText()
    assert(text.includes('上次检索未完成，未自动重试'), '切题返回 pending 必须说明未自动重试')
    assert(text.includes('旧课题') && text.includes('sample loading attempt'), '旧推荐必须明确属于旧 query')
    assert(!text.includes('按当前课题相关度推荐'), 'pending 的旧推荐不得称为当前课题推荐')
    assert(await derivedPage.locator('.message--agent').getByRole('button', { name: '采用推荐并比较', exact: true }).count() === 0,
      'pending 态不得渲染采用推荐动作：旧课题推荐不能当作当前选择')
  })

  await check('C22 Agent 矩阵摘要沿用本次比较来源', async () => {
    const response = derivedPage.waitForResponse('**/functions/v1/app/search?*')
    await derivedInput.fill('matrix source attempt')
    await derivedSend.click()
    await response
    await derivedStatus.filter({ hasText: '检索完成' }).waitFor({ state: 'attached' })
    await activateTool(derivedPage, 'matrix')
    await waitForEntranceAnimations(derivedPage)
    const region = derivedPage.getByRole('region', { name: '比较矩阵', exact: true })
    const choices = region.locator('.matrix__option input[type="checkbox"]')
    assert(await choices.count() === 2, '矩阵来源测试需要两篇真实检索夹具论文')
    for (const index of [0, 1]) {
      const choice = choices.nth(index)
      await choice.focus()
      await choice.press('Space')
      await derivedPage.waitForFunction(
        ({ index, checkedCount }) => document.querySelectorAll('.matrix__option input[type="checkbox"]')[index]?.checked
          && document.querySelectorAll('.matrix__option input[type="checkbox"]:checked').length === checkedCount,
        { index, checkedCount: index + 1 },
      )
    }
    await region.getByRole('button', { name: '开始比较', exact: true }).click()
    const compareResponse = derivedPage.waitForResponse('**/functions/v1/app/compare*')
    await region.getByRole('button', { name: '确认发送并比较', exact: true }).click()
    await compareResponse
    await region.getByRole('status').filter({ hasText: '本次比较完成' }).waitFor()
    await derivedPage.waitForFunction(() => Object.keys(JSON.parse(window.localStorage.getItem('yanban.projects.v1') ?? '[]')[0]?.matrixCache ?? {}).length > 0)
    const summary = derivedPage.locator('.message--agent .message__matrix')
    assert(await summary.count() === 1, '比较完成后 Agent 必须显示矩阵摘要')
    assert((await summary.innerText()).includes('本次比较完成'), 'Agent 不得把本次比较摘要退化为裸计数')
  })

  await check('C23 恢复矩阵摘要标明本机缓存来源且零重放', async () => {
    const before = { search: searchCalls, compare: compareCalls }
    await derivedPage.reload({ waitUntil: 'domcontentloaded' })
    await derivedInput.waitFor()
    assert(await derivedPage.locator('.message--user').innerText() === 'matrix source attempt', '矩阵恢复必须保留课题')
    assert(searchCalls === before.search, `矩阵恢复重放了检索：${before.search} -> ${searchCalls}`)
    assert(compareCalls === before.compare, `矩阵恢复重放了比较：${before.compare} -> ${compareCalls}`)
    const summary = derivedPage.locator('.message--agent .message__matrix')
    assert(await summary.count() === 1, '恢复后 Agent 必须保留矩阵摘要')
    const text = await summary.innerText()
    assert(text.includes('来自本机缓存的矩阵'), `恢复矩阵必须标明缓存来源，实际：${text}`)
    assert(!text.includes('本次比较完成'), '刷新后的缓存矩阵不得仍称为本次比较')
  })

  await waitForEntranceAnimations(derivedPage)
  await capture(derivedPage, join(harness.evidenceDir, 'restored.png'), { fullPage: true })
  await check('C16 派生会话无浏览器运行错误', async () => {
    assert(derivedErrors.length === 0, `console errors: ${JSON.stringify(derivedErrors)}`)
  })
  await derivedPage.close()

  // Task 4: a fresh page keeps privacyAccepted=false so adoption must open the notice.
  const adoptPage = await browser.newPage({ viewport: { width: 1440, height: 1000 }, locale: 'zh-CN' })
  const adoptErrors = []
  let adoptCompareCalls = 0
  adoptPage.on('console', message => { if (message.type() === 'error') adoptErrors.push(message.text()) })
  adoptPage.on('pageerror', error => adoptErrors.push(String(error)))
  await adoptPage.route('**/functions/v1/app/search?*', route => {
    searchCalls += 1
    const query = new URL(route.request().url()).searchParams.get('q')
    const papers = query === 'adopt attempt' ? [CONVERSATION_PAPER, SECOND_CONVERSATION_PAPER] : [CONVERSATION_PAPER]
    return route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ papers, failedSources: [] }) })
  })
  await adoptPage.route('**/functions/v1/app/compare*', route => {
    adoptCompareCalls += 1
    const request = JSON.parse(route.request().postData() ?? '{}')
    const columns = request.columns ?? []
    // M2: one filled cell per fixture paper, each citing a continuous span of that paper's abstract;
    // every other cell stays 未知, so the receipt must read 填入 2 / 8 格，未知 6 格.
    const rows = (request.papers ?? []).map(paper => {
      const supported = ADOPT_CELL_EVIDENCE[paper.id]
      return {
        id: paper.id, title: paper.title,
        cells: Object.fromEntries(columns.map((column, index) => [column.key,
          supported !== undefined && index === 0
            ? { value: supported.answer, evidence: supported.evidence }
            : { value: '未知', evidence: '' }])),
      }
    })
    const total = rows.length * columns.length
    const filled = rows.reduce((sum, row) => sum + Object.values(row.cells).filter(cell => cell.value !== '未知').length, 0)
    return route.fulfill({
      status: 200, contentType: 'application/json',
      body: JSON.stringify({ requestId: request.requestId, matrix: { columns, rows, filled, total, unknown: total - filled }, quotaRemaining: 59 }),
    })
  })
  await adoptPage.goto(harness.baseUrl, { waitUntil: 'domcontentloaded' })
  await adoptPage.getByRole('heading', { level: 1 }).waitFor()
  const adoptInput = adoptPage.getByRole('textbox', { name: '课题关键词', exact: true })
  const adoptSend = adoptPage.getByRole('button', { name: '发送', exact: true })
  const adoptStatus = adoptPage.locator('.topic-search [role="status"]')

  await check('C24 采用推荐只打开隐私确认，确认前零模型调用', async () => {
    const response = adoptPage.waitForResponse('**/functions/v1/app/search?*')
    await adoptInput.fill('adopt attempt')
    await adoptSend.click()
    await response
    await adoptStatus.filter({ hasText: '检索完成' }).waitFor({ state: 'attached' })
    const adopt = adoptPage.locator('.message--agent').getByRole('button', { name: '采用推荐并比较', exact: true })
    assert(await adopt.count() === 1, '两篇合格论文必须出现采用推荐动作')
    const before = adoptCompareCalls
    await adopt.click()
    await assertMatrixOpen(adoptPage, '采用推荐必须激活矩阵面板')
    await adoptPage.getByRole('alertdialog').waitFor()
    // M1: give the count assertion a real observation window (one 250ms merge window plus margin),
    // so a mutant that keeps the notice but also offers the batch is caught by the count itself.
    const premature = await adoptPage.waitForResponse('**/functions/v1/app/compare*', { timeout: 600 })
      .then(() => true).catch(() => false)
    assert(!premature && adoptCompareCalls === before, `采用推荐不得直接调用模型（确认前 ${adoptCompareCalls - before} 次）`)
    const compareResponse = adoptPage.waitForResponse('**/functions/v1/app/compare*')
    await adoptPage.getByRole('button', { name: '确认发送并比较', exact: true }).click()
    await compareResponse
    assert(adoptCompareCalls === before + 1, '确认后必须恰好一次比较')
    await adoptPage.locator('.message--agent .message__matrix').filter({ hasText: '本次比较完成' }).waitFor()
    const receipt = await adoptPage.locator('.message--agent .message__matrix').innerText()
    assert(receipt.includes('填入 2 / 8 格，未知 6 格'), `摘要回执必须如实报告填格与未知：${receipt}`)
    assert(await adoptPage.locator('.message--agent').getByRole('button', { name: '查看矩阵和证据', exact: true }).count() === 1,
      '比较完成后 Agent 必须提供证据入口')
  })

  await check('C26 证据入口重新打开矩阵卡', async () => {
    // Same project as C24: matrix cached and the recommended pair still selected.
    // "Closing" the matrix now means switching the single-panel workspace back to another tab.
    await activateTool(adoptPage, 'screening')
    const open = adoptPage.locator('.message--agent').getByRole('button', { name: '查看矩阵和证据', exact: true })
    assert(await open.count() === 1, '缓存矩阵也必须提供证据入口')
    await open.click()
    await assertMatrixOpen(adoptPage, '证据入口必须激活矩阵面板')
    // M2: a filled cell must open the drawer with the exact verbatim abstract span highlighted.
    const fixture = ADOPT_CELL_EVIDENCE[CONVERSATION_PAPER.id]
    const cell = matrixPanel(adoptPage).getByRole('button', {
      name: `查看证据：《${CONVERSATION_PAPER.title}》的「方法」，${fixture.answer}`, exact: true,
    })
    assert(await cell.count() === 1, '带连续原文依据的格必须提供证据入口')
    await cell.click()
    const drawer = adoptPage.locator('dialog.drawer')
    await drawer.waitFor()
    assert((await drawer.locator('.drawer__value').innerText()).includes(fixture.answer), '证据抽屉必须显示该格结论')
    const mark = drawer.locator('.drawer__abstract mark')
    assert(await mark.count() === 1, '连续原文依据必须被逐字高亮')
    assert(await mark.innerText() === fixture.evidence, `高亮必须逐字等于引句：${await mark.innerText()}`)
    assert(await drawer.locator('.drawer__abstract').innerText() === CONVERSATION_PAPER.abstract,
      '证据抽屉必须展示完整摘要原文')
    assert(await drawer.locator('.drawer__note').filter({ hasText: '不在这篇摘要的连续原文中' }).count() === 0,
      '连续原文依据不得被判为非原文')
    await drawer.getByRole('button', { name: '关闭证据', exact: true }).click()
    await drawer.waitFor({ state: 'detached' })
  })

  await check('C25 不足两篇合格论文不显示采用推荐', async () => {
    const response = adoptPage.waitForResponse('**/functions/v1/app/search?*')
    await adoptInput.fill('adopt single')
    await adoptSend.click()
    await response
    await adoptStatus.filter({ hasText: '检索完成' }).waitFor({ state: 'attached' })
    assert(await adoptPage.locator('.message--agent').getByRole('button', { name: '采用推荐并比较', exact: true }).count() === 0,
      '不足两篇不得提供虚假采用入口')
    assert((await adoptPage.locator('.message--agent').innerText()).includes('不足 2 篇'), '必须说明无法形成比较建议')
  })

  await check('C27 采用推荐流程无浏览器运行错误', async () => {
    assert(adoptErrors.length === 0, `console errors: ${JSON.stringify(adoptErrors)}`)
  })
  await adoptPage.close()

  // I3: a fresh page keeps privacyAccepted=false, so replacing a full manual selection still has to
  // pass the privacy notice and spend exactly one comparison after confirmation.
  const replacePage = await browser.newPage({ viewport: { width: 1440, height: 1000 }, locale: 'zh-CN' })
  const replaceErrors = []
  let replaceCompareCalls = 0
  let replaceCompareIds = []
  replacePage.on('console', message => { if (message.type() === 'error') replaceErrors.push(message.text()) })
  replacePage.on('pageerror', error => replaceErrors.push(String(error)))
  await replacePage.route('**/functions/v1/app/search?*', route => {
    searchCalls += 1
    return route.fulfill({
      status: 200, contentType: 'application/json',
      body: JSON.stringify({ papers: [...REPLACEMENT_PAPERS, ...DISTRACTOR_PAPERS], failedSources: [] }),
    })
  })
  await replacePage.route('**/functions/v1/app/compare*', route => {
    replaceCompareCalls += 1
    const request = JSON.parse(route.request().postData() ?? '{}')
    replaceCompareIds = (request.papers ?? []).map(paper => paper.id).sort()
    const columns = request.columns ?? []
    const rows = (request.papers ?? []).map(paper => ({
      id: paper.id, title: paper.title,
      cells: Object.fromEntries(columns.map(column => [column.key, { value: '未知', evidence: '' }])),
    }))
    const total = rows.length * columns.length
    return route.fulfill({
      status: 200, contentType: 'application/json',
      body: JSON.stringify({ requestId: request.requestId, matrix: { columns, rows, filled: 0, total, unknown: total }, quotaRemaining: 59 }),
    })
  })
  await replacePage.goto(harness.baseUrl, { waitUntil: 'domcontentloaded' })
  await replacePage.getByRole('heading', { level: 1 }).waitFor()

  await check('C28 手工选满四篇后采用推荐恰好替换为推荐集', async () => {
    const response = replacePage.waitForResponse('**/functions/v1/app/search?*')
    await replacePage.getByRole('textbox', { name: '课题关键词', exact: true }).fill(REPLACEMENT_QUERY)
    await replacePage.getByRole('button', { name: '发送', exact: true }).click()
    await response
    await replacePage.locator('.topic-search [role="status"]').filter({ hasText: '检索完成' }).waitFor({ state: 'attached' })
    await activateTool(replacePage, 'matrix')
    const region = replacePage.getByRole('region', { name: '比较矩阵', exact: true })
    assert(await region.locator('.matrix__option input[type="checkbox"]').count() === 6,
      '选择替换夹具必须有六篇合格论文（推荐器截断为四篇）')
    // Two recommended plus two non-recommended: adoption must drop and add while already at the cap.
    const manual = [
      'Replacement cohort study two', 'Replacement cohort study three',
      'Unrelated survey five', 'Unrelated survey six',
    ]
    for (const title of manual) {
      const choice = region.locator('.matrix__option').filter({ hasText: `《${title}》` }).locator('input[type="checkbox"]')
      await choice.focus()
      await choice.press('Space')
      await replacePage.waitForFunction(
        name => [...document.querySelectorAll('.matrix__option')]
          .some(option => option.textContent.includes(`《${name}》`) && option.querySelector('input')?.checked),
        title,
      )
    }
    const beforeCalls = replaceCompareCalls
    const manualSelection = await selectionKeys(replacePage, [])
    assert(manualSelection.checked.length === 4, `手工选择必须先选满 4 篇：${JSON.stringify(manualSelection.checked)}`)
    const adopt = replacePage.locator('.message--agent').getByRole('button', { name: '采用推荐并比较', exact: true })
    assert(await adopt.count() === 1, '六篇合格论文必须出现采用推荐动作')
    await adopt.click()
    const { checked, expected } = await selectionKeys(replacePage, REPLACEMENT_PAPERS.map(paper => paper.title))
    assert(expected.every(key => typeof key === 'string'), '夹具必须能定位推荐论文的勾选框')
    assert(checked.length === expected.length && expected.every(key => checked.includes(key)),
      `采用推荐后勾选必须恰为推荐 key 集：${JSON.stringify({ checked, expected })}`)
    await replacePage.getByRole('alertdialog').waitFor()
    const premature = await replacePage.waitForResponse('**/functions/v1/app/compare*', { timeout: 600 })
      .then(() => true).catch(() => false)
    assert(!premature && replaceCompareCalls === beforeCalls,
      `替换选择不得直接调用模型（确认前 ${replaceCompareCalls - beforeCalls} 次）`)
    const compareResponse = replacePage.waitForResponse('**/functions/v1/app/compare*')
    await replacePage.getByRole('button', { name: '确认发送并比较', exact: true }).click()
    await compareResponse
    assert(replaceCompareCalls === beforeCalls + 1, `确认后必须恰好一次比较，实际 ${replaceCompareCalls - beforeCalls} 次`)
    assert(JSON.stringify(replaceCompareIds) === JSON.stringify(REPLACEMENT_PAPERS.map(paper => paper.id).sort()),
      `比较请求必须只含推荐论文：${JSON.stringify(replaceCompareIds)}`)
    await replacePage.locator('.message--agent .message__matrix').filter({ hasText: '本次比较完成' }).waitFor()
  })

  await check('C29 选择替换流程无浏览器运行错误', async () => {
    assert(replaceErrors.length === 0, `console errors: ${JSON.stringify(replaceErrors)}`)
  })
  await replacePage.close()

  // I2: while the inspector is collapsed only the slim rail shows (no tool panel in the DOM), and
  // below 1280px the tools are an off-canvas drawer, so adoption must reveal the panel holding the matrix card and the notice.
  const toolsPage = await browser.newPage({ viewport: { width: 1440, height: 1000 }, locale: 'zh-CN' })
  const toolsErrors = []
  let toolsCompareCalls = 0
  toolsPage.on('console', message => { if (message.type() === 'error') toolsErrors.push(message.text()) })
  toolsPage.on('pageerror', error => toolsErrors.push(String(error)))
  await toolsPage.route('**/functions/v1/app/search?*', route => {
    searchCalls += 1
    return route.fulfill({
      status: 200, contentType: 'application/json',
      body: JSON.stringify({ papers: [CONVERSATION_PAPER, SECOND_CONVERSATION_PAPER], failedSources: [] }),
    })
  })
  await toolsPage.route('**/functions/v1/app/compare*', route => {
    toolsCompareCalls += 1
    const request = JSON.parse(route.request().postData() ?? '{}')
    const columns = request.columns ?? []
    const rows = (request.papers ?? []).map(paper => ({
      id: paper.id, title: paper.title,
      cells: Object.fromEntries(columns.map(column => [column.key, { value: '未知', evidence: '' }])),
    }))
    const total = rows.length * columns.length
    return route.fulfill({
      status: 200, contentType: 'application/json',
      body: JSON.stringify({ requestId: request.requestId, matrix: { columns, rows, filled: 0, total, unknown: total }, quotaRemaining: 59 }),
    })
  })
  await toolsPage.goto(harness.baseUrl, { waitUntil: 'domcontentloaded' })
  await toolsPage.getByRole('heading', { level: 1 }).waitFor()
  const tools = toolsPage.locator('.shell__tools')
  const toolsAdopt = toolsPage.locator('.message--agent').getByRole('button', { name: '采用推荐并比较', exact: true })

  await check('C30 桌面收起工具后采用推荐仍展开工具容器', async () => {
    const response = toolsPage.waitForResponse('**/functions/v1/app/search?*')
    await toolsPage.getByRole('textbox', { name: '课题关键词', exact: true }).fill('tools reveal attempt')
    await toolsPage.getByRole('button', { name: '发送', exact: true }).click()
    await response
    await toolsPage.locator('.topic-search [role="status"]').filter({ hasText: '检索完成' }).waitFor({ state: 'attached' })
    // The desktop inspector starts collapsed: the slim rail is always visible but no tool panel
    // is in the DOM, so "collapsed" is asserted on the shell class / absent panel, not on the aside.
    assert(await toolsPage.locator('.shell').evaluate(node => !node.classList.contains('shell--inspector')),
      '夹具前置：桌面概览默认收起')
    assert(await toolsPage.locator('.tool-panel').count() === 0, '夹具前置：收起时不得有展开的工具面板')
    assert(await toolsAdopt.count() === 1, '两篇合格论文必须出现采用推荐动作')
    await toolsAdopt.click()
    assert(await toolsPage.locator('.shell').evaluate(node => node.classList.contains('shell--inspector')),
      '采用推荐必须展开承载矩阵卡的工具容器')
    const bounds = await matrixPanel(toolsPage).boundingBox()
    assert(bounds !== null && bounds.width > 0, '采用推荐必须展开承载矩阵卡的工具容器')
    await assertMatrixOpen(toolsPage, '工具容器展开后矩阵面板必须激活')
    await toolsPage.getByRole('alertdialog').waitFor()
    assert(toolsCompareCalls === 0, `展开工具容器不得触发模型调用（${toolsCompareCalls} 次）`)
    await capture(toolsPage, join(harness.evidenceDir, 'tools-revealed-desktop.png'), { fullPage: true })
    await toolsPage.getByRole('button', { name: '取消', exact: true }).click()
    await toolsPage.getByRole('alertdialog').waitFor({ state: 'detached' })
  })

  await check('C31 窄屏抽屉关闭时采用推荐仍打开工具抽屉', async () => {
    // Switch away from the matrix at desktop width first, so the narrow assertion cannot pass on a stale active panel.
    // The rail is always visible on desktop, so this activation is unconditional.
    await activateTool(toolsPage, 'screening')
    await toolsPage.setViewportSize({ width: 390, height: 844 })
    await toolsPage.waitForFunction(() => window.matchMedia('(max-width: 1279px)').matches)
    assert(await tools.getAttribute('data-open') === 'false', '夹具前置：窄屏工具抽屉必须默认关闭')
    await toolsAdopt.click()
    assert(await tools.getAttribute('data-open') === 'true', '窄屏采用推荐必须打开工具抽屉')
    await toolsPage.waitForFunction(() => {
      const bounds = document.querySelector('.shell__tools')?.getBoundingClientRect()
      return bounds !== undefined && bounds.x >= 0 && bounds.right <= window.innerWidth + 1
    })
    await assertMatrixOpen(toolsPage, '窄屏采用推荐必须激活矩阵面板')
    await toolsPage.getByRole('alertdialog').waitFor()
    assert(toolsCompareCalls === 0, `窄屏展开抽屉不得触发模型调用（${toolsCompareCalls} 次）`)
    // Viewport-only: a fullPage capture stitches the fixed drawer over scrolled content and misreads.
    await capture(toolsPage, join(harness.evidenceDir, 'tools-revealed-390.png'))
  })

  await check('C32 工具容器可见性流程无浏览器运行错误', async () => {
    assert(toolsErrors.length === 0, `console errors: ${JSON.stringify(toolsErrors)}`)
  })
  await toolsPage.close()
  await writeEvidence('browser-evidence.json', {
    suite: 'conversation', searchCalls, compareCalls, scenarios, failures,
  }, harness.evidenceDir)
  console.log(`[conversation] ${scenarios.length - failures.length}/${scenarios.length} passed`)
  if (failures.length > 0) throw new Error(`conversation failures: ${failures.map(item => item.name).join(', ')}`)
}

if (isDirectRun(import.meta.url)) {
  withHarness(run, { outputDir: evidenceDir }).catch(error => {
    console.error(`conversation e2e FAILED\n${error instanceof Error ? error.stack ?? error.message : String(error)}`)
    process.exitCode = 1
  })
}
