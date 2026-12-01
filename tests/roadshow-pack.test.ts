import { createHash } from 'node:crypto'
import { existsSync, mkdirSync, mkdtempSync, readFileSync, renameSync, rmSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { afterEach, describe, expect, it } from 'vitest'
import { buildRoadshowPack } from '../dev/roadshow-pack.mjs'

const created: string[] = []
const sha256 = (bytes: Uint8Array) => createHash('sha256').update(bytes).digest('hex')

function fixture() {
  const root = mkdtempSync(join(tmpdir(), 'yanban-roadshow-'))
  created.push(root)
  mkdirSync(join(root, 'dist', 'assets'), { recursive: true })
  mkdirSync(join(root, 'dev'), { recursive: true })
  mkdirSync(join(root, 'functions'), { recursive: true })
  writeFileSync(join(root, 'dist', 'index.html'), '<html>published build</html>\n')
  writeFileSync(join(root, 'dist', 'assets', 'index-test.js'), 'console.log("release")\n')
  const records = ['index.html', 'assets/index-test.js'].map(path => {
    const bytes = readFileSync(join(root, 'dist', path))
    return { path, bytes: bytes.length, sha256: sha256(bytes), gzipBytes: bytes.length }
  })
  writeFileSync(join(root, 'dev', 'server.mjs'), readFileSync(new URL('../dev/server.mjs', import.meta.url)))
  writeFileSync(join(root, 'functions', 'index.ts'), 'export default () => new Response("ok")\n')
  writeFileSync(join(root, 'package.json'), JSON.stringify({ name: 'roadshow-fixture', type: 'module' }))
  const fingerprintPath = join(root, 'release-fingerprint.json')
  const publishPath = join(root, 'publish-status.json')
  const dist = records
  const entrySha256 = dist[1].sha256
  const fingerprint = {
    status: 'PASS', version: '0.2.1-roadshow', entry: '/assets/index-test.js', actionId: 'action-1',
    entrySha256, allAssetsMatch: true, distGate: { ok: true, files: dist },
  }
  const publish = {
    status: 'PASS', published: true, appVersion: '0.2.1-roadshow', entry: '/assets/index-test.js',
    entrySha256, entryBytes: dist[1].bytes, actionId: 'action-1',
  }
  writeFileSync(fingerprintPath, JSON.stringify(fingerprint))
  writeFileSync(publishPath, JSON.stringify(publish))
  return { root, dist, fingerprint, publish, fingerprintPath, publishPath }
}

afterEach(() => {
  for (const dir of created.splice(0)) rmSync(dir, { recursive: true, force: true })
})

describe('roadshow offline pack', () => {
  it('refuses a dist that does not match the published manifest before creating output', () => {
    const f = fixture()
    const out = join(f.root, 'pack')
    f.fingerprint.distGate.files[0].sha256 = 'c'.repeat(64)
    expect(() => buildRoadshowPack({
      rootDir: f.root, distDir: join(f.root, 'dist'), outDir: out, stamp: '20261124T000000Z',
      fingerprint: f.fingerprint, publish: f.publish,
      fingerprintPath: f.fingerprintPath, publishPath: f.publishPath,
    })).toThrow(/dist.*published|published.*dist/i)
    expect(existsSync(out)).toBe(false)
  })

  it('requires both published release inputs', () => {
    const f = fixture()
    expect(() => buildRoadshowPack({
      rootDir: f.root, distDir: join(f.root, 'dist'), outDir: join(f.root, 'pack'), stamp: '20261124T000000Z',
    })).toThrow(/fingerprint|publish/i)
    expect(existsSync(join(f.root, 'pack'))).toBe(false)
  })

  it('requires an explicit distDir', () => {
    const f = fixture()
    expect(() => buildRoadshowPack({
      rootDir: f.root, outDir: join(f.root, 'pack'), stamp: '20261124T000000Z',
      fingerprint: f.fingerprint, publish: f.publish,
      fingerprintPath: f.fingerprintPath, publishPath: f.publishPath,
    } as unknown as Parameters<typeof buildRoadshowPack>[0])).toThrow(/distDir|dist/i)
    expect(existsSync(join(f.root, 'pack'))).toBe(false)
  })

  it('records the exact release identity and separates current function sources from the deployed snapshot', () => {
    const f = fixture()
    const out = join(f.root, 'pack')
    const result = buildRoadshowPack({
      rootDir: f.root, distDir: join(f.root, 'dist'), outDir: out, stamp: '20261124T000000Z',
      fingerprint: f.fingerprint, publish: f.publish,
      fingerprintPath: f.fingerprintPath, publishPath: f.publishPath,
    })
    const identity = JSON.parse(readFileSync(join(out, 'release-identity.json'), 'utf8'))
    expect(identity).toMatchObject({
      appVersion: '0.2.1-roadshow', entry: '/assets/index-test.js',
      entrySha256: f.dist[1].sha256, distMatchesPublished: true,
      functionsSourceScope: 'current_worktree_at_pack_generation',
      functionsMatchesPublishedSnapshot: false,
    })
    expect(identity.fingerprintSha256).toBe(sha256(readFileSync(f.fingerprintPath)))
    expect(identity.publishStatusSha256).toBe(sha256(readFileSync(f.publishPath)))
  })

  it('freezes an explicit published dist without reading a rebuilt worktree dist', () => {
    const f = fixture()
    const frozenDist = join(f.root, 'published-dist')
    renameSync(join(f.root, 'dist'), frozenDist)
    mkdirSync(join(f.root, 'dist', 'assets'), { recursive: true })
    writeFileSync(join(f.root, 'dist', 'index.html'), '<html>new candidate</html>\n')
    writeFileSync(join(f.root, 'dist', 'assets', 'index-test.js'), 'console.log("candidate")\n')
    const out = join(f.root, 'pack')
    buildRoadshowPack({
      rootDir: f.root, outDir: out, stamp: '20261124T000000Z', distDir: frozenDist,
      fingerprint: f.fingerprint, publish: f.publish,
      fingerprintPath: f.fingerprintPath, publishPath: f.publishPath,
    })
    expect(readFileSync(join(out, 'dist', 'assets', 'index-test.js'), 'utf8')).toBe('console.log("release")\n')
    expect(readFileSync(join(out, 'dist', 'index.html'), 'utf8')).toBe('<html>published build</html>\n')
  })

  it('uses a verified publish-time Function snapshot instead of the current worktree', () => {
    const f = fixture()
    const snapshotDir = join(f.root, 'source-snapshot')
    mkdirSync(join(snapshotDir, 'functions'), { recursive: true })
    writeFileSync(join(snapshotDir, 'functions', 'index.ts'), 'export default () => new Response("published")\n')
    const snapshotPath = join(snapshotDir, 'publish-source-snapshot.json')
    const bytes = readFileSync(join(snapshotDir, 'functions', 'index.ts'))
    writeFileSync(snapshotPath, JSON.stringify({
      status: 'PASS', phase: 'captured_before_prepare', actionId: 'action-1',
      files: [{ path: 'functions/index.ts', bytes: bytes.length, sha256: sha256(bytes) }],
    }))
    const out = join(f.root, 'pack')
    buildRoadshowPack({
      rootDir: f.root, distDir: join(f.root, 'dist'), outDir: out, stamp: '20261125T000000Z',
      fingerprint: f.fingerprint, publish: f.publish,
      fingerprintPath: f.fingerprintPath, publishPath: f.publishPath,
      functionsSourceDir: join(snapshotDir, 'functions'), sourceSnapshotPath: snapshotPath,
    })
    const identity = JSON.parse(readFileSync(join(out, 'release-identity.json'), 'utf8'))
    expect(identity).toMatchObject({
      functionsSourceScope: 'publish_time_source_snapshot',
      functionsMatchesPublishedSnapshot: true,
      sourceSnapshotSha256: sha256(readFileSync(snapshotPath)),
    })
    expect(readFileSync(join(out, 'functions', 'index.ts'), 'utf8')).toContain('published')
    expect(readFileSync(join(out, 'README.md'), 'utf8')).toContain('发布前源码快照')
  })

  it('refuses a Function snapshot bound to another release before creating output', () => {
    const f = fixture()
    const snapshotDir = join(f.root, 'source-snapshot')
    mkdirSync(join(snapshotDir, 'functions'), { recursive: true })
    writeFileSync(join(snapshotDir, 'functions', 'index.ts'), 'export default () => new Response("wrong release")\n')
    const snapshotPath = join(snapshotDir, 'publish-source-snapshot.json')
    writeFileSync(snapshotPath, JSON.stringify({ status: 'PASS', phase: 'captured_before_prepare', actionId: 'other-action', files: [] }))
    const out = join(f.root, 'pack')
    expect(() => buildRoadshowPack({
      rootDir: f.root, distDir: join(f.root, 'dist'), outDir: out, stamp: '20261125T000000Z',
      fingerprint: f.fingerprint, publish: f.publish,
      fingerprintPath: f.fingerprintPath, publishPath: f.publishPath,
      functionsSourceDir: join(snapshotDir, 'functions'), sourceSnapshotPath: snapshotPath,
    })).toThrow(/snapshot.*action|action.*snapshot/i)
    expect(existsSync(out)).toBe(false)
  })

  it('refuses Function bytes that differ from the passing publish-time snapshot before creating output', () => {
    const f = fixture()
    const snapshotDir = join(f.root, 'source-snapshot')
    mkdirSync(join(snapshotDir, 'functions'), { recursive: true })
    const published = Buffer.from('export default () => new Response("published")\n')
    writeFileSync(join(snapshotDir, 'functions', 'index.ts'), published)
    const snapshotPath = join(snapshotDir, 'publish-source-snapshot.json')
    writeFileSync(snapshotPath, JSON.stringify({
      status: 'PASS', phase: 'captured_before_prepare', actionId: 'action-1',
      files: [{ path: 'functions/index.ts', bytes: published.length, sha256: sha256(published) }],
    }))
    writeFileSync(join(snapshotDir, 'functions', 'index.ts'), 'export default () => new Response("tampered")\n')
    const out = join(f.root, 'pack')
    expect(() => buildRoadshowPack({
      rootDir: f.root, distDir: join(f.root, 'dist'), outDir: out, stamp: '20261125T000000Z',
      fingerprint: f.fingerprint, publish: f.publish,
      fingerprintPath: f.fingerprintPath, publishPath: f.publishPath,
      functionsSourceDir: join(snapshotDir, 'functions'), sourceSnapshotPath: snapshotPath,
    })).toThrow(/Function source snapshot sha256\/bytes mismatch: index\.ts/)
    expect(existsSync(out)).toBe(false)
  })

  it('uses distinct configurable local ports and never defaults to 8080', () => {
    const f = fixture()
    const out = join(f.root, 'pack')
    const result = buildRoadshowPack({
      rootDir: f.root, distDir: join(f.root, 'dist'), outDir: out, stamp: '20261124T000000Z',
      fingerprint: f.fingerprint, publish: f.publish,
      fingerprintPath: f.fingerprintPath, publishPath: f.publishPath,
    })
    const serve = readFileSync(join(out, 'serve.mjs'), 'utf8')
    const server = readFileSync(join(out, 'dev', 'server.mjs'), 'utf8')
    const readme = readFileSync(join(out, 'README.md'), 'utf8')
    expect(serve).toContain('process.env.ROADSHOW_FUNCTION_PORT || 18081')
    expect(serve).toContain('port: functionPort')
    expect(serve).toContain('process.env.PORT || 18080')
    expect(serve).not.toContain('port: 8000')
    expect(serve).not.toMatch(/\|\|\s*8080\b/)
    expect(server).toContain('process.env.FUNCTION_PORT || 18081')
    expect(readme).toContain('18080')
    expect(readme).toContain('18081')
    expect(readme).toContain('不是发布时 Function 源码快照')
    expect(result.fileCount).toBeGreaterThan(0)
  })
})
