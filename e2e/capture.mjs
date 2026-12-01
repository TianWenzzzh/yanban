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
import { existsSync, readFileSync } from 'node:fs'
import { createHash } from 'node:crypto'
import { mkdir, readFile } from 'node:fs/promises'
import { dirname, join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

import { DEFAULT_COLUMNS } from '../functions/core/project.ts'
import { matrixCacheKey, validateMatrixPayload } from '../functions/core/matrix.ts'
import { paperKey } from '../functions/core/paper.ts'
import { verifyDrawerProbe } from '../dev/capture-geometry.mjs'

import { activateTool, assert, capture as captureFrame, openExportCenter, openLibraryDetails, openToolCards, waitForQuiet, writeEvidence } from './harness.mjs'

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
  id, title: `[测试数据] ${title}`, abstract, authors: ['测试作者'], year: 2024, doi: null,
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
const searchButton = page => page.getByRole('button', { name: '发送', exact: true })
const libraryRegion = page => page.getByRole('region', { name: '文献库' })
const matrixRegion = page => page.getByRole('region', { name: '比较矩阵' })
const followRegion = page => page.getByRole('region', { name: '追新' })
const matrixTable = page => matrixRegion(page).locator('table')
const evidenceDrawer = page => page.getByRole('dialog', { name: '证据原文' })
const firstCellButton = page => matrixRegion(page).getByRole('button', { name: /^查看证据：《/ }).first()

async function openMobileTools(page) {
  if (await page.evaluate(() => innerWidth !== 390)) return
  if (await page.locator('.shell__tools').getAttribute('data-open') === 'true') return
  await page.getByRole('button', { name: '展开工具：切换课题工具栏' }).click()
  await openToolCards(page)
}

async function until(probe, message) {
  const deadline = Date.now() + SETTLE_TIMEOUT_MS
  for (;;) {
    const result = await probe()
    if (result.ok) return result.value
    if (Date.now() >= deadline) throw new Error(message ?? `condition not met within ${SETTLE_TIMEOUT_MS}ms`)
    await sleep(80)
  }
}
async function settle(page) {
  try {
    await page.waitForFunction(() => [...document.querySelectorAll('.reveal')].every(node => {
      const rect = node.getBoundingClientRect()
      if (rect.bottom <= 0 || rect.top >= innerHeight) return true
      return getComputedStyle(node).opacity === '1'
    }), null, { timeout: SETTLE_TIMEOUT_MS })
  } catch (error) {
    const pending = await page.evaluate(() => [...document.querySelectorAll('.reveal')].map(node => {
      const rect = node.getBoundingClientRect()
      return {
        tag: node.tagName, id: node.id, className: node.className, text: (node.textContent ?? '').trim().slice(0, 100),
        rect: { top: rect.top, bottom: rect.bottom, width: rect.width, height: rect.height },
        inView: rect.bottom > 0 && rect.top < innerHeight,
        isIn: node.classList.contains('is-in'), opacity: getComputedStyle(node).opacity,
        display: getComputedStyle(node).display, visibility: getComputedStyle(node).visibility,
        inert: node.closest('[inert]') !== null, dialogOpen: document.querySelector('dialog[open]') !== null,
      }
    }).filter(node => node.inView && node.opacity !== '1'))
    throw new Error(`${error.message}; pending reveal: ${JSON.stringify(pending)}`)
  }
  await page.evaluate(() => new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done))))
}
async function submitSearch(page, query) {
  await input(page).fill(query)
  await searchButton(page).click()
  await openLibraryDetails(page)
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
    trigger: 'load / with an empty store; hero (h1 + search) at scroll top',
    act: async page => {
      await input(page).waitFor()
      await page.evaluate(() => window.scrollTo(0, 0))
    },
  },
  {
    face: '文献库', slug: 'library', seedSample: true,
    trigger: 'seed the frozen sample via localStorage (as states/matrix sampleSeed); scroll 文献库 region into view',
    act: async page => {
      await openLibraryDetails(page)
      await libraryRegion(page).waitFor()
      await page.getByRole('article').first().waitFor()
      await libraryRegion(page).scrollIntoViewIfNeeded()
    },
  },
  {
    face: '矩阵', slug: 'matrix', seedSample: true, tool: 'matrix',
    trigger: 'seed the frozen sample; scroll 比较矩阵 region (cached 3x4 table) into view'
      + '（390px 口径：表格在自身容器内横向滚动，帧内可见前两列；3x4 的完整性由 DOM 的 filled/total 读数证明，不由这张图证明）',
    // 390px 复核 P1：只把 region 顶边滚进画面时，表格主体仍在视口外，所以必须声明表格本体为 reveal 目标
    reveal: '.matrix__table',
    act: async page => {
      await matrixTable(page).waitFor()
      await matrixRegion(page).scrollIntoViewIfNeeded()
    },
  },
  {
    face: '写作导航', slug: 'writing', seedSample: true, tool: 'writing',
    trigger: 'seed the frozen sample; open the deterministic six-step writing guide with revalidated counts',
    act: async page => {
      await page.locator('#writing').waitFor()
      await page.locator('#writing').scrollIntoViewIfNeeded()
    },
  },
  {
    face: '暗色写作导航', slug: 'dark-writing', theme: 'dark', seedSample: true, tool: 'writing',
    trigger: 'persisted dark preference; open the deterministic writing guide with revalidated counts',
    act: async page => {
      await page.locator('#writing').waitFor()
      await page.locator('#writing').scrollIntoViewIfNeeded()
    },
  },
  {
    face: '导出中心', slug: 'export-center', seedSample: true,
    trigger: 'seed the frozen sample; enter the independent export center from the history-block button',
    act: async page => {
      await openExportCenter(page)
      await page.locator('.export-center__grid').waitFor()
    },
  },
  {
    face: '证据', slug: 'evidence', seedSample: true, tool: 'matrix',
    trigger: 'seed the frozen sample; open the first evidence cell; keep the abstract quote visible (scroll it into view at 390px)',
    act: async page => {
      await matrixTable(page).waitFor()
      await firstCellButton(page).click()
      await evidenceDrawer(page).waitFor()
      if (await page.evaluate(() => innerWidth === 390)) {
        await evidenceDrawer(page).locator('.drawer__abstract').scrollIntoViewIfNeeded()
      } else {
        await evidenceDrawer(page).locator('mark').waitFor()
      }
    },
  },
  {
    face: '核对面板', slug: 'drawer-audit', seedSample: true, tool: 'matrix',
    trigger: 'seed the frozen sample; open the first evidence cell; scroll the token audit + fact-card tools into view',
    // 1440x900 复核 P1：只滚标题时工具区仍在折下 ⇒ reveal 指向核对面板本体
    reveal: '.drawer__audit',
    act: async page => {
      await matrixTable(page).waitFor()
      await firstCellButton(page).click()
      await evidenceDrawer(page).waitFor()
      await evidenceDrawer(page).getByRole('region', { name: '数字与专名核对' }).scrollIntoViewIfNeeded()
    },
  },
  {
    face: '筛选计数', slug: 'screening', seedSample: true, tool: 'screening',
    trigger: 'seed the frozen sample; scroll the PRISMA-style screening count boxes into view',
    act: async page => {
      await page.locator('.screening').waitFor()
      await page.locator('.screening').scrollIntoViewIfNeeded()
    },
  },
  {
    face: '故事线', slug: 'storyline', seedSample: true, tool: 'storyline',
    trigger: 'seed the frozen sample; open the storyline panel from the right icon rail',
    act: async page => {
      await page.locator('.paper__title a').first().waitFor({ state: 'attached' })
      await page.locator('.storyline').waitFor({ state: 'visible' })
      await page.locator('.storyline').scrollIntoViewIfNeeded()
    },
  },
  {
    face: '对照演示', slug: 'contrast', seedSample: true, tool: 'contrast',
    trigger: 'seed the frozen sample; open the constructed contrast demo from the right icon rail',
    act: async page => {
      await page.locator('.contrast').waitFor({ state: 'visible' })
      await page.locator('.contrast').scrollIntoViewIfNeeded()
    },
  },
  {
    face: '追新', slug: 'follow-up', tool: 'followup',
    search: index => (index === 0 ? ok([FU_A, FU_B, FU_C]) : ok([FU_A, FU_B, FU_C, FU_D])),
    trigger: 'live search fixture (3 papers) -> 检查新文献 (a 4th is fresh) -> 追新 result; scroll region into view',
    act: async page => {
      await input(page).waitFor()
      await submitSearch(page, '[测试数据] follow-up probe')
      await until(async () => ({ ok: (await page.getByRole('article').count()) === 3 }), 'three papers after the live search')
      await openMobileTools(page)
      await activateTool(page, 'followup')
      await followRegion(page).getByRole('button', { name: '检查新文献', exact: true }).click()
      await followRegion(page).getByText(/发现 1 篇新文献/).waitFor()
      await followRegion(page).scrollIntoViewIfNeeded()
    },
  },
  {
    face: '429', slug: 'quota-429',
    search: index => (index === 0 ? ok([ST_A, ST_B]) : httpError(429, 'upstream_rate_limited')),
    trigger: 'search fixture: 1st ok (2 cached papers), 2nd HTTP 429 -> stable quota alert, cache kept; alert and retry in view',
    act: async page => {
      await input(page).waitFor()
      await submitSearch(page, '[测试数据] rate limit probe')
      await until(async () => ({ ok: (await page.getByRole('article').count()) === 2 }), 'two cached papers after the first search')
      await submitSearch(page, 'second query hits 429')
      await page.getByRole('alert').getByText(/检索失败/).waitFor()
      await page.getByRole('alert').scrollIntoViewIfNeeded()
      await page.getByRole('button', { name: '重试', exact: true }).scrollIntoViewIfNeeded()
    },
  },
  {
    face: '暗色首屏', slug: 'dark-hero', theme: 'dark',
    trigger: 'persisted dark preference; hero (h1 + search) at scroll top',
    act: async page => {
      await input(page).waitFor()
      await page.evaluate(() => window.scrollTo(0, 0))
    },
  },
  {
    face: '暗色矩阵', slug: 'dark-matrix', theme: 'dark', seedSample: true, tool: 'matrix',
    trigger: 'persisted dark preference; cached 3x4 matrix scrolled into view'
      + '（390px 口径同 matrix 帧：表体横向滚动，完整性由 DOM 读数证明）',
    reveal: '.matrix__table',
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
    face: '移动抽屉', slug: 'mobile-drawer', seedSample: true, tool: 'matrix',
    trigger: 'seed the frozen sample; open the evidence drawer; show the paper header at 390px and copy/export tools at desktop; bottom-sheet layout',
    act: async page => {
      await matrixTable(page).waitFor()
      await firstCellButton(page).click()
      await evidenceDrawer(page).waitFor()
      if (await page.evaluate(() => innerWidth === 390)) {
        await evidenceDrawer(page).locator('.drawer__paper').scrollIntoViewIfNeeded()
      } else {
        await page.locator('.drawer__tools').scrollIntoViewIfNeeded()
      }
    },
  },
  {
    face: '执行轨迹', slug: 'trace', tool: 'trace',
    trigger: 'B0 T06/T07/T08: [测试数据] live search fixture (3 papers), then expand 执行轨迹 so the recorded steps, FSM phase pill, latency and quota meters are visible',
    search: () => ok([ST_A, ST_B]),
    act: async page => {
      await input(page).fill('[测试数据] reasoning agents')
      await searchButton(page).click()
      await openLibraryDetails(page)
      await page.locator('.paper__title a').first().waitFor()
      await openMobileTools(page)
      await activateTool(page, 'trace')
      await page.locator('.trace__toggle').click()
      await page.locator('.trace__item').first().waitFor()
      const searchResult = page.locator('.trace__item').filter({ hasText: '返回 2 篇' })
      assert(await searchResult.locator('.trace__kind').innerText() === '结果',
        `search result must be labelled as a result, not another search: ${await searchResult.innerText()}`)
      await page.locator('.trace').scrollIntoViewIfNeeded()
    },
  },
  {
    face: '阅读模式', slug: 'reading-mode', seedSample: true, tool: 'matrix', reveal: '.reading-mode .matrix__cell',
    trigger: 'B0 T10: seed the frozen sample; press 阅读模式 (aria-pressed=true) so the matrix switches to the serif reading typography'
      + '（实际效果经探针实测：Georgia/Songti 衬线 + 行高 1.85 + letter-spacing；`max-width:68ch` 已生效为 638px，但因矩阵位于 ~360px 宽的右栏面板，68ch 上限不额外变宽 ⇒ 这张图证明的是"排版切换"，不是"宽版心"）',
    act: async page => {
      await matrixTable(page).waitFor()
      await page.getByRole('button', { name: '阅读模式' }).click()
      await page.locator('.reading-mode').waitFor()
      await matrixRegion(page).scrollIntoViewIfNeeded()
    },
  },
  {
    face: '失败归因', slug: 'failure-attribution', compareFailure: true, tool: 'matrix',
    trigger: 'B0 T09/T11: live search fixture, select 2 papers, compare answers 429 quota_exhausted -> attribution line + 继续上次未完成的比较 resume control',
    // 390px 复核 P1：归因行在画里但声称的续跑按钮不在 ⇒ reveal 必须指向按钮本体，而不是让 region 顶边入镜就算过
    reveal: '.draft-resume',
    search: () => ok([ST_A, ST_B]),
    act: async page => {
      await input(page).fill('[测试数据] reasoning agents')
      await searchButton(page).click()
      await openLibraryDetails(page)
      await page.locator('.paper__title a').first().waitFor()
      await openMobileTools(page)
      await activateTool(page, 'matrix')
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
    /* Reviewer F1: this suite used to force the product's reduced-motion path plus --site-motion:0, which
     * made every settle/reveal/quiet judgment vacuously true on all 40 published frames. Frames are now
     * shot with product motion ON so the harness instrument is what proves them painted; a face that
     * genuinely must stay static declares `staticByDesign` and is then recorded as instrumentInert. */
    const staticByDesign = face.staticByDesign === true || process.env.YANBAN_CAPTURE_STATIC === '1'
    if (staticByDesign) {
      await page.emulateMedia({ reducedMotion: 'reduce' })
      await page.evaluate(() => document.documentElement.style.setProperty('--site-motion', '0'))
    }
    try {
      // On a narrow viewport the rail is a drawer. Only the faces that drive a rail control
      // (故事线 / 对照演示) open it, and they close it again so the scrim cannot block the shot.
      const openedNav = viewport.width === 390 && face.railControl === true
      if (openedNav) {
        await page.getByRole('button', { name: '打开导航' }).click()
        await page.waitForFunction(() => {
          const nav = document.querySelector('.shell__nav')
          return nav !== null && nav.getBoundingClientRect().left >= -1
        }, undefined, { timeout: 5_000 })
        await page.locator('.shell__nav').evaluate(nav => { nav.scrollTop = nav.scrollHeight })
      }
      const preDrawer = new Set(['matrix', 'writing', 'dark-writing', 'evidence', 'drawer-audit', 'screening', 'dark-matrix', 'mobile-drawer', 'reading-mode', 'storyline', 'contrast'])
      if (face.tool !== undefined && !(viewport.width === 390 && face.railControl === true)) {
        if (viewport.width !== 390) await activateTool(page, face.tool)
        else if (preDrawer.has(face.slug)) {
          await openMobileTools(page)
          await activateTool(page, face.tool)
        }
      }
      await face.act(page)
      await settle(page)
      if (openedNav) {
        await page.keyboard.press('Escape')
        await page.waitForFunction(() => {
          const nav = document.querySelector('.shell__nav')
          return nav !== null && nav.getBoundingClientRect().right <= 1
        }, undefined, { timeout: 5_000 })
      }
      if (viewport.width === 390 && face.railControl === true) await openMobileTools(page)
    } catch (error) {
      throw new Error(`capture face ${viewport.label}/${face.slug}: ${error instanceof Error ? error.message : String(error)}`)
    }
    const probe = await domProbe(page)
    const faceProbe = face.slug === 'quota-429'
      ? await page.evaluate(() => {
        const rect = node => {
          const box = node.getBoundingClientRect()
          return { top: box.top, bottom: box.bottom, left: box.left, right: box.right }
        }
        const alert = document.querySelector('[role="alert"]')
        const retry = [...document.querySelectorAll('button')].find(node => node.textContent?.trim() === '重试')
        return {
          alert: rect(alert),
          retry: rect(retry),
          viewportHeight: innerHeight,
          viewportWidth: document.documentElement.clientWidth,
          text: alert.textContent,
          cachedTitles: [...document.querySelectorAll('.paper__title a')].map(node => node.textContent.trim()).sort(),
          articleCount: document.querySelectorAll('article.paper').length,
        }
      })
      : null
    const drawerRegions = { evidence: '.drawer__abstract', 'drawer-audit': '.drawer__audit:not(.drawer__extended)', 'mobile-drawer': viewport.width === 390 ? '.drawer__paper' : '.drawer__tools' }
    const drawerProbe = drawerRegions[face.slug]
      ? await page.evaluate(selector => {
        const dialog = document.querySelector('.drawer')
        const region = dialog.querySelector(selector)
        const box = region.getBoundingClientRect()
        const dialogBox = dialog.getBoundingClientRect()
        return {
          expectedRegion: selector,
          region: { top: box.top, bottom: box.bottom, left: box.left, right: box.right, width: box.width, height: box.height },
          viewportHeight: innerHeight,
          dialogScrollTop: dialog.scrollTop,
          dialog: { top: dialogBox.top, bottom: dialogBox.bottom, left: dialogBox.left, right: dialogBox.right, width: dialogBox.width, height: dialogBox.height, viewportWidth: document.documentElement.clientWidth, viewportHeight: innerHeight, bottomGap: innerHeight - dialogBox.bottom },
        }
      }, drawerRegions[face.slug])
      : null
    if (faceProbe) {
      for (const name of ['alert', 'retry']) {
        const box = faceProbe[name]
        assert(box.left >= -2 && box.right <= faceProbe.viewportWidth + 2, `429 ${name} must be inside the horizontal viewport: ${JSON.stringify(faceProbe)}`)
        assert(box.top >= -2 && box.bottom <= faceProbe.viewportHeight + 2, `429 ${name} must be inside the vertical viewport: ${JSON.stringify(faceProbe)}`)
      }
      assert(faceProbe.text?.includes('已保留上次成功的 2 篇结果'), `429 must explain cache retention: ${JSON.stringify(faceProbe)}`)
      assert(faceProbe.articleCount === 2, `429 must retain two cached papers: ${JSON.stringify(faceProbe)}`)
      assert(JSON.stringify(faceProbe.cachedTitles) === JSON.stringify([ST_A.title, ST_B.title].sort()), `429 changed cached paper identity: ${JSON.stringify(faceProbe)}`)
    }
    if (drawerProbe) {
      drawerProbe.geometry = verifyDrawerProbe(drawerProbe, `${face.slug}/${viewport.label}`)
    }
    // The automation pointer otherwise leaves a hover background on the rail tab next to the
    // active one, so park it outside the viewport before the frame that judges will read.
    await page.mouse.move(-10, -10)
    await waitForQuiet(page)
    const shot = await captureFrame(page, file, {
      reveal: face.reveal === undefined ? undefined : page.locator(face.reveal).first(),
      // bind the element actually scrolled to to the selector this face declares (reviewer F10)
      revealMustMatch: face.reveal === undefined ? null : face.reveal.split(/[\s>]+/).pop().replace(/^\./, ''),
      staticByDesign,
      skeletonExpected: face.skeletonExpected === true,
      frame: { face: face.face, slug: face.slug, viewport: viewport.label, trigger: face.trigger },
    })
    assert(existsSync(file), `screenshot was not written: ${file}`)
    assert(blocked.length === 0, `capture face ${face.slug} left the preview origin: ${JSON.stringify(blocked)}`)
    return {
      path: file, viewport: viewport.label, face: face.face, slug: face.slug,
      trigger: face.trigger, domProbe: probe, faceProbe, drawerProbe,
      instrument: {
        settled: shot.settled, staticByDesign: shot.staticByDesign, instrumentBlind: shot.instrumentBlind,
        instrumentInert: shot.instrumentInert, fullPageEffective: shot.fullPageEffective,
        rearm: shot.rearm,
        skeletons: shot.skeletons, motion: shot.motion, reveal: shot.reveal,
      },
    }
  } finally {
    await context.close()
  }
}

/**
 * Captures two viewports x nineteen faces into <evidenceDir>/capture and writes capture-manifest.json.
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
  for (const viewport of VIEWPORTS) {
    const hash = slug => createHash('sha256').update(readFileSync(join(captureDir, `${viewport.label}-${slug}.png`))).digest('hex')
    assert(hash('evidence') !== hash('mobile-drawer'), `${viewport.label}: evidence and mobile-drawer captures must show different states`)
    assert(hash('drawer-audit') !== hash('mobile-drawer'), `${viewport.label}: audit tools and mobile drawer captures must show different states`)
  }
  const mobileDrawer = manifest.find(entry => entry.viewport === '390x844' && entry.slug === 'mobile-drawer')
  const layout = mobileDrawer?.drawerProbe?.dialog
  assert(layout?.left === 0 && layout.right === layout.viewportWidth,
    `390px evidence drawer must span the viewport: ${JSON.stringify(layout)}`)
  assert(layout?.top >= -2 && layout.bottomGap >= -2 && layout.bottomGap <= 2,
    `390px evidence drawer must be fully inside and bottom-aligned as a mobile sheet: ${JSON.stringify(layout)}`)
  const manifestPath = await writeEvidence('capture-manifest.json', {
    generatedAt: new Date().toISOString(),
    baseUrl: harness.baseUrl,
    viewports: VIEWPORTS.map(v => v.label),
    faces: FACES.map(f => ({ face: f.face, slug: f.slug })),
    motionMode: 'product motion ON (frames are no longer shot through the reduced-motion path); a face may '
      + 'declare staticByDesign, and run-all fails if any frame comes back instrumentInert.',
    note: 'Screenshots are produced here; the visual pass/fail verdict is the controller\'s (R15-1/R15-5). '
      + '390px horizontal overflow is measured via domProbe.scrollWidth > domProbe.clientWidth at the real 390 viewport, '
      + 'not from the PNG right edge (headless Edge pixel-instrument floor ~500px).',
    entries: manifest,
  }, captureDir)
  return {
    status: 'PASS',
    captureDir,
    manifestPath,
    count: manifest.length,
    frames: manifest.map(entry => ({
      path: entry.path,
      instrumentInert: entry.instrument?.instrumentInert === true,
      fullPage: false,
      fullPageEffective: entry.instrument?.fullPageEffective === true,
    })),
  }
}