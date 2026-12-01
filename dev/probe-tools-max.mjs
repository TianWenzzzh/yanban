import { chromium } from 'playwright-core'

const URL = process.argv[2]
if (!URL) { console.error('usage: node dev/probe-tools-max.mjs <url>'); process.exit(2) }
const browser = await chromium.launch({ headless: true, executablePath: 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe' })
try {
  for (const width of [1440, 1920, 2560]) {
    const ctx = await browser.newContext({ viewport: { width, height: 1000 } })
    const page = await ctx.newPage()
    await page.goto(URL, { waitUntil: 'domcontentloaded' })
    await page.getByRole('button', { name: /展开工具：切换课题工具栏/ }).click()
    await page.locator('.tool-panel').waitFor()
    const before = (await page.locator('.shell__tools').boundingBox()).width
    const sep = page.locator('.shell [role="separator"]').nth(1)
    const box = await sep.boundingBox()
    await page.mouse.move(box.x + box.width / 2, box.y + 200)
    await page.mouse.down()
    await page.mouse.move(20, box.y + 200, { steps: 15 })
    await page.mouse.up()
    const after = (await page.locator('.shell__tools').boundingBox()).width
    const info = await page.evaluate(() => ({
      innerWidth: window.innerWidth,
      third: Math.floor(window.innerWidth / 3),
      expected: Math.max(560, Math.floor(window.innerWidth / 3)),
      shellWidth: document.querySelector('.shell').getBoundingClientRect().width,
      varValue: getComputedStyle(document.querySelector('.shell')).getPropertyValue('--tools-w').trim(),
    }))
    console.log(`VIEWPORT=${width} INNER=${info.innerWidth} THIRD=${info.third} EXPECTED_MAX=${info.expected} BEFORE=${Math.round(before)} AFTER=${Math.round(after)} SHELL=${Math.round(info.shellWidth)} VAR=${info.varValue} REACHES_THIRD=${info.third <= 560 ? 'n/a(floor560)' : Math.round(after) >= info.third - 4}`)
    await ctx.close()
  }
} finally { await browser.close() }