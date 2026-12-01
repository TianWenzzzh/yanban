import { createHash } from 'node:crypto'
import { existsSync, mkdirSync, readFileSync, readdirSync, writeFileSync } from 'node:fs'
import { dirname, extname, isAbsolute, join, relative, resolve, sep } from 'node:path'
import { fileURLToPath } from 'node:url'

const VERDICTS = new Set(['pass', 'issue', 'skip', 'pending'])
const GROUPS = new Set(['acceptance', 'capture', 'post'])
const sha256 = bytes => createHash('sha256').update(bytes).digest('hex')

function readJson(path, label) {
  let value
  try {
    value = JSON.parse(readFileSync(path, 'utf8'))
  } catch (error) {
    throw new Error(`${label} cannot be read as JSON: ${error.message}`)
  }
  if (!value || typeof value !== 'object' || Array.isArray(value)) throw new Error(`${label} must be an object`)
  return value
}

function inside(root, path, label) {
  const target = resolve(root, path)
  const rel = relative(root, target)
  if (!rel || rel === '..' || rel.startsWith(`..${sep}`) || isAbsolute(rel)) {
    throw new Error(`${label} resolves outside the repository: ${path}`)
  }
  return target
}

function topLevelPngs(dir) {
  return readdirSync(dir, { withFileTypes: true })
    .filter(entry => entry.isFile() && extname(entry.name).toLowerCase() === '.png')
    .map(entry => join(dir, entry.name))
    .sort()
}

function walkPngs(dir) {
  const files = []
  for (const entry of readdirSync(dir, { withFileTypes: true })) {
    const full = join(dir, entry.name)
    if (entry.isDirectory()) files.push(...walkPngs(full))
    else if (entry.isFile() && extname(entry.name).toLowerCase() === '.png') files.push(full)
  }
  return files.sort()
}

function relPath(root, path) {
  return relative(root, path).replace(/\\/g, '/')
}

function sourceFile(frame) {
  const file = frame.file.replace(/\\/g, '/')
  const group = frame.id.split('/')[0]
  return file.startsWith(`${group}/`) ? file.slice(group.length + 1) : file
}

function validateFrame(frame, label) {
  if (!frame || typeof frame !== 'object') throw new Error(`${label} must be an object`)
  if (typeof frame.id !== 'string' || !frame.id) throw new Error(`${label}.id must be a non-empty string`)
  if (typeof frame.file !== 'string' || !frame.file || isAbsolute(frame.file)) {
    throw new Error(`${label}.file must be a repository-relative path`)
  }
  if (!Number.isSafeInteger(frame.bytes) || frame.bytes < 0) throw new Error(`${label}.bytes is invalid`)
  if (typeof frame.sha256 !== 'string' || !/^[0-9a-f]{64}$/.test(frame.sha256)) {
    throw new Error(`${label}.sha256 is invalid`)
  }
  const group = frame.id.split('/')[0]
  if (!GROUPS.has(group)) throw new Error(`${label}.id has an unknown source group: ${frame.id}`)
  if (frame.id !== `${group}/${sourceFile(frame)}`) {
    throw new Error(`${label}.id does not match its source group and file path`)
  }
  return group
}

function verifyImage(root, dir, frame, label) {
  const path = inside(root, join(dir, sourceFile(frame)), `${label} image`)
  let bytes
  try {
    bytes = readFileSync(path)
  } catch (error) {
    throw new Error(`${label} image is missing: ${relPath(root, path)} (${error.code || error.message})`)
  }
  if (bytes.length !== frame.bytes || sha256(bytes) !== frame.sha256) {
    throw new Error(`${label} sha256/bytes mismatch: ${frame.id}`)
  }
}

function sameSet(actual, expected, label) {
  const a = [...actual].sort()
  const e = [...expected].sort()
  if (a.length !== e.length || a.some((value, index) => value !== e[index])) {
    const missing = e.filter(value => !a.includes(value))
    const extra = a.filter(value => !e.includes(value))
    const detail = [...missing.map(value => `missing:${value}`), ...extra.map(value => `extra:${value}`)].slice(0, 8).join(', ')
    throw new Error(`${label} complete set mismatch (missing ${missing.length}, extra ${extra.length}${detail ? `; ${detail}` : ''})`)
  }
}

export function visualSignoffLimitation(gate) {
  return gate.humanVerdict === 'approved'
    ? `Human per-frame visual sign-off approved ${gate.counts.pass}/${gate.total} frames; source and hashes are recorded in gates.visualSignoff.`
    : `Human per-frame visual sign-off is ${gate.humanVerdict}; issue/pending frames are recorded in gates.visualSignoff and are not treated as approved.`
}

export function applyVisualSignoff({ rootDir, freezePath, indexPath, signoffPath, outPath, postSource = 'public/shots' }) {
  const root = resolve(rootDir)
  const freezeFile = resolve(root, freezePath)
  const indexFile = resolve(root, indexPath)
  const signoffFile = resolve(root, signoffPath)
  const outFile = resolve(root, outPath)
  if (existsSync(outFile)) throw new Error(`output already exists; refusing to overwrite: ${outFile}`)

  const freeze = readJson(freezeFile, 'freeze manifest')
  const index = readJson(indexFile, 'signoff index')
  const signoff = readJson(signoffFile, 'human signoff export')
  const indexBytes = readFileSync(indexFile)
  const signoffBytes = readFileSync(signoffFile)

  if (!freeze.gates || typeof freeze.gates !== 'object') throw new Error('freeze.gates is missing')
  if (typeof freeze.gates.verifyManifest !== 'string' || typeof freeze.gates.cloudAcceptance !== 'string') {
    throw new Error('freeze manifest must point to verifyManifest and cloudAcceptance')
  }
  if (!Array.isArray(index.frames) || index.frames.length === 0) throw new Error('signoff index frames are missing')
  if (index.frameCount !== index.frames.length) throw new Error('signoff index frameCount does not match frames')
  if (typeof index.title !== 'string' || typeof index.source !== 'string') throw new Error('signoff index title/source is invalid')
  if (signoff.title !== index.title || signoff.source !== index.source) {
    throw new Error('human signoff title/source does not match the signoff index')
  }
  if (!Array.isArray(signoff.items) || signoff.items.length !== index.frames.length) {
    throw new Error('human signoff item count does not match the index frame count')
  }
  if (typeof signoff.exportedAt !== 'string' || !Number.isFinite(Date.parse(signoff.exportedAt))) {
    throw new Error('human signoff exportedAt is invalid')
  }

  const indexById = new Map()
  for (const [position, frame] of index.frames.entries()) {
    validateFrame(frame, `index.frames[${position}]`)
    if (indexById.has(frame.id)) throw new Error(`duplicate signoff id: ${frame.id}`)
    indexById.set(frame.id, frame)
  }

  const reviewDir = inside(root, index.source, 'review source')
  const reviewFiles = walkPngs(reviewDir).map(file => relPath(reviewDir, file))
  sameSet(reviewFiles, indexById.keys(), 'review source')

  const verifyPath = inside(root, freeze.gates.verifyManifest, 'verify manifest')
  const verify = readJson(verifyPath, 'verify manifest')
  const captureRelative = verify?.e2e?.outputDir
  if (typeof captureRelative !== 'string') throw new Error('verify manifest e2e.outputDir is missing')
  const captureDir = inside(root, join(resolve(root, captureRelative), 'capture'), 'capture source')
  const acceptancePath = inside(root, freeze.gates.cloudAcceptance, 'cloud acceptance')
  const acceptanceDir = dirname(acceptancePath)
  const acceptance = readJson(acceptancePath, 'cloud acceptance')
  if (!Array.isArray(acceptance.screenshots) || acceptance.screenshots.length === 0) {
    throw new Error('cloud acceptance screenshots are missing')
  }
  const acceptanceScreenshots = acceptance.screenshots.map((file, position) => {
    if (typeof file !== 'string' || !file) {
      throw new Error(`cloud acceptance screenshots[${position}] must be a non-empty path`)
    }
    const screenshot = resolve(acceptanceDir, file)
    if (dirname(screenshot) !== acceptanceDir || extname(screenshot).toLowerCase() !== '.png') {
      throw new Error(`cloud acceptance screenshots[${position}] must resolve to a top-level PNG file`)
    }
    return screenshot
  })
  if (new Set(acceptanceScreenshots).size !== acceptanceScreenshots.length) {
    throw new Error('cloud acceptance screenshots contain duplicates')
  }
  const postDir = inside(root, postSource, 'post source')
  const authorityDirs = { acceptance: acceptanceDir, capture: captureDir, post: postDir }

  for (const group of GROUPS) {
    const expected = [...indexById.keys()].filter(id => id.startsWith(`${group}/`))
    const files = group === 'acceptance' ? topLevelPngs(authorityDirs[group]) : walkPngs(authorityDirs[group])
    const actual = files.map(file => `${group}/${relPath(authorityDirs[group], file)}`)
    if (group === 'acceptance') {
      sameSet(files, acceptanceScreenshots, 'acceptance authoritative source declaration')
    }
    sameSet(actual, expected, `${group} authoritative source`)
  }

  const counts = { pass: 0, issue: 0, skip: 0, pending: 0 }
  const issueFrames = []
  const pendingFrames = []
  const seen = new Set()
  for (const [position, item] of signoff.items.entries()) {
    if (!item || typeof item !== 'object') throw new Error(`signoff.items[${position}] must be an object`)
    const frame = indexById.get(item.id)
    if (!frame) throw new Error(`human signoff references an unknown frame: ${item.id}`)
    if (seen.has(item.id)) throw new Error(`duplicate human signoff id: ${item.id}`)
    seen.add(item.id)
    if (item.bytes !== frame.bytes || item.sha256 !== frame.sha256) {
      throw new Error(`human signoff sha256/bytes mismatch against index: ${item.id}`)
    }
    if (!VERDICTS.has(item.verdict)) throw new Error(`unknown human verdict for ${item.id}: ${item.verdict}`)
    if (typeof item.note !== 'string') throw new Error(`human signoff note must be a string: ${item.id}`)
    counts[item.verdict] += 1
    if (item.verdict === 'issue') issueFrames.push(item.id)
    if (item.verdict === 'pending' || item.verdict === 'skip') pendingFrames.push(item.id)
  }

  for (const frame of index.frames.values()) {
    const group = frame.id.split('/')[0]
    verifyImage(root, authorityDirs[group], frame, `${group} authoritative source`)
    const reviewPath = inside(root, join(reviewDir, frame.id), 'review image')
    const reviewBytes = readFileSync(reviewPath)
    if (reviewBytes.length !== frame.bytes || sha256(reviewBytes) !== frame.sha256) {
      throw new Error(`review source sha256/bytes mismatch: ${frame.id}`)
    }
  }

  const humanVerdict = counts.issue > 0 ? 'issues_found'
    : counts.pass === index.frames.length ? 'approved' : 'pending'
  const gate = {
    humanVerdict,
    counts,
    total: index.frames.length,
    source: relPath(root, signoffFile),
    sourceSha256: sha256(signoffBytes),
    exportedAt: signoff.exportedAt,
    appliedAt: new Date().toISOString(),
    index: relPath(root, indexFile),
    indexSha256: sha256(indexBytes),
    reviewSource: relPath(root, reviewDir),
    authoritativeSources: {
      acceptance: relPath(root, acceptanceDir),
      capture: relPath(root, captureDir),
      post: relPath(root, postDir),
    },
    issueFrames,
    pendingFrames,
    tool: 'dev/apply-visual-signoff.mjs',
  }

  const output = structuredClone(freeze)
  output.gates.visualSignoff = gate
  output.artifactStatus = gate.humanVerdict === 'approved' ? 'human_visual_signoff_approved'
    : gate.humanVerdict === 'issues_found' ? 'human_visual_signoff_issues_found'
    : 'pending_user_visual_signoff'
  if (Array.isArray(output.knownLimits) && output.knownLimits.length > 0) {
    const index = output.knownLimits.findIndex(limit => typeof limit === 'string' && limit.startsWith('Human per-frame visual sign-off'))
    if (index >= 0) output.knownLimits[index] = visualSignoffLimitation(gate)
    else output.knownLimits.push(visualSignoffLimitation(gate))
  }
  mkdirSync(dirname(outFile), { recursive: true })
  writeFileSync(outFile, `${JSON.stringify(output, null, 2)}\n`, { encoding: 'utf8', flag: 'wx' })
  return { outputPath: outFile, gate }
}

function main() {
  const argv = process.argv.slice(2)
  const value = name => {
    const position = argv.indexOf(name)
    if (position < 0 || !argv[position + 1]) throw new Error(`missing ${name}`)
    return argv[position + 1]
  }
  try {
    const root = fileURLToPath(new URL('..', import.meta.url))
    const result = applyVisualSignoff({
      rootDir: root,
      freezePath: value('--freeze'),
      indexPath: value('--index'),
      signoffPath: value('--signoff'),
      outPath: value('--out'),
      postSource: value('--post-source') ?? undefined,
    })
    console.log(`VISUAL_SIGNOFF=${result.gate.humanVerdict}`)
    console.log(`FRAMES=${result.gate.total} PASS=${result.gate.counts.pass} ISSUE=${result.gate.counts.issue} PENDING=${result.gate.counts.pending} SKIP=${result.gate.counts.skip}`)
    console.log(`OUT=${result.outputPath}`)
    console.log('RC=0')
  } catch (error) {
    console.error(`VISUAL_SIGNOFF_ERROR=${error.message}`)
    console.error('RC=2')
    process.exitCode = 2
  }
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) main()
