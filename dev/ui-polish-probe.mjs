import { withHarness } from '../e2e/harness.mjs'

const run = await withHarness(async (browser, harness) => {
  const context = await browser.newContext({ viewport: { width: 2300, height: 1080 }, locale: 'zh-CN' })
  const page = await context.newPage()
  await page.goto(`${harness.baseUrl}/`, { waitUntil: 'domcontentloaded' })
  await page.locator('.composer').waitFor()
  await page.getByRole('button', { name: /展开工具/ }).click()
  await page.locator('.tool-panel').waitFor()
  await page.locator('.tool-rail [data-tool="matrix"]').click()
  await page.locator('.matrix__select').waitFor()
  const data = await page.evaluate(() => {
    const rect = el => { const r = el.getBoundingClientRect(); return { x: +r.x.toFixed(1), y: +r.y.toFixed(1), w: +r.width.toFixed(1), h: +r.height.toFixed(1), right: +r.right.toFixed(1) } }
    const panel = document.querySelector('.tool-panel')
    const cs = getComputedStyle(panel)
    const select = document.querySelector('.matrix__select')
    const contentRight = panel.getBoundingClientRect().right - parseFloat(cs.paddingRight)
    const overflowers = Array.from(panel.querySelectorAll('*')).filter(el => el.getBoundingClientRect().right > contentRight + 1).slice(0, 8).map(el => ({ cls: el.className.toString().slice(0, 40), right: +el.getBoundingClientRect().right.toFixed(1) }))
    const rail = Array.from(document.querySelectorAll('.tool-rail [role="tab"]')).map(t => ({ key: t.getAttribute('data-tool'), sel: t.getAttribute('aria-selected'), bg: getComputedStyle(t).backgroundColor }))
    const cache = Array.from(document.querySelectorAll('.composer p, .composer div, .composer span')).find(el => el.textContent.includes('已从本机缓存恢复'))
    return {
      panel: { ...rect(panel), padR: cs.paddingRight, clientW: panel.clientWidth, scrollW: panel.scrollWidth, contentRight: +contentRight.toFixed(1) },
      select: select ? rect(select) : null,
      overflowers,
      railSelected: rail.filter(r => r.sel === 'true').map(r => r.key),
      railTinted: rail.map(r => ({ key: r.key, sel: r.sel, bg: r.bg })),
      railRules: (() => {
        const out = []
        for (const sheet of document.styleSheets) {
          let rules; try { rules = sheet.cssRules } catch { continue }
          for (const rule of rules) {
            if (rule.selectorText && rule.selectorText.includes('tool-rail__tab')) out.push(rule.selectorText + ' { ' + rule.style.cssText.slice(0, 160) + ' }')
          }
        }
        return out
      })(),
      selectedComputed: (() => {
        const tab = document.querySelector('.tool-rail [aria-selected="true"]')
        if (!tab) return null
        const cs = getComputedStyle(tab)
        return {
          cls: tab.className, attr: tab.getAttribute('aria-selected'),
          bg: cs.backgroundColor, color: cs.color, shadow: cs.boxShadow,
          accentVar: cs.getPropertyValue('--site-accent').trim(), overlayVar: cs.getPropertyValue('--site-overlay').trim(),
          supportsMix: CSS.supports('background', 'color-mix(in srgb, red 14%, white)'),
          matchesSel: tab.matches('.tool-rail__tab[aria-selected="true"]'),
          railCount: document.querySelectorAll('.tool-rail').length,
          inline: tab.getAttribute('style'),
          forced: (() => { tab.style.background = 'red'; const v = getComputedStyle(tab).backgroundColor; tab.style.background = ''; return v })(),
        }
      })(),
      cache: cache ? { weight: getComputedStyle(cache).fontWeight, size: getComputedStyle(cache).fontSize, cls: cache.className.toString().slice(0, 40) } : null,
      switcher: (() => {
        const add = document.querySelector('.switcher__icon:not(.switcher__delete)')
        if (!add) return null
        const cs = getComputedStyle(add)
        const row = add.closest('.switcher__row')
        return { flex: cs.flex, width: cs.width, w: add.getBoundingClientRect().width, rowW: row && +row.getBoundingClientRect().width.toFixed(1), rowDir: row && getComputedStyle(row).flexDirection, actionsW: +add.parentElement.getBoundingClientRect().width.toFixed(1) }
      })(),
    }
  })
  console.log(JSON.stringify(data, null, 1))
  await page.screenshot({ path: 'D:/yanban-logo-visual/rail-active.png' })
  await context.close()
  return data
}, { outputDir: 'D:/AIC智能体互联/code/yanban-studyhack/artifacts/2026-11-29-ui-polish-probe' })
void run