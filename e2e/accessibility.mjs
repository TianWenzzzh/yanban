/**
 * Task 11 browser scenarios: 键盘焦点、提示文案一致性、role/可访问名称与 reduced motion.
 *
 * Runs against the real `dist` build served by `vite preview` in local Edge (e2e/harness.mjs).
 * Only the two same-origin API routes are ever requested and both are fulfilled from fixtures;
 * no real literature source, model, database, cloud Function or other host is contacted.
 *
 * Scenario map (controller rulings F4/F5 + plan Task 11 Step 1 a11y assertions):
 *   1 F4: the inline privacy alertdialog focuses 取消 on open, Escape cancels, focus returns
 *     to the trigger button (the ProjectSwitcher delete-dialog pattern)
 *   2 F5: with the notice open and a valid selection the guidance no longer contradicts the
 *     state; with an invalid selection the original guidance is consistent again
 *   3 roles & names: status/alert regions carry text (colour is not the only channel), every
 *     button has an accessible name, every field is labelled, reduced motion is honoured
 *   4 mobile sample at 390px: no overflow, named buttons, drawer Escape restores cell focus
 *
 * Evidence folder defaults to artifacts/2026-11-07-task-11-a11y (GREEN). The RED capture overrides
 * it with A11Y_EVIDENCE=2026-11-07-task-11-a11y-red; the two rounds never share a directory.
 */
import { readFile } from 'node:fs/promises'
import { createRequire } from 'node:module'
import { dirname, join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

import { DEFAULT_COLUMNS } from '../functions/core/project.ts'
import { matrixCacheKey, validateMatrixPayload } from '../functions/core/matrix.ts'
import { paperKey } from '../functions/core/paper.ts'

import { activateTool, assert, capture, isDirectRun, openLibraryDetails, openToolCards, withHarness, writeEvidence } from './harness.mjs'

const evidenceDir = resolve(
  dirname(fileURLToPath(import.meta.url)), '..', 'artifacts',
  process.env.A11Y_EVIDENCE || '2026-11-07-task-11-a11y',
)
const samplePapersPath = resolve(dirname(fileURLToPath(import.meta.url)), '..', 'src', 'demo', 'papers.json')
const sampleMatrixPath = resolve(dirname(fileURLToPath(import.meta.url)), '..', 'src', 'demo', 'sample-matrix.json')

const SEARCH_ROUTE = /\/functions\/v1\/app\/search(?:\?.*)?$/
const COMPARE_ROUTE = /\/functions\/v1\/app\/compare(?:\?.*)?$/
const OLD_GUIDANCE = '选择 2–4 篇有摘要的论文后点击'
const READY_GUIDANCE = '选择已就绪，请确认发送或取消本次比较。'
const SETTLE_TIMEOUT_MS = 5_000
const TOOL_KEYS = ['screening', 'matrix', 'followup', 'writing', 'trace', 'dashboard', 'storyline', 'mindmap', 'contrast', 'overview', 'assistant']

const sleep = ms => new Promise(done => setTimeout(done, ms))

/* ------------------------------------------------------------------ fixtures */

const AX_A = {
  id: 'ax-a', title: 'Tree of Thoughts with Audited Evidence',
  abstract: 'We search over reasoning branches and keep the promising ones; the reported success rate rises by 15 points on Game of 24.',
  authors: ['Shunyu Yao'], year: 2023, doi: null,
  url: 'https://example.test/ax-a', source: 'arxiv', status: 'unread', exclusionReason: '', key: '',
}
const AX_B = {
  id: 'ax-b', title: 'Verbal Feedback for Language Agents',
  abstract: 'Agents store reflections in episodic memory and retry; the pass rate reaches 91 percent on HumanEval.',
  authors: ['Noah Shinn'], year: 2023, doi: null,
  url: 'https://example.test/ax-b', source: 'crossref', status: 'unread', exclusionReason: '', key: '',
}

function ok(papers, failedSources = []) {
  return { status: 200, contentType: 'application/json; charset=utf-8', body: JSON.stringify({ papers, failedSources }) }
}
function httpError(status, code) {
  return { status, contentType: 'application/json; charset=utf-8', body: JSON.stringify({ error: code }) }
}
function compareResponse(body) {
  const rows = body.papers.map(paper => {
    const rowCells = {}
    for (const column of body.columns) {
      rowCells[column.key] = paper.id === 'ax-a' && column.key === 'method'
        ? { value: '在推理分支上搜索', evidence: 'We search over reasoning branches' }
        : { value: '未知', evidence: '' }
    }
    return { id: paper.id, title: paper.title, cells: rowCells }
  })
  const matrix = { columns: body.columns, rows, filled: 1, total: rows.length * body.columns.length, unknown: rows.length * body.columns.length - 1 }
  return { status: 200, contentType: 'application/json; charset=utf-8', body: JSON.stringify({ requestId: body.requestId, matrix }) }
}

async function sampleSeed() {
  const snapshot = JSON.parse(await readFile(samplePapersPath, 'utf8'))
  const payload = JSON.parse(await readFile(sampleMatrixPath, 'utf8'))
  const papers = snapshot.papers.map(paper => ({ ...paper, key: paperKey(paper), source: 'sample', status: 'unread', exclusionReason: '' }))
  const matrix = validateMatrixPayload(payload, papers, DEFAULT_COLUMNS)
  const project = {
    schemaVersion: 1, id: 'sample-reasoning-and-tools', title: '冻结示例：推理、反思与工具使用',
    query: 'reasoning agents and tool use', mode: 'sample', papers,
    seenKeys: papers.map(paper => paper.key), columns: DEFAULT_COLUMNS,
    matrixCache: { [matrixCacheKey(papers, DEFAULT_COLUMNS)]: matrix },
    createdAt: snapshot.fetchedAt, updatedAt: snapshot.fetchedAt,
    lastCheckedAt: null, lastCheckFailedSources: [],
  }
  return { raw: JSON.stringify([project]), papers }
}
const seedInit = raw => ({ content: `window.localStorage.setItem('yanban.projects.v1', ${JSON.stringify(raw)})` })

/* ------------------------------------------------------------------ app harness */

async function openApp(browser, harness, { search, compare, initScripts = [] }) {
  const context = await browser.newContext({ viewport: { width: 1440, height: 1000 }, locale: 'zh-CN' })
  context.setDefaultTimeout(6_000)
  const page = await context.newPage()
  const trace = { searchCalls: [], compareCalls: [], blocked: [], requestFailures: [], console: [] }

  page.on('request', request => { if (!request.url().startsWith(harness.baseUrl)) trace.blocked.push(request.url()) })
  page.on('requestfailed', request => trace.requestFailures.push({ url: request.url(), error: request.failure()?.errorText ?? 'unknown' }))
  page.on('console', message => {
    if (message.type() === 'error' || message.type() === 'warning') trace.console.push({ type: message.type(), text: message.text() })
  })
  page.on('pageerror', error => trace.console.push({ type: 'pageerror', text: String(error) }))

  for (const initScript of initScripts) await context.addInitScript(initScript)

  await context.route('**/*', route => {
    const url = new URL(route.request().url())
    if (url.hostname === '127.0.0.1' && String(url.port) === String(harness.port)) return route.continue()
    trace.blocked.push(route.request().url())
    return route.abort('blockedbyclient')
  })
  await context.route(SEARCH_ROUTE, async route => {
    trace.searchCalls.push(route.request().url())
    const descriptor = search(route.request().url(), trace.searchCalls.length - 1)
    try {
      if (descriptor.delayMs) await sleep(descriptor.delayMs)
      await route.fulfill({
        status: descriptor.status ?? 200,
        contentType: descriptor.contentType ?? 'application/json; charset=utf-8',
        headers: descriptor.headers, body: descriptor.body ?? '',
      })
    } catch { /* deliberately cancelled by the page */ }
  })
  await context.route(COMPARE_ROUTE, async route => {
    const raw = route.request().postData() ?? ''
    let parsed = null
    try { parsed = JSON.parse(raw) } catch { /* scenarios assert on the raw body instead */ }
    trace.compareCalls.push({ url: route.request().url(), raw, body: parsed })
    const descriptor = compare(parsed, trace.compareCalls.length - 1, raw)
    try {
      if (descriptor.delayMs) await sleep(descriptor.delayMs)
      await route.fulfill({
        status: descriptor.status ?? 200,
        contentType: descriptor.contentType ?? 'application/json; charset=utf-8',
        headers: descriptor.headers, body: descriptor.body ?? '',
      })
    } catch { /* superseded */ }
  })

  await page.goto(`${harness.baseUrl}/`, { waitUntil: 'domcontentloaded' })
  // The rail is a single-panel tab workspace now; the notice/guidance/drawer scenarios assert
  // inside the matrix panel, so make it the active tool up front.
  await openToolCards(page, 'matrix')
  await openLibraryDetails(page)

  const finish = async ({ abortedRequests = 0, allowedStatuses = [] } = {}) => {
    await context.close()
    assert(trace.blocked.length === 0, `requests left the preview origin: ${JSON.stringify(trace.blocked)}`)
    const pageErrors = trace.console.filter(entry => entry.type === 'pageerror')
    assert(pageErrors.length === 0, `uncaught page errors: ${JSON.stringify(pageErrors)}`)
    const allowed = allowedStatuses.map(String)
    const declared = []
    const unexplained = []
    for (const entry of trace.console.filter(message => message.type === 'error')) {
      const status = /status of (\d{3})/.exec(entry.text)?.[1]
      if (status !== undefined && allowed.includes(status)) declared.push(entry)
      else unexplained.push(entry)
    }
    assert(unexplained.length === 0, `unexplained console errors: ${JSON.stringify(unexplained)}`)
    const cancels = trace.requestFailures.filter(failure =>
      failure.error === 'net::ERR_ABORTED' && /\/functions\/v1\/app\/(search|compare)/.test(failure.url))
    const otherFailures = trace.requestFailures.filter(failure => !cancels.includes(failure))
    assert(otherFailures.length === 0, `unexpected request failures: ${JSON.stringify(otherFailures)}`)
    assert(cancels.length === abortedRequests,
      `expected ${abortedRequests} deliberately cancelled bodies, saw ${JSON.stringify(cancels)}`)
    return {
      searchCalls: trace.searchCalls.length,
      compareCalls: trace.compareCalls.length,
      requestFailures: trace.requestFailures,
      consoleMessages: trace.console,
      declaredResourceErrors: declared,
    }
  }
  return { context, page, trace, finish }
}

/* ------------------------------------------------------------------ probes */

async function until(probe, message) {
  const deadline = Date.now() + SETTLE_TIMEOUT_MS
  for (;;) {
    const result = await probe()
    if (result.ok) return result.value
    if (Date.now() >= deadline) throw new Error(message ?? `condition not met within ${SETTLE_TIMEOUT_MS}ms`)
    await sleep(80)
  }
}

const forms = page => ({
  input: page.getByRole('textbox', { name: '课题关键词' }),
  search: page.getByRole('button', { name: '发送', exact: true }),
})
const matrixRegion = page => page.getByRole('region', { name: '比较矩阵' })
const notice = page => matrixRegion(page).getByRole('alertdialog')
const drawer = page => page.getByRole('dialog', { name: '证据原文' })
const compareButton = page => matrixRegion(page).getByRole('button', { name: '开始比较', exact: true })
const checkboxFor = (page, paper) => matrixRegion(page).getByRole('checkbox', { name: paper.title })

async function submitSearch(page, query) {
  await forms(page).input.fill(query)
  await forms(page).search.click()
  await openLibraryDetails(page)
}
async function expectPapers(page, papers, where) {
  const expected = papers.map(paper => paper.title).sort()
  return until(async () => {
    const titles = (await page.getByRole('article').getByRole('link').evaluateAll(nodes => nodes.map(node => node.textContent ?? ''))).sort()
    return { ok: JSON.stringify(titles) === JSON.stringify(expected), value: titles }
  }, `${where}: expected ${JSON.stringify(expected)}`)
}
async function expectAbsent(locator, what) {
  return until(async () => ({ ok: (await locator.count()) === 0 }), `${what}: still present`)
}
async function expectUntilVisible(locator, what) {
  try { await locator.first().waitFor({ state: 'visible' }) } catch { throw new Error(`${what}: not visible`) }
}
async function checkBox(page, paper) {
  const box = checkboxFor(page, paper)
  const deadline = Date.now() + SETTLE_TIMEOUT_MS
  for (;;) {
    if (await box.isChecked().catch(() => false)) return
    if (Date.now() >= deadline) throw new Error(`selecting 《${paper.title}》 never stuck`)
    if (await box.isEnabled().catch(() => false)) await box.click({ timeout: 1_500 }).catch(() => undefined)
    await sleep(60)
  }
}
const activeName = page => page.evaluate(() => {
  const node = document.activeElement
  if (!(node instanceof HTMLElement)) return ''
  return node.getAttribute('aria-label') ?? (node.textContent ?? '').trim()
})
const focusInsideNotice = page => page.evaluate(() => {
  const active = document.activeElement
  return active instanceof HTMLElement && active.closest('[role="alertdialog"]') !== null
})

/** Visible buttons without an accessible name, and visible fields without a label. */
async function auditNamesAndLabels(page) {
  return page.evaluate(() => {
    const unnamedButtons = []
    for (const button of document.querySelectorAll('button')) {
      const rect = button.getBoundingClientRect()
      if (rect.width === 0 || rect.height === 0) continue
      const name = (button.getAttribute('aria-label') ?? button.textContent ?? '').trim()
      if (name === '') unnamedButtons.push(button.outerHTML.slice(0, 120))
    }
    const unlabelledFields = []
    for (const field of document.querySelectorAll('input, select, textarea')) {
      const rect = field.getBoundingClientRect()
      if (rect.width === 0 || rect.height === 0) continue
      const labelled = (field.labels?.length ?? 0) > 0 || (field.getAttribute('aria-label') ?? '') !== ''
      if (!labelled) unlabelledFields.push(field.outerHTML.slice(0, 120))
    }
    return { unnamedButtons, unlabelledFields }
  })
}

/** Only the active tabpanel is exposed, so visit every tool tab to keep the old all-cards coverage. */
async function auditAllToolTabs(page) {
  const combined = { unnamedButtons: [], unlabelledFields: [] }
  for (const key of TOOL_KEYS) {
    await activateTool(page, key)
    const audit = await auditNamesAndLabels(page)
    combined.unnamedButtons.push(...audit.unnamedButtons)
    combined.unlabelledFields.push(...audit.unlabelledFields)
  }
  return combined
}

/* ------------------------------------------------------------------ scenario 1: F4 notice focus + Escape */

async function noticeFocusEscapeScenario(browser, harness) {
  const app = await openApp(browser, harness, {
    search: () => ok([AX_A, AX_B]),
    compare: body => compareResponse(body),
  })
  const { page } = app
  try {
    await forms(page).input.waitFor()
    await submitSearch(page, 'focus probe')
    await expectPapers(page, [AX_A, AX_B], 'library before the notice')
    await checkBox(page, AX_A)
    await checkBox(page, AX_B)
    await until(async () => ({ ok: await compareButton(page).isEnabled() }), 'compare enabled')

    // Open: focus lands on the safe default action (取消) inside the alertdialog.
    await compareButton(page).click()
    await expectUntilVisible(notice(page), 'privacy notice')
    await until(async () => ({ ok: await focusInsideNotice(page) }), 'F4: focus must move into the notice')
    assert(await activeName(page) === '取消', `F4: the default focus is 取消, got ${JSON.stringify(await activeName(page))}`)
    assert(app.trace.compareCalls.length === 0, 'opening the notice sends nothing')
    const focusShot = join(harness.evidenceDir, 'desktop-1440x1000-notice-focus.png')
    await capture(page, focusShot, { fullPage: true })

    // The pointer-opened frame above cannot show a ring: `:focus-visible` only matches once the
    // modality is keyboard. Press Tab inside the dialog and require the ring to be painted.
    await page.keyboard.press('Tab')
    assert(await focusInsideNotice(page), 'F4: Tab inside the alertdialog must keep focus trapped in the notice')
    const ring = await page.evaluate(() => {
      const el = document.activeElement
      const style = getComputedStyle(el)
      return {
        name: (el?.textContent ?? '').trim().slice(0, 12),
        focusVisible: el?.matches(':focus-visible') ?? false,
        outlineStyle: style.outlineStyle,
        outlineWidth: style.outlineWidth,
      }
    })
    assert(ring.focusVisible === true && ring.outlineStyle !== 'none' && parseFloat(ring.outlineWidth) >= 2,
      `keyboard focus inside the notice must be visible: ${JSON.stringify(ring)}`)
    const keyboardShot = join(harness.evidenceDir, 'desktop-1440x1000-notice-focus-keyboard.png')
    await capture(page, keyboardShot, { fullPage: true })

    // Escape cancels and hands focus back to the trigger button.
    await notice(page).getByRole('button', { name: '取消', exact: true }).press('Escape')
    await expectAbsent(notice(page), 'notice after Escape')
    assert(await activeName(page) === '开始比较',
      `F4: Escape must restore focus to the trigger, got ${JSON.stringify(await activeName(page))}`)
    assert(app.trace.compareCalls.length === 0, 'Escape sends nothing')

    // The explicit 取消 button behaves the same way.
    await compareButton(page).click()
    await expectUntilVisible(notice(page), 'notice reopened')
    await notice(page).getByRole('button', { name: '取消' }).click()
    await expectAbsent(notice(page), 'notice after 取消')
    assert(await activeName(page) === '开始比较',
      `F4: 取消 must restore focus to the trigger, got ${JSON.stringify(await activeName(page))}`)

    // Confirm still works end to end after the focus changes.
    await compareButton(page).click()
    await expectUntilVisible(notice(page), 'notice for the confirm path')
    await notice(page).getByRole('button', { name: '确认发送并比较' }).click()
    await matrixRegion(page).getByRole('status').getByText(/比较完成/).waitFor()
    assert(app.trace.compareCalls.length === 1, 'confirm sent exactly one request')

    const receipts = await app.finish()
    return {
      ...receipts,
      screenshots: [{ path: focusShot, viewport: '1440x1000', state: 'privacy notice open with 取消 focused' }],
    }
  } catch (error) {
    await app.context.close()
    throw error
  }
}

/* ------------------------------------------------------------------ scenario 2: F5 guidance consistency */

async function noticeGuidanceScenario(browser, harness) {
  const app = await openApp(browser, harness, {
    search: () => ok([AX_A, AX_B]),
    compare: body => compareResponse(body),
  })
  const { page } = app
  try {
    await forms(page).input.waitFor()
    await submitSearch(page, 'guidance probe')
    await expectPapers(page, [AX_A, AX_B], 'library before the notice')
    await checkBox(page, AX_A)
    await checkBox(page, AX_B)
    await compareButton(page).click()
    await expectUntilVisible(notice(page), 'privacy notice with a valid selection')

    // F5: the selection is already valid, so the "select 2-4 papers" guidance contradicts the state.
    const regionText = await matrixRegion(page).innerText()
    assert(!regionText.includes(OLD_GUIDANCE),
      `F5: the contradictory guidance must be gone while the notice is open with a valid selection, got: ${regionText}`)
    assert(regionText.includes('选择已就绪'),
      `F5: the state-consistent guidance is required, got: ${regionText}`)
    const receiptText = await matrixRegion(page).getByRole('status').innerText()
    assert(receiptText === READY_GUIDANCE, `F5: the status receipt states the ready state, got: ${receiptText}`)
    assert(regionText.split(READY_GUIDANCE).length - 1 === 1, 'F5: ready guidance must appear exactly once')
    const guidanceShot = join(harness.evidenceDir, 'desktop-1440x1000-notice-guidance.png')
    await capture(page, guidanceShot, { fullPage: true })

    // Negative control: with an invalid selection the original guidance is consistent again.
    await notice(page).getByRole('button', { name: '取消' }).click()
    await expectAbsent(notice(page), 'notice after cancel')
    await checkboxFor(page, AX_B).click()
    await sleep(120)
    const invalidText = await matrixRegion(page).innerText()
    assert(invalidText.includes(OLD_GUIDANCE),
      `with one selected paper the original guidance is the consistent one, got: ${invalidText}`)
    assert(invalidText.split(OLD_GUIDANCE).length - 1 === 1, 'selection guidance must appear exactly once')
    assert(app.trace.compareCalls.length === 0, 'no request on this path')

    const receipts = await app.finish()
    return {
      ...receipts, readyReceipt: receiptText,
      screenshots: [{ path: guidanceShot, viewport: '1440x1000', state: 'notice open, valid selection, consistent guidance' }],
    }
  } catch (error) {
    await app.context.close()
    throw error
  }
}

/* ------------------------------------------------------------------ scenario 3: roles, names, reduced motion */

async function rolesNamesMotionScenario(browser, harness) {
  const app = await openApp(browser, harness, {
    search: (url, index) => (index === 0 ? { ...ok([AX_A]), delayMs: 700 } : httpError(500, 'internal_error')),
    compare: () => { throw new Error('no compare on this path') },
  })
  const { page } = app
  try {
    await forms(page).input.waitFor()
    // Every status region carries text: colour is never the only state channel. The idle search
    // receipt stays empty until a real state exists (clarity contract), so audit the receipts once
    // the first search has settled. Only the active tabpanel is exposed, so read the matrix receipt
    // from its tab and the follow-up receipt from its own panel; the search receipt stays in the main column.
    const readStatuses = scope => scope.evaluateAll(nodes => nodes.map(node => ({
      text: (node.textContent ?? '').trim(), state: node.getAttribute('data-state'),
    })))
    const idleStatus = (await page.locator('.topic-search').getByRole('status').innerText()).trim()
    assert(idleStatus === '', `the idle search receipt must stay empty until a real state exists: ${idleStatus}`)

    const initialAudit = await auditAllToolTabs(page)
    assert(initialAudit.unnamedButtons.length === 0, `unnamed buttons: ${JSON.stringify(initialAudit.unnamedButtons)}`)
    assert(initialAudit.unlabelledFields.length === 0, `unlabelled fields: ${JSON.stringify(initialAudit.unlabelledFields)}`)

    // Loading is expressed in text plus data-state, not colour alone.
    await forms(page).input.fill('roles probe')
    await forms(page).search.click()
    await openLibraryDetails(page)
    await page.locator('.topic-search').getByRole('status').getByText(/正在检索/).waitFor()
    assert(await forms(page).search.isDisabled(), 'loading disables the submit')
    await page.locator('.topic-search').getByRole('status').getByText(/检索完成/).waitFor()

    await activateTool(page, 'matrix')
    const statuses = await readStatuses(page.getByRole('status'))
    await activateTool(page, 'followup')
    statuses.push(...await readStatuses(page.locator('.tool-workspace__section[data-tool="followup"]').getByRole('status')))
    assert(statuses.length >= 3, `search/matrix/follow-up receipts exist, saw ${statuses.length}`)
    assert(statuses.every(status => status.text !== ''), 'every status region has textual content')

    // Failure is a role=alert with stable text.
    await submitSearch(page, 'failing roles probe')
    await page.getByRole('alert').getByText(/检索失败/).waitFor()
    const alertText = await page.getByRole('alert').innerText()
    assert(!alertText.includes('internal_error') && !alertText.includes('{'), `stable alert wording: ${alertText}`)

    // Reduced motion: transitions are disabled by the existing media rule.
    await page.emulateMedia({ reducedMotion: 'reduce' })
    const motion = await page.evaluate(() => {
      const button = document.querySelector('button')
      const style = getComputedStyle(button)
      return { transitionDuration: style.transitionDuration, animationDuration: style.animationDuration }
    })
    assert(motion.transitionDuration === '0s', `reduced motion must disable transitions, got ${JSON.stringify(motion)}`)

    const finalAudit = await auditAllToolTabs(page)
    assert(finalAudit.unnamedButtons.length === 0 && finalAudit.unlabelledFields.length === 0,
      `names/labels after the failure state: ${JSON.stringify(finalAudit)}`)
    const shot = join(harness.evidenceDir, 'desktop-1440x1000-roles-alert.png')
    // The frame exists to prove reduced motion is honoured, so motion-suppression here is the claim,
    // not a blind spot: declare it (run-all records instrumentInert for such frames).
    await capture(page, shot, { fullPage: true, staticByDesign: true })
    const receipts = await app.finish({ allowedStatuses: [500] })
    return {
      ...receipts, statuses, motion, alert: alertText,
      screenshots: [{ path: shot, viewport: '1440x1000', state: 'failure alert + textual receipts under reduced motion' }],
    }
  } catch (error) {
    await app.context.close()
    throw error
  }
}

/* ------------------------------------------------------------------ scenario 4: mobile sample a11y */

async function mobileSampleA11yScenario(browser, harness) {
  const seed = await sampleSeed()
  const app = await openApp(browser, harness, {
    search: () => { throw new Error('the sample must never search') },
    compare: () => { throw new Error('the sample must never compare') },
    initScripts: [seedInit(seed.raw)],
  })
  const { page } = app
  try {
    await forms(page).input.waitFor()
    await expectPapers(page, seed.papers, 'sample library')
    await page.setViewportSize({ width: 390, height: 844 })
    await page.getByRole('button', { name: '展开工具：切换课题工具栏' }).click()
    await sleep(300)
    const metrics = await page.evaluate(() => ({
      scrollWidth: document.documentElement.scrollWidth, innerWidth: window.innerWidth,
    }))
    assert(metrics.scrollWidth <= metrics.innerWidth, `mobile overflow: ${metrics.scrollWidth} > ${metrics.innerWidth}`)
    const audit = await auditNamesAndLabels(page)
    assert(audit.unnamedButtons.length === 0, `mobile unnamed buttons: ${JSON.stringify(audit.unnamedButtons)}`)
    assert(audit.unlabelledFields.length === 0, `mobile unlabelled fields: ${JSON.stringify(audit.unlabelledFields)}`)
    const mobileShot = join(harness.evidenceDir, 'mobile-390x844-sample.png')
    await capture(page, mobileShot, { fullPage: true })

    // Drawer: focus moves in, Escape closes and restores the cell focus at 390px.
    const trigger = matrixRegion(page).getByRole('button', { name: /^查看证据：《ReAct/ }).first()
    const triggerName = await trigger.evaluate(node => node.getAttribute('aria-label') ?? '')
    await trigger.click()
    await expectUntilVisible(drawer(page), 'mobile drawer')
    assert(await page.evaluate(() => document.activeElement?.closest('dialog') !== null), 'focus moves into the drawer')
    const closeButton = drawer(page).getByRole('button', { name: '关闭证据' })
    const hittable = await closeButton.evaluate(button => {
      const rect = button.getBoundingClientRect()
      const hit = document.elementFromPoint(rect.x + rect.width / 2, rect.y + rect.height / 2)
      return hit === button || button.contains(hit)
    })
    assert(hittable, 'the drawer never covers its close button at 390px')
    const drawerShot = join(harness.evidenceDir, 'mobile-390x844-sample-drawer.png')
    await capture(page, drawerShot, { fullPage: false })
    await page.keyboard.press('Escape')
    await expectAbsent(drawer(page), 'drawer after Escape')
    assert(await activeName(page) === triggerName, 'Escape restores the cell focus at 390px')

    const receipts = await app.finish()
    return {
      ...receipts, mobileMetrics: metrics,
      screenshots: [
        { path: mobileShot, viewport: '390x844', state: 'frozen sample at 390px, named controls, no overflow' },
        { path: drawerShot, viewport: '390x844', state: 'sample drawer with an unobstructed close button' },
      ],
    }
  } catch (error) {
    await app.context.close()
    throw error
  }
}

/* ------------------------------------------------------------------ runner */

/* ------------------------------------------------------------------ scenario 5: axe-core gate */

const axePath = createRequire(import.meta.url).resolve('axe-core/axe.min.js')

async function axeScenario(browser, harness) {
  const seed = await sampleSeed()
  const app = await openApp(browser, harness, {
    search: () => { throw new Error('the sample must never search') },
    compare: () => { throw new Error('the sample must never compare') },
    initScripts: [seedInit(seed.raw)],
  })
  const { page } = app
  try {
    await forms(page).input.waitFor()
    // The library lives in the Agent details now; open it so axe scans the same paper cards the
    // flat library used to expose.
    await openLibraryDetails(page)
    // Entrance animations leave opacity < 1 mid-flight, which axe blends into false contrast
    // failures; reduced motion also exercises the prefers-reduced-motion path.
    await page.emulateMedia({ reducedMotion: 'reduce' })
    // The product CSP is script-src 'self'; inject axe as a same-origin script (routed to the local
    // axe-core build) instead of an inline tag, which the CSP would (correctly) block.
    const { readFileSync } = createRequire(import.meta.url)('node:fs')
    await page.route('**/__axe__.js', route => route.fulfill({ status: 200, contentType: 'application/javascript', body: readFileSync(axePath, 'utf8') }))
    await page.addScriptTag({ url: `${harness.baseUrl}/__axe__.js` })
    const results = []
    for (const theme of ['light', 'dark']) {
      await page.evaluate(t => document.documentElement.setAttribute('data-theme', t), theme)
      await sleep(250)
      const violations = await page.evaluate(async () => {
        const res = await window.axe.run(document, { resultTypes: ['violations'] })
        return res.violations.map(v => ({ id: v.id, impact: v.impact, nodes: v.nodes.length, target: v.nodes[0]?.target ?? [] }))
      })
      results.push({ theme, violations })
    }
    const bad = results.flatMap(r => r.violations.filter(v => v.impact === 'serious' || v.impact === 'critical').map(v => ({ theme: r.theme, ...v })))
    assert(bad.length === 0, `axe serious/critical violations: ${JSON.stringify(bad)}`)
    // A whole-page scan only sees the active tabpanel now. Activate every tool tab and scan its
    // panel in both themes so matrix/followup/trace (and all other) controls keep the coverage
    // the stacked disclosure cards used to expose in a single scan. The extended-surface scan
    // below re-checks the storyline/contrast panel surfaces the rail icons now activate.
    const panels = []
    for (const key of TOOL_KEYS) {
      await activateTool(page, key)
      for (const theme of ['light', 'dark']) {
        await page.evaluate(t => document.documentElement.setAttribute('data-theme', t), theme)
        await sleep(250)
        const violations = await page.evaluate(async tool => {
          const panel = document.querySelector(`.tool-workspace__section[data-tool="${tool}"]`)
          const res = await window.axe.run(panel, { resultTypes: ['violations'] })
          return res.violations.map(v => ({ id: v.id, impact: v.impact, nodes: v.nodes.length, target: v.nodes[0]?.target ?? [] }))
        }, key)
        panels.push({ tool: key, theme, violations })
      }
    }
    const panelBad = panels.flatMap(r => r.violations.filter(v => v.impact === 'serious' || v.impact === 'critical').map(v => ({ tool: r.tool, theme: r.theme, ...v })))
    assert(panelBad.length === 0, `axe serious/critical per tool panel: ${JSON.stringify(panelBad)}`)
    // Extended surfaces: the rail icons activate the storyline/contrast panels themselves (the old
    // sidebar wiring is gone). Scan each activated panel surface — the same per-panel scope the loop
    // above uses, and the whole-page scan already covers the shared shell chrome — with no modal
    // open, so background elements are not blended into false contrast failures.
    await page.evaluate(() => document.documentElement.setAttribute('data-theme', 'light'))
    const scanSurface = () => page.evaluate(async () => {
      const panel = document.querySelector('.tool-workspace__section:not([hidden])')
      const res = await window.axe.run(panel, { resultTypes: ['violations'] })
      return res.violations.filter(v => v.impact === 'serious' || v.impact === 'critical').map(v => ({ id: v.id, impact: v.impact, target: v.nodes[0]?.target ?? [], message: v.nodes[0]?.any?.[0]?.message ?? '' }))
    })
    await activateTool(page, 'storyline')
    await page.locator('.storyline').waitFor()
    const storylineViolations = await scanSurface()
    await activateTool(page, 'contrast')
    await page.locator('.contrast').waitFor()
    const extended = [...storylineViolations, ...await scanSurface()]
    assert(extended.length === 0, `axe serious/critical on extended surfaces: ${JSON.stringify(extended)}`)
    // The drawer is scanned in its own scope so background elements are not blended by the modal.
    await activateTool(page, 'matrix')
    await page.locator('.matrix__cell').first().click()
    const drawer = page.getByRole('dialog', { name: '证据原文' })
    await drawer.waitFor()
    const drawerViolations = await page.evaluate(async () => {
      const dialog = document.querySelector('dialog.drawer')
      const res = await window.axe.run(dialog, { resultTypes: ['violations'] })
      return res.violations.filter(v => v.impact === 'serious' || v.impact === 'critical').map(v => ({ id: v.id, impact: v.impact, target: v.nodes[0]?.target ?? [] }))
    })
    assert(drawerViolations.length === 0, `axe serious/critical inside drawer: ${JSON.stringify(drawerViolations)}`)
    return { axe: results, panels, extendedViolations: extended.length, drawerViolations: drawerViolations.length }
  } finally {
    await app.context.close()
  }
}

/* ------------------------------------------------------------------ scenario 6: axe at 390px */

/**
 * The desktop axe run cannot see the mobile shell: the nav utility row is icon-only, so those
 * buttons lose their accessible name unless they carry one. This scenario pins that.
 */
async function mobileAxeScenario(browser, harness) {
  const context = await browser.newContext({
    viewport: { width: 390, height: 844 },
    locale: 'zh-CN',
    isMobile: true,
    hasTouch: true,
  })
  context.setDefaultTimeout(6_000)
  const page = await context.newPage()
  const consoleErrors = []
  page.on('console', message => { if (message.type() === 'error') consoleErrors.push(message.text()) })
  try {
    await page.goto(harness.baseUrl, { waitUntil: 'domcontentloaded' })
    await page.getByRole('heading', { level: 1 }).waitFor()
    await page.emulateMedia({ reducedMotion: 'reduce' })
    // Same-origin axe injection (the product CSP blocks inline scripts).
    const { readFileSync } = createRequire(import.meta.url)('node:fs')
    await page.route('**/__axe__.js', route => route.fulfill({
      status: 200,
      contentType: 'application/javascript',
      body: readFileSync(axePath),
    }))
    await page.addScriptTag({ url: `${harness.baseUrl}/__axe__.js` })
    const results = []
    for (const theme of ['light', 'dark']) {
      await page.evaluate(t => document.documentElement.setAttribute('data-theme', t), theme)
      await sleep(250)
      const violations = await page.evaluate(async () => {
        const res = await window.axe.run(document, { resultTypes: ['violations'] })
        return res.violations.map(v => ({ id: v.id, impact: v.impact, nodes: v.nodes.length, target: v.nodes[0]?.target ?? [] }))
      })
      results.push({ theme, violations })
    }
    const bad = results.flatMap(r => r.violations
      .filter(v => v.impact === 'serious' || v.impact === 'critical')
      .map(v => ({ theme: r.theme, ...v })))
    assert(bad.length === 0, `axe serious/critical at 390px: ${JSON.stringify(bad)}`)
    return { viewport: '390x844', themes: results.map(r => r.theme), consoleErrors }
  } finally {
    await context.close()
  }
}

const SCENARIOS = [
  ['F4: notice focuses 取消, Escape cancels, focus returns to the trigger', noticeFocusEscapeScenario],
  ['F5: notice-open guidance matches the valid selection state', noticeGuidanceScenario],
  ['roles/names/labels carry every state; reduced motion honoured', rolesNamesMotionScenario],
  ['mobile sample: names, overflow, drawer focus restoration at 390px', mobileSampleA11yScenario],
  ['axe-core: zero serious/critical violations on sample workbench (light + dark)', axeScenario],
  ['axe-core at 390px: zero serious/critical violations (mobile shell)', mobileAxeScenario],
]

export async function run(browser, harness) {
  const started = Date.now()
  const evidence = { baseUrl: harness.baseUrl, generatedAt: new Date().toISOString(), scenarios: [], failures: [] }
  for (const [name, scenario] of SCENARIOS) {
    try {
      const detail = await scenario(browser, harness)
      evidence.scenarios.push({ name, status: 'PASS', ...detail })
      console.log(`PASS  ${name}`)
    } catch (error) {
      const message = error instanceof Error ? error.message : String(error)
      evidence.failures.push({ name, error: message })
      console.log(`FAIL  ${name}\n      ${message.split('\n').join('\n      ')}`)
    }
  }
  const reportPath = await writeEvidence('browser-evidence.json', evidence, harness.evidenceDir)
  const passed = SCENARIOS.length - evidence.failures.length
  console.log(`\nscenarios ${passed}/${SCENARIOS.length} passed in ${((Date.now() - started) / 1000).toFixed(1)}s`)
  console.log(`evidence: ${reportPath}`)
  if (evidence.failures.length) {
    throw new Error(`${evidence.failures.length} of ${SCENARIOS.length} scenarios failed:\n`
      + evidence.failures.map(failure => `- ${failure.name}`).join('\n'))
  }
}

if (isDirectRun(import.meta.url)) {
  withHarness(run, { outputDir: evidenceDir }).catch(error => {
    console.error(`\naccessibility e2e FAILED\n${error instanceof Error ? error.stack ?? error.message : String(error)}`)
    process.exitCode = 1
  })
}