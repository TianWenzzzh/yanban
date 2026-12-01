import { afterEach, describe, expect, it } from 'vitest'
import { createHash } from 'node:crypto'
import { execFileSync } from 'node:child_process'
import { existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'
// @ts-ignore -- dev scripts are plain Node ESM modules
import { applyVisualSignoff } from '../dev/apply-visual-signoff.mjs'

type Verdict = 'pass' | 'issue' | 'skip' | 'pending'
type Frame = { id: string; file: string; bytes: number; sha256: string }
type Fixture = ReturnType<typeof makeFixture>

const tempDirs: string[] = []
const sha256 = (bytes: Buffer | string) => createHash('sha256').update(bytes).digest('hex')

function makeFrame(id: string, file: string, bytes: Buffer): Frame {
  return { id, file, bytes: bytes.length, sha256: sha256(bytes) }
}

function makeFixture() {
  const root = mkdtempSync(join(tmpdir(), 'studyhack-signoff-'))
  tempDirs.push(root)
  const captureDir = join(root, 'artifacts/run/capture')
  const acceptanceDir = join(root, 'artifacts/cloud/acceptance')
  const postDir = join(root, 'public/shots')
  const reviewDir = join(root, 'artifacts/review-src')
  for (const dir of [captureDir, acceptanceDir, postDir]) mkdirSync(dir, { recursive: true })

  const captureBytes = Buffer.from('synthetic-capture')
  const acceptanceBytes = Buffer.from('synthetic-acceptance')
  const postBytes = Buffer.from('synthetic-post')
  writeFileSync(join(captureDir, '01-library.png'), captureBytes)
  writeFileSync(join(acceptanceDir, '20-acceptance.png'), acceptanceBytes)
  writeFileSync(join(postDir, 'post-01.png'), postBytes)
  const frames = [
    makeFrame('acceptance/20-acceptance.png', '20-acceptance.png', acceptanceBytes),
    makeFrame('capture/01-library.png', '01-library.png', captureBytes),
    makeFrame('post/post-01.png', 'post-01.png', postBytes),
  ]
  for (const [dir, file, bytes] of [
    [join(reviewDir, 'acceptance'), '20-acceptance.png', acceptanceBytes],
    [join(reviewDir, 'capture'), '01-library.png', captureBytes],
    [join(reviewDir, 'post'), 'post-01.png', postBytes],
  ] as const) {
    mkdirSync(dir, { recursive: true })
    writeFileSync(join(dir, file), bytes)
  }
  const index = {
    title: 'StudyHack 目视签收',
    source: 'artifacts/review-src',
    generatedAt: '2026-11-23T16:00:00.000Z',
    frameCount: frames.length,
    humanVerdict: 'pending_user_signoff',
    frames,
  }
  const signoff = {
    title: index.title,
    source: index.source,
    exportedAt: '2026-11-23T17:00:00.000Z',
    items: frames.map(({ id, bytes, sha256 }) => ({ id, bytes, sha256, verdict: 'pass' as Verdict, note: '' })),
  }
  const freeze: {
    version: string
    gates: {
      verifyManifest: string
      cloudAcceptance: string
      visualSignoff?: { humanVerdict: string; counts: Record<Verdict, number>; total: number }
    }
    untouched: { keep: boolean }
    knownLimits: string[]
    artifactStatus?: string
  } = {
    version: '0.2.1-roadshow',
    gates: {
      verifyManifest: 'artifacts/run/verify.json',
      cloudAcceptance: 'artifacts/cloud/acceptance/acceptance-summary.json',
    },
    untouched: { keep: true },
    knownLimits: ['Human per-frame visual sign-off is pending or was not supplied.'],
  }
  const verify = { e2e: { outputDir: join(root, 'artifacts/run') } }
  const paths = {
    freeze: join(root, 'artifacts/freeze.json'),
    index: join(root, 'artifacts/signoff-index.json'),
    signoff: join(root, 'artifacts/signoff-export.json'),
    out: join(root, 'artifacts/freeze-signed.json'),
  }
  const writeJson = (path: string, value: unknown) => {
    mkdirSync(dirname(path), { recursive: true })
    writeFileSync(path, JSON.stringify(value, null, 2))
  }
  writeJson(paths.freeze, freeze)
  writeJson(paths.index, index)
  writeJson(paths.signoff, signoff)
  writeJson(join(root, 'artifacts/run/verify.json'), verify)
  writeJson(join(root, 'artifacts/cloud/acceptance/acceptance-summary.json'), {
    status: 'pass',
    screenshots: ['20-acceptance.png'],
  })
  return { root, captureDir, acceptanceDir, postDir, reviewDir, frames, index, signoff, freeze, verify, paths, writeJson }
}

function apply(f: Fixture) {
  return applyVisualSignoff({
    rootDir: f.root,
    freezePath: f.paths.freeze,
    indexPath: f.paths.index,
    signoffPath: f.paths.signoff,
    outPath: f.paths.out,
  })
}

function expectRejected(f: Fixture, pattern: RegExp) {
  expect(() => apply(f)).toThrow(pattern)
  expect(existsSync(f.paths.out)).toBe(false)
}

afterEach(() => {
  for (const dir of tempDirs.splice(0)) rmSync(dir, { recursive: true, force: true })
})

describe('visual signoff write-back', () => {
  it('namespaces saved verdicts by the complete frame hash set', () => {
    const f = makeFixture()
    const out = join(f.root, 'artifacts/sheet')
    const script = fileURLToPath(new URL('../dev/visual-signoff.mjs', import.meta.url))
    execFileSync(process.execPath, [script, f.reviewDir, '--out', out], { cwd: f.root, encoding: 'utf8' })
    const index = JSON.parse(readFileSync(join(out, 'signoff-index.json'), 'utf8'))
    const expectedSetHash = sha256(f.frames.map(frame => `${frame.id} ${frame.sha256}`).join('\n'))
    expect(index.frameSetSha256).toBe(expectedSetHash)
    expect(index.storageKey).toBe(`yanban-visual-signoff-v2:${expectedSetHash}`)
    const html = readFileSync(join(out, 'signoff.html'), 'utf8')
    expect(html).toContain(JSON.stringify(index.storageKey))
    expect(html).toContain('value.sha256 === it.sha256')
    expect(html).toContain('frameSetSha256')
  })

  it('uses the declared acceptance screenshots and ignores nested public freeze copies', () => {
    const f = makeFixture()
    const nested = join(f.acceptanceDir, 'published-dist-freeze/dist/og.png')
    mkdirSync(dirname(nested), { recursive: true })
    writeFileSync(nested, Buffer.from('nested-public-freeze-copy'))
    f.writeJson(join(f.acceptanceDir, 'acceptance-summary.json'), {
      status: 'pass',
      screenshots: ['20-acceptance.png'],
    })

    const result = apply(f)

    expect(result.gate.humanVerdict).toBe('approved')
    expect(result.gate.counts.pass).toBe(3)
  })

  it('accepts absolute declared paths that resolve to acceptance top-level files', () => {
    const f = makeFixture()
    const screenshot = join(f.acceptanceDir, '20-acceptance.png')
    f.writeJson(join(f.acceptanceDir, 'acceptance-summary.json'), {
      status: 'pass',
      screenshots: [screenshot],
    })

    expect(apply(f).gate.counts.pass).toBe(3)
  })

  it('rejects a declared acceptance path outside its top-level directory', () => {
    const f = makeFixture()
    const screenshot = join(f.root, 'artifacts/run/capture/01-library.png')
    f.writeJson(join(f.acceptanceDir, 'acceptance-summary.json'), {
      status: 'pass',
      screenshots: [screenshot],
    })
    expectRejected(f, /top-level|outside|acceptance/i)
  })

  it('rejects an undeclared top-level acceptance screenshot', () => {
    const f = makeFixture()
    writeFileSync(join(f.acceptanceDir, '21-undeclared.png'), Buffer.from('undeclared-acceptance'))
    f.writeJson(join(f.acceptanceDir, 'acceptance-summary.json'), {
      status: 'pass',
      screenshots: ['20-acceptance.png'],
    })
    expectRejected(f, /acceptance authoritative source/i)
  })

  it('keeps the signed copy limitation aligned with the actual verdict', () => {
    const f = makeFixture()
    const result = apply(f)
    const output = JSON.parse(readFileSync(f.paths.out, 'utf8'))
    expect(result.gate.humanVerdict).toBe('approved')
    expect(output.knownLimits[0]).toContain('approved 3/3 frames')
    expect(output.knownLimits[0]).not.toContain('pending or was not supplied')
  })

  it('preserves unrelated limitations when applying a signed verdict', () => {
    const f = makeFixture()
    f.freeze.knownLimits = [
      'The sourceTree digest identifies the current worktree only.',
      'Human per-frame visual sign-off is pending or was not supplied.',
      'Human narrated roadshow timing is not measured by machine.',
    ]
    f.freeze.artifactStatus = 'pending_user_visual_signoff'
    f.writeJson(f.paths.freeze, f.freeze)
    apply(f)
    const output = JSON.parse(readFileSync(f.paths.out, 'utf8'))
    expect(output.artifactStatus).toBe('human_visual_signoff_approved')
    expect(output.knownLimits).toEqual([
      'The sourceTree digest identifies the current worktree only.',
      expect.stringContaining('approved 3/3 frames'),
      'Human narrated roadshow timing is not measured by machine.',
    ])
  })

  it('accepts index file paths that already include their source group', () => {
    const f = makeFixture()
    f.index.frames = f.index.frames.map(frame => ({ ...frame, file: frame.id }))
    f.writeJson(f.paths.index, f.index)
    expect(apply(f).gate.counts.pass).toBe(3)
  })

  it('approves a complete synthetic all-pass review and updates the signoff gate and limitation', () => {
    const f = makeFixture()
    const before = readFileSync(f.paths.freeze, 'utf8')
    const result = apply(f)
    const output = JSON.parse(readFileSync(f.paths.out, 'utf8'))
    expect(result.gate.humanVerdict).toBe('approved')
    expect(result.gate.counts).toEqual({ pass: 3, issue: 0, skip: 0, pending: 0 })
    expect(output).toEqual({
      ...f.freeze,
      artifactStatus: 'human_visual_signoff_approved',
      gates: { ...f.freeze.gates, visualSignoff: result.gate },
      knownLimits: [expect.stringContaining('approved 3/3 frames')],
    })
    expect(readFileSync(f.paths.freeze, 'utf8')).toBe(before)
  })

  it.each([
    ['issue', 'issues_found'],
    ['pending', 'pending'],
    ['skip', 'pending'],
  ] as const)('maps %s frames to %s', (verdict, expected) => {
    const f = makeFixture()
    f.signoff.items = f.signoff.items.map(item => ({ ...item, verdict }))
    f.writeJson(f.paths.signoff, f.signoff)
    expect(apply(f).gate.humanVerdict).toBe(expected)
  })

  it('lets issue outrank pending and never hides issue frames', () => {
    const f = makeFixture()
    f.signoff.items[0].verdict = 'issue'
    f.signoff.items[1].verdict = 'pending'
    f.signoff.items[0].note = 'synthetic problem page'
    f.writeJson(f.paths.signoff, f.signoff)
    const gate = apply(f).gate
    expect(gate.humanVerdict).toBe('issues_found')
    expect(gate.issueFrames).toEqual(['acceptance/20-acceptance.png'])
    expect(gate.pendingFrames).toEqual(['capture/01-library.png'])
  })

  it('rejects a missing reviewed frame', () => {
    const f = makeFixture()
    f.signoff.items.pop()
    f.writeJson(f.paths.signoff, f.signoff)
    expectRejected(f, /count|frame/i)
  })

  it('rejects duplicate item ids', () => {
    const f = makeFixture()
    f.signoff.items[1].id = f.signoff.items[0].id
    f.writeJson(f.paths.signoff, f.signoff)
    expectRejected(f, /duplicate/i)
  })

  it('rejects an index sha mismatch and a signoff sha mismatch', () => {
    const f = makeFixture()
    f.index.frames[0].sha256 = '0'.repeat(64)
    f.writeJson(f.paths.index, f.index)
    expectRejected(f, /index.*sha|sha.*index/i)

    const g = makeFixture()
    g.signoff.items[0].sha256 = '0'.repeat(64)
    g.writeJson(g.paths.signoff, g.signoff)
    expectRejected(g, /sha256/i)
  })

  it('rejects a modified authoritative image', () => {
    const f = makeFixture()
    writeFileSync(join(f.captureDir, '01-library.png'), 'tampered')
    expectRejected(f, /sha256|capture/i)
  })

  it('rejects a wrong-round capture set even when its index is internally consistent', () => {
    const f = makeFixture()
    const nextRound = Buffer.from('next-round-capture')
    writeFileSync(join(f.reviewDir, 'capture/01-library.png'), nextRound)
    const frame = f.index.frames.find(frame => frame.id.startsWith('capture/'))!
    frame.bytes = nextRound.length
    frame.sha256 = sha256(nextRound)
    const item = f.signoff.items.find(item => item.id === frame.id)!
    item.bytes = nextRound.length
    item.sha256 = sha256(nextRound)
    f.writeJson(f.paths.index, f.index)
    f.writeJson(f.paths.signoff, f.signoff)
    expectRejected(f, /capture authoritative source/i)
  })

  it('uses an explicit published post source instead of drifted working-tree shots', () => {
    const f = makeFixture()
    const publishedPostDir = join(f.root, 'artifacts/public-snapshot/dist/shots')
    mkdirSync(publishedPostDir, { recursive: true })
    writeFileSync(join(publishedPostDir, 'post-01.png'), 'synthetic-post')
    writeFileSync(join(f.postDir, 'post-01.png'), 'drifted-working-tree-shot')

    const result = applyVisualSignoff({
      rootDir: f.root,
      freezePath: f.paths.freeze,
      indexPath: f.paths.index,
      signoffPath: f.paths.signoff,
      outPath: f.paths.out,
      postSource: publishedPostDir,
    })

    expect(result.gate.humanVerdict).toBe('approved')
    expect(result.gate.authoritativeSources.post.replace(/\\/g, '/')).toBe('artifacts/public-snapshot/dist/shots')
  })

  it('rejects a wrong-round explicit published post source', () => {
    const f = makeFixture()
    const publishedPostDir = join(f.root, 'artifacts/public-snapshot/dist/shots')
    mkdirSync(publishedPostDir, { recursive: true })
    writeFileSync(join(publishedPostDir, 'post-01.png'), 'wrong-round-post')

    expect(() => applyVisualSignoff({
      rootDir: f.root,
      freezePath: f.paths.freeze,
      indexPath: f.paths.index,
      signoffPath: f.paths.signoff,
      outPath: f.paths.out,
      postSource: publishedPostDir,
    })).toThrow(/post.*sha256|sha256.*post/i)
    expect(existsSync(f.paths.out)).toBe(false)
  })

  it('rejects a wrong-round post set', () => {
    const f = makeFixture()
    writeFileSync(join(f.postDir, 'post-02.png'), 'next-round-shot')
    expectRejected(f, /post.*(complete|set|count)|complete.*post/i)
  })

  it('rejects an acceptance image that is not in the authoritative cloud directory', () => {
    const f = makeFixture()
    f.index.frames[0].file = '../run/capture/01-library.png'
    f.writeJson(f.paths.index, f.index)
    f.writeJson(f.paths.signoff, f.signoff)
    expectRejected(f, /outside|acceptance|path/i)
  })

  it('rejects unknown verdicts', () => {
    const f = makeFixture()
    f.signoff.items[0].verdict = 'approved' as Verdict
    f.writeJson(f.paths.signoff, f.signoff)
    expectRejected(f, /verdict/i)
  })

  it('rejects an incomplete review source set', () => {
    const f = makeFixture()
    f.index.frames = f.index.frames.filter(frame => !frame.id.startsWith('acceptance/'))
    f.index.frameCount = f.index.frames.length
    f.signoff.items = f.signoff.items.filter(item => !item.id.startsWith('acceptance/'))
    rmSync(join(f.reviewDir, 'acceptance/20-acceptance.png'))
    f.writeJson(f.paths.index, f.index)
    f.writeJson(f.paths.signoff, f.signoff)
    expectRejected(f, /complete|set|count|acceptance/i)
  })

  it('never approves a mixed pass and skip review', () => {
    const f = makeFixture()
    f.signoff.items[0].verdict = 'skip'
    f.writeJson(f.paths.signoff, f.signoff)
    const gate = apply(f).gate
    expect(gate.humanVerdict).toBe('pending')
    expect(gate.pendingFrames).toContain('acceptance/20-acceptance.png')
  })

  it('rejects a reused export with the wrong title or source', () => {
    const f = makeFixture()
    f.signoff.title = 'another review'
    f.writeJson(f.paths.signoff, f.signoff)
    expectRejected(f, /title|source/i)

    const g = makeFixture()
    g.signoff.source = 'another/signoff.html'
    g.writeJson(g.paths.signoff, g.signoff)
    expectRejected(g, /title|source/i)
  })

  it('rejects an inconsistent frameCount', () => {
    const f = makeFixture()
    f.index.frameCount = 99
    f.writeJson(f.paths.index, f.index)
    expectRejected(f, /frameCount|count/i)
  })

  it('maps a newly found issue over an older approved artifact status', () => {
    const f = makeFixture()
    f.freeze.artifactStatus = 'human_visual_signoff_approved'
    f.freeze.gates.visualSignoff = { humanVerdict: 'approved', counts: { pass: 3, issue: 0, skip: 0, pending: 0 }, total: 3 }
    f.signoff.items[0].verdict = 'issue'
    f.signoff.items[0].note = 'new issue found after an older approval'
    f.writeJson(f.paths.freeze, f.freeze)
    f.writeJson(f.paths.signoff, f.signoff)
    const result = apply(f)
    const output = JSON.parse(readFileSync(f.paths.out, 'utf8'))
    expect(result.gate.humanVerdict).toBe('issues_found')
    expect(output.artifactStatus).toBe('human_visual_signoff_issues_found')
  })

  it('refuses to overwrite an existing signed manifest', () => {
    const f = makeFixture()
    apply(f)
    const before = readFileSync(f.paths.out, 'utf8')
    expect(() => apply(f)).toThrow(/exist|overwrite/i)
    expect(readFileSync(f.paths.out, 'utf8')).toBe(before)
  })
})
