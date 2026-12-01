import { chromium } from 'playwright-core'
import { mkdir } from 'node:fs/promises'
import { join, resolve, dirname } from 'node:path'
import { fileURLToPath } from 'node:url'

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..')
const URL = process.argv[2]
if (!URL) { console.error('usage: node dev/public-live-shot.mjs <url>'); process.exit(2) }
const stamp = new Date().toISOString().replace(/[-:]/g, '').replace(/\.\d+Z/, 'Z')
const out = join(root, 'artifacts', `${stamp}-public-live`)
await mkdir(out, { recursive: true })

const browser = await chromium.launch({ headless: false, executablePath: 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe' })
try {
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 } })
  const page = await ctx.newPage()
  const errors = []
  page.on('pageerror', e => errors.push(String(e)))
  await page.goto(URL, { waitUntil: 'networkidle' })
  await page.getByRole('textbox', { name: '课题关键词' }).fill('recursive self-improvement agents')
  await page.getByRole('button', { name: '发送', exact: true }).click()
  await page.locator('.message--agent').waitFor({ timeout: 30000 })
  await page.locator('.message__recommendation').waitFor({ timeout: 30000 })
  await page.waitForTimeout(800)
  const processCount = await page.locator('.message__process-toggle').count()
  if (processCount > 0) {
    await page.locator('.message__process-toggle').click()
    await page.waitForTimeout(300)
  }
  await page.screenshot({ path: join(out, 'public-live-conversation.png'), fullPage: true })
  const text = await page.locator('.message--agent').innerText()
  console.log('PROCESS_TOGGLE=' + processCount)
  console.log('AGENT_HEAD=' + text.slice(0, 80).replace(/\n/g, ' '))
  console.log('PAGE_ERRORS=' + errors.length)
  console.log('OUT=' + out.replace(/\\/g, '/'))
  await ctx.close()
} finally {
  await browser.close()
}