import { readFileSync, writeFileSync, mkdirSync } from 'node:fs'
import { spawnSync } from 'node:child_process'
import { resolve } from 'node:path'

const root = resolve(import.meta.dirname, '..')
const out = resolve(root, 'artifacts/2026-11-28-eval-card-negative')
mkdirSync(out, { recursive: true })

const files = {
  evalcard: resolve(root, 'functions/core/evalcard.ts'),
  lexicon: resolve(root, 'functions/core/lexicon.ts'),
}
const original = Object.fromEntries(Object.entries(files).map(([key, path]) => [key, readFileSync(path)]))

function build() {
  const result = spawnSync(process.execPath, ['scripts/build.mjs'], { cwd: root, encoding: 'utf8' })
  writeFileSync(resolve(out, 'build.log'), `${result.stdout ?? ''}${result.stderr ?? ''}`)
  return result.status ?? 1
}

function run(name, args, env = {}) {
  const result = spawnSync(process.execPath, args, { cwd: root, encoding: 'utf8', env: { ...process.env, ...env } })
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
  const baselineRc = run('baseline', ['e2e/eval-card.mjs'], { HEADED: '1', EVAL_CARD_EVIDENCE: '2026-11-28-ec-neg-baseline' })
  records.push({ name: 'baseline', buildRc: baselineBuild, rc: baselineRc })
  if (baselineBuild !== 0 || baselineRc !== 0) throw new Error('baseline not green')

  mutate('evalcard', "const UNKNOWN = '未知'", "const UNKNOWN = '0'")
  const m1Build = build()
  const m1Rc = run('invent-zero', ['e2e/eval-card.mjs'], { HEADED: '1', EVAL_CARD_EVIDENCE: '2026-11-28-ec-neg-invent-zero' })
  writeFileSync(files.evalcard, original.evalcard)
  records.push({ name: 'invent-zero-for-unknown', buildRc: m1Build, rc: m1Rc, expected: 'unknown-fallback scenario fails' })

  mutate('evalcard', 'return paper.retracted === true || (paper.retractionNotice ?? null) !== null', 'return paper.retracted === true')
  const m2Build = build()
  const m2Rc = run('drop-notice-gate', ['e2e/eval-card.mjs'], { HEADED: '1', EVAL_CARD_EVIDENCE: '2026-11-28-ec-neg-notice-gate' })
  writeFileSync(files.evalcard, original.evalcard)
  records.push({ name: 'drop-retraction-notice-gate', buildRc: m2Build, rc: m2Rc, expected: 'notice gate scenario fails' })

  mutate('lexicon', "if (!CJK.test(query)) return { english: '', mapped: [], unmapped: [] }", "if (true) return { english: '', mapped: [], unmapped: [] }")
  const m3Build = build()
  const m3Rc = run('drop-cjk-plan', ['node_modules/vitest/vitest.mjs', 'run', 'tests/rank-cjk.test.ts'])
  writeFileSync(files.lexicon, original.lexicon)
  records.push({ name: 'drop-cjk-query-plan', buildRc: m3Build, rc: m3Rc, expected: 'CJK routing/rerank tests fail' })

  const restoredBuild = build()
  const restoredRc = run('restored', ['e2e/eval-card.mjs'], { HEADED: '1', EVAL_CARD_EVIDENCE: '2026-11-28-ec-neg-restored' })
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