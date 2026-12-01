import type { DistIdentityFile, PublishIdentity, ReleaseFingerprint, ReleaseIdentity } from './release-identity-core.mjs'

export type DistGate = {
  ok: boolean
  failures: string[]
  initialJsGzipBytes: number
  totalGzipBytes: number
  files: DistIdentityFile[]
}

export type RoadshowPackResult = {
  out: string
  fileCount: number
  identity: ReleaseIdentity
  distGate: DistGate
}

export function buildRoadshowPack(input: {
  rootDir: string
  distDir: string
  outDir: string
  stamp: string
  fingerprint?: ReleaseFingerprint
  publish?: PublishIdentity
  fingerprintPath?: string
  publishPath?: string
  functionsSourceDir?: string
  sourceSnapshotPath?: string
}): RoadshowPackResult
