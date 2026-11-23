/**
 * T16 V5: one-command evidence pack. Zips receipts + manifest + verify log + video + offline pack +
 * transparency.json into artifacts/evidence-pack-<stamp>.zip and writes a sha256 sidecar.
 * Uses PowerShell Compress-Archive (Windows) — dev tooling only, not part of the product bundle.
 * Run: npm run evidence-pack
 */
import { execFileSync } from 'node:child_process'
import { createHash } from 'node:crypto'
import { existsSync, readFileSync, writeFileSync, mkdirSync, readdirSync } from 'node:fs'
import { dirname, resolve, join } from 'node:path'
import { fileURLToPath } from 'node:url'

const root = resolve(fileURLToPath(new URL('..', import.meta.url)))
const stamp = new Date().toISOString().replace(/[-:]/g, '').replace(/\.\d+Z$/, 'Z')
const outDir = resolve(root, 'artifacts')
mkdirSync(outDir, { recursive: true })
const zipPath = join(outDir, `evidence-pack-${stamp}.zip`)

const candidates = [
  'src/demo/transparency.json',
  'artifacts/recall-eval.json',
  'docs/competition/fillrate-ab-preregistration.md',
  'docs/competition/g1-verify-ab-preregistration.md',
  'docs/competition/submission-post.md',
  'docs/competition/rehearsal.md',
  'docs/competition/qoder-evidence.md',
]
// newest verify manifest + its run-all summary
const verifyDirs = readdirSync(outDir).filter(d => /-verify$/.test(d)).sort()
if (verifyDirs.length) {
  const latest = verifyDirs[verifyDirs.length - 1]
  candidates.push(`artifacts/${latest}/manifest.json`)
  const e2e = latest.replace(/-verify$/, '-e2e')
  if (existsSync(resolve(root, 'artifacts', e2e, 'run-all-summary.json'))) candidates.push(`artifacts/${e2e}/run-all-summary.json`)
}
// newest demo video + roadshow pack manifest
for (const prefix of ['demo-video-', 'roadshow-pack-']) {
  const dirs = readdirSync(outDir).filter(d => d.startsWith(prefix)).sort()
  if (dirs.length) {
    const latest = dirs[dirs.length - 1]
    for (const f of readdirSync(resolve(root, 'artifacts', latest))) {
      if (/\.(mp4|json|sha256)$/.test(f)) candidates.push(`artifacts/${latest}/${f}`)
    }
  }
}

const present = candidates.filter(rel => existsSync(resolve(root, rel)))
if (present.length === 0) { console.error('evidence-pack: no input artefacts found'); process.exit(1) }

// Compress-Archive needs a staging dir of the selected files (preserves relative names via -Path list).
const ps = [
  `$ErrorActionPreference='Stop'`,
  `if (Test-Path '${zipPath}') { Remove-Item '${zipPath}' }`,
  `Compress-Archive -Path ${present.map(p => `'${resolve(root, p)}'`).join(',')} -DestinationPath '${zipPath}'`,
].join('; ')
execFileSync('powershell.exe', ['-NoProfile', '-Command', ps], { stdio: 'inherit' })

const sha = createHash('sha256').update(readFileSync(zipPath)).digest('hex')
writeFileSync(`${zipPath}.sha256`, `${sha}  ${zipPath.split(/[\\/]/).pop()}\n`)
console.log(`evidence-pack: ${present.length} files -> ${zipPath}`)
console.log(`sha256 ${sha}`)