/**
 * P0 polish suite (v2 plan B1-B6 + E7). RED-first: every check must fail on the current build
 * for its own reason, then pass after the minimal product change.
 *
 * Checks:
 *  C1 favicon: dist/index.html carries a non-empty inline SVG icon (B3)
 *  C2 mobile disclosures: the footer mode chip stays visible and untruncated; the version moved
 *     to the left nav bottom and must stay reachable through the 390px drawer (B1, v5 visual review)
 *  C3 mobile matrix: row header stays visible after 200px horizontal scroll (B5)
 *  C4 library abstract: clamped by default with an aria-expanded toggle that really expands (B6)
 *  C5 evidence drawer: states the abstract-level granularity (E7)
 *  C6 inspector KPI: the follow-up timestamp value is not ellipsized at 232px rail (B2)
 *  C7 explicit retry: a failed search offers a named 重试 button that re-issues exactly once (B4)
 *
 * Existing suites are untouched: the retry here is user-clicked (declared), never automatic, so
 * run-all assertion 5 (no hidden retry) baselines stay valid.
 */
import { readFile } from 'node:fs/promises'
import { dirname, join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

import { activateTool, assert, isDirectRun, openLibraryDetails, openToolCards, withHarness, writeEvidence } from './harness.mjs'

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..')
const evidenceDir = resolve(root, 'artifacts', process.env.P0_EVIDENCE || '2026-11-13-p0-polish-red')
const SEARCH_ROUTE = /\/functions\/v1\/app\/search(?:\?.*)?$/

const P_A = {
  id: 'p0-a', title: 'Audited Branch Search for Tool Agents',
  abstract: 'We search over reasoning branches and keep the promising ones; the success rate rises by 15 points on Game of 24.',
  authors: ['A. Author'], year: 2024, doi: null, url: 'https://example.test/p0-a', source: 'arxiv', status: 'unread', exclusionReason: '',
}
const P_B = {
  id: 'p0-b', title: 'Verbal Feedback Replays for Language Agents',
  abstract: 'Agents store reflections in episodic memory and retry; the pass rate reaches 91 percent on HumanEval.',
  authors: ['B. Author'], year: 2024, doi: '10.1234/p0.b', url: 'https://example.test/p0-b', source: 'crossref', status: 'unread', exclusionReason: '',
}
const okBody = papers => ({ status: 200, contentType: 'application/json; charset=utf-8', body: JSON.stringify({ papers, failedSources: [] }) })

const sleep = ms => new Promise(done => setTimeout(done, ms))

function watch(page, bag) {
  page.on('console', m => { if (m.type() === 'error' || m.type() === 'warning') bag.consoleMessages.push({ type: m.type(), text: m.text() }) })
  page.on('pageerror', e => bag.consoleMessages.push({ type: 'pageerror', text: String(e.message ?? e) }))
  page.on('requestfailed', r => bag.requestFailures.push({ url: r.url(), error: r.failure()?.errorText ?? 'unknown' }))
}

export async function run(browser, harness) {
  const scenarios = []
  const failures = []
  async function check(name, fn, bag = { consoleMessages: [], requestFailures: [], declaredResourceErrors: [] }, counts = { searchCalls: 0, compareCalls: 0 }) {
    try {
      await fn()
      scenarios.push({ name, status: 'PASS', ...counts, consoleMessages: bag.consoleMessages, requestFailures: bag.requestFailures, declaredResourceErrors: bag.declaredResourceErrors })
      console.log(`[p0] PASS ${name}`)
    } catch (error) {
      const message = error instanceof Error ? error.message : String(error)
      failures.push({ name, error: message })
      scenarios.push({ name, status: 'FAIL', ...counts, consoleMessages: bag.consoleMessages, requestFailures: bag.requestFailures, declaredResourceErrors: bag.declaredResourceErrors, failed: true })
      console.log(`[p0] FAIL ${name}: ${message}`)
    }
  }

  /* C1 — build artifact */
  await check('C1 favicon inline svg', async () => {
    const html = await readFile(join(root, 'dist', 'index.html'), 'utf8')
    assert(/rel="icon"[^>]*href="data:image\/svg\+xml[^"]+"/.test(html), 'dist/index.html icon is empty or not an inline SVG data URI')
  })

  /* C2-C5 — mobile sample page */
  const mobileBag = { consoleMessages: [], requestFailures: [], declaredResourceErrors: [] }
  const mobile = await browser.newPage({ viewport: { width: 390, height: 844 } })
  watch(mobile, mobileBag)
  await mobile.goto(harness.baseUrl)
  await mobile.locator('#topic').getByRole('button', { name: '打开示例课题' }).click()
  await mobile.getByRole('button', { name: '展开工具：切换课题工具栏' }).click()
  await mobile.waitForFunction(() => document.querySelector('.shell__tools')?.getAttribute('data-open') === 'true')
  await openToolCards(mobile, 'matrix')
  await mobile.waitForSelector('.matrix__table', { state: 'attached' })
  await mobile.locator('.shell__tools').getByRole('button', { name: '关闭工具', exact: true }).click()
  await openLibraryDetails(mobile)

  await check('C2 mobile mode chip visible, version reachable in the drawer', async () => {
    // The topbar badges are gone: the mode chip now lives in the footer and the version sits at
    // the left nav bottom (a drawer at 390px). Both disclosures must stay reachable, untruncated.
    const chip = await mobile.evaluate(() => {
      const el = document.querySelector('.foot .badge--mode')
      if (el === null) return null
      const rect = el.getBoundingClientRect()
      return {
        text: el.textContent ?? '', title: el.getAttribute('title') ?? '',
        over: el.scrollWidth > el.clientWidth + 1,
        visible: rect.width > 0 && rect.top >= 0 && rect.bottom <= innerHeight,
      }
    })
    assert(chip !== null && chip.visible, 'the footer mode chip must remain visible at 390px')
    assert(chip.text === '冻结示例', `the sample mode chip must read 冻结示例, got ${JSON.stringify(chip?.text)}`)
    assert(!chip.over, `mode chip is truncated at 390px: "${chip.text}"`)
    assert(chip.title.length >= chip.text.length, 'the mode chip must keep its full text in title')
    const footText = await mobile.locator('.foot').innerText()
    assert(footText.includes('仅存本机'), `the storage disclosure must stay visible in the footer: ${footText}`)
    // Version info must remain reachable on mobile: open the nav drawer and read the left bottom.
    await mobile.getByRole('button', { name: '打开导航', exact: true }).click()
    await mobile.waitForFunction(() => {
      const nav = document.querySelector('.shell__nav')
      return nav !== null && nav.getBoundingClientRect().left >= -1
    }, undefined, { timeout: 5_000 })
    const version = await mobile.evaluate(() => {
      const el = document.querySelector('.shell__nav .shell__version')
      if (el === null) return null
      const rect = el.getBoundingClientRect()
      return {
        text: el.textContent ?? '', over: el.scrollWidth > el.clientWidth + 1,
        visible: rect.width > 0 && rect.left >= -1 && rect.right <= innerWidth + 1,
      }
    })
    assert(version !== null && version.visible, 'the drawer must expose the version at the left bottom')
    assert(/^v\d/.test(version.text), `version text must keep the semver prefix, got ${JSON.stringify(version.text)}`)
    assert(!version.over, `version is truncated at 390px: "${version.text}"`)
    // Close the drawer again so the scrim cannot swallow the clicks of the following scenarios.
    await mobile.keyboard.press('Escape')
    await mobile.waitForFunction(() => {
      const nav = document.querySelector('.shell__nav')
      return nav !== null && nav.getBoundingClientRect().right <= 1
    }, undefined, { timeout: 5_000 })
  }, mobileBag)

  await check('C8 mobile project title wraps without clipping', async () => {
    const title = await mobile.evaluate(() => {
      const el = document.querySelector('.topbar__crumb > span:first-child')
      return { client: el.clientWidth, scroll: el.scrollWidth, whiteSpace: getComputedStyle(el).whiteSpace }
    })
    assert(title.scroll <= title.client + 1, `project title is clipped at 390px (${title.scroll}>${title.client})`)
    assert(title.whiteSpace !== 'nowrap', 'project title still uses hard nowrap truncation')
  }, mobileBag)

  await check('C9 mobile navigation drawer keeps every section reachable', async () => {
    // The view switches moved into the rail, so mobile now opens a drawer instead of a tab strip.
    const menu = mobile.getByRole('button', { name: '打开导航' })
    assert(await menu.count() === 1, 'mobile must expose the navigation toggle')
    await menu.click()
    await mobile.waitForFunction(() => {
      const nav = document.querySelector('.shell__nav')
      return nav !== null && nav.getBoundingClientRect().left >= -1
    }, undefined, { timeout: 5_000 })
    const drawer = mobile.locator('.shell__nav')
    const groups = await drawer.evaluate(node => [...node.querySelectorAll('.shell__group')].map(group => ({
      title: group.querySelector('.shell__group-title')?.textContent ?? '',
      width: group.getBoundingClientRect().width,
      left: group.getBoundingClientRect().left,
      right: group.getBoundingClientRect().right,
      viewportWidth: innerWidth,
      targets: group.querySelectorAll('a, button').length,
    })))
    assert(groups.length === 2, `the drawer must show the two navigation groups, got ${JSON.stringify(groups.map(g => g.title))}`)
    assert(JSON.stringify(groups.map(g => g.title)) === JSON.stringify(['对话', '扩展']),
      `unexpected navigation groups: ${JSON.stringify(groups.map(g => g.title))}`)
    for (const group of groups) {
      assert(group.targets >= 1, `section "${group.title}" has no reachable target`)
      assert(group.width > 0 && group.left >= -1 && group.right <= group.viewportWidth + 1,
        `section "${group.title}" escapes the drawer: ${JSON.stringify(group)}`)
    }
    const itemHeights = await drawer.locator('.shell__items a, .shell__items button').evaluateAll(nodes =>
      nodes.map(node => node.getBoundingClientRect().height))
    assert(itemHeights.every(height => height >= 44), `drawer items must keep a 44px touch target: ${JSON.stringify(itemHeights)}`)
    // Close the drawer again so the scrim cannot swallow the clicks of the following scenarios.
    await mobile.keyboard.press('Escape')
    await mobile.waitForFunction(() => {
      const nav = document.querySelector('.shell__nav')
      return nav !== null && nav.getBoundingClientRect().right <= 1
    }, undefined, { timeout: 5_000 })
  }, mobileBag)

  await check('C3 mobile matrix row header sticky', async () => {
    await mobile.getByRole('button', { name: '展开工具：切换课题工具栏' }).click()
    await mobile.waitForFunction(() => document.querySelector('.shell__tools')?.getAttribute('data-open') === 'true')
    await openToolCards(mobile, 'matrix')
    const before = await mobile.evaluate(() => {
      const sc = document.querySelector('.matrix__scroll')
      return { client: sc.clientWidth, scroll: sc.scrollWidth, page: document.documentElement.scrollWidth, viewport: document.documentElement.clientWidth }
    })
    assert(before.scroll > before.client, 'wide matrix is not scrollable inside its own container')
    assert(before.page <= before.viewport, `matrix widened the page (${before.page}>${before.viewport})`)
    await mobile.evaluate(() => { const sc = document.querySelector('.matrix__scroll'); sc.scrollLeft = 200 })
    await sleep(150)
    const x = await mobile.evaluate(() => document.querySelector('.matrix__table tbody th[scope="row"]').getBoundingClientRect().x)
    assert(x >= 0, `row header scrolled out of view (x=${x}) after 200px horizontal scroll`)
    await mobile.locator('.shell__tools').getByRole('button', { name: '关闭工具' }).click()
  }, mobileBag)

  await check('C4 abstract clamped with working toggle', async () => {
    const toggle = mobile.locator('.paper button[aria-expanded]').first()
    assert(await toggle.count() === 1, 'no aria-expanded abstract toggle in library')
    assert(await toggle.getAttribute('aria-expanded') === 'false', 'abstract must start clamped')
    const before = await mobile.evaluate(() => {
      const el = document.querySelector('.paper__abstract')
      return { h: el.clientHeight, line: parseFloat(getComputedStyle(el).lineHeight) }
    })
    assert(before.h <= 3 * before.line + 1, `abstract not clamped to 3 lines (clientHeight=${before.h}, line=${before.line})`)
    // At 390px the bottom-anchored composer can cover the library controls; prefer a real pointer
    // click and fall back to keyboard activation (a valid user path) when it is intercepted.
    try {
      await toggle.click({ timeout: 2_000 })
    } catch {
      await toggle.focus()
      await toggle.press('Enter')
    }
    await sleep(100)
    const after = await mobile.evaluate(() => document.querySelector('.paper__abstract').clientHeight)
    assert(after > before.h, `toggle did not expand abstract (${before.h} -> ${after})`)
    assert(await toggle.getAttribute('aria-expanded') === 'true', 'aria-expanded not flipped')
  }, mobileBag)

  await check('C5 drawer states abstract-level granularity', async () => {
    if (await mobile.locator('.shell__tools').getAttribute('data-open') !== 'true') {
      await mobile.getByRole('button', { name: '展开工具：切换课题工具栏' }).click()
      await mobile.waitForFunction(() => document.querySelector('.shell__tools')?.getAttribute('data-open') === 'true')
    }
    await openToolCards(mobile, 'matrix')
    await mobile.locator('.matrix__cell').first().click()
    await mobile.waitForSelector('dialog.drawer')
    const text = await mobile.locator('dialog.drawer').innerText()
    assert(text.includes('摘要级'), 'evidence drawer does not state abstract-level granularity')
    await mobile.getByRole('button', { name: '关闭证据' }).click()
  }, mobileBag)
  await mobile.close()

  /* C6 — desktop inspector KPI after a manual follow-up */
  const kpiBag = { consoleMessages: [], requestFailures: [], declaredResourceErrors: [] }
  const kpiCounts = { searchCalls: 0, compareCalls: 0 }
  const desk = await browser.newPage({ viewport: { width: 1440, height: 900 } })
  watch(desk, kpiBag)
  await desk.route(SEARCH_ROUTE, route => { kpiCounts.searchCalls += 1; return route.fulfill(okBody([P_A, P_B])) })
  await desk.goto(harness.baseUrl)
  // 检查新文献 lives in the follow-up panel; the KPI receipt is read from the overview panel below.
  await openToolCards(desk, 'followup')
  await desk.fill('#topic-query', 'tool use')
  await desk.getByRole('button', { name: '发送', exact: true }).click()
  await openLibraryDetails(desk)
  await desk.waitForSelector('.paper')
  await desk.getByRole('button', { name: '检查新文献' }).click()
  await desk.waitForSelector('.follow-up__stamp')
  await check('C6 follow-up KPI value untruncated', async () => {
    await activateTool(desk, 'overview')
    const over = await desk.evaluate(() => {
      const kpis = Array.from(document.querySelectorAll('.kpi'))
      const k = kpis.find(el => el.querySelector('.kpi__label')?.textContent === '上次追新')
      const v = k.querySelector('.kpi__value')
      return { over: v.scrollWidth > v.clientWidth + 1, text: v.textContent }
    })
    assert(!over.over, `follow-up KPI value ellipsized: "${over.text}"`)
  }, kpiBag, kpiCounts)
  await desk.close()

  /* C7 — explicit user-clicked retry after a failed search */
  const retryBag = { consoleMessages: [], requestFailures: [], declaredResourceErrors: [{ type: 'error', text: 'Failed to load resource: the server responded with a status of 429 (Too Many Requests)' }] }
  const retryCounts = { searchCalls: 0, compareCalls: 0 }
  const retry = await browser.newPage({ viewport: { width: 1440, height: 900 } })
  watch(retry, retryBag)
  await retry.route(SEARCH_ROUTE, route => {
    retryCounts.searchCalls += 1
    if (retryCounts.searchCalls === 1) return route.fulfill({ status: 429, contentType: 'application/json; charset=utf-8', body: JSON.stringify({ error: 'upstream_rate_limited' }) })
    return route.fulfill(okBody([P_A, P_B]))
  })
  await retry.goto(harness.baseUrl)
  await openToolCards(retry, 'screening')
  await retry.fill('#topic-query', 'tool use')
  await retry.getByRole('button', { name: '发送', exact: true }).click()
  await retry.waitForSelector('[role="alert"]')
  await check('C7 named retry button re-issues once', async () => {
    const btn = retry.getByRole('button', { name: '重试' })
    assert(await btn.count() === 1, 'failed search offers no named 重试 button')
    await btn.click()
    await openLibraryDetails(retry)
    await retry.locator('.topic-search').getByRole('status').filter({ hasText: /检索完成/ }).waitFor({ timeout: 6000 })
    for (const { title } of [P_A, P_B]) {
      await retry.getByRole('article').getByRole('link', { name: title, exact: true }).waitFor({ timeout: 6000 })
    }
    assert(retryCounts.searchCalls === 2, `expected exactly 2 search calls (initial + user retry), got ${retryCounts.searchCalls}`)
    assert(await retry.getByRole('article').count() === 2, 'retry did not render exactly the two recovered papers')
  }, retryBag, retryCounts)
  await retry.close()

  /* C10 — explicit user-clicked retry after a failed compare */
  const cmpBag = { consoleMessages: [], requestFailures: [], declaredResourceErrors: [{ type: 'error', text: 'Failed to load resource: the server responded with a status of 503 (Service Unavailable)' }] }
  const cmpCounts = { searchCalls: 0, compareCalls: 0 }
  const cmp = await browser.newPage({ viewport: { width: 1440, height: 900 } })
  watch(cmp, cmpBag)
  await cmp.route(SEARCH_ROUTE, route => { cmpCounts.searchCalls += 1; return route.fulfill(okBody([P_A, P_B])) })
  await cmp.route(/\/functions\/v1\/app\/compare(?:\?.*)?$/, route => {
    cmpCounts.compareCalls += 1
    if (cmpCounts.compareCalls === 1) return route.fulfill({ status: 503, contentType: 'application/json; charset=utf-8', body: JSON.stringify({ error: 'upstream_unavailable' }) })
    const body = route.request().postDataJSON()
    const rows = body.papers.map(paper => ({
      id: paper.id, title: paper.title,
      cells: Object.fromEntries(body.columns.map(column => [column.key, { value: '在推理分支上搜索并保留有希望的分支', evidence: paper.abstract.slice(0, 40) }])),
    }))
    const total = rows.length * body.columns.length
    return route.fulfill({ status: 200, contentType: 'application/json; charset=utf-8', body: JSON.stringify({ requestId: body.requestId, matrix: { columns: body.columns, rows, filled: total, total, unknown: 0 } }) })
  })
  await cmp.goto(harness.baseUrl)
  await openToolCards(cmp, 'matrix')
  await cmp.fill('#topic-query', 'tool use')
  await cmp.getByRole('button', { name: '发送', exact: true }).click()
  await cmp.waitForSelector('.matrix__option input')
  for (const i of [0, 1]) {
    const box = cmp.locator('.matrix__option input').nth(i)
    for (let attempt = 0; attempt < 5 && !(await box.isChecked()); attempt++) { await box.click(); await sleep(120) }
  }
  await cmp.getByRole('button', { name: '开始比较' }).click()
  await cmp.getByRole('button', { name: '确认发送并比较' }).click()
  await cmp.waitForSelector('.matrix__submit [role="alert"]')
  await check('C10 named compare retry re-issues once', async () => {
    const btn = cmp.getByRole('button', { name: '重试' })
    assert(await btn.count() === 1, 'failed compare offers no named 重试 button')
    // Scroll-spy re-renders can drop a click that lands on a replaced node; retry until it sticks.
    // The privacy notice intentionally returns until the first success, so confirm it again.
    for (let attempt = 0; attempt < 5; attempt++) {
      if (await cmp.locator('.matrix__table').count() > 0) break
      await btn.click().catch(() => undefined)
      await sleep(300)
      const confirm = cmp.getByRole('button', { name: '确认发送并比较' })
      if (await confirm.count() > 0) await confirm.click().catch(() => undefined)
      await sleep(400)
    }
    await cmp.waitForSelector('.matrix__table')
    assert(cmpCounts.compareCalls === 2, `expected exactly 2 compare calls (initial + user retry), got ${cmpCounts.compareCalls}`)
  }, cmpBag, cmpCounts)
  await cmp.close()

  await writeEvidence('browser-evidence.json', { scenarios, failures }, harness.evidenceDir)
  assert(failures.length === 0, `${failures.length} p0 checks failed: ${failures.map(f => f.name).join(', ')}`)
}

if (isDirectRun(import.meta.url)) {
  withHarness(run, { outputDir: evidenceDir }).catch(error => {
    console.error(`[p0] suite failed: ${error instanceof Error ? error.message : String(error)}`)
    process.exitCode = 1
  })
}