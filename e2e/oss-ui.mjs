/**
 * OSS-adapted UI craft suite (survey R3-R8). RED-first against the current build.
 *  U1 shape skeletons while a search is in flight (shadcn/vercel pattern)
 *  U2 library empty state carries a working CTA
 *  U3 print media hides the shell and un-clips the matrix (lobe print-root mechanism, rewritten)
 *  U4 command palette Home/End/loop keyboard (cmdk mechanism)
 *  U5 toast hover pauses its dismissal timer (sonner mechanism)
 *  U6 screening flow boxes carry real counts (PRISMA2020 + asreview arithmetic)
 *  U7 storyline view = verbatim span role chain, unknown empty, side branches folded, no connectives
 *  U8 review preset columns switch without polluting the default matrix cache (robvis domains)
 *  U9 library sort + bulk pick with the 4-paper ceiling enforced by toast
 */
import { activateTool, assert, isDirectRun, openExportCenter, openLibraryDetails, openToolCards, withHarness, writeEvidence } from './harness.mjs'
import { screeningCounts } from '../functions/core/screening.ts'
import { verbatimSentence } from '../functions/core/factcard.ts'
import { DEFAULT_COLUMNS } from '../functions/core/project.ts'
import { paperKey } from '../functions/core/paper.ts'
import { readFile } from 'node:fs/promises'
import { dirname, join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..')
const evidenceDir = resolve(root, 'artifacts', process.env.OSSUI_EVIDENCE || '2026-11-13-oss-ui-red')
const SEARCH_ROUTE = /\/functions\/v1\/app\/search(?:\?.*)?$/
const COMPARE_ROUTE = /\/functions\/v1\/app\/compare(?:\?.*)?$/
const sleep = ms => new Promise(done => setTimeout(done, ms))

const P = (id, year, abstract) => ({
  id, title: `Paper ${id} on reasoning agents`, abstract, authors: ['A. Author'], year,
  doi: `10.1234/${id}`, url: `https://example.test/${id}`, source: 'crossref', status: 'unread', exclusionReason: '',
})
const PAPERS = [P('a', 2024, 'We search over reasoning branches and keep the promising ones; success rises by 15 points.'), P('b', 2021, 'Agents store reflections and retry; the pass rate reaches 91 percent.'), P('c', 2019, 'Sparse tool traces are replayed to decide the next call.')]
const okBody = papers => ({ status: 200, contentType: 'application/json; charset=utf-8', body: JSON.stringify({ papers, failedSources: [] }) })

function watch(page, bag) {
  page.on('console', m => { if (m.type() === 'error') bag.consoleMessages.push({ type: m.type(), text: m.text() }) })
  page.on('pageerror', e => bag.consoleMessages.push({ type: 'pageerror', text: String(e.message ?? e) }))
}

export async function run(browser, harness) {
  const scenarios = []
  const failures = []
  async function check(name, fn, bag = { consoleMessages: [] }, counts = { searchCalls: 0, compareCalls: 0 }) {
    try {
      await fn()
      scenarios.push({ name, status: 'PASS', ...counts, consoleMessages: bag.consoleMessages, requestFailures: [], declaredResourceErrors: [] })
      console.log(`[oss-ui] PASS ${name}`)
    } catch (error) {
      const message = error instanceof Error ? error.message : String(error)
      failures.push({ name, error: message })
      scenarios.push({ name, status: 'FAIL', ...counts, consoleMessages: bag.consoleMessages, requestFailures: [], declaredResourceErrors: [], failed: true })
      console.log(`[oss-ui] FAIL ${name}: ${message}`)
    }
  }

  /* U1 + U2 */
  const bagA = { consoleMessages: [] }
  const a = await browser.newPage({ viewport: { width: 1440, height: 900 } })
  watch(a, bagA)
  const countsA = { searchCalls: 0, compareCalls: 0 }
  // The library empty state now lives inside the Agent answer's details after an empty search.
  await a.route(SEARCH_ROUTE, route => { countsA.searchCalls += 1; return route.fulfill(okBody([])) })
  await a.goto(harness.baseUrl)
  await openToolCards(a, 'matrix')
  await check('U2 empty state CTA opens the sample', async () => {
    await a.fill('#topic-query', 'empty state probe')
    await a.getByRole('button', { name: '发送', exact: true }).click()
    await openLibraryDetails(a)
    const cta = a.locator('.empty-state').getByRole('button', { name: '从文献库空态打开示例课题' })
    assert(await cta.count() === 1, 'library empty state has no CTA')
    await cta.click()
    await a.waitForSelector('.matrix__table')
  }, bagA, countsA)
  await a.close()

  const b = await browser.newPage({ viewport: { width: 1440, height: 900 } })
  watch(b, bagA)
  await b.route(SEARCH_ROUTE, async route => { countsA.searchCalls += 1; await sleep(1500); return route.fulfill(okBody(PAPERS)) })
  await b.goto(harness.baseUrl)
  await openToolCards(b, 'screening')
  await b.fill('#topic-query', 'reasoning agents')
  await b.getByRole('button', { name: '发送', exact: true }).click()
  await openLibraryDetails(b)
  await check('U1 skeletons visible while searching', async () => {
    await b.waitForSelector('.skeleton', { timeout: 3000 })
    assert(await b.locator('.skeleton').count() >= 3, 'fewer than 3 skeleton bars during load')
    await b.waitForSelector('.paper__title a')
    assert(await b.locator('.skeleton').count() === 0, 'skeletons remain after load')
  }, bagA, countsA)

  /* U4 palette keyboard */
  await check('U4 palette Home/End/loop', async () => {
    await b.keyboard.press('Control+k')
    await b.waitForSelector('dialog[aria-label="命令面板"]')
    const options = b.locator('dialog[aria-label="命令面板"] [role="option"]')
    const n = await options.count()
    assert(n >= 3, 'palette has too few options to test loop')
    await b.keyboard.press('End')
    assert(await options.nth(n - 1).getAttribute('aria-selected') === 'true', 'End did not select last option')
    await b.keyboard.press('Home')
    assert(await options.nth(0).getAttribute('aria-selected') === 'true', 'Home did not select first option')
    await b.keyboard.press('ArrowUp')
    assert(await options.nth(n - 1).getAttribute('aria-selected') === 'true', 'ArrowUp at first did not loop to last')
    await b.keyboard.press('Escape')
  }, bagA, countsA)

  /* U5 toast hover pause */
  await check('U5 toast survives hover past its ttl', async () => {
    await openExportCenter(b)
    await b.getByRole('button', { name: '导出课题 Markdown' }).first().click()
    await b.waitForSelector('.toasts .toast')
    await sleep(300)
    await b.locator('.toasts .toast').first().hover()
    await sleep(4200)
    assert(await b.locator('.toasts .toast').count() >= 1, 'toast dismissed while hovered')
    await b.mouse.move(0, 0)
    await sleep(4200)
    assert(await b.locator('.toasts .toast').count() === 0, 'toast never dismissed after unhover')
  }, bagA, countsA)
  await b.close()

  /* U6 + U7 on the frozen sample (zero network) */
  const bagC = { consoleMessages: [] }
  const c = await browser.newPage({ viewport: { width: 1440, height: 900 } })
  watch(c, bagC)
  await c.goto(harness.baseUrl)
  await openToolCards(c, 'matrix')
  await c.locator('#topic').getByRole('button', { name: '打开示例课题' }).click()
  await c.waitForSelector('.matrix__table')
  await check('U3 print hides shell and un-clips matrix', async () => {
    await c.emulateMedia({ media: 'print' })
    const styles = await c.evaluate(() => ({
      nav: getComputedStyle(document.querySelector('.shell__nav')).display,
      scroll: getComputedStyle(document.querySelector('.matrix__scroll')).overflowX,
    }))
    assert(styles.nav === 'none', `shell nav still visible in print (${styles.nav})`)
    assert(styles.scroll === 'visible', `matrix still clipped in print (${styles.scroll})`)
    await c.emulateMedia({ media: 'screen' })
  }, bagC)
  await check('U6 screening boxes carry real counts', async () => {
    await activateTool(c, 'screening')
    const snapshot = JSON.parse(await readFile(join(root, 'src', 'demo', 'papers.json'), 'utf8'))
    const papers = snapshot.papers.map(paper => ({ ...paper, key: paperKey(paper), source: 'sample', status: 'unread', exclusionReason: '' }))
    const expected = screeningCounts(papers)
    const got = await c.evaluate(() => Array.from(document.querySelectorAll('.screening__box')).map(el => ({
      box: el.getAttribute('data-box'), n: Number(el.querySelector('.screening__n')?.textContent ?? '-1'),
    })))
    const byBox = Object.fromEntries(got.map(g => [g.box, g.n]))
    assert(byBox.identified === expected.identified, `identified ${byBox.identified} != ${expected.identified}`)
    assert(byBox.unlabeled === expected.unlabeled, `unlabeled ${byBox.unlabeled} != ${expected.unlabeled}`)
    assert(byBox.included === expected.included, `included ${byBox.included} != ${expected.included}`)
  }, bagC)
  await check('U10 drawer token three-state audit', async () => {
    await activateTool(c, 'matrix')
    await c.locator('.matrix__cell').first().click()
    await c.waitForSelector('dialog.drawer')
    const states = await c.evaluate(() => Array.from(document.querySelectorAll('.drawer__tokens li')).map(el => el.getAttribute('data-state')))
    assert(states.length >= 1, 'drawer shows no token audit list')
    assert(states.every(s => ['span', 'abstract-only', 'missing'].includes(s)), `unexpected token state: ${states}`)
  }, bagC)
  await check('U11 default copy is the verbatim fact-card sentence', async () => {
    await c.context().grantPermissions(['clipboard-read', 'clipboard-write'])
    const span = await c.locator('dialog.drawer mark').first().textContent()
    // The OS clipboard read-back leg is unreliable in this Edge build (write resolves, readText
    // returns ''), so the contract is asserted on the payload handed to the clipboard API.
    await c.evaluate(() => {
      window.__clipWrites = []
      const orig = navigator.clipboard.writeText.bind(navigator.clipboard)
      navigator.clipboard.writeText = text => { window.__clipWrites.push(text); return orig(text) }
    })
    await c.getByRole('button', { name: '复制逐字句' }).click()
    await sleep(200)
    const writes = await c.evaluate(() => window.__clipWrites)
    const status = await c.locator('dialog.drawer [role="status"]').textContent()
    const readBack = await c.evaluate(() => navigator.clipboard.readText().catch(() => null))
    console.log(`[oss-ui] U11 clipboard read-back (environment leg, disclosed not asserted): ${JSON.stringify(readBack)}`)
    assert(writes.length === 1 && writes[0] === verbatimSentence({ value: '', evidence: span }), `clipboard payload is not the verbatim sentence: ${JSON.stringify(writes).slice(0, 120)}`)
    assert(status.includes('逐字句已复制'), `copy status must report success: ${status}`)
    await c.getByRole('button', { name: '关闭证据' }).click()
  }, bagC)
  await check('U7 storyline role chain without connectives', async () => {
    // The rail icon activates the storyline panel itself; no separate card toggle exists.
    await activateTool(c, 'storyline')
    await c.waitForSelector('.storyline')
    const text = await c.locator('.storyline').innerText()
    for (const word of ['因此', '所以', '导致', '从而']) assert(!text.includes(word), `storyline inserts connective ${word}`)
    const roles = await c.evaluate(() => Array.from(document.querySelectorAll('.storyline__line')[0].querySelectorAll('.storyline__node')).map(el => el.getAttribute('data-role')))
    assert(JSON.stringify(roles) === JSON.stringify(DEFAULT_COLUMNS.map(col => col.label)), `main line roles ${roles} != default columns`)
    assert(await c.locator('.storyline__node[data-status="unknown"]').count() >= 1, 'no unknown node rendered')
    const unknown = c.locator('.storyline__node[data-status="unknown"]').first()
    assert((await unknown.innerText()).includes('未知'), 'unknown node does not say 未知')
    if (await c.locator('.storyline__side').count() > 0) {
      assert(await c.locator('.storyline__side').first().evaluate(el => !el.open), 'side branch not folded by default')
    }
  }, bagC)
  await check('U12 contrast demo is labelled constructed and keeps conditions', async () => {
    await activateTool(c, 'contrast')
    await c.waitForSelector('.contrast')
    const text = await c.locator('.contrast').innerText()
    assert(text.includes('构造示例'), 'contrast demo not labelled as constructed')
    assert(text.includes('所有指标都提高了'), 'bare overclaim missing')
    assert(text.includes('未知'), 'audited column does not mark unknown')
    assert(text.includes('some metrics improved'), 'audited verbatim span missing')
    assert(text.includes('条件丢失'), 'condition-loss verdict missing')
  }, bagC)
  await check('U13 share meta present', async () => {
    const meta = await c.evaluate(() => ({
      desc: document.querySelector('meta[name="description"]')?.content ?? '',
      ogTitle: document.querySelector('meta[property="og:title"]')?.content ?? '',
      ogImage: document.querySelector('meta[property="og:image"]')?.content ?? '',
    }))
    assert(meta.desc.length > 10, 'meta description missing')
    assert(meta.ogTitle.length > 0, 'og:title missing')
    assert(meta.ogImage.length > 0, 'og:image missing')
  }, bagC)
  await c.close()
  const bagD = { consoleMessages: [] }
  const d = await browser.newPage({ viewport: { width: 1440, height: 900 } })
  watch(d, bagD)
  const countsD = { searchCalls: 0, compareCalls: 0 }
  await d.route(SEARCH_ROUTE, route => { countsD.searchCalls += 1; return route.fulfill(okBody(PAPERS)) })
  await d.route(COMPARE_ROUTE, route => {
    countsD.compareCalls += 1
    const body = route.request().postDataJSON()
    const rows = body.papers.map(paper => ({
      id: paper.id, title: paper.title,
      cells: Object.fromEntries(body.columns.map(column => [column.key, { value: '在推理分支上搜索', evidence: paper.abstract.slice(0, 40) }])),
    }))
    const total = rows.length * body.columns.length
    return route.fulfill({ status: 200, contentType: 'application/json; charset=utf-8', body: JSON.stringify({ requestId: body.requestId, matrix: { columns: body.columns, rows, filled: total, total, unknown: 0 } }) })
  })
  await d.goto(harness.baseUrl)
  await openToolCards(d, 'matrix')
  await d.fill('#topic-query', 'reasoning agents')
  await d.getByRole('button', { name: '发送', exact: true }).click()
  await openLibraryDetails(d)
  await d.waitForSelector('.matrix__option input')
  await check('U9 sort by year and bulk ceiling', async () => {
    await d.selectOption('#paper-sort', 'year')
    const years = await d.evaluate(() => Array.from(document.querySelectorAll('.paper__meta')).map(el => Number((el.textContent.match(/· (\d{4}) ·/) ?? [])[1])))
    assert(JSON.stringify(years) === JSON.stringify([...years].sort((x, y) => y - x)), `year sort not descending: ${years}`)
    const meta0 = await d.locator('.paper__meta').first().innerText()
    assert(/FWCI (未知|[\d.]+)/.test(meta0) && /OA (未知|是|否)/.test(meta0), `metadata badges must surface FWCI/OA honestly (unknown when absent): ${meta0}`)
    const picks = d.locator('.paper__pick')
    for (let i = 0; i < 3; i++) {
      const box = picks.nth(i)
      for (let attempt = 0; attempt < 5 && !(await box.isChecked()); attempt++) { await box.click(); await sleep(120) }
      assert(await box.isChecked(), `bulk pick ${i} did not stick`)
    }
    await d.getByRole('button', { name: '加入比较' }).click()
    await sleep(200)
    const checked = await d.evaluate(() => Array.from(document.querySelectorAll('.matrix__option input')).filter(el => el.checked).length)
    assert(checked === 3, `bulk pick did not transfer 3 selections (got ${checked})`)
  }, bagD, countsD)
  await check('U8 review preset switches columns without cache pollution', async () => {
    for (const i of [0, 1]) {
      const box = d.locator('.matrix__option input').nth(i)
      for (let attempt = 0; attempt < 5 && !(await box.isChecked()); attempt++) { await box.click(); await sleep(120) }
    }
    await d.getByRole('button', { name: '开始比较' }).click()
    await d.getByRole('button', { name: '确认发送并比较' }).click()
    await d.waitForSelector('.matrix__table')
    const defaultHeaders = await d.evaluate(() => Array.from(document.querySelectorAll('.matrix__table thead th')).slice(1).map(el => el.textContent))
    await d.getByRole('button', { name: '审读视角' }).click()
    await sleep(200)
    const presetHeaders = await d.evaluate(() => Array.from(document.querySelectorAll('.matrix__column')).map(el => el.textContent.replace('移除', '')))
    assert(JSON.stringify(presetHeaders) === JSON.stringify(['测试数据', '对照与样本', '因果强度', '可迁移条件']), `preset columns wrong: ${presetHeaders}`)
    await d.getByRole('button', { name: '审读视角' }).click()
    await sleep(200)
    const backHeaders = await d.evaluate(() => Array.from(document.querySelectorAll('.matrix__table thead th')).slice(1).map(el => el.textContent))
    assert(JSON.stringify(backHeaders) === JSON.stringify(defaultHeaders), 'default matrix lost after preset round-trip')
    assert(countsD.compareCalls === 1, `preset round-trip re-issued compare (${countsD.compareCalls})`)
  }, bagD, countsD)
  await d.close()

  /* U14-U16 regression pins for pre-release review findings */
  const bagE = { consoleMessages: [] }
  const e = await browser.newPage({ viewport: { width: 1440, height: 900 } })
  watch(e, bagE)
  const countsE = { searchCalls: 0, compareCalls: 0 }
  const FIVE = [...PAPERS, P('d', 2020, 'Sparse replays decide the next call; accuracy rises by 7 points.'), P('e', 2018, 'Episodic memory retries improve pass rate by 4 points.')]
  await e.route(SEARCH_ROUTE, route => { countsE.searchCalls += 1; return route.fulfill(okBody(FIVE)) })
  await e.goto(harness.baseUrl)
  await openToolCards(e, 'matrix')
  await e.fill('#topic-query', 'reasoning agents')
  await e.getByRole('button', { name: '发送', exact: true }).click()
  await openLibraryDetails(e)
  await e.waitForSelector('.paper__title a')
  await check('U14 column failure alert offers no retry', async () => {
    await e.getByRole('button', { name: '添加自定义列' }).click()
    await e.getByRole('textbox', { name: '自定义列名称' }).fill('')
    await e.getByRole('button', { name: '添加此列' }).click()
    await e.waitForSelector('.matrix__submit [role="alert"]')
    assert(await e.getByRole('button', { name: '重试' }).count() === 0, 'column failure must not offer a model retry')
  }, bagE, countsE)
  await check('U15 bulk pick respects the 4-paper ceiling with a truthful receipt', async () => {
    const picks = e.locator('.paper__pick')
    for (let i = 0; i < 5; i++) {
      const box = picks.nth(i)
      for (let attempt = 0; attempt < 5 && !(await box.isChecked()); attempt++) { await box.click(); await sleep(120) }
    }
    await e.getByRole('button', { name: '加入比较' }).click()
    await sleep(300)
    const checked = await e.evaluate(() => Array.from(document.querySelectorAll('.matrix__option input')).filter(el => el.checked).length)
    assert(checked === 4, `ceiling must hold at 4, got ${checked}`)
    const toasts = await e.locator('.toasts').innerText()
    assert(toasts.includes('最多比较 4 篇'), 'ceiling warning toast missing')
    assert(!toasts.includes('已加入 5 篇'), 'receipt must not claim 5 additions')
  }, bagE, countsE)
  await check('U16 hovered toast survives a concurrent new toast', async () => {
    await openExportCenter(e)
    await e.getByRole('button', { name: '导出课题 Markdown' }).first().click()
    await e.waitForSelector('.toasts .toast')
    await sleep(300)
    await e.locator('.toasts .toast').first().hover()
    // Programmatic click keeps the pointer inside the toast stack: hover-pause must survive the
    // re-render caused by a new toast (a real pointer leaving the stack legitimately resumes timers).
    await e.evaluate(() => { Array.from(document.querySelectorAll('button')).find(b => (b.textContent ?? '').includes('导出课题 Markdown'))?.click() })
    await sleep(4200)
    assert(await e.locator('.toasts .toast').count() >= 1, 'hovered toast dismissed despite hold across re-render')
    await e.mouse.move(0, 0)
    await sleep(4200)
    assert(await e.locator('.toasts .toast').count() === 0, 'toasts never dismissed after unhover')
  }, bagE, countsE)
  await e.close()

  await writeEvidence('browser-evidence.json', { scenarios, failures }, harness.evidenceDir)
  assert(failures.length === 0, `${failures.length} oss-ui checks failed: ${failures.map(f => f.name).join(', ')}`)
}

if (isDirectRun(import.meta.url)) {
  withHarness(run, { outputDir: evidenceDir }).catch(error => {
    console.error(`[oss-ui] suite failed: ${error instanceof Error ? error.message : String(error)}`)
    process.exitCode = 1
  })
}