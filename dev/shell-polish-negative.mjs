import { readFileSync, writeFileSync, mkdirSync } from 'node:fs'
import { spawnSync } from 'node:child_process'
import { resolve } from 'node:path'

const root = resolve(import.meta.dirname, '..')
const out = resolve(root, 'artifacts/2026-11-28-shell-polish-negative')
mkdirSync(out, { recursive: true })

const files = {
  css: resolve(root, 'src/shell-v4.css'),
  app: resolve(root, 'src/App.tsx'),
  sidebar: resolve(root, 'src/components/WorkbenchSidebar.tsx'),
}
const original = Object.fromEntries(Object.entries(files).map(([key, path]) => [key, readFileSync(path)]))

function build() {
  const result = spawnSync(process.execPath, ['scripts/build.mjs'], { cwd: root, encoding: 'utf8' })
  writeFileSync(resolve(out, 'build.log'), `${result.stdout ?? ''}${result.stderr ?? ''}`)
  return result.status ?? 1
}

function runSuite(name) {
  const result = spawnSync(process.execPath, ['e2e/shell-polish.mjs'], {
    cwd: root, encoding: 'utf8', env: { ...process.env, HEADED: '1', SHELL_POLISH_EVIDENCE: name },
  })
  writeFileSync(resolve(out, `${name}.log`), `${result.stdout ?? ''}${result.stderr ?? ''}`)
  writeFileSync(resolve(out, `${name}.rc`), `${result.status ?? 1}\n`)
  return result.status ?? 1
}

function mutate(key, anchor, replacement) {
  const text = original[key].toString('utf8')
  const count = text.split(anchor).length - 1
  if (count !== 1) throw new Error(`${key} anchor occurs ${count} times, expected 1`)
  writeFileSync(files[key], text.replace(anchor, replacement))
}

const records = []
try {
  const baselineBuild = build()
  const baselineRc = runSuite('2026-11-28-sp-neg-baseline')
  records.push({ name: 'baseline', buildRc: baselineBuild, rc: baselineRc })
  if (baselineBuild !== 0 || baselineRc !== 0) throw new Error('baseline not green')

  mutate('css', '.conversation { display: flex; flex-direction: column; }', '.conversation { display: block; }')
  const anchorBuild = build()
  const anchorRc = runSuite('2026-11-28-sp-neg-unanchored')
  writeFileSync(files.css, original.css)
  records.push({ name: 'unanchor-composer', buildRc: anchorBuild, rc: anchorRc, expected: 'anchor scenario fails' })

  mutate('app', `      <div
        role="separator"
        aria-orientation="vertical"
        aria-label="调整左栏宽度"`, `      <div
        role="presentation"
        aria-orientation="vertical"
        aria-label="调整左栏宽度"`)
  const sepBuild = build()
  const sepRc = runSuite('2026-11-28-sp-neg-no-separator')
  writeFileSync(files.app, original.app)
  records.push({ name: 'remove-left-separator', buildRc: sepBuild, rc: sepRc, expected: 'resize scenario fails' })

  mutate('sidebar', '{menuOpen && (', '{false && (')
  const menuBuild = build()
  const menuRc = runSuite('2026-11-28-sp-neg-no-menu')
  writeFileSync(files.sidebar, original.sidebar)
  records.push({ name: 'remove-settings-menu', buildRc: menuBuild, rc: menuRc, expected: 'left-compact scenario fails' })

  mutate('css', '  .shell:not(.shell--inspector) { grid-template-columns: minmax(0, 1fr); }\n', '')
  const columnBuild = build()
  const columnRc = runSuite('2026-11-28-sp-neg-mobile-column')
  writeFileSync(files.css, original.css)
  records.push({ name: 'remove-mobile-single-column', buildRc: columnBuild, rc: columnRc, expected: 'mobile scenario fails on main width' })

  mutate('sidebar', 'setMenuOpen(false); gearRef.current?.focus(); onOpenSettings()', 'setMenuOpen(false); onOpenSettings()')
  const focusBuild = build()
  const focusRc = runSuite('2026-11-28-sp-neg-no-focus-return')
  writeFileSync(files.sidebar, original.sidebar)
  records.push({ name: 'remove-gear-focus-return', buildRc: focusBuild, rc: focusRc, expected: 'focus-return scenario fails' })

  mutate('css', `@media (max-width: 900px) {
  .topbar { flex-wrap: nowrap; align-items: center; }
  .topbar__crumb { flex: 1 1 auto; flex-wrap: nowrap; gap: 6px; }
  .topbar__crumb .badge--version, .topbar__crumb .badge--local { display: none; }
  .topbar__tools { flex-wrap: nowrap; margin-left: 0; }
  .topbar__tools button { white-space: nowrap; }
  .hero { padding: calc(8px * var(--site-space)) 0 calc(6px * var(--site-space)); }
  .hero__mark { width: 28px; height: 28px; margin: 0 auto calc(4px * var(--site-space)); font-size: 15px; border-radius: 8px; }
  .hero h1 { font-size: calc(18px * var(--site-type)); }
  .hero .tagline { display: none; }
  .ask__hints { flex-wrap: nowrap; overflow-x: auto; padding-bottom: 2px; }
  .ask__hint, .ask__hints-label, .ask__hints-note { flex: 0 0 auto; white-space: nowrap; }
}
`, '')
  const densityBuild = build()
  const densityRc = runSuite('2026-11-28-sp-neg-mobile-density')
  writeFileSync(files.css, original.css)
  records.push({ name: 'remove-mobile-density', buildRc: densityBuild, rc: densityRc, expected: 'mobile scenario fails on topbar/thread height' })

  const restoredBuild = build()
  const restoredRc = runSuite('2026-11-28-sp-neg-restored')
  const restoredExact = Object.entries(files).every(([key, path]) => readFileSync(path).equals(original[key]))
  records.push({ name: 'restored', buildRc: restoredBuild, rc: restoredRc, restoredExact })

  const valid = baselineRc === 0
    && records.filter(r => !['baseline', 'restored'].includes(r.name)).every(r => r.rc === 1)
    && restoredBuild === 0 && restoredRc === 0 && restoredExact
  writeFileSync(resolve(out, 'negative-control.json'), `${JSON.stringify({ valid, records }, null, 2)}\n`)
  process.exitCode = valid ? 0 : 1
} catch (error) {
  for (const key of Object.keys(files)) writeFileSync(files[key], original[key])
  writeFileSync(resolve(out, 'negative-control.json'), `${JSON.stringify({ valid: false, error: String(error), records }, null, 2)}\n`)
  process.exitCode = 1
}
