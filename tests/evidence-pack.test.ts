import { afterEach, describe, expect, it } from 'vitest'
import { execFileSync } from 'node:child_process'
import { createHash } from 'node:crypto'
import { copyFileSync, mkdirSync, mkdtempSync, readFileSync, readdirSync, rmSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { dirname, join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import { resolvePackFiles } from '../dev/evidence-pack-core.mjs'

const root = 'D:/repo'
const file = (rel: string, real = resolve(root, rel)) => ({
  exists: (path: string) => path === resolve(root, rel),
  realpath: (path: string) => {
    if (path === root) return root
    if (path === resolve(root, rel)) return real
    throw new Error('missing')
  },
  stat: (path: string) => {
    if (path !== real) throw new Error('missing')
    return { isFile: () => true }
  },
})

const tempDirs: string[] = []
const fixedNow = '2026-11-24T12:34:56.000Z'
const fixedStamp = '20261124T123456Z'
const requiredFiles = [
  'src/demo/transparency.json',
  'docs/competition/fillrate-ab-preregistration.md',
  'docs/competition/g1-verify-ab-preregistration.md',
  'docs/competition/submission-post.md',
  'docs/competition/rehearsal.md',
  'docs/competition/qoder-evidence.md',
  'docs/competition/user-actions-v5.md',
]

function writeFixture(path: string, contents: string) {
  mkdirSync(dirname(path), { recursive: true })
  writeFileSync(path, contents, 'utf8')
}

function makePackFixture() {
  const root = mkdtempSync(join(tmpdir(), 'studyhack-evidence-pack-'))
  tempDirs.push(root)
  mkdirSync(join(root, 'artifacts'))
  mkdirSync(join(root, 'dev'))
  for (const name of ['evidence-pack.mjs', 'evidence-pack-core.mjs', 'transparency-core.mjs']) {
    copyFileSync(fileURLToPath(new URL(`../dev/${name}`, import.meta.url)), join(root, 'dev', name))
  }
  for (const rel of requiredFiles.filter(rel => rel !== 'src/demo/transparency.json')) {
    writeFixture(join(root, rel), `synthetic fixture: ${rel}\n`)
  }
  writeFixture(join(root, 'src/demo/transparency.json'), JSON.stringify({ fillRateTable: [] }))
  return {
    root,
    script: join(root, 'dev/evidence-pack.mjs'),
    zip: join(root, 'artifacts', `evidence-pack-${fixedStamp}.zip`),
    stage: join(root, 'artifacts', `${fixedStamp}-evidence-pack-src`),
  }
}

function runPack(fixture: ReturnType<typeof makePackFixture>, args: string[] = []) {
  const clock = `const NativeDate = Date; globalThis.Date = class extends NativeDate { constructor(...args) { super(...(args.length ? args : [${JSON.stringify(fixedNow)}])); } };`
  execFileSync(process.execPath, ['--import', `data:text/javascript,${encodeURIComponent(clock)}`, fixture.script, ...args], {
    cwd: fixture.root,
    encoding: 'utf8',
  })
}

function unpackZip(fixture: ReturnType<typeof makePackFixture>) {
  const destination = join(fixture.root, 'unpacked')
  const quote = (value: string) => `'${value.replaceAll("'", "''")}'`
  execFileSync('powershell.exe', ['-NoProfile', '-Command', [
    '$ErrorActionPreference=\'Stop\'',
    'Add-Type -AssemblyName System.IO.Compression.FileSystem',
    `[System.IO.Compression.ZipFile]::ExtractToDirectory(${quote(fixture.zip)}, ${quote(destination)})`,
  ].join('; ')], { encoding: 'utf8' })
  return destination
}

function listFiles(root: string, prefix = ''): string[] {
  return readdirSync(join(root, prefix), { withFileTypes: true }).flatMap(entry => {
    const rel = prefix ? `${prefix}/${entry.name}` : entry.name
    return entry.isDirectory() ? listFiles(root, rel) : [rel]
  }).sort()
}

afterEach(() => {
  for (const dir of tempDirs.splice(0)) rmSync(dir, { recursive: true, force: true })
})

describe('evidence pack file planning', () => {
  it('keeps repository files and reports optional omissions explicitly', () => {
    const result = resolvePackFiles({
      root,
      candidates: ['docs/post.md', 'artifacts/optional.json'],
      required: ['docs/post.md'],
      io: file('docs/post.md'),
    })
    expect(result.present).toEqual(['docs/post.md'])
    expect(result.missingOptional).toEqual(['artifacts/optional.json'])
  })

  it.each([
    '../outside.json',
    'docs/../src/post.md',
    'src/../../outside.json',
    '/outside.json',
    'D:/outside.json',
    'docs\\post.md',
    'docs\\..\\src\\post.md',
  ])('rejects non-canonical repository path %s', rel => {
    expect(() => resolvePackFiles({ root, candidates: [rel], required: [], io: file('src/post.md') })).toThrow(/relative|repository|outside/i)
  })

  it('fails when a required receipt is missing', () => {
    expect(() => resolvePackFiles({
      root,
      candidates: ['artifacts/cloud/missing/evidence.json'],
      required: ['artifacts/cloud/missing/evidence.json'],
      io: { exists: () => false, realpath: () => root, stat: () => ({ isFile: () => true }) },
    })).toThrow(/missing|required/i)
  })

  it('rejects a symlink whose real target leaves the repository', () => {
    expect(() => resolvePackFiles({
      root,
      candidates: ['artifacts/link.json'],
      required: ['artifacts/link.json'],
      io: file('artifacts/link.json', 'D:/outside.json'),
    })).toThrow(/outside|repository/i)
  })

  it('rejects directories instead of packaging them as files', () => {
    const io = file('artifacts/folder')
    io.stat = () => ({ isFile: () => false })
    expect(() => resolvePackFiles({ root, candidates: ['artifacts/folder'], required: [], io })).toThrow(/regular file|directory/i)
  })
})

describe('evidence pack archive', () => {
  it('uses an explicit source list instead of defaults and newer unrelated artifact directories', () => {
    const fixture = makePackFixture()
    const selected = 'artifacts/20261123T193134Z-verify/manifest.json'
    const newer = 'artifacts/20261123T999999Z-verify/manifest.json'
    const transparencyOnly = 'artifacts/transparency-only.json'
    const sourceList = 'artifacts/release-sources.json'
    writeFixture(join(fixture.root, selected), '{"selected":true}\n')
    writeFixture(join(fixture.root, newer), '{"selected":false}\n')
    writeFixture(join(fixture.root, transparencyOnly), '{"automatic":true}\n')
    writeFixture(join(fixture.root, 'src/demo/transparency.json'), JSON.stringify({
      fillRateTable: [{ evidencePath: transparencyOnly }],
    }))
    writeFixture(join(fixture.root, sourceList), JSON.stringify({ files: [selected] }))

    runPack(fixture, ['--source-list', sourceList])

    const unpacked = unpackZip(fixture)
    const contents = JSON.parse(readFileSync(join(unpacked, 'contents.json'), 'utf8'))
    expect(contents.files).toEqual([selected, sourceList].sort())
    expect(contents.files).not.toContain(newer)
    expect(contents.files).not.toContain(transparencyOnly)
    expect(contents.sourceList).toBe(sourceList)
  }, 30_000)

  it('packages a Chinese dot-prefixed descriptor without losing its name', () => {
    const fixture = makePackFixture()
    const descriptor = '.研伴.qoder.site'
    writeFixture(join(fixture.root, descriptor), '{"publicUrl":"https://example.invalid"}\n')
    writeFixture(join(fixture.root, 'artifacts/release-sources.json'), JSON.stringify({ files: [descriptor] }))

    runPack(fixture, ['--source-list', 'artifacts/release-sources.json'])

    const unpacked = unpackZip(fixture)
    expect(readFileSync(join(unpacked, descriptor), 'utf8')).toBe('{"publicUrl":"https://example.invalid"}\n')
    const contents = JSON.parse(readFileSync(join(unpacked, 'contents.json'), 'utf8'))
    expect(contents.files).toContain(descriptor)
  }, 30_000)

  it('rejects an explicit source list with a missing required file', () => {
    const fixture = makePackFixture()
    writeFixture(join(fixture.root, 'artifacts/release-sources.json'), JSON.stringify({ files: ['artifacts/missing.json'] }))

    expect(() => runPack(fixture, ['--source-list', 'artifacts/release-sources.json'])).toThrow(/required evidence file is missing/i)
  })

  it.each([
    '.env',
    'auth.json',
    'tokens/session.json',
    '.acps-cli/tokens/session.json',
    'certs/server.pem',
    'keyfiles/private.pem',
    'code/yanban-registry/config.json',
  ])('rejects credential-shaped files in an explicit source list: %s', rel => {
    const fixture = makePackFixture()
    writeFixture(join(fixture.root, rel), 'DO_NOT_PACKAGE=true\n')
    writeFixture(join(fixture.root, 'artifacts/release-sources.json'), JSON.stringify({ files: [rel] }))

    expect(() => runPack(fixture, ['--source-list', 'artifacts/release-sources.json'])).toThrow(/credential-shaped evidence path/i)
  })

  it('rejects a credential-shaped source-list path before reading it', () => {
    const fixture = makePackFixture()
    writeFixture(join(fixture.root, 'auth.json'), '{"files":[]}\n')

    expect(() => runPack(fixture, ['--source-list', 'auth.json'])).toThrow(/credential-shaped evidence path/i)
  })

  it('rejects credential-shaped automatic transparency evidence', () => {
    const fixture = makePackFixture()
    const forbidden = 'artifacts/auth.json'
    writeFixture(join(fixture.root, forbidden), '{"secret":"DO_NOT_PACKAGE"}\n')
    writeFixture(join(fixture.root, 'src/demo/transparency.json'), JSON.stringify({
      fillRateTable: [{ evidencePath: forbidden }],
    }))

    expect(() => runPack(fixture)).toThrow(/credential-shaped evidence path/i)
  })

  it('excludes staging residue when the pack is rerun in the same second', () => {
    const fixture = makePackFixture()
    runPack(fixture)
    const residue = join(fixture.stage, 'artifacts/stale-run/leftover.json')
    writeFixture(residue, 'synthetic stale residue\n')

    runPack(fixture)

    const unpacked = unpackZip(fixture)
    expect(listFiles(unpacked)).toEqual([...requiredFiles, 'contents.json', 'manifest.sha256'].sort())
    const contents = JSON.parse(readFileSync(join(unpacked, 'contents.json'), 'utf8'))
    expect(contents.files).toEqual([...requiredFiles].sort())
    expect(contents.files).not.toContain('artifacts/stale-run/leftover.json')
    const expectedManifest = [...requiredFiles].sort().concat('contents.json').map(rel =>
      `${createHash('sha256').update(readFileSync(join(unpacked, rel))).digest('hex')}  ${rel}`,
    ).join('\n') + '\n'
    expect(readFileSync(join(unpacked, 'manifest.sha256'), 'utf8')).toBe(expectedManifest)
  }, 30_000)
})
