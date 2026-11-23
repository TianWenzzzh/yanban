/**
 * Task 15 frozen screenshot capture (R15-2 / R15-7).
 *
 * Mirrors each suite's `run(browser, harness)` signature and is called by run-all.mjs INSIDE the
 * SAME `withHarness` callback — never boots its own preview or browser. The research build has no
 * router/deep-link (src/main.tsx renders one <App/> into #root); the seven faces are sections and
 * dialogs of the single `/` page, so every face is driven by INTERACTION exactly the way the five
 * read-only suites already drive it:
 *   - 首屏      : load `/` with an empty store (hero at scroll top)
 *   - 文献库    : seed the frozen sample via localStorage (as states/matrix sampleSeed) -> 文献库 region
 *   - 矩阵      : seed the frozen sample -> 比较矩阵 region table
 *   - 证据      : seed the frozen sample -> click a matrix evidence cell (evidence/open) -> 证据原文 dialog
 *   - 追新      : live search fixture (3 papers) -> 检查新文献 (a 4th is fresh) -> 追新 result
 *   - 429       : search fixture (1st ok, 2nd HTTP 429) -> stable quota alert, cached library kept
 *   - 移动抽屉  : seed the frozen sample -> open the evidence drawer (the drawer fitted at 390px)
 *
 * Two viewports (1440x900, 390x844) x seven faces -> capture/<viewport>-<slug>.png + capture-manifest.json.
 * Every temp context is closed in `finally`. No real source/model/host is contacted: a same-origin
 * guard aborts anything off the preview origin and the only API routes are local fixtures.
 *
 * This module PRODUCES screenshots and records a DOM overflow probe; it makes NO visual pass/fail
 * verdict (R15-1: the controller Reads each frozen PNG personally).
 */
import { existsSync } from 'node:fs'
import { mkdir, readFile } from 'node:fs/promises'
import { dirname, join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

import { DEFAULT_COLUMNS } from '../functions/core/project.ts'
import { matrixCacheKey, validateMatrixPayload } from '../functions/core/matrix.ts'
import { paperKey } from '../functions/core/paper.ts'

import { assert, writeEvidence } from './harness.mjs'

const here = dirname(fileURLToPath(import.meta.url))
const projectRoot = resolve(here, '..')
const samplePapersPath = join(projectRoot, 'src', 'demo', 'papers.json')
const sampleMatrixPath = join(projectRoot, 'src', 'demo', 'sample-matrix.json')

const SEARCH_ROUTE = /\/functions\/v1\/app\/search(?:\?.*)?$/
const COMPARE_ROUTE = /\/functions\/v1\/app\/compare(?:\?.*)?$/
const SETTLE_TIMEOUT_MS = 6_000
const sleep = ms => new Promise(done => setTimeout(done, ms))

const VIEWPORTS = [
  { label: '1440x900', width: 1440, height: 900 },
  { label: '390x844', width: 390, height: 844 },
]

/* ------------------------------------------------------------------ fixtures (local only) */

const paper = (id, title, abstract) => ({
  id, title, abstract, authors: ['Fixture Author'], year: 2024, doi: null,
  url: `https://example.test/${id}`, source: 'arxiv', status: 'unread', exclusionReason: '', key: '',
})
const FU_A = paper('fu-a', 'Reasoning Branches for Tool Use', 'We search over reasoning branches and keep the promising ones.')
const FU_B = paper('fu-b', 'Verbal Feedback for Agents', 'Agents store reflections in episodic memory and retry.')
const FU_C = paper('fu-c', 'Sparse Memory Replays', 'The agent replays sparse tool traces to decide the next call.')
const FU_D = paper('fu-d', 'Audited Evidence Synthesis', 'A fourth paper that is fresh relative to the seen set.')
const ST_A = paper('st-a', 'Tree of Thoughts with Audited Evidence', 'We search over reasoning branches; the success rate rises by 15 points.')
const ST_B = paper('st-b', 'Verbal Feedback for Language Agents', 'Agents store reflections and retry; the pass rate reaches 91 percent.')

const ok = papers => ({ status: 200, contentType: 'application/json; charset=utf-8', body: JSON.stringify({ papers, failedSources: [] }) })
const httpError = (status, code) => ({ status, contentType: 'application/json; charset=utf-8', body: JSON.stringify({ error: code }) })

/** The frozen sample Project, built with the production core functions (identical to states/matrix sampleSeed). */
async function sampleSeed() {
  const snapshot = JSON.parse(await readFile(samplePapersPath, 'utf8'))
  const payload = JSON.parse(await readFile(sampleMatrixPath, 'utf8'))
  const papers = snapshot.papers.map(p => ({ ...p, key: paperKey(p), source: 'sample', status: 'unread', exclusionReason: '' }))
  const matrix = validateMatrixPayload(payload, papers, DEFAULT_COLUMNS)
  const project = {
    schemaVersion: 1, id: 'sample-reasoning-and-tools', title: '冻结示例：推理、反思与工具使用',
    query: 'reasoning agents and tool use', mode: 'sample', papers,
    seenKeys: papers.map(p => p.key), columns: DEFAULT_COLUMNS,
    matrixCache: { [matrixCacheKey(papers, DEFAULT_COLUMNS)]: matrix },
    createdAt: snapshot.fetchedAt, updatedAt: snapshot.fetchedAt,
    lastCheckedAt: null, lastCheckFailedSources: [],
  }
  return JSON.stringify([project])
}
const seedInit = raw => ({ content: `window.localStorage.setItem('yanban.projects.v1', ${JSON.stringify(raw)})` })

/* ------------------------------------------------------------------ locators (mirror the suites) */

const input = page => page.getByRole('textbox', { name: '课题关键词' })
const searchButton = page => page.getByRole('button', { name: '检索', exact: true })
const libraryRegion = page => page.getByRole('region', { name: '文献库' })
const matrixRegion = page => page.getByRole('region', { name: '比较矩阵' })
const followRegion = page => page.getByRole('region', { name: '追新' })
const matrixTable = page => matrixRegion(page).locator('table')
const evidenceDrawer = page => page.getByRole('dialog', { name: '证据原文' })
const firstCellButton = page => matrixRegion(page).getByRole('button', { name: /^查看证据：《/ }).first()

async function until(probe, message) {
  const deadline = Date.now() + SETTLE_TIMEOUT_MS
  for (;;) {
    const result = await probe()
    if (result.ok) return result.value
    if (Date.now() >= deadline) throw new Error(message ?? `condition not met within ${SETTLE_TIMEOUT_MS}ms`)
    await sleep(80)
  }
}
async function submitSearch(page, query) {
  await input(page).fill(query)
  await searchButton(page).click()
}
const domProbe = page => page.evaluate(() => ({
  scrollWidth: document.documentElement.scrollWidth,
  clientWidth: document.documentElement.clientWidth,
  innerWidth: window.innerWidth,
  bodyScrollWidth: document.body.scrollWidth,
}))

/* ------------------------------------------------------------------ per-face interaction */

/**
 * Each face declares its seed/routes and an `act(page)` that drives the real interaction.
 * `search`/`compare` are local fixtures; `seedSample` injects the frozen sample localStorage.
 */
const FACES = [
  {
    face: '首屏', slug: 'hero',
    trigger: 'load / with an empty store; hero (h1 + tagline + search) at scroll top',
    act: async page => {
      await input(page).waitFor()
      await page.evaluate(() => window.scrollTo(0, 0))
    },
  },
  {
    face: '文献库', slug: 'library', seedSample: true,
    trigger: 'seed the frozen sample via localStorage (as states/matrix sampleSeed); scroll 文献库 region into view',
    act: async page => {
      await libraryRegion(page).waitFor()
      await page.getByRole('article').first().waitFor()
      await libraryRegion(page).scrollIntoViewIfNeeded()
    },
  },
  {
    face: '矩阵', slug: 'matrix', seedSample: true,
    trigger: 'seed the frozen sample; scroll 比较矩阵 region (cached 3x4 table) into view',
    act: async page => {
      await matrixTable(page).waitFor()
      await matrixRegion(page).scrollIntoViewIfNeeded()
    },
  },
  {
    face: '证据', slug: 'evidence', seedSample: true,
    trigger: 'seed the frozen sample; click the first matrix evidence cell (evidence/open) -> 证据原文 dialog',
    act: async page => {
      await matrixTable(page).waitFor()
      await firstCellButton(page).click()
      await evidenceDrawer(page).waitFor()
    },
  },
  {
    face: '核对面板', slug: 'drawer-audit', seedSample: true,
    trigger: 'seed the frozen sample; open the first evidence cell; scroll the token audit + fact-card tools into view',
    act: async page => {
      await matrixTable(page).waitFor()
      await firstCellButton(page).click()
      await evidenceDrawer(page).waitFor()
      await page.locator('.drawer__audit').scrollIntoViewIfNeeded()
    },
  },
  {
    face: '筛选计数', slug: 'screening', seedSample: true,
    trigger: 'seed the frozen sample; scroll the PRISMA-style screening count boxes into view',
    act: async page => {
      await page.locator('.screening').waitFor()
      await page.locator('.screening').scrollIntoViewIfNeeded()
    },
  },
  {
    face: '故事线', slug: 'storyline', seedSample: true,
    trigger: 'seed the frozen sample; toggle 故事线; scroll the role-chain view into view',
    act: async page => {
      await matrixTable(page).waitFor()
      await page.getByRole('button', { name: '故事线' }).click()
      await page.locator('.storyline').waitFor()
      await page.locator('.storyline').scrollIntoViewIfNeeded()
    },
  },
  {
    face: '对照演示', slug: 'contrast', seedSample: true,
    trigger: 'seed the frozen sample; toggle 对照演示 (constructed example, labelled); scroll into view',
    act: async page => {
      await page.getByRole('button', { name: '对照演示' }).click()
      await page.locator('.contrast').waitFor()
      await page.locator('.contrast').scrollIntoViewIfNeeded()
    },
  },
  {
    face: '追新', slug: 'follow-up',
    search: index => (index === 0 ? ok([FU_A, FU_B, FU_C]) : ok([FU_A, FU_B, FU_C, FU_D])),
    trigger: 'live search fixture (3 papers) -> 检查新文献 (a 4th is fresh) -> 追新 result; scroll region into view',
    act: async page => {
      await input(page).waitFor()
      await submitSearch(page, 'follow-up probe')
      await until(async () => ({ ok: (await page.getByRole('article').count()) === 3 }), 'three papers after the live search')
      await followRegion(page).getByRole('button', { name: '检查新文献', exact: true }).click()
      await followRegion(page).getByText(/发现 1 篇新文献/).waitFor()
      await followRegion(page).scrollIntoViewIfNeeded()
    },
  },
  {
    face: '429', slug: 'quota-429',
    search: index => (index === 0 ? ok([ST_A, ST_B]) : httpError(429, 'upstream_rate_limited')),
    trigger: 'search fixture: 1st ok (2 cached papers), 2nd HTTP 429 -> stable quota alert, cache kept; scroll to top',
    act: async page => {
      await input(page).waitFor()
      await submitSearch(page, 'rate limit probe')
      await until(async () => ({ ok: (await page.getByRole('article').count()) === 2 }), 'two cached papers after the first search')
      await submitSearch(page, 'second query hits 429')
      await page.getByRole('alert').getByText(/检索失败/).waitFor()
      await page.evaluate(() => window.scrollTo(0, 0))
    },
  },
  {
    face: '暗色首屏', slug: 'dark-hero', theme: 'dark',
    trigger: 'persisted dark preference; hero (h1 + tagline + search) at scroll top',
    act: async page => {
      await input(page).waitFor()
      await page.evaluate(() => window.scrollTo(0, 0))
    },
  },
  {
    face: '暗色矩阵', slug: 'dark-matrix', theme: 'dark', seedSample: true,
    trigger: 'persisted dark preference; cached 3x4 matrix scrolled into view',
    act: async page => {
      await matrixTable(page).waitFor()
      await matrixRegion(page).scrollIntoViewIfNeeded()
    },
  },
  {
    face: '命令面板', slug: 'palette',
    trigger: 'Ctrl+K opens the command palette with real actions',
    act: async page => {
      await input(page).waitFor()
      await page.keyboard.press('Control+k')
      await page.getByRole('dialog', { name: '命令面板' }).waitFor()
    },
  },
  {
    face: '移动抽屉', slug: 'mobile-drawer', seedSample: true,
    trigger: 'seed the frozen sample; open the evidence drawer (the drawer fitted at 390px); DOM overflow probe recorded at the real viewport',
    act: async page => {
      await matrixTable(page).waitFor()
      await firstCellButton(page).click()
      await evidenceDrawer(page).waitFor()
    },
  },
  {
    face: '执行轨迹', slug: 'trace',
    trigger: 'B0 T06/T07/T08: live search fixture (3 papers), then expand 执行轨迹 so the recorded steps, FSM phase pill, latency and quota meters are visible',
    search: () => ok([ST_A, ST_B]),
    act: async page => {
      await input(page).fill('reasoning agents')
      await searchButton(page).click()
      await page.locator('.paper__title a').first().waitFor()
      await page.locator('.trace__toggle').click()
      await page.locator('.trace__item').first().waitFor()
      await page.locator('.trace').scrollIntoViewIfNeeded()
    },
  },
  {
    face: '阅读模式', slug: 'reading-mode', seedSample: true,
    trigger: 'B0 T10: seed the frozen sample; press 阅读模式 (aria-pressed=true) so the matrix switches to the serif wide-measure reading view',
    act: async page => {
      await matrixTable(page).waitFor()
      await page.getByRole('button', { name: '阅读模式' }).click()
      await page.locator('.reading-mode').waitFor()
      await matrixRegion(page).scrollIntoViewIfNeeded()
    },
  },
  {
    face: '失败归因', slug: 'failure-attribution', compareFailure: true,
    trigger: 'B0 T09/T11: live search fixture, select 2 papers, compare answers 429 quota_exhausted -> attribution line + 继续上次未完成的比较 resume control',
    search: () => ok([ST_A, ST_B]),
    act: async page => {
      await input(page).fill('reasoning agents')
      await searchButton(page).click()
      await page.locator('.paper__title a').first().waitFor()
      const region = matrixRegion(page)
      const titles = (await page.locator('.paper__title a').allInnerTexts()).slice(0, 2)
      for (const title of titles) {
        const box = region.getByRole('checkbox', { name: title })
        const deadline = Date.now() + 10_000
        for (;;) {
          if (await box.isChecked().catch(() => false)) break
          if (Date.now() >= deadline) throw new Error(`capture: selecting 《${title}》 never stuck`)
          if (await box.isEnabled().catch(() => false)) await box.click({ timeout: 1_500 }).catch(() => undefined)
          await sleep(80)
        }
      }
      await region.getByRole('button', { name: '开始比较', exact: true }).click()
      const confirm = region.getByRole('button', { name: '确认发送并比较' })
      await confirm.waitFor({ state: 'visible', timeout: 5_000 }).catch(() => undefined)
      if (await confirm.count() > 0) await confirm.click()
      await page.locator('.failure-attribution').waitFor()
      await page.locator('.draft-resume').waitFor()
      await page.locator('.failure-attribution').scrollIntoViewIfNeeded()
    },
  },
]

/** Opens one temp context for a face, drives the interaction, shoots the viewport, closes in finally. */
async function captureFace(browser, harness, viewport, face, captureDir, sampleRaw) {
  const context = await browser.newContext({ viewport: { width: viewport.width, height: viewport.height }, locale: 'zh-CN' })
  context.setDefaultTimeout(SETTLE_TIMEOUT_MS)
  const blocked = []
  const file = join(captureDir, `${viewport.label}-${face.slug}.png`)
  try {
    const page = await context.newPage()
    page.on('request', request => { if (!request.url().startsWith(harness.baseUrl)) blocked.push(request.url()) })

    if (face.seedSample) await context.addInitScript(seedInit(sampleRaw))
    if (face.theme) await context.addInitScript(theme => sessionStorage.setItem('yanban-theme', theme), face.theme)

    // Same-origin guard: only the preview origin may be reached; everything else is aborted.
    await context.route('**/*', route => {
      const url = new URL(route.request().url())
      if (url.hostname === '127.0.0.1' && String(url.port) === String(harness.port)) return route.continue()
      blocked.push(route.request().url())
      return route.abort('blockedbyclient')
    })
    let searchIndex = 0
    await context.route(SEARCH_ROUTE, async route => {
      const descriptor = face.search ? face.search(searchIndex) : ok([])
      searchIndex += 1
      try {
        await route.fulfill({ status: descriptor.status ?? 200, contentType: descriptor.contentType, body: descriptor.body ?? '' })
      } catch { /* page cancelled on purpose */ }
    })
    await context.route(COMPARE_ROUTE, async route => {
      // No capture face triggers a live compare; fulfil defensively so nothing reaches a real model.
      try {
        if (face.compareFailure) {
          await route.fulfill({ status: 429, contentType: 'application/json; charset=utf-8', body: JSON.stringify({ error: 'quota_exhausted' }) })
          return
        }
        await route.fulfill({ status: 200, contentType: 'application/json; charset=utf-8', body: JSON.stringify({ requestId: 'capture', matrix: { columns: [], rows: [], filled: 0, total: 0, unknown: 0 } }) })
      } catch { /* cancelled */ }
    })

    await page.goto(`${harness.baseUrl}/`, { waitUntil: 'domcontentloaded' })
    // Static evidence: freeze motion so entrance/reveal animations never catch a half-faded frame.
    await page.evaluate(() => document.documentElement.style.setProperty('--site-motion', '0'))
    await face.act(page)
    await sleep(250) // post-interaction / post-resize repaint settle (instrument discipline)
    const probe = await domProbe(page)
    await page.screenshot({ path: file, fullPage: false })
    assert(existsSync(file), `screenshot was not written: ${file}`)
    assert(blocked.length === 0, `capture face ${face.slug} left the preview origin: ${JSON.stringify(blocked)}`)
    return {
      path: file, viewport: viewport.label, face: face.face, slug: face.slug,
      trigger: face.trigger, domProbe: probe,
    }
  } finally {
    await context.close()
  }
}

/**
 * Captures two viewports x seven faces into <evidenceDir>/capture and writes capture-manifest.json.
 * Returns a status object; run-all wires a capture failure into overallRc.
 */
export async function capture(browser, harness) {
  const captureDir = join(harness.evidenceDir, 'capture')
  await mkdir(captureDir, { recursive: true })
  const sampleRaw = await sampleSeed()
  const manifest = []
  for (const viewport of VIEWPORTS) {
    for (const face of FACES) {
      manifest.push(await captureFace(browser, harness, viewport, face, captureDir, sampleRaw))
    }
  }
  const manifestPath = await writeEvidence('capture-manifest.json', {
    generatedAt: new Date().toISOString(),
    baseUrl: harness.baseUrl,
    viewports: VIEWPORTS.map(v => v.label),
    faces: FACES.map(f => ({ face: f.face, slug: f.slug })),
    note: 'Screenshots are produced here; the visual pass/fail verdict is the controller\'s (R15-1/R15-5). '
      + '390px horizontal overflow is measured via domProbe.scrollWidth > domProbe.clientWidth at the real 390 viewport, '
      + 'not from the PNG right edge (headless Edge pixel-instrument floor ~500px).',
    entries: manifest,
  }, captureDir)
  return { status: 'PASS', captureDir, manifestPath, count: manifest.length }
}