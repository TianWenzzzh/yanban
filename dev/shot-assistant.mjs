import { readFile } from 'node:fs/promises'
import { join, resolve, dirname } from 'node:path'
import { fileURLToPath } from 'node:url'
import { withHarness, activateTool, waitForEntranceAnimations } from '../e2e/harness.mjs'
import { DEFAULT_COLUMNS } from '../functions/core/project.ts'
import { matrixCacheKey, validateMatrixPayload } from '../functions/core/matrix.ts'
import { paperKey } from '../functions/core/paper.ts'

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..')
const stamp = new Date().toISOString().replace(/[-:]/g, '').replace(/\.\d+Z/, 'Z')
const out = join(root, 'artifacts', `${stamp}-assistant-shot`)

const snapshot = JSON.parse(await readFile(join(root, 'src/demo/papers.json'), 'utf8'))
const payload = JSON.parse(await readFile(join(root, 'src/demo/sample-matrix.json'), 'utf8'))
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
const raw = JSON.stringify([project])

await withHarness(async (browser, { baseUrl, evidenceDir }) => {
  for (const vp of [{ label: '1440x900', width: 1440, height: 900 }, { label: '390x844', width: 390, height: 844 }]) {
    const ctx = await browser.newContext({ viewport: { width: vp.width, height: vp.height } })
    await ctx.addInitScript({ content: `window.localStorage.setItem('yanban.projects.v1', ${JSON.stringify(raw)})` })
    const page = await ctx.newPage()
    await page.goto(baseUrl, { waitUntil: 'networkidle' })
    await waitForEntranceAnimations(page)
    if (vp.width === 390) await page.getByRole('button', { name: '展开工具：切换课题工具栏' }).click()
    await activateTool(page, 'assistant')
    await page.locator('.assistant').waitFor()
    await page.locator('.assistant').scrollIntoViewIfNeeded()
    await page.waitForTimeout(300)
    await page.screenshot({ path: join(evidenceDir, `${vp.label}-assistant.png`), fullPage: true })
    const text = await page.locator('.assistant').innerText()
    console.log(`SHOT ${vp.label} chars=${text.length} head=${text.slice(0, 60).replace(/\n/g, ' ')}`)
    await ctx.close()
  }
  console.log('OUT=' + out.replace(/\\/g, '/'))
}, { outputDir: out })