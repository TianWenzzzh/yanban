/**
 * Live fill-rate sampling for the deployed compare prompt (2 rounds, same 2 real papers).
 * Run: HEADED=1 node dev/cloud-fillrate.mjs   (or via host node REPL child_process)
 */
import { existsSync } from 'node:fs'
import { mkdir, writeFile } from 'node:fs/promises'
import { join, resolve, dirname } from 'node:path'
import { fileURLToPath } from 'node:url'
import { chromium } from 'playwright-core'

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..')
const BASE = 'https://yanban-studyhack-4yv4jmtng37.qoder.zone'
const EDGE = [
  'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',
  'C:/Program Files/Microsoft/Edge/Application/msedge.exe',
].find(p => existsSync(p))
const stamp = new Date().toISOString().replace(/[-:]/g, '').replace(/\.\d+Z/, 'Z')
const out = join(root, 'artifacts', 'cloud', stamp + '-fillrate')
await mkdir(out, { recursive: true })

const browser = await chromium.launch({ headless: process.env.HEADED !== '1', executablePath: EDGE })
const page = await (await browser.newContext({ viewport: { width: 1440, height: 900 }, locale: 'zh-CN' })).newPage()
page.setDefaultTimeout(30000)
const rounds = []
try {
  await page.goto(BASE, { waitUntil: 'domcontentloaded', timeout: 60000 })
  await page.getByRole('heading', { level: 1 }).waitFor()
  await page.getByRole('textbox', { name: '课题关键词' }).fill('reasoning agents and tool use')
  await page.getByRole('button', { name: '检索', exact: true }).click()
  await page.getByRole('article').first().waitFor({ timeout: 75000 })
  const region = page.getByRole('region', { name: '比较矩阵' })
  const boxes = region.getByRole('checkbox')
  const n = await boxes.count()
  let picked = 0
  for (let i = 0; i < n && picked < 2; i++) {
    const b = boxes.nth(i)
    if (!(await b.isEnabled())) continue
    // Scroll-spy re-renders can drop a click; retry until it sticks (acceptance convention).
    for (let attempt = 0; attempt < 5 && !(await b.isChecked()); attempt++) { await b.click().catch(() => undefined); await page.waitForTimeout(150) }
    if (await b.isChecked()) picked++
  }
  for (let r = 1; r <= 2; r++) {
    await page.getByRole('button', { name: '开始比较', exact: true }).click()
    const notice = region.getByRole('alertdialog')
    if (await notice.count() > 0) await notice.getByRole('button', { name: '确认发送并比较' }).click()
    await page.waitForFunction(() => document.body.innerText.includes('本次比较完成') || document.body.innerText.includes('比较服务'), null, { timeout: 60000 })
    const receipt = await region.getByRole('status').allInnerTexts()
    rounds.push({ round: r, receipt })
    console.log('ROUND', r, JSON.stringify(receipt))
    await page.waitForTimeout(1500)
  }
  await writeFile(join(out, 'fillrate.json'), JSON.stringify({ base: BASE, stamp, rounds }, null, 2))
  console.log('EVIDENCE_DIR', out)
} finally {
  await browser.close()
}