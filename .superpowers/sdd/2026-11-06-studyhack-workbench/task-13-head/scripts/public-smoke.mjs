/**
 * Credential-free public smoke shape for StudyHack (R13-5).
 *
 * Accepts ONLY a user-confirmed public URL. With no URL argument it prints usage and exits 2 --
 * it never fabricates or guesses a URL. With a URL it issues credential-free fetches (no cookie /
 * token / authorization header) and checks: HTML 200 + entry-asset reference, entry asset 200,
 * /functions/v1/app/health 200, and an unknown path 404. Any mismatch -> exit 1; all match -> exit 0.
 *
 * This does NOT replace browser acceptance, and Task 13 does NOT run it against any public URL
 * (public smoke belongs to Task 16/17 after authorization). It is self-tested only against a local
 * mock/preview to prove the shape.
 *
 * Usage: node scripts/public-smoke.mjs <url>
 */
import { randomBytes } from 'node:crypto'

function usage() {
  console.error('Usage: node scripts/public-smoke.mjs <url>')
  console.error('  <url> must be a user-confirmed public http(s) URL. No URL is guessed or defaulted.')
}

const arg = process.argv[2]
if (!arg) {
  usage()
  process.exit(2)
}

let base
try {
  base = new URL(arg)
  if (base.protocol !== 'http:' && base.protocol !== 'https:') throw new Error(`unsupported protocol ${base.protocol}`)
} catch (error) {
  console.error(`invalid URL: ${error instanceof Error ? error.message : String(error)}`)
  usage()
  process.exit(2)
}

/** Credential-free fetch: explicitly no cookie/token/authorization, no cached response. */
function smokeFetch(url) {
  // `connection: close` avoids lingering undici keep-alive sockets so the process can drain gracefully.
  return fetch(url, { redirect: 'follow', headers: { connection: 'close' }, cache: 'no-store' })
}

function findEntryAsset(html, baseUrl) {
  const scriptMatch = html.match(/<script\b[^>]*\bsrc\s*=\s*["']([^"']+)["'][^>]*>/i)
  const preloadMatch = html.match(/<link\b[^>]*\brel\s*=\s*["']modulepreload["'][^>]*\bhref\s*=\s*["']([^"']+)["']/i)
    || html.match(/<link\b[^>]*\bhref\s*=\s*["']([^"']+)["'][^>]*\brel\s*=\s*["']modulepreload["']/i)
  const ref = (scriptMatch && scriptMatch[1]) || (preloadMatch && preloadMatch[1])
  if (!ref || /^[a-z][a-z0-9+.-]*:/i.test(ref) || ref.startsWith('//')) return null
  return new URL(ref, baseUrl)
}

const checks = []
function record(name, ok, detail) {
  checks.push({ name, ok, detail })
  console.log(`${ok ? 'PASS' : 'FAIL'}  ${name}: ${detail}`)
}

const origin = base.origin
const unknownPath = `/__studyhack_unknown_${randomBytes(6).toString('hex')}__`

try {
  // 1. HTML 200 + entry-asset reference.
  const htmlResponse = await smokeFetch(base.href)
  const html = await htmlResponse.text()
  const entryAsset = findEntryAsset(html, base.href)
  record('html-200', htmlResponse.status === 200, `status=${htmlResponse.status}`)
  record('html-entry-ref', entryAsset !== null, entryAsset ? `entry=${entryAsset.href}` : 'no same-origin entry asset reference found')

  // 2. Entry asset 200.
  if (entryAsset) {
    const assetResponse = await smokeFetch(entryAsset.href)
    record('entry-asset-200', assetResponse.status === 200, `status=${assetResponse.status} url=${entryAsset.href}`)
  } else {
    record('entry-asset-200', false, 'skipped: no entry asset reference')
  }

  // 3. Health 200.
  const healthUrl = new URL('/functions/v1/app/health', origin)
  const healthResponse = await smokeFetch(healthUrl.href)
  record('health-200', healthResponse.status === 200, `status=${healthResponse.status} url=${healthUrl.href}`)

  // 4. Unknown path 404.
  const unknownUrl = new URL(unknownPath, origin)
  const unknownResponse = await smokeFetch(unknownUrl.href)
  record('unknown-path-404', unknownResponse.status === 404, `status=${unknownResponse.status} url=${unknownUrl.href}`)
} catch (error) {
  record('fetch', false, error instanceof Error ? error.message : String(error))
}

const failed = checks.filter(check => !check.ok)
console.log(`\npublic-smoke: ${checks.length - failed.length}/${checks.length} checks passed (credential-free)`)
if (failed.length) {
  console.error(`public-smoke FAILED: ${failed.map(check => check.name).join(', ')}`)
  process.exitCode = 1
} else {
  console.log('public-smoke OK')
  process.exitCode = 0
}