export function reconcileReleaseIdentity({ dist, fingerprint, publish }) {
  if (publish?.status !== 'PASS' || publish.published !== true) {
    throw new Error('publish receipt must have PASS status and published=true')
  }
  if (fingerprint?.status !== 'PASS' || fingerprint.allAssetsMatch !== true || fingerprint.distGate?.ok !== true) {
    throw new Error('release fingerprint must be PASS with matching assets and a passing dist gate')
  }
  if (publish.appVersion !== fingerprint.version) throw new Error('publish receipt and release fingerprint versions differ')
  if (publish.entry !== fingerprint.entry || publish.entrySha256 !== fingerprint.entrySha256) {
    throw new Error('publish receipt entry does not match the release fingerprint')
  }
  const publishedFiles = fingerprint.distGate.files
  if (!Array.isArray(dist) || !Array.isArray(publishedFiles) || dist.length !== publishedFiles.length) {
    throw new Error('current dist file count does not match the published dist')
  }
  const normalize = files => [...files].sort((a, b) => a.path.localeCompare(b.path))
    .map(({ path, bytes, sha256 }) => ({ path, bytes, sha256 }))
  if (JSON.stringify(normalize(dist)) !== JSON.stringify(normalize(publishedFiles))) {
    throw new Error('current dist does not match the published dist manifest')
  }
  const entry = dist.find(file => `/${file.path}` === publish.entry)
  if (!entry || entry.sha256 !== publish.entrySha256 || entry.bytes !== publish.entryBytes) {
    throw new Error('current dist entry does not match the publish receipt')
  }
  return {
    status: 'PASS',
    appVersion: publish.appVersion,
    publicUrl: publish.publicUrl,
    actionId: publish.actionId,
    publishOperationId: publish.publishOperationId,
    entry: publish.entry,
    entrySha256: publish.entrySha256,
    entryBytes: publish.entryBytes,
    distMatchesPublished: true,
    publishedFileCount: publishedFiles.length,
  }
}
