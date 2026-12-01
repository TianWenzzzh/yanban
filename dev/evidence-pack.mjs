import { execFileSync } from 'node:child_process'
import { createHash } from 'node:crypto'
import { existsSync, readFileSync, writeFileSync, mkdirSync, readdirSync, copyFileSync, realpathSync, statSync } from 'node:fs'
import { dirname, resolve, join } from 'node:path'
import { fileURLToPath } from 'node:url'
import { resolvePackFiles } from './evidence-pack-core.mjs'
import { validateEvidencePaths } from './transparency-core.mjs'

const root = resolve(fileURLToPath(new URL('..', import.meta.url)))
const stamp = new Date().toISOString().replace(/[-:]/g, '').replace(/\.\d+Z$/, 'Z')
const outDir = resolve(root, 'artifacts')
const zipPath = join(outDir, `evidence-pack-${stamp}.zip`)
const stageDir = join(outDir, `${stamp}-evidence-pack-src`)
const arg = name => { const i = process.argv.indexOf(name); return i >= 0 ? process.argv[i + 1] : null }
const sourceListPath = arg('--source-list')

const assertEvidencePathAllowed = rel => {
  if (typeof rel !== 'string') throw new Error(`credential-shaped evidence path is forbidden: ${String(rel)}`)
  const segments = rel.split('/')
  if (segments.some(segment => ['.env', 'keyfiles', 'certs', '.acps-cli', 'tokens', 'yanban-registry'].includes(segment.toLowerCase()))
    || /\.pem$/i.test(rel) || segments.at(-1).toLowerCase() === 'auth.json') {
    throw new Error(`credential-shaped evidence path is forbidden: ${rel}`)
  }
}

const candidates = new Set()
const requiredFiles = []
if (sourceListPath) {
  assertEvidencePathAllowed(sourceListPath)
  const io = { exists: existsSync, realpath: realpathSync, stat: statSync }
  resolvePackFiles({ root, candidates: [sourceListPath], required: [sourceListPath], io })
  const sourceList = JSON.parse(readFileSync(resolve(root, sourceListPath), 'utf8'))
  if (!Array.isArray(sourceList.files) || sourceList.files.length === 0) throw new Error('source list must contain a non-empty files array')
  for (const rel of sourceList.files) {
    assertEvidencePathAllowed(rel)
    candidates.add(rel)
    requiredFiles.push(rel)
  }
  candidates.add(sourceListPath)
  requiredFiles.push(sourceListPath)
} else {
  for (const rel of [
    'src/demo/transparency.json',
    'artifacts/recall-eval.json',
    'docs/competition/fillrate-ab-preregistration.md',
    'docs/competition/g1-verify-ab-preregistration.md',
    'docs/competition/submission-post.md',
    'docs/competition/rehearsal.md',
    'docs/competition/qoder-evidence.md',
    'docs/competition/user-actions-v5.md',
  ]) candidates.add(rel)
  const transparency = JSON.parse(readFileSync(resolve(root, 'src/demo/transparency.json'), 'utf8'))
  for (const row of transparency.fillRateTable) {
    if (row.evidencePath) {
      assertEvidencePathAllowed(row.evidencePath)
      candidates.add(row.evidencePath)
    }
  }
  validateEvidencePaths(transparency.fillRateTable, rel => existsSync(resolve(root, rel)))
  const auditDirs = readdirSync(outDir).filter(name => name.endsWith('-transparency-audit')).sort()
  if (auditDirs.length) {
    const latest = auditDirs.at(-1)
    for (const name of ['transparency-audit.json', 'summary.md']) candidates.add(`artifacts/${latest}/${name}`)
  }

    const verifyDirs = readdirSync(outDir).filter(name => name.endsWith('-verify')).sort()
  if (verifyDirs.length) {
    const latest = verifyDirs.at(-1)
    for (const name of readdirSync(resolve(root, 'artifacts', latest))) {
      if (name === 'manifest.json' || name.endsWith('.log')) candidates.add(`artifacts/${latest}/${name}`)
    }
    const e2e = latest.replace(/-verify$/, '-e2e')
    const summary = resolve(root, 'artifacts', e2e, 'run-all-summary.json')
    if (existsSync(summary)) candidates.add(`artifacts/${e2e}/run-all-summary.json`)
  }

  const demoDirs = readdirSync(outDir).filter(name => name.startsWith('demo-video-')).sort()
  if (demoDirs.length) {
    const latest = demoDirs.at(-1)
    for (const name of readdirSync(resolve(root, 'artifacts', latest))) {
      if (/\.(mp4|json|ass)$/.test(name)) candidates.add(`artifacts/${latest}/${name}`)
    }
    for (const name of ['demo.mp4', 'cues.json', 'cues.ass']) candidates.add(`artifacts/${latest}/${name}`)
  }

  const packDirs = readdirSync(outDir).filter(name => name.startsWith('roadshow-pack-')).sort()
  if (packDirs.length) {
    const latest = packDirs.at(-1)
    for (const name of readdirSync(resolve(root, 'artifacts', latest))) {
      if (/\.(json|sha256)$/.test(name)) candidates.add(`artifacts/${latest}/${name}`)
    }
  }

  const cloudDir = resolve(root, 'artifacts', 'cloud')
  if (existsSync(cloudDir)) {
    const acceptanceDirs = readdirSync(cloudDir)
      .filter(name => /^\d{8}T\d{6}Z/.test(name) && existsSync(join(cloudDir, name, 'acceptance-summary.json')))
      .sort()
    if (acceptanceDirs.length) candidates.add(`artifacts/cloud/${acceptanceDirs.at(-1)}/acceptance-summary.json`)
  }
}

for (const rel of candidates) assertEvidencePathAllowed(rel)
const required = new Set([...candidates, ...requiredFiles])
if (!sourceListPath) required.delete('artifacts/recall-eval.json')
const { present, missingOptional } = resolvePackFiles({
  root,
  candidates: [...candidates],
  required: [...required],
  io: { exists: existsSync, realpath: realpathSync, stat: statSync },
})
mkdirSync(stageDir, { recursive: true })

const staged = []
for (const rel of present) {
  const destination = join(stageDir, rel)
  mkdirSync(dirname(destination), { recursive: true })
  copyFileSync(resolve(root, rel), destination)
  if (!readFileSync(destination).equals(readFileSync(resolve(root, rel)))) {
    console.error(`evidence-pack: staged bytes differ for ${rel}`)
    process.exit(1)
  }
  staged.push(rel)
}

writeFileSync(join(stageDir, 'contents.json'), `${JSON.stringify({
  stamp,
  purpose: 'StudyHack competition evidence pack; paths are relative to the project root.',
  sourceList: sourceListPath ?? null,
  files: staged,
  missingOptional,
  generatedFiles: ['contents.json', 'manifest.sha256'],
}, null, 2)}\n`, 'utf8')

const manifestFiles = [...staged, 'contents.json']
const lines = manifestFiles.map(rel => `${createHash('sha256').update(readFileSync(join(stageDir, rel))).digest('hex')}  ${rel}`)
writeFileSync(join(stageDir, 'manifest.sha256'), `${lines.join('\n')}\n`, 'utf8')

const quote = value => `'${value.replaceAll("'", "''")}'`
const ps = [
  "$ErrorActionPreference='Stop'",
  'Add-Type -AssemblyName System.IO.Compression.FileSystem',
  `if (Test-Path ${quote(zipPath)}) { Remove-Item ${quote(zipPath)} }`,
  `$stage = (Resolve-Path -LiteralPath ${quote(stageDir)}).Path`,
  `$contents = Get-Content -LiteralPath ${quote(join(stageDir, 'contents.json'))} -Raw -Encoding UTF8 | ConvertFrom-Json`,
  '$entries = @($contents.files) + @($contents.generatedFiles)',
  `$archive = [System.IO.Compression.ZipFile]::Open(${quote(zipPath)}, 'Create')`,
  'try {',
  '  foreach ($relative in $entries) {',
  `    $source = Join-Path -Path $stage -ChildPath $relative`,
  "    [System.IO.Compression.ZipFileExtensions]::CreateEntryFromFile($archive, $source, $relative, [System.IO.Compression.CompressionLevel]::Optimal) | Out-Null",
  '  }',
  '} finally { $archive.Dispose() }',
].join('; ')
execFileSync('powershell.exe', ['-NoProfile', '-Command', ps], { stdio: 'inherit' })

const sha = createHash('sha256').update(readFileSync(zipPath)).digest('hex')
writeFileSync(`${zipPath}.sha256`, `${sha}  ${zipPath.split(/[\\/]/).pop()}\n`, 'utf8')
console.log(`evidence-pack: ${staged.length} source files + contents.json + manifest.sha256 -> ${zipPath}`)
console.log(`sha256 ${sha}`)
console.log('verify inside the unpacked pack: sha256sum -c manifest.sha256')
