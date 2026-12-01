import { readFileSync, writeFileSync, mkdirSync } from 'node:fs'
import { spawnSync } from 'node:child_process'
import { resolve } from 'node:path'

const root = resolve(import.meta.dirname, '..')
const out = resolve(root, 'artifacts/2026-11-28-export-center-negative')
mkdirSync(out, { recursive: true })

const files = {
  sidebar: resolve(root, 'src/components/WorkbenchSidebar.tsx'),
  center: resolve(root, 'src/components/ExportCenter.tsx'),
}
const original = Object.fromEntries(Object.entries(files).map(([key, path]) => [key, readFileSync(path)]))

function build() {
  const result = spawnSync(process.execPath, ['scripts/build.mjs'], { cwd: root, encoding: 'utf8' })
  writeFileSync(resolve(out, 'build.log'), `${result.stdout ?? ''}${result.stderr ?? ''}`)
  return result.status ?? 1
}

function runSuite(name) {
  const result = spawnSync(process.execPath, ['e2e/export-center.mjs'], {
    cwd: root, encoding: 'utf8', env: { ...process.env, HEADED: '1', EXPORT_CENTER_EVIDENCE: name },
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
  const baselineRc = runSuite('2026-11-28-ec-neg-baseline')
  records.push({ name: 'baseline', buildRc: baselineBuild, rc: baselineRc })
  if (baselineBuild !== 0 || baselineRc !== 0) throw new Error('baseline not green')

  mutate('sidebar', `      <button type="button" className="shell__export-entry" onClick={onOpenExport}>
        <Icon name="download" />
        <span className="shell__label">导出中心</span>
      </button>
`, '')
  const entryBuild = build()
  const entryRc = runSuite('2026-11-28-ec-neg-no-entry')
  writeFileSync(files.sidebar, original.sidebar)
  records.push({ name: 'remove-history-entry', buildRc: entryBuild, rc: entryRc, expected: 'entry scenario fails' })

  mutate('center', 'disabled={option.disabled === true}', 'disabled={false}')
  const disabledBuild = build()
  const disabledRc = runSuite('2026-11-28-ec-neg-always-enabled')
  writeFileSync(files.center, original.center)
  records.push({ name: 'ignore-disabled-state', buildRc: disabledBuild, rc: disabledRc, expected: 'empty-state scenario fails' })

  mutate('center', 'onClick={onBack}', 'onClick={() => {}}')
  const backBuild = build()
  const backRc = runSuite('2026-11-28-ec-neg-dead-back')
  writeFileSync(files.center, original.center)
  records.push({ name: 'dead-back-button', buildRc: backBuild, rc: backRc, expected: 'options scenario fails on back' })

  const restoredBuild = build()
  const restoredRc = runSuite('2026-11-28-ec-neg-restored')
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
