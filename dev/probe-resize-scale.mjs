import { chromium } from 'playwright-core'

const url = process.argv[2]
if (!url) throw new Error('usage: node dev/probe-resize-scale.mjs <url>')
const browser = await chromium.launch({ headless: true, executablePath: 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe' })
try {
  for (const scale of [1, 1.25, 1.5, 1.8]) {
    const cssWidth = Math.round(2536 / scale)
    const context = await browser.newContext({ viewport: { width: cssWidth, height: 752 }, deviceScaleFactor: scale })
    const page = await context.newPage()
    await page.goto(url, { waitUntil: 'domcontentloaded' })
    await page.getByRole('button', { name: /展开工具：切换课题工具栏/ }).click()
    await page.locator('.tool-panel').waitFor()
    const separator = page.locator('.shell [role="separator"]').nth(1)
    const box = await separator.boundingBox()
    const before = await page.locator('.shell__tools').boundingBox()
    await page.mouse.move(box.x + box.width / 2, box.y + 200)
    await page.mouse.down()
    await page.mouse.move(0, box.y + 200, { steps: 20 })
    await page.mouse.up()
    const after = await page.locator('.shell__tools').boundingBox()
    const info = await page.evaluate(() => {
      const shell = document.querySelector('.shell')
      const tools = document.querySelector('.shell__tools')
      const sep = document.querySelector('.shell__resizer--right')
      const sr = sep.getBoundingClientRect()
      const hit = document.elementFromPoint(sr.left + sr.width / 2, sr.top + 200)
      return {
        innerWidth, innerHeight, dpr: devicePixelRatio,
        expected: Math.max(560, Math.floor(innerWidth / 3)),
        varValue: getComputedStyle(shell).getPropertyValue('--tools-w').trim(),
        valueNow: sep.getAttribute('aria-valuenow'),
        hitClass: hit?.className,
        toolsWidth: tools.getBoundingClientRect().width,
      }
    })
    await page.screenshot({ path: `artifacts/20261130-resize-scale-${String(scale).replace('.', '_')}.png` })
    console.log(JSON.stringify({ scale, cssWidth, physicalWidth: cssWidth * scale, before: Math.round(before.width), after: Math.round(after.width), physicalAfter: Math.round(after.width * scale), physicalThird: Math.round(2536 / 3), ...info }))
    await context.close()
  }
} finally { await browser.close() }
