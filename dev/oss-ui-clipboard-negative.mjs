import { readFileSync, writeFileSync, mkdirSync } from 'node:fs'
import { spawnSync } from 'node:child_process'
import { resolve } from 'node:path'

const root = resolve(import.meta.dirname, '..')
const out = resolve(root, 'artifacts/2026-11-28-oss-clipboard-negative')
mkdirSync(out, { recursive: true })
const file = resolve(root, 'src/components/EvidenceDrawer.tsx')
const original = readFileSync(file)

function build() {
  const result = spawnSync(process.execPath, ['scripts/build.mjs'], { cwd: root, encoding: 'utf8' })
  writeFileSync(resolve(out, 'build.log'), `${result.stdout ?? ''}${result.stderr ?? ''}`)
  return result.status ?? 1
}

function runSuite(name) {
  const result = spawnSync(process.execPath, ['e2e/oss-ui.mjs'], {
    cwd: root, encoding: 'utf8', env: { ...process.env, HEADED: '1' },
  })
  writeFileSync(resolve(out, `${name}.log`), `${result.stdout ?? ''}${result.stderr ?? ''}`)
  writeFileSync(resolve(out, `${name}.rc`), `${result.status ?? 1}\n`)
  return result.status ?? 1
}

const records = []
try {
  const anchor = 'navigator.clipboard.writeText(verbatimSentence(cell))'
  const text = original.toString('utf8')
  if (text.split(anchor).length - 1 !== 1) throw new Error('anchor count != 1')
  const baselineBuild = build()
  const baselineRc = runSuite('baseline')
  records.push({ name: 'baseline', buildRc: baselineBuild, rc: baselineRc })
  if (baselineBuild !== 0 || baselineRc !== 0) throw new Error('baseline not green')

  writeFileSync(file, text.replace(anchor, 'navigator.clipboard.writeText(citation)'))
  const mutantBuild = build()
  const mutantRc = runSuite('wrong-payload')
  writeFileSync(file, original)
  records.push({ name: 'wrong-clipboard-payload', buildRc: mutantBuild, rc: mutantRc, expected: 'U11 fails on payload' })

  const restoredBuild = build()
  const restoredRc = runSuite('restored')
  const restoredExact = readFileSync(file).equals(original)
  records.push({ name: 'restored', buildRc: restoredBuild, rc: restoredRc, restoredExact })

  const valid = baselineRc === 0 && mutantRc === 1 && restoredBuild === 0 && restoredRc === 0 && restoredExact
  writeFileSync(resolve(out, 'negative-control.json'), `${JSON.stringify({ valid, records }, null, 2)}\n`)
  process.exitCode = valid ? 0 : 1
} catch (error) {
  writeFileSync(file, original)
  writeFileSync(resolve(out, 'negative-control.json'), `${JSON.stringify({ valid: false, error: String(error), records }, null, 2)}\n`)
  process.exitCode = 1
}