import { spawnSync } from 'node:child_process'
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { fileURLToPath } from 'node:url'
import { afterEach, describe, expect, it } from 'vitest'

const root = fileURLToPath(new URL('..', import.meta.url))
const temporaryDirs: string[] = []

afterEach(() => {
  for (const dir of temporaryDirs.splice(0)) rmSync(dir, { recursive: true, force: true })
})

describe('freeze manifest dist input', () => {
  const publishedDist = 'artifacts/cloud/20261123T203930Z-published-dist-freeze/dist'
  const releaseFingerprint = 'artifacts/20261123T193800Z-release-final/release-fingerprint.json'
  const publishStatus = 'artifacts/20261123T193800Z-release-final/publish-status.json'

  it('reconciles an explicit published dist while keeping visual signoff blocking', () => {
    const out = mkdtempSync(join(tmpdir(), 'studyhack-freeze-'))
    temporaryDirs.push(out)
    const result = spawnSync(process.execPath, [
      'dev/freeze-manifest.mjs',
      '--dist', publishedDist,
      '--release-fingerprint', releaseFingerprint,
      '--publish-status', publishStatus,
      '--out', out,
    ], { cwd: root, encoding: 'utf8' })

    expect(result.status, result.stderr).toBe(1)
    expect(result.stdout).toContain('PUBLICATION=PASS')
    expect(result.stdout).toContain('DIST_MATCH=true')
    expect(result.stdout).toContain('ARTIFACT_STATUS=pending_user_visual_signoff')
    expect(result.stdout).toContain('FREEZE_READY=BLOCKED')
    const manifest = JSON.parse(readFileSync(join(out, 'freeze-manifest.json'), 'utf8'))
    expect(manifest.publication.entry).toBe('/assets/index-5Dhr6E_9.js')
    expect(manifest.publication.distMatchesPublished).toBe(true)
    expect(manifest.budget.entryAsset).toBe('assets/index-5Dhr6E_9.js')
    expect(manifest.budget.entryAssetGzipBytes).toBe(manifest.budget.initialJsGzipBytes)
    expect(manifest.artifactStatus).toBe('pending_user_visual_signoff')
  })

  it('binds a passing pre-prepare source snapshot to the published action', () => {
    const out = mkdtempSync(join(tmpdir(), 'studyhack-freeze-snapshot-'))
    temporaryDirs.push(out)
    const result = spawnSync(process.execPath, [
      'dev/freeze-manifest.mjs',
      '--dist', 'artifacts/cloud/20261125T211514Z-blank-abstract-release/candidate-dist',
      '--release-fingerprint', 'artifacts/cloud/20261125T211514Z-blank-abstract-release/release-fingerprint.json',
      '--publish-status', 'artifacts/cloud/20261125T211514Z-blank-abstract-release/publish-status.json',
      '--publish-source-snapshot', 'artifacts/cloud/20261125T211514Z-blank-abstract-release/publish-source-snapshot.json',
      '--out', out,
    ], { cwd: root, encoding: 'utf8' })

    expect(result.status, result.stderr).toBe(1)
    expect(result.stdout).toContain('PUBLICATION=PASS')
    expect(result.stdout).toContain('FREEZE_READY=BLOCKED')
    const manifest = JSON.parse(readFileSync(join(out, 'freeze-manifest.json'), 'utf8'))
    expect(manifest.publishSourceSnapshot).toMatchObject({
      status: 'PASS',
      phase: 'captured_before_prepare',
      actionId: 'b7db14da-b99d-40f1-b86f-f646c40cb5cf',
      sourceFileCount: 231,
      sourceTreeSha256: '40170c6f0cdf3375c3b10fe4f3e0817a86a8dadc97a4d42e042802ee19f1e2d6',
      matchesPublishedAction: true,
    })
    expect(manifest.sourceTree.limitation).not.toContain('was not captured')
  })

  it('refuses a source snapshot bound to another published action', () => {
    const out = mkdtempSync(join(tmpdir(), 'studyhack-freeze-snapshot-wrong-'))
    temporaryDirs.push(out)
    const result = spawnSync(process.execPath, [
      'dev/freeze-manifest.mjs',
      '--dist', 'artifacts/cloud/20261123T203930Z-published-dist-freeze/dist',
      '--release-fingerprint', 'artifacts/20261123T193800Z-release-final/release-fingerprint.json',
      '--publish-status', 'artifacts/20261123T193800Z-release-final/publish-status.json',
      '--publish-source-snapshot', 'artifacts/cloud/20261125T211514Z-blank-abstract-release/publish-source-snapshot.json',
      '--out', out,
    ], { cwd: root, encoding: 'utf8' })

    expect(result.status).toBe(1)
    expect(result.stderr).toContain('source snapshot actionId does not match the published release')
  })

  it('refuses a source snapshot that was not captured before prepare', () => {
    const out = mkdtempSync(join(tmpdir(), 'studyhack-freeze-snapshot-phase-'))
    temporaryDirs.push(out)
    const snapshotPath = join(out, 'snapshot.json')
    const snapshot = JSON.parse(readFileSync(join(root, 'artifacts/cloud/20261125T211514Z-blank-abstract-release/publish-source-snapshot.json'), 'utf8'))
    writeFileSync(snapshotPath, JSON.stringify({ ...snapshot, phase: 'captured_after_prepare' }), 'utf8')
    const result = spawnSync(process.execPath, [
      'dev/freeze-manifest.mjs',
      '--dist', 'artifacts/cloud/20261125T211514Z-blank-abstract-release/candidate-dist',
      '--release-fingerprint', 'artifacts/cloud/20261125T211514Z-blank-abstract-release/release-fingerprint.json',
      '--publish-status', 'artifacts/cloud/20261125T211514Z-blank-abstract-release/publish-status.json',
      '--publish-source-snapshot', snapshotPath,
      '--out', join(out, 'freeze'),
    ], { cwd: root, encoding: 'utf8' })

    expect(result.status).toBe(1)
    expect(result.stderr).toContain('source snapshot is not a passing pre-prepare capture')
  })

  it('refuses a source snapshot whose file manifest does not match its tree digest', () => {
    const out = mkdtempSync(join(tmpdir(), 'studyhack-freeze-snapshot-digest-'))
    temporaryDirs.push(out)
    const snapshotPath = join(out, 'snapshot.json')
    const snapshot = JSON.parse(readFileSync(join(root, 'artifacts/cloud/20261125T211514Z-blank-abstract-release/publish-source-snapshot.json'), 'utf8'))
    snapshot.files[0].sha256 = '0'.repeat(64)
    writeFileSync(snapshotPath, JSON.stringify(snapshot), 'utf8')
    const result = spawnSync(process.execPath, [
      'dev/freeze-manifest.mjs',
      '--dist', 'artifacts/cloud/20261125T211514Z-blank-abstract-release/candidate-dist',
      '--release-fingerprint', 'artifacts/cloud/20261125T211514Z-blank-abstract-release/release-fingerprint.json',
      '--publish-status', 'artifacts/cloud/20261125T211514Z-blank-abstract-release/publish-status.json',
      '--publish-source-snapshot', snapshotPath,
      '--out', join(out, 'freeze'),
    ], { cwd: root, encoding: 'utf8' })

    expect(result.status).toBe(1)
    expect(result.stderr).toContain('source snapshot file manifest does not match its source tree digest')
  })

  it('uses the current acceptance schema and does not let legacy PASS override a failed check', () => {
    const out = mkdtempSync(join(tmpdir(), 'studyhack-freeze-schema-'))
    temporaryDirs.push(out)
    const acceptancePath = join(out, 'acceptance.json')
    const acceptance = {
      pass: true,
      checks: [{ pass: true }, { pass: true }],
      consoleErrors: [],
      failedRequests: [],
    }
    const run = (name: string) => spawnSync(process.execPath, [
      'dev/freeze-manifest.mjs',
      '--dist', publishedDist,
      '--release-fingerprint', releaseFingerprint,
      '--publish-status', publishStatus,
      '--acceptance', acceptancePath,
      '--out', join(out, name),
    ], { cwd: root, encoding: 'utf8' })

    writeFileSync(acceptancePath, JSON.stringify(acceptance), 'utf8')
    const positive = run('positive')
    expect(positive.status, positive.stderr).toBe(1)
    expect(positive.stdout).toContain('ACCEPTANCE=PASS')
    const positiveManifest = JSON.parse(readFileSync(join(out, 'positive/freeze-manifest.json'), 'utf8'))
    expect(positiveManifest.gates.cloudAcceptanceSchema).toBe('current')
    expect(positiveManifest.gates.cloudAcceptanceStatus).toBe('PASS')

    writeFileSync(acceptancePath, JSON.stringify({
      ...acceptance,
      pass: false,
      status: 'PASS',
      checks: [{ pass: true }, { pass: false }],
    }), 'utf8')
    const negative = run('negative')
    expect(negative.status, negative.stderr).toBe(1)
    expect(negative.stdout).toContain('ACCEPTANCE=FAIL')
    const negativeManifest = JSON.parse(readFileSync(join(out, 'negative/freeze-manifest.json'), 'utf8'))
    expect(negativeManifest.gates.cloudAcceptanceSchema).toBe('current')
    expect(negativeManifest.gates.cloudAcceptanceStatus).toBe('FAIL')
  })
})
