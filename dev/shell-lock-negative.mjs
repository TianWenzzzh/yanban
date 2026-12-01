import { readFileSync, writeFileSync, mkdirSync } from 'node:fs'
import { spawnSync } from 'node:child_process'
import { resolve } from 'node:path'

const root = resolve(import.meta.dirname, '..')
const out = resolve(root, 'artifacts/2026-11-28-shell-lock-negative')
mkdirSync(out, { recursive: true })

const files = {
  css: resolve(root, 'src/shell-v4.css'),
  app: resolve(root, 'src/App.tsx'),
  workspace: resolve(root, 'src/components/ToolWorkspace.tsx'),
}
const original = Object.fromEntries(Object.entries(files).map(([key, path]) => [key, readFileSync(path)]))

function build() {
  const result = spawnSync(process.execPath, ['scripts/build.mjs'], { cwd: root, encoding: 'utf8' })
  writeFileSync(resolve(out, 'build.log'), `${result.stdout ?? ''}${result.stderr ?? ''}`)
  return result.status ?? 1
}

function runSuite(name) {
  const result = spawnSync(process.execPath, ['e2e/shell-lock.mjs'], {
    cwd: root, encoding: 'utf8', env: { ...process.env, HEADED: '1', SHELL_LOCK_EVIDENCE: name },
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
  const baselineRc = runSuite('2026-11-28-sl-neg-baseline')
  records.push({ name: 'baseline', buildRc: baselineBuild, rc: baselineRc })
  if (baselineBuild !== 0 || baselineRc !== 0) throw new Error('baseline not green')

  mutate('css', 'html, body { height: 100%; overflow: hidden; }', 'html, body { height: 100%; overflow: visible; }')
  const scrollBuild = build()
  const scrollRc = runSuite('2026-11-28-sl-neg-page-scrolls')
  writeFileSync(files.css, original.css)
  records.push({ name: 'unlock-page-scroll', buildRc: scrollBuild, rc: scrollRc, expected: 'page-lock scenario fails' })

  mutate('app', "const [inspectorOpen, setInspectorOpen] = useState(() => { try { return sessionStorage.getItem('yanban-inspector') === 'on' } catch { return false } })", 'const [inspectorOpen, setInspectorOpen] = useState(true)')
  const defaultBuild = build()
  const defaultRc = runSuite('2026-11-28-sl-neg-default-open')
  writeFileSync(files.app, original.app)
  records.push({ name: 'default-expanded-rail', buildRc: defaultBuild, rc: defaultRc, expected: 'collapsed-rail scenario fails' })

  mutate('workspace', '{expanded && (', '{true && (')
  const alwaysBuild = build()
  const alwaysRc = runSuite('2026-11-28-sl-neg-always-panel')
  writeFileSync(files.workspace, original.workspace)
  records.push({ name: 'panel-always-open', buildRc: alwaysBuild, rc: alwaysRc, expected: 'collapsed-rail scenario fails' })

  const restoredBuild = build()
  const restoredRc = runSuite('2026-11-28-sl-neg-restored')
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
