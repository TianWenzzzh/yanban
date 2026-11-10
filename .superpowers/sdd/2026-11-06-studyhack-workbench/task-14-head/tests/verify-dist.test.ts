import { afterEach, describe, expect, it } from 'vitest'
import { createHash, randomBytes } from 'node:crypto'
import { mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { dirname, join } from 'node:path'
import { gzipSync } from 'node:zlib'
// @ts-ignore -- verify-dist.mjs is a plain Node ESM module with no bundled type declarations
import { checkDist as checkDistUntyped } from '../scripts/verify-dist.mjs'

type DistFile = { path: string; sha256: string; bytes: number; gzipBytes: number }
type DistResult = {
  ok: boolean
  failures: string[]
  initialJsGzipBytes: number
  totalGzipBytes: number
  files: DistFile[]
}
const checkDist = checkDistUntyped as (distDir: string) => DistResult

const KIB = 1024
const BASE_HTML = `<!doctype html>
<html lang="zh-CN"><head><meta charset="UTF-8" />
<script type="module" crossorigin src="/assets/entry.js"></script>
<link rel="stylesheet" crossorigin href="/assets/style.css">
</head><body><div id="root"></div></body></html>`
const ENTRY_JS = 'console.log("studyhack entry")\n'
const STYLE_CSS = 'body{margin:0}\n'

const tempDirs: string[] = []

/** Builds a real temp dist that checkDist actually reads (implants land in-tree, not on a decoy). */
function makeDist(files: Record<string, string | Buffer>, html = BASE_HTML): string {
  const dir = mkdtempSync(join(tmpdir(), 'studyhack-verify-dist-'))
  tempDirs.push(dir)
  writeFileSync(join(dir, 'index.html'), html, 'utf8')
  for (const [rel, content] of Object.entries(files)) {
    const target = join(dir, rel)
    mkdirSync(dirname(target), { recursive: true })
    writeFileSync(target, content)
  }
  return dir
}

function baseFiles(): Record<string, string> {
  return { 'assets/entry.js': ENTRY_JS, 'assets/style.css': STYLE_CSS }
}

afterEach(() => {
  for (const dir of tempDirs.splice(0)) rmSync(dir, { recursive: true, force: true })
})

describe('checkDist resource budget gate', () => {
  it('passes a normal small product and fingerprints every file', () => {
    const dir = makeDist(baseFiles())
    const result = checkDist(dir)
    expect(result.ok).toBe(true)
    expect(result.failures).toEqual([])
    expect(result.initialJsGzipBytes).toBeGreaterThan(0)
    expect(result.initialJsGzipBytes).toBeLessThanOrEqual(200 * KIB)
    expect(result.totalGzipBytes).toBeGreaterThanOrEqual(result.initialJsGzipBytes)
    expect(result.totalGzipBytes).toBeLessThanOrEqual(350 * KIB)
    // index.html + entry.js + style.css, each with a real SHA-256 and gzip size.
    expect(result.files).toHaveLength(3)
    for (const file of result.files) {
      expect(file.sha256).toMatch(/^[0-9a-f]{64}$/)
      const raw = readFileSync(join(dir, file.path))
      expect(file.bytes).toBe(raw.length)
      expect(file.gzipBytes).toBe(gzipSync(raw, { level: 9 }).length)
      expect(file.sha256).toBe(createHash('sha256').update(raw).digest('hex'))
    }
  })

  it('fires on entry JS over the 200 KiB gzip budget, then clears on restore', () => {
    const dir = makeDist(baseFiles())
    expect(checkDist(dir).ok).toBe(true)

    // Implant: incompressible random bytes gzip to ~their own size, well over 200 KiB.
    writeFileSync(join(dir, 'assets/entry.js'), randomBytes(220 * KIB))
    const fired = checkDist(dir)
    expect(fired.ok).toBe(false)
    expect(fired.initialJsGzipBytes).toBeGreaterThan(200 * KIB)
    expect(fired.failures.some(f => /initial JS/i.test(f) && /200/.test(f))).toBe(true)

    // Restore the small entry: the gate must go green again.
    writeFileSync(join(dir, 'assets/entry.js'), ENTRY_JS, 'utf8')
    expect(checkDist(dir).ok).toBe(true)
  })

  it('fires on a chunk containing mermaid, then clears on restore', () => {
    const dir = makeDist(baseFiles())
    expect(checkDist(dir).ok).toBe(true)

    const html = BASE_HTML.replace(
      '</head>',
      '<link rel="modulepreload" href="/assets/chunk.js"></head>',
    )
    writeFileSync(join(dir, 'index.html'), html, 'utf8')
    writeFileSync(join(dir, 'assets/chunk.js'), 'export const diagram = "mermaid"\n', 'utf8')
    const fired = checkDist(dir)
    expect(fired.ok).toBe(false)
    expect(fired.failures.some(f => /mermaid/i.test(f))).toBe(true)

    rmSync(join(dir, 'assets/chunk.js'))
    writeFileSync(join(dir, 'index.html'), BASE_HTML, 'utf8')
    expect(checkDist(dir).ok).toBe(true)
  })

  it('fires on an asset leaking the GLM_API_KEY secret name, then clears on restore', () => {
    const dir = makeDist(baseFiles())
    expect(checkDist(dir).ok).toBe(true)

    writeFileSync(join(dir, 'assets/config.js'), 'const name = "GLM_API_KEY"\n', 'utf8')
    const fired = checkDist(dir)
    expect(fired.ok).toBe(false)
    expect(fired.failures.some(f => /GLM_API_KEY/.test(f))).toBe(true)

    rmSync(join(dir, 'assets/config.js'))
    expect(checkDist(dir).ok).toBe(true)
  })
})