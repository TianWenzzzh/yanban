/** T17 W1 citation explorer: referenced_works ranked text list + add-to-compare cap, zero model. */
import { assert, capture, isDirectRun, openLibraryDetails, openToolCards, withHarness, writeEvidence } from './harness.mjs'
import { dirname, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..')
const evidenceDir = resolve(root, 'artifacts', process.env.CIT_EVIDENCE || '2026-11-14-citations')
const SEARCH_ROUTE = /\/functions\/v1\/app\/search(?:\?.*)?$/
const CITATIONS_ROUTE = /\/functions\/v1\/app\/citations(?:\?.*)?$/
const COMPARE_ROUTE = /\/functions\/v1\/app\/compare(?:\?.*)?$/

const SOURCE_PAPER = {
  id: 'https://openalex.org/W999', title: 'Source paper on agents', abstract: 'We study agents.',
  authors: ['A. Author'], year: 2024, doi: null, url: 'https://openalex.org/W999',
  source: 'openalex', status: 'unread', exclusionReason: '',
}

/** Deliberately NOT in cited order: the client must re-rank before rendering. */
const REFERENCES = [
  { id: 'W1', title: 'Low cited', citedByCount: 5, year: 2019, doi: null, url: 'https://openalex.org/W1', abstract: 'Low abstract.' },
  { id: 'W2', title: 'High cited', citedByCount: 900, year: 2020, doi: null, url: 'https://openalex.org/W2', abstract: 'High abstract.' },
  { id: 'W3', title: 'Mid cited', citedByCount: 40, year: 2021, doi: null, url: 'https://openalex.org/W3', abstract: 'Mid abstract.' },
  { id: 'W4', title: 'Fourth ref', citedByCount: 30, year: 2022, doi: null, url: 'https://openalex.org/W4', abstract: 'Fourth abstract.' },
  { id: 'W5', title: 'Fifth ref', citedByCount: 20, year: 2023, doi: null, url: 'https://openalex.org/W5', abstract: 'Fifth abstract.' },
  { id: 'W6', title: 'Sixth ref', citedByCount: 10, year: 2024, doi: null, url: 'https://openalex.org/W6', abstract: 'Sixth abstract.' },
]
const RANKED_TITLES = ['High cited', 'Mid cited', 'Fourth ref', 'Fifth ref', 'Sixth ref', 'Low cited']

function watch(page, bag) {
  page.on('console', m => { if (m.type() === 'error') bag.consoleMessages.push({ type: m.type(), text: m.text() }) })
  page.on('pageerror', e => bag.consoleMessages.push({ type: 'pageerror', text: String(e.message ?? e) }))
}

const rowFor = (page, title) => page.locator('.citations__item').filter({ hasText: title })

export async function run(browser, harness) {
  const scenarios = []
  const failures = []
  const bag = { consoleMessages: [] }
  const counts = { searchCalls: 0, compareCalls: 0, citationsCalls: 0 }
  async function check(name, fn) {
    try {
      await fn()
      scenarios.push({ name, status: 'PASS', ...counts, consoleMessages: bag.consoleMessages, requestFailures: [], declaredResourceErrors: [] })
      console.log(`[citations] PASS ${name}`)
    } catch (error) {
      const message = error instanceof Error ? error.message : String(error)
      failures.push({ name, error: message })
      scenarios.push({ name, status: 'FAIL', ...counts, consoleMessages: bag.consoleMessages, requestFailures: [], declaredResourceErrors: [], failed: true })
      console.log(`[citations] FAIL ${name}: ${message}`)
    }
  }

  const page = await browser.newPage({ viewport: { width: 1440, height: 900 } })
  watch(page, bag)
  await page.route(SEARCH_ROUTE, route => { counts.searchCalls += 1; return route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ papers: [SOURCE_PAPER], failedSources: [] }) }) })
  await page.route(CITATIONS_ROUTE, route => { counts.citationsCalls += 1; return route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ citations: REFERENCES }) }) })
  await page.route(COMPARE_ROUTE, route => { counts.compareCalls += 1; return route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ requestId: 'x', matrix: { columns: [], rows: [], filled: 0, total: 0, unknown: 0 } }) }) })

  await page.goto(`${harness.baseUrl}/`)
  // Add-to-compare feeds the matrix selection, so keep the matrix panel active.
  await openToolCards(page, 'matrix')
  await page.getByRole('textbox', { name: '课题关键词' }).fill('agents')
  await page.getByRole('button', { name: '发送', exact: true }).click()
  await openLibraryDetails(page)
  const sourceArticle = page.getByRole('article').filter({ has: page.getByRole('link', { name: SOURCE_PAPER.title }) })
  await sourceArticle.waitFor()
  await sourceArticle.getByRole('button', { name: /探索《.*》的相关文献/ }).click()
  await page.waitForSelector('.citations__list')

  await check('T17a explorer ranks referenced_works by cited_by_count with zero model calls', async () => {
    const titles = await page.locator('.citations__title a').evaluateAll(nodes => nodes.map(n => n.textContent ?? ''))
    assert(JSON.stringify(titles) === JSON.stringify(RANKED_TITLES), `order ${JSON.stringify(titles)} != ranked ${JSON.stringify(RANKED_TITLES)}`)
    // Negative control: the rendered order must differ from the server's delivery order.
    assert(JSON.stringify(titles) !== JSON.stringify(REFERENCES.map(r => r.title)), 'client did not re-rank the payload')
    assert((await rowFor(page, 'High cited').locator('.citations__meta').innerText()).includes('被引 900'), 'top row missing cited count 900')
    assert(counts.citationsCalls === 1, `expected one batch citation call, got ${counts.citationsCalls}`)
    assert(counts.compareCalls === 0, 'citation explorer issued a model compare')
    const rowsInView = await page.evaluate(() => [...document.querySelectorAll('.citations__item')]
      .filter(node => { const box = node.getBoundingClientRect(); return box.top >= 0 && box.bottom <= innerHeight }).length)
    assert(rowsInView >= 3, `the ranked list must be readable in the frame, only ${rowsInView} rows fully inside the viewport`)
    await capture(page, resolve(harness.evidenceDir, 'citations-explorer.png'), { fullPage: true, reveal: page.locator('.citations__item').first() })
  })

  await check('T17b add-to-compare caps at four and marks the rest full', async () => {
    const rowButtonState = title => page.waitForFunction(t => {
      const row = [...document.querySelectorAll('.citations__item')].find(el => (el.textContent ?? '').includes(t))
      const button = row?.querySelector('button')
      if (!button || !button.disabled) return null
      return { disabled: button.disabled, text: button.textContent ?? '' }
    }, title).then(handle => handle.jsonValue())
    for (const title of ['High cited', 'Mid cited', 'Fourth ref', 'Fifth ref']) {
      await rowFor(page, title).getByRole('button').click()
      const state = await rowButtonState(title)
      assert(state.disabled && state.text.includes('已加入'), `${title} not marked 已加入: ${JSON.stringify(state)}`)
    }
    const sixth = await rowButtonState('Sixth ref')
    assert(sixth.disabled && sixth.text.includes('比较已满'), `sixth row not capped: ${JSON.stringify(sixth)}`)
    const low = await rowButtonState('Low cited')
    assert(low.disabled && low.text.includes('比较已满'), `low row not capped: ${JSON.stringify(low)}`)
    assert(counts.compareCalls === 0, 'adding citations issued a model compare')
    await capture(page, resolve(harness.evidenceDir, 'citations-cap.png'), { fullPage: true, reveal: page.locator('.citations__item').first() })
  })

  await check('T17c no console/CSP errors across the explorer flow', async () => {
    assert(bag.consoleMessages.length === 0, `console errors: ${JSON.stringify(bag.consoleMessages)}`)
  })

  await page.close()
  await writeEvidence('browser-evidence.json', { suite: 'citations', scenarios, failures }, harness.evidenceDir)
  console.log(`[citations] ${scenarios.length - failures.length}/${scenarios.length} passed`)
  if (failures.length > 0) throw new Error(`citations failures: ${failures.map(f => f.name).join(', ')}`)
}

if (isDirectRun(import.meta.url)) {
  withHarness(run, { outputDir: evidenceDir }).catch(error => { console.error(error); process.exitCode = 1 })
}