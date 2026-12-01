import { spawnSync } from 'node:child_process'
import { mkdirSync, copyFileSync, existsSync, readFileSync, readdirSync, writeFileSync } from 'node:fs'
import { resolve, join } from 'node:path'

const root = resolve(import.meta.dirname, '..')
const out = resolve(root, 'artifacts/2026-11-29-borrow-p1')
mkdirSync(out, { recursive: true })

function run(name, args, env = {}) {
  const result = spawnSync(process.execPath, args, { cwd: root, encoding: 'utf8', env: { ...process.env, ...env } })
  writeFileSync(resolve(out, `${name}.log`), `${result.stdout ?? ''}${result.stderr ?? ''}`)
  writeFileSync(resolve(out, `${name}.rc`), `${result.status ?? 1}\n`)
  return result.status ?? 1
}

const verifyRc = run('verify', ['scripts/verify.mjs'])
const negativeRc = run('negative', ['dev/ui-clarity-negative.mjs'], { HEADED: '1' })

const verifyDirs = readdirSync(resolve(root, 'artifacts')).filter(name => name.endsWith('-verify')).sort()
const manifestPath = verifyDirs.length ? resolve(root, 'artifacts', verifyDirs[verifyDirs.length - 1], 'manifest.json') : null
const manifest = manifestPath && existsSync(manifestPath) ? JSON.parse(readFileSync(manifestPath, 'utf8')) : null
const e2eDir = manifest?.e2e?.outputDir ?? null
const shots = []
if (e2eDir) {
  for (const rel of ['ui-clarity/transparency-page.png', 'export-center/export-center.png', 'ui-clarity/progress-wide.png']) {
    const src = join(e2eDir, rel)
    if (existsSync(src)) {
      const dst = resolve(out, `shot-${rel.replaceAll('/', '_')}`)
      copyFileSync(src, dst)
      shots.push(dst)
    }
  }
}
const summary = { verifyRc, negativeRc, manifestPath, overallRc: manifest?.overallRc ?? null, shots }
writeFileSync(resolve(out, 'batch-gates.json'), `${JSON.stringify(summary, null, 2)}\n`)
console.log(JSON.stringify(summary))
process.exitCode = verifyRc === 0 && negativeRc === 0 ? 0 : 1