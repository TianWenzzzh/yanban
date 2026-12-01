export type DistIdentityFile = { path: string; bytes: number; sha256: string }
export type ReleaseFingerprint = {
  status: string
  version: string
  entry: string
  entrySha256: string
  allAssetsMatch: boolean
  distGate: { ok: boolean; files: DistIdentityFile[] }
}
export type PublishIdentity = {
  status: string
  published: boolean
  appVersion: string
  entry: string
  entrySha256: string
  entryBytes: number
  publicUrl?: string
  actionId?: string
  publishOperationId?: string
}
export type ReleaseIdentity = {
  status: 'PASS'
  appVersion: string
  publicUrl?: string
  actionId?: string
  publishOperationId?: string
  entry: string
  entrySha256: string
  entryBytes: number
  distMatchesPublished: true
  publishedFileCount: number
}
export function reconcileReleaseIdentity(input: {
  dist: DistIdentityFile[]
  fingerprint: ReleaseFingerprint
  publish: PublishIdentity
}): ReleaseIdentity
