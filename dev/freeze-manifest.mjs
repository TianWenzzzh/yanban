/**
 * Freeze manifest generator: produce the byte-level identity of a frozen release.
 *
 * Writes artifacts/<stamp>-v5-freeze/{freeze-manifest.json,freeze.md} containing:
 *  - productName / APP_VERSION (read from source, never retyped)
 *  - dist file list with sha256 + bytes + gzip bytes, plus the entry-JS and total budgets
 *  - current-worktree source manifest (not a publish-time source snapshot)
 *  - git identity: HEAD, branch, dirty-file list, tags
 *  - supplied verify/cloud-acceptance readings and published-dist reconciliation
 *
 * Usage: node dev/freeze-manifest.mjs --verify <verifyManifest> --acceptance <acceptanceSummary>
 *        --release-fingerprint <releaseFingerprint> --publish-status <publishStatus>
 *        [--dist <dir> --signoff-index <index> --signoff-export <export> --post-source <dir>]
 */
import { createHash } from 'node:crypto'
import { execFileSync } from 'node:child_process'
import { existsSync, mkdirSync, readFileSync, readdirSync, statSync, writeFileSync } from 'node:fs'
import { join, relative, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import { checkDist } from '../scripts/verify-dist.mjs'
import { applyVisualSignoff } from './apply-visual-signoff.mjs'
import { reconcileReleaseIdentity } from './release-identity-core.mjs'
import { acceptanceGate, freezeGatePasses, instrumentGate } from './freeze-gate.mjs'

const root = resolve(fileURLToPath(new URL('..', import.meta.url)))
const argv = process.argv.slice(2)
const arg = (name, fallback = null) => { const i = argv.indexOf(name); return i >= 0 ? argv[i + 1] : fallback }
const verifyManifestPath = arg('--verify')
const acceptancePath = arg('--acceptance')
const signoffIndexPath = arg('--signoff-index')
const signoffExportPath = arg('--signoff-export')
const postSourcePath = arg('--post-source')
const releaseFingerprintPath = arg('--release-fingerprint')
const publishStatusPath = arg('--publish-status')
const publishSourceSnapshotPath = arg('--publish-source-snapshot')

const sha256 = buf => createHash('sha256').update(buf).digest('hex')
const readText = rel => readFileSync(resolve(root, rel), 'utf8')

function walk(dir, out = []) {
  for (const entry of readdirSync(dir, { withFileTypes: true })) {
    const full = join(dir, entry.name)
    if (entry.isDirectory()) walk(full, out)
    else out.push(full)
  }
  return out
}

const stamp = new Date().toISOString().replace(/[-:]/g, '').replace(/\.\d+Z/, 'Z')
const outDir = resolve(root, arg('--out', join('artifacts', `${stamp}-v5-freeze`)))
mkdirSync(outDir, { recursive: true })

// --- version / identity, read from source -------------------------------------------------
const fnConfig = readText('functions/config.ts')
const srcConfig = readText('src/config.ts')
const pkg = JSON.parse(readText('package.json'))
const appVersion = (/APP_VERSION\s*=\s*'([^']+)'/.exec(fnConfig) ?? [])[1]
const frontendVersion = (/APP_VERSION\s*=\s*'([^']+)'/.exec(srcConfig) ?? [])[1]
const productName = (/productName\s*=\s*'([^']+)'/.exec(srcConfig) ?? [])[1]
if (!appVersion || !frontendVersion) throw new Error('could not read APP_VERSION from source')
if (appVersion !== frontendVersion) throw new Error(`frontend/backend version mismatch: ${frontendVersion} vs ${appVersion}`)
if (appVersion !== pkg.version) throw new Error(`package.json version ${pkg.version} != APP_VERSION ${appVersion}`)

// --- dist fingerprints ---------------------------------------------------------------------
// The budget numbers come from the AUTHORITATIVE gate (scripts/verify-dist.mjs checkDist), never
// from a second implementation here: the shipped dist also carries the post screenshots, which are
// not first-screen payload, so a naive "sum every file" would invent a budget violation.
const distDir = arg('--dist') ? resolve(root, arg('--dist')) : join(root, 'dist')
const gate = checkDist(distDir)
const dist = gate.files
const entryJs = dist.find(f => /^assets\/index-[^/]+\.js$/.test(f.path)) ?? null
const allFilesGzipBytes = dist.reduce((s, f) => s + f.gzipBytes, 0)
const budget = {
  source: 'scripts/verify-dist.mjs checkDist() — single source of truth for the first-load budget',
  gateOk: gate.ok,
  gateFailures: gate.failures,
  initialJsGzipBytes: gate.initialJsGzipBytes,
  initialJsLimitBytes: 200 * 1024,
  initialJsWithinBudget: gate.initialJsGzipBytes <= 200 * 1024,
  totalGzipBytes: gate.totalGzipBytes,
  totalLimitBytes: 350 * 1024,
  totalWithinBudget: gate.totalGzipBytes <= 350 * 1024,
  entryAsset: entryJs?.path ?? null,
  entryAssetGzipBytes: entryJs?.gzipBytes ?? null,
  allShippedFilesGzipBytes: allFilesGzipBytes,
  note: 'allShippedFilesGzipBytes includes the 12 post screenshots shipped under dist/shots; those are linked from the forum post, not loaded on first screen, so they are outside the 350 KiB first-load budget.',
}

// --- current worktree manifest (not the publish-time source snapshot) ---------------------
const SOURCE_DIRS = ['functions', 'src', 'scripts', 'e2e', 'tests', 'dev', 'database', 'public']
const sourceFiles = []
for (const dir of SOURCE_DIRS) {
  const full = join(root, dir)
  if (!existsSync(full)) continue
  for (const file of walk(full).sort()) {
    const rel = relative(root, file).replace(/\\/g, '/')
    if (rel.includes('node_modules')) continue
    sourceFiles.push({ path: rel, bytes: statSync(file).size, sha256: sha256(readFileSync(file)) })
  }
}
for (const rel of ['package.json', 'package-lock.json', 'index.html', 'tsconfig.json', 'vite.config.ts']) {
  const full = join(root, rel)
  if (!existsSync(full)) continue
  sourceFiles.push({ path: rel, bytes: statSync(full).size, sha256: sha256(readFileSync(full)) })
}
sourceFiles.sort((a, b) => a.path.localeCompare(b.path))
const sourceTreeSha256 = sha256(sourceFiles.map(f => `${f.path} ${f.sha256}`).join('\n'))
let sourceTreeLimitation = 'The publish-time source-tree snapshot was not captured; the sourceTree digest identifies the current worktree only. The published dist identity is reconciled separately in publication.'

// --- git identity ---------------------------------------------------------------------------
const git = args => {
  try { return execFileSync('git', args, { cwd: root, encoding: 'utf8' }).trim() } catch { return null }
}
const dirty = (git(['status', '--porcelain']) ?? '').split('\n').filter(Boolean)
const tags = (git(['tag', '-l']) ?? '').split('\n').filter(Boolean)

// --- gate readings --------------------------------------------------------------------------
const readJson = p => { try { return JSON.parse(readFileSync(resolve(root, p), 'utf8')) } catch { return null } }
const verify = verifyManifestPath ? readJson(verifyManifestPath) : null
const acceptance = acceptancePath ? readJson(acceptancePath) : null
const acceptanceStatus = acceptanceGate(acceptance)
if (Boolean(releaseFingerprintPath) !== Boolean(publishStatusPath)) throw new Error('--release-fingerprint and --publish-status must be supplied together')
const releaseFingerprint = releaseFingerprintPath ? readJson(releaseFingerprintPath) : null
const publishStatus = publishStatusPath ? readJson(publishStatusPath) : null
const publication = releaseFingerprintPath
  ? reconcileReleaseIdentity({ dist, fingerprint: releaseFingerprint, publish: publishStatus })
  : null
if (publication && publication.appVersion !== appVersion) throw new Error('published appVersion does not match current source APP_VERSION')
let publishSourceSnapshot = null
if (publishSourceSnapshotPath) {
  if (!releaseFingerprintPath || !publishStatusPath) throw new Error('--publish-source-snapshot requires release fingerprint and publish status')
  const snapshotBytes = readFileSync(resolve(root, publishSourceSnapshotPath))
  const snapshot = JSON.parse(snapshotBytes.toString('utf8'))
  if (snapshot.status !== 'PASS' || snapshot.phase !== 'captured_before_prepare') {
    throw new Error('source snapshot is not a passing pre-prepare capture')
  }
  if (snapshot.actionId !== releaseFingerprint?.actionId || snapshot.actionId !== publishStatus?.actionId) {
    throw new Error('source snapshot actionId does not match the published release')
  }
  if (!Array.isArray(snapshot.files) || !Number.isSafeInteger(snapshot.sourceFileCount)
    || snapshot.sourceFileCount < 1 || snapshot.files.length !== snapshot.sourceFileCount
    || snapshot.files.some(file => !file || typeof file.path !== 'string' || !file.path
      || !Number.isSafeInteger(file.bytes) || file.bytes < 0
      || typeof file.sha256 !== 'string' || !/^[0-9a-f]{64}$/.test(file.sha256))
    || new Set(snapshot.files.map(file => file.path)).size !== snapshot.files.length) {
    throw new Error('source snapshot file manifest is invalid')
  }
  const snapshotTreeSha256 = sha256(snapshot.files.map(file => `${file.path} ${file.sha256}`).join('\n'))
  if (snapshotTreeSha256 !== snapshot.sourceTreeSha256) {
    throw new Error('source snapshot file manifest does not match its source tree digest')
  }
  publishSourceSnapshot = {
    path: publishSourceSnapshotPath,
    sha256: sha256(snapshotBytes),
    status: snapshot.status,
    phase: snapshot.phase,
    actionId: snapshot.actionId,
    sourceFileCount: snapshot.sourceFileCount,
    sourceTreeSha256: snapshot.sourceTreeSha256,
    matchesPublishedAction: true,
    limitation: snapshot.limitation ?? null,
  }
  sourceTreeLimitation = 'The sourceTree digest identifies the current worktree at freeze generation only. The publish-time source snapshot is recorded separately in publishSourceSnapshot; the two digests need not match because tooling changed after publication. The platform does not return deployed Function source bytes, so cloud Function byte identity remains unverified.'
}
if (Boolean(signoffIndexPath) !== Boolean(signoffExportPath)) throw new Error('--signoff-index and --signoff-export must be supplied together')
let visualGate = null

const manifest = {
  generatedAt: new Date().toISOString(),
  stamp,
  productName,
  appVersion,
  frontendVersion,
  packageVersion: pkg.version,
  artifactStatus: 'pending_user_visual_signoff',
  publication: publication ? {
    ...publication,
    receipt: publishStatusPath,
    receiptSha256: sha256(readFileSync(resolve(root, publishStatusPath))),
    releaseFingerprint: releaseFingerprintPath,
    releaseFingerprintSha256: sha256(readFileSync(resolve(root, releaseFingerprintPath))),
  } : null,
  publishSourceSnapshot,
  dist,
  budget,
  sourceTree: {
    scope: 'current_worktree_at_generation',
    matchesPublishedSourceTree: false,
    limitation: sourceTreeLimitation,
    fileCount: sourceFiles.length,
    sha256: sourceTreeSha256,
    files: sourceFiles,
  },
  git: {
    head: git(['rev-parse', 'HEAD']),
    branch: git(['rev-parse', '--abbrev-ref', 'HEAD']),
    dirtyFileCount: dirty.length,
    dirtyFiles: dirty,
    tags,
  },
  gates: {
    verifyManifest: verifyManifestPath ?? null,
    verifyOverallRc: verify?.overallRc ?? null,
    verifySteps: verify?.steps?.map(s => `${s.name}:${s.rc}`) ?? null,
    instrument: instrumentGate(verify),
    cloudAcceptance: acceptancePath ?? null,
    cloudAcceptanceStatus: acceptanceStatus.status,
    cloudAcceptanceSchema: acceptanceStatus.schema,
    visualSignoff: null,
  },
  knownLimits: [
    sourceTreeLimitation,
    'Human per-frame visual sign-off is pending or was not supplied; machine screenshots and DOM probes do not substitute for the reviewer verdict.',
    '429 quota-exhaustion negative control is not deliberately triggered on the public site (it would consume the judges daily allowance).',
    'Human narrated roadshow timing is not measured by machine; the automated screen-flow wall clock is a lower bound only.',
  ],
}

const manifestPath = join(outDir, 'freeze-manifest.json')
writeFileSync(manifestPath, JSON.stringify(manifest, null, 2), 'utf8')
if (signoffIndexPath && signoffExportPath) {
  visualGate = applyVisualSignoff({
    rootDir: root,
    freezePath: relative(root, manifestPath).replace(/\\/g, '/'),
    indexPath: signoffIndexPath,
    signoffPath: signoffExportPath,
    outPath: join(outDir, 'visual-signoff-signed.json'),
    postSource: postSourcePath ?? undefined,
  }).gate
  manifest.gates.visualSignoff = visualGate
  manifest.artifactStatus = visualGate.humanVerdict === 'approved' ? 'human_visual_signoff_approved'
    : visualGate.humanVerdict === 'issues_found' ? 'human_visual_signoff_issues_found'
    : 'pending_user_visual_signoff'
  writeFileSync(manifestPath, JSON.stringify(manifest, null, 2), 'utf8')
}

const md = [
  `# 研伴冻结凭据（${stamp}）`,
  '',
  `- 产品名：${productName}`,
  `- 冻结版本：${appVersion}（前端/后端/package.json 三处一致）`,
  `- 首屏 JS：${budget.initialJsGzipBytes} B gzip（门限 ${budget.initialJsLimitBytes} B，${budget.initialJsWithinBudget ? 'PASS' : 'FAIL'}）`,
  `- 首屏总载荷：${budget.totalGzipBytes} B gzip（门限 ${budget.totalLimitBytes} B，${budget.totalWithinBudget ? 'PASS' : 'FAIL'}）——口径取自 \`scripts/verify-dist.mjs checkDist()\`（首屏引用集合）`,
  `- 随站发布的全部文件：${dist.length} 个，合计 ${budget.allShippedFilesGzipBytes} B gzip（其中含 12 张帖子截图 PNG，它们**不在首屏载荷**内，故不计入 350 KiB 门限）`,
  `- 资源门总判定：${budget.gateOk ? 'PASS（0 违例）' : 'FAIL ' + JSON.stringify(budget.gateFailures)}`,
  `- 发布身份：${publication ? `${publication.appVersion} / ${publication.entry} / ${publication.entrySha256}；当前 dist ${publication.publishedFileCount} 个文件与发布清单逐字节一致` : '未提供发布回执与发布指纹，未核对'}`,
  `- 发布回执：${publishStatusPath ?? '未提供'} actionId=${publication?.actionId ?? '未提供'} publishOperationId=${publication?.publishOperationId ?? '未提供'}`,
  `- 当前工作树指纹：${sourceTreeSha256}（${sourceFiles.length} 个文件；仅标识生成时工作树，不是发布时源码快照）`,
  `- 发布前源码快照：${publishSourceSnapshot ? `${publishSourceSnapshot.path}；${publishSourceSnapshot.sourceTreeSha256}（${publishSourceSnapshot.sourceFileCount} 个文件，actionId=${publishSourceSnapshot.actionId}）` : '未提供'}`,
  `- git HEAD：${manifest.git.head}（分支 ${manifest.git.branch}，脏文件 ${dirty.length} 个，tag：${tags.join(', ') || '无'}）`,
  `- verify：${verifyManifestPath ?? '未提供'} overallRc=${manifest.gates.verifyOverallRc ?? '未提供'} ${(manifest.gates.verifySteps ?? []).join(' ')}`,
  `- 截图仪器：${JSON.stringify(manifest.gates.instrument)}`,
  `- 公网验收：${acceptancePath ?? '未提供'} status=${manifest.gates.cloudAcceptanceStatus ?? '未提供'}`,
  `- 人工逐帧签收：${visualGate ? `${visualGate.humanVerdict}（${visualGate.counts.pass}/${visualGate.total} 通过）` : '未提供 / pending'}`,
  '',
  '## dist 文件指纹',
  '',
  '| 文件 | 字节 | gzip | sha256 |',
  '|---|---|---|---|',
  ...dist.map(f => `| ${f.path} | ${f.bytes} | ${f.gzipBytes} | ${f.sha256} |`),
  '',
  '## 已知限制（如实登记）',
  '',
  ...manifest.knownLimits.map(k => `- ${k}`),
  '',
]
writeFileSync(join(outDir, 'freeze.md'), md.join('\n'), 'utf8')
console.log(`FREEZE_DIR=${outDir}`)
console.log(`FIRST_SCREEN_JS_GZIP=${budget.initialJsGzipBytes}/${budget.initialJsLimitBytes} FIRST_SCREEN_TOTAL_GZIP=${budget.totalGzipBytes}/${budget.totalLimitBytes} GATE=${budget.gateOk ? 'PASS' : 'FAIL ' + JSON.stringify(budget.gateFailures)}`)
console.log(`SOURCE_TREE_SHA256=${sourceTreeSha256} FILES=${sourceFiles.length} GIT_HEAD=${manifest.git.head} DIRTY=${dirty.length} TAGS=${tags.join(',') || 'none'}`)
console.log(`VERIFY_RC=${manifest.gates.verifyOverallRc} ACCEPTANCE=${manifest.gates.cloudAcceptanceStatus}`)
console.log(`PUBLICATION=${publication?.status ?? 'NOT_SUPPLIED'} ENTRY=${publication?.entry ?? 'none'} DIST_MATCH=${publication?.distMatchesPublished ?? false}`)
console.log(`ARTIFACT_STATUS=${manifest.artifactStatus} VISUAL=${visualGate?.humanVerdict ?? 'not_supplied'} PASS=${visualGate?.counts.pass ?? 0}/${visualGate?.total ?? 0}`)
const freezePassed = freezeGatePasses({ budget, verify, acceptance, publication, visualGate })
console.log(`FREEZE_READY=${freezePassed ? 'PASS' : 'BLOCKED'} MANIFEST_WRITE=PASS`)
const freezeRc = freezePassed ? 0 : 1
console.log(`FREEZE_RC=${freezeRc}`)
process.exitCode = freezeRc
