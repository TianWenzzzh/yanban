import { describe, expect, it } from 'vitest'
import { reconcileReleaseIdentity } from '../dev/release-identity-core.mjs'

const dist = [
  { path: 'index.html', bytes: 10, sha256: 'a'.repeat(64) },
  { path: 'assets/index-test.js', bytes: 20, sha256: 'b'.repeat(64), gzipBytes: 8 },
]
const fingerprint = {
  status: 'PASS',
  version: '0.2.1-roadshow',
  entry: '/assets/index-test.js',
  entrySha256: 'b'.repeat(64),
  allAssetsMatch: true,
  distGate: { ok: true, files: dist },
}
const publish = {
  status: 'PASS',
  published: true,
  appVersion: '0.2.1-roadshow',
  entry: '/assets/index-test.js',
  entrySha256: 'b'.repeat(64),
  entryBytes: 20,
  actionId: 'action-1',
}

describe('published release identity', () => {
  it('accepts only a dist that matches the published asset manifest', () => {
    expect(reconcileReleaseIdentity({ dist, fingerprint, publish })).toMatchObject({
      status: 'PASS',
      appVersion: '0.2.1-roadshow',
      entry: '/assets/index-test.js',
      entrySha256: 'b'.repeat(64),
      distMatchesPublished: true,
    })
  })

  it('rejects a changed dist file even when the entry asset is unchanged', () => {
    expect(() => reconcileReleaseIdentity({
      dist: [{ ...dist[0], sha256: 'c'.repeat(64) }, dist[1]],
      fingerprint,
      publish,
    })).toThrow(/dist.*published|published.*dist/i)
  })

  it('rejects a publish receipt for another entry build', () => {
    expect(() => reconcileReleaseIdentity({
      dist,
      fingerprint,
      publish: { ...publish, entry: '/assets/index-other.js', entrySha256: 'd'.repeat(64) },
    })).toThrow(/entry|publish/i)
  })

  it('rejects an unpublished or failed receipt', () => {
    expect(() => reconcileReleaseIdentity({ dist, fingerprint, publish: { ...publish, published: false } })).toThrow(/published/i)
    expect(() => reconcileReleaseIdentity({ dist, fingerprint, publish: { ...publish, status: 'FAIL' } })).toThrow(/status/i)
  })
})
