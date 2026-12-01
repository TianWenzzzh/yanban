import { readFileSync, writeFileSync, mkdirSync } from 'node:fs'
import { spawnSync } from 'node:child_process'
import { resolve } from 'node:path'

const root = resolve(import.meta.dirname, '..')
const out = resolve(root, 'artifacts/2026-11-29-logo-separate-negative')
mkdirSync(out, { recursive: true })

const files = {
  tools: resolve(root, 'src/components/ToolWorkspace.tsx'),
  transparency: resolve(root, 'src/components/TransparencyView.tsx'),
  sidebar: resolve(root, 'src/components/WorkbenchSidebar.tsx'),
  app: resolve(root, 'src/App.tsx'),
  css: resolve(root, 'src/shell-v4.css'),
}
const original = Object.fromEntries(Object.entries(files).map(([key, path]) => [key, readFileSync(path)]))

function build() {
  const result = spawnSync(process.execPath, ['scripts/build.mjs'], { cwd: root, encoding: 'utf8' })
  writeFileSync(resolve(out, 'build.log'), `${result.stdout ?? ''}${result.stderr ?? ''}`)
  return result.status ?? 1
}

function runSuite(name) {
  const result = spawnSync(process.execPath, ['e2e/ui-clarity.mjs'], {
    cwd: root, encoding: 'utf8', env: { ...process.env, HEADED: '1', UI_CLARITY_EVIDENCE: name },
  })
  writeFileSync(resolve(out, `${name}.log`), `${result.stdout ?? ''}${result.stderr ?? ''}`)
  writeFileSync(resolve(out, `${name}.rc`), `${result.status ?? 1}\n`)
  return result.status ?? 1
}

function runPolish(name) {
  const result = spawnSync(process.execPath, ['e2e/ui-polish.mjs'], {
    cwd: root, encoding: 'utf8', env: { ...process.env, HEADED: '1', UI_POLISH_EVIDENCE: name },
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
  const baselineRc = runSuite('2026-11-28-uc-neg-baseline')
  records.push({ name: 'baseline', buildRc: baselineBuild, rc: baselineRc })
  if (baselineBuild !== 0 || baselineRc !== 0) throw new Error('baseline not green')

  mutate('tools', "storyline: 'flow', mindmap: 'map'", "storyline: 'map', mindmap: 'map'")
  const iconBuild = build()
  const iconRc = runSuite('2026-11-28-uc-neg-duplicate-icon')
  writeFileSync(files.tools, original.tools)
  records.push({ name: 'duplicate-storyline-icon', buildRc: iconBuild, rc: iconRc, expected: 'icons scenario fails' })

  mutate('transparency', '      <button type="button" className="transparency__back" onClick={() => { window.location.hash = \'\' }}>返回工作台</button>\n', '')
  const backBuild = build()
  const backRc = runSuite('2026-11-28-uc-neg-no-back')
  writeFileSync(files.transparency, original.transparency)
  records.push({ name: 'remove-transparency-back', buildRc: backBuild, rc: backRc, expected: 'evidence-back scenario fails' })

  mutate('sidebar', '        <span className="shell__version" title="构建版本">v{version}</span>\n', '')
  const versionBuild = build()
  const versionRc = runSuite('2026-11-28-uc-neg-no-version')
  writeFileSync(files.sidebar, original.sidebar)
  records.push({ name: 'remove-left-bottom-version', buildRc: versionBuild, rc: versionRc, expected: 'version scenario fails' })

  mutate('app', '零模型调用 · 仅存本机 · 检索词仅发往本站 Function · Enter 发送 / Shift+Enter 换行。', '仅存本机 · Enter 发送 / Shift+Enter 换行。')
  const footBuild = build()
  const footRc = runSuite('2026-11-28-uc-neg-foot-disclosure')
  writeFileSync(files.app, original.app)
  records.push({ name: 'drop-foot-disclosures', buildRc: footBuild, rc: footRc, expected: 'foot scenario fails' })

  mutate('app', '{!hasConversation && (', '{false && (')
  const stripBuild = build()
  const stripRc = runSuite('2026-11-29-logo-neg-no-wide-strip')
  writeFileSync(files.app, original.app)
  records.push({ name: 'remove-wide-progress-strip', buildRc: stripBuild, rc: stripRc, expected: 'progress scenario fails' })

  mutate('app', '            {heroNode}\n            <div className="flow-strip flow-strip--compact">', '            <div className="flow-strip flow-strip--compact">')
  const heroBuild = build()
  const heroRc = runSuite('2026-11-29-logo-neg-no-conversation-hero')
  writeFileSync(files.app, original.app)
  records.push({ name: 'remove-conversation-hero', buildRc: heroBuild, rc: heroRc, expected: 'progress scenario fails' })

  mutate('transparency', '{data.honesty && (', '{false && (')
  const honestyBuild = build()
  const honestyRc = runSuite('2026-11-29-b8-neg-no-honesty')
  writeFileSync(files.transparency, original.transparency)
  records.push({ name: 'remove-honesty-section', buildRc: honestyBuild, rc: honestyRc, expected: 'evidence-back scenario fails' })

  mutate('css', '.tool-rail__tab[aria-selected="true"] {\n  color: var(--site-accent);\n  background: rgba(11, 107, 79, 0.14);', '.tool-rail__tab[aria-selected="true"] {\n  color: var(--site-accent);\n  background: transparent;')
  const railBuild = build()
  const railRc = runPolish('2026-11-29-polish-neg-no-active-tint')
  writeFileSync(files.css, original.css)
  records.push({ name: 'remove-rail-active-tint', buildRc: railBuild, rc: railRc, expected: 'polish rail scenario fails' })

  mutate('app', '          <>\n            {heroNode}\n            <div className="flow-strip flow-strip--wide">{flowNode}</div>\n          </>', '          <div className="flow-strip flow-strip--wide">\n            {heroNode}\n            {flowNode}\n          </div>')
  const mergeBuild = build()
  const mergeRc = runSuite('2026-11-29-logo-separate-neg-merged-card')
  writeFileSync(files.app, original.app)
  records.push({ name: 'merge-hero-into-progress-card', buildRc: mergeBuild, rc: mergeRc, expected: 'progress scenario fails' })

  const restoredBuild = build()
  const restoredRc = runSuite('2026-11-29-logo-neg-restored')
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