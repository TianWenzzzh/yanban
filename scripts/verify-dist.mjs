/**
 * Build-product resource gate for StudyHack.
 *
 * checkDist(distDir) reads the real shipped `dist`, measures first-load gzip transfer against the
 * product budget (initial JS <= 200 KiB, total <= 350 KiB, KiB = 1024, gzip level 9), fingerprints
 * every product file with SHA-256, and scans for forbidden heavy-library tokens, server Secret names
 * and database files. Any violation -> ok:false; the CLI wrapper exits 1 on failure, 0 on success.
 *
 * Secret name provenance (read live, not guessed): functions/providers/glm.ts:49 serverApiKey() reads
 * exactly `GLM_API_KEY` from the Deno environment; functions/config.ts declares no other Secret name
 * (only APP_VERSION / DAILY_COMPARE_LIMIT / GLM_MODEL). So GLM_API_KEY is the identifier that must
 * never appear in a browser product.
 */
import { createHash } from 'node:crypto'
import { existsSync, readFileSync, readdirSync, statSync } from 'node:fs'
import { dirname, join, relative, resolve, sep } from 'node:path'
import { fileURLToPath } from 'node:url'
import { gzipSync } from 'node:zlib'

const projectRoot = resolve(dirname(fileURLToPath(import.meta.url)), '..')

const KIB = 1024
const INITIAL_JS_LIMIT = 200 * KIB
const TOTAL_LIMIT = 350 * KIB
const FORBIDDEN_TOKENS = ['mermaid', 'elk', 'katex']
const SECRET_NAMES = ['GLM_API_KEY']
const DB_EXTENSIONS = ['.db', '.sqlite']

function toPosix(relPath) {
  return relPath.split(sep).join('/')
}

/** Collects same-origin script / modulepreload / stylesheet / icon references from index.html. */
function collectRefs(html) {
  const refs = []
  for (const match of html.matchAll(/<script\b[^>]*\bsrc\s*=\s*["']([^"']+)["'][^>]*>/gi)) {
    refs.push({ url: match[1], kind: 'script' })
  }
  for (const match of html.matchAll(/<link\b[^>]*>/gi)) {
    const tag = match[0]
    const relMatch = tag.match(/\brel\s*=\s*["']([^"']+)["']/i)
    const hrefMatch = tag.match(/\bhref\s*=\s*["']([^"']+)["']/i)
    if (!relMatch || !hrefMatch) continue
    const rel = relMatch[1].toLowerCase()
    const url = hrefMatch[1]
    if (rel.includes('modulepreload')) refs.push({ url, kind: 'modulepreload' })
    else if (rel.includes('stylesheet')) refs.push({ url, kind: 'stylesheet' })
    else if (rel.includes('icon')) refs.push({ url, kind: 'icon' })
  }
  return refs
}

/** Resolves a same-origin reference to a dist file path; external/data URLs return null. */
function resolveRef(distDir, url) {
  if (/^[a-z][a-z0-9+.-]*:/i.test(url) || url.startsWith('//')) return null
  const clean = url.split('#')[0].split('?')[0]
  if (clean === '') return null
  return join(distDir, clean.replace(/^\/+/, ''))
}

function walkFiles(dir, base = dir) {
  const out = []
  for (const entry of readdirSync(dir, { withFileTypes: true })) {
    const full = join(dir, entry.name)
    if (entry.isDirectory()) out.push(...walkFiles(full, base))
    else if (entry.isFile()) out.push(full)
  }
  return out
}

function gzipBytes(buf) {
  return gzipSync(buf, { level: 9 }).length
}

export function checkDist(distDir) {
  const root = resolve(distDir)
  const failures = []
  const files = []
  const fileIndex = new Map()

  const indexPath = join(root, 'index.html')
  if (!existsSync(indexPath)) {
    return { ok: false, failures: [`missing index.html in ${root}`], initialJsGzipBytes: 0, totalGzipBytes: 0, files }
  }

  // Fingerprint + scan every product file.
  for (const full of walkFiles(root)) {
    const relPath = toPosix(relative(root, full))
    const buf = readFileSync(full)
    const sha256 = createHash('sha256').update(buf).digest('hex')
    const gz = gzipBytes(buf)
    const record = { path: relPath, sha256, bytes: buf.length, gzipBytes: gz }
    files.push(record)
    fileIndex.set(full, record)

    const lowerName = relPath.toLowerCase()
    if (DB_EXTENSIONS.some(ext => lowerName.endsWith(ext))) {
      failures.push(`database file not allowed: ${relPath}`)
    }
    // The leak scan targets shipped TEXT (code/markup/data). Binary assets (screenshots, video,
    // fonts) cannot carry meaningful leaked tokens; scanning their raw bytes yields false positives
    // (e.g. the byte run "elk" inside a PNG). Fingerprints + gzip above still cover every file.
    const isBinary = /\.(png|jpe?g|gif|webp|avif|mp4|webm|zip|woff2?|ttf|otf|ico|pdf|wasm)$/.test(lowerName)
    if (!isBinary) {
      const text = buf.toString('utf8').toLowerCase()
      for (const token of FORBIDDEN_TOKENS) {
        if (text.includes(token)) failures.push(`forbidden token "${token}" found in ${relPath}`)
      }
      const raw = buf.toString('utf8')
      for (const name of SECRET_NAMES) {
        if (raw.includes(name)) failures.push(`secret name "${name}" found in ${relPath}`)
      }
    }
  }

  // Measure first-load transfer from the same-origin references in index.html.
  const html = readFileSync(indexPath, 'utf8')
  const refs = collectRefs(html)
  const initialSeen = new Set()
  const totalSeen = new Set()
  let initialJsGzipBytes = 0
  let totalGzipBytes = 0
  for (const ref of refs) {
    const full = resolveRef(root, ref.url)
    if (full === null) continue
    const record = fileIndex.get(full)
    if (!record) {
      if (!existsSync(full) || !statSync(full).isFile()) failures.push(`referenced asset missing: ${ref.url}`)
      continue
    }
    if (!totalSeen.has(full)) {
      totalSeen.add(full)
      totalGzipBytes += record.gzipBytes
    }
    if ((ref.kind === 'script' || ref.kind === 'modulepreload') && !initialSeen.has(full)) {
      initialSeen.add(full)
      initialJsGzipBytes += record.gzipBytes
    }
  }

  if (initialJsGzipBytes > INITIAL_JS_LIMIT) {
    failures.push(`initial JS gzip ${initialJsGzipBytes} bytes exceeds 200 KiB (${INITIAL_JS_LIMIT} bytes)`)
  }
  if (totalGzipBytes > TOTAL_LIMIT) {
    failures.push(`total transfer gzip ${totalGzipBytes} bytes exceeds 350 KiB (${TOTAL_LIMIT} bytes)`)
  }

  files.sort((a, b) => a.path.localeCompare(b.path))
  return { ok: failures.length === 0, failures, initialJsGzipBytes, totalGzipBytes, files }
}

const isMain = process.argv[1]
  && resolve(process.argv[1]).toLowerCase() === fileURLToPath(import.meta.url).toLowerCase()
if (isMain) {
  const distDir = process.argv[2] ? resolve(process.argv[2]) : join(projectRoot, 'dist')
  const result = checkDist(distDir)
  console.log(JSON.stringify(result, null, 2))
  if (!result.ok) {
    console.error(`\ncheckDist FAILED (${result.failures.length} violation(s)):`)
    for (const failure of result.failures) console.error(`  - ${failure}`)
    process.exit(1)
  }
  console.log(`\ncheckDist OK: initial JS ${result.initialJsGzipBytes} B gzip, total ${result.totalGzipBytes} B gzip, ${result.files.length} files`)
  process.exit(0)
}