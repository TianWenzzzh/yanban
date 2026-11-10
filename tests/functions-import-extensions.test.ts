import { describe, expect, it } from 'vitest'
import { readdirSync, readFileSync } from 'node:fs'
import { join, relative } from 'node:path'
import { fileURLToPath } from 'node:url'

const functionsRoot = fileURLToPath(new URL('../functions', import.meta.url))
const posix = (path: string) => path.replaceAll('\\', '/')

function tsFiles(dir: string): string[] {
  const found: string[] = []
  for (const entry of readdirSync(dir, { withFileTypes: true })) {
    const full = join(dir, entry.name)
    if (entry.isDirectory()) found.push(...tsFiles(full))
    else if (entry.isFile() && entry.name.endsWith('.ts')) found.push(full)
  }
  return found
}

// The Deno edge runtime has no import map (functions.md runtime contract), so every relative
// module specifier must carry an explicit .ts/.mjs extension. An extensionless './paper' resolves
// locally under Bundler + allowImportingTsExtensions but fails at cloud deploy. Covers static
// import/export-from, side-effect import and dynamic import() forms.
const RELATIVE_SPECIFIER = /(?:\bfrom\s*|\bimport\s*\(\s*|\bimport\s+)['"](\.\.?\/[^'"]+)['"]/g

describe('functions/ Deno import extensions', () => {
  const files = tsFiles(functionsRoot)

  it('scans the real functions tree, not an empty glob', () => {
    const rel = files.map(file => posix(relative(functionsRoot, file)))
    expect(rel).toContain('index.ts')
    expect(rel).toContain('core/paper.ts')
    expect(rel.length).toBeGreaterThanOrEqual(12)
  })

  it('gives every relative import an explicit .ts or .mjs extension', () => {
    const offenders: string[] = []
    let matched = 0
    for (const file of files) {
      const source = readFileSync(file, 'utf8')
      for (const match of source.matchAll(RELATIVE_SPECIFIER)) {
        matched += 1
        const specifier = match[1]
        if (!/\.(ts|mjs)$/.test(specifier)) {
          offenders.push(`${posix(relative(functionsRoot, file))}: ${specifier}`)
        }
      }
    }
    // A regex that matched nothing must not pass as "no offenders".
    expect(matched).toBeGreaterThanOrEqual(20)
    expect(offenders).toEqual([])
  })
})