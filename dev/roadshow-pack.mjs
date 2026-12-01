/**
 * Freeze the published dist with a local server, one-click start and sha256 manifest.
 * The sample flow needs zero network; real sources need net.
 * Run: node dev/roadshow-pack.mjs --release-fingerprint <json> --publish-status <json>
 */
import { createHash } from 'node:crypto'
import { cpSync, existsSync, mkdirSync, readFileSync, readdirSync, statSync, writeFileSync } from 'node:fs'
import { join, relative, resolve, dirname } from 'node:path'
import { fileURLToPath } from 'node:url'
import { checkDist } from '../scripts/verify-dist.mjs'
import { reconcileReleaseIdentity } from './release-identity-core.mjs'

const projectRoot = resolve(dirname(fileURLToPath(import.meta.url)), '..')
const sha256 = bytes => createHash('sha256').update(bytes).digest('hex')

export function buildRoadshowPack({ rootDir, distDir, outDir, stamp, fingerprint, publish, fingerprintPath, publishPath, functionsSourceDir, sourceSnapshotPath }) {
  if (typeof distDir !== 'string' || distDir === '') throw new Error('explicit distDir is required')
  const root = resolve(rootDir)
  const out = resolve(outDir)
  const sourceDist = resolve(distDir)
  if (!fingerprint || !publish) throw new Error('release fingerprint and publish status are required')
  const distGate = checkDist(sourceDist)
  const identity = reconcileReleaseIdentity({ dist: distGate.files, fingerprint, publish })
  if (!distGate.ok) throw new Error(`dist gate failed: ${distGate.failures.join('; ')}`)
  if (existsSync(out)) throw new Error(`output already exists: ${out}`)

  let functionSource = join(root, 'functions')
  let functionIdentity = {
    functionsSourceScope: 'current_worktree_at_pack_generation',
    functionsMatchesPublishedSnapshot: false,
    functionsLimitation: 'The publish-time Function source snapshot was not captured; bundled functions are the current worktree, not the deployed Function source.',
  }
  if (functionsSourceDir || sourceSnapshotPath) {
    if (!functionsSourceDir || !sourceSnapshotPath) throw new Error('functionsSourceDir and sourceSnapshotPath are required together')
    const snapshot = JSON.parse(readFileSync(sourceSnapshotPath, 'utf8'))
    if (snapshot.status !== 'PASS' || snapshot.phase !== 'captured_before_prepare') throw new Error('Function source snapshot is not a passing pre-prepare capture')
    if (snapshot.actionId !== fingerprint.actionId || snapshot.actionId !== publish.actionId) throw new Error('Function source snapshot actionId does not match the published release')
    const expected = new Map(snapshot.files.filter(file => file.path.startsWith('functions/')).map(file => [file.path.slice('functions/'.length), file]))
    const actualFiles = []
    const walkFunctions = dir => {
      for (const entry of readdirSync(dir, { withFileTypes: true })) {
        const path = join(dir, entry.name)
        if (entry.isDirectory()) walkFunctions(path)
        else if (entry.isFile()) actualFiles.push(path)
      }
    }
    functionSource = resolve(functionsSourceDir)
    walkFunctions(functionSource)
    const actual = actualFiles.map(path => relative(functionSource, path).replace(/\\/g, '/')).sort()
    const declared = [...expected.keys()].sort()
    if (JSON.stringify(actual) !== JSON.stringify(declared)) throw new Error('Function source snapshot file set differs from the supplied source directory')
    for (const path of actualFiles) {
      const key = path.slice(functionSource.length + 1).replace(/\\/g, '/')
      const bytes = readFileSync(path)
      const record = expected.get(key)
      if (bytes.length !== record.bytes || sha256(bytes) !== record.sha256) throw new Error(`Function source snapshot sha256/bytes mismatch: ${key}`)
    }
    functionIdentity = {
      functionsSourceScope: 'publish_time_source_snapshot',
      functionsMatchesPublishedSnapshot: true,
      sourceSnapshotSha256: sha256(readFileSync(sourceSnapshotPath)),
      functionsLimitation: 'Bundled Function bytes match the pre-prepare source snapshot; the platform does not return deployed Function source bytes, so cloud byte identity remains unverified.',
    }
  }

  mkdirSync(out)
  cpSync(sourceDist, join(out, 'dist'), { recursive: true })
  mkdirSync(join(out, 'dev'), { recursive: true })
  cpSync(join(root, 'dev', 'server.mjs'), join(out, 'dev', 'server.mjs'))
  cpSync(functionSource, join(out, 'functions'), { recursive: true })
  cpSync(join(root, 'package.json'), join(out, 'package.json'))

  writeFileSync(join(out, 'release-identity.json'), `${JSON.stringify({
    ...identity,
    generatedAt: new Date().toISOString(),
    packStamp: stamp,
    fingerprintSha256: sha256(readFileSync(fingerprintPath)),
    publishStatusSha256: sha256(readFileSync(publishPath)),
    ...functionIdentity,
  }, null, 2)}\n`)
  writeFileSync(join(out, 'start.cmd'), '@echo off\r\ncd /d "%~dp0"\r\nnode serve.mjs\r\npause\r\n')
  writeFileSync(join(out, 'start.sh'), '#!/bin/sh\ncd "$(dirname "$0")"\nexec node serve.mjs\n')
  writeFileSync(join(out, 'serve.mjs'), [
    '// Static dist with SPA fallback and a proxy to the local Function dev server.',
    "import { createServer, request as httpRequest } from 'node:http'",
    "import { spawn } from 'node:child_process'",
    "import { readFileSync, existsSync, statSync } from 'node:fs'",
    "import { join, extname, normalize } from 'node:path'",
    "import { fileURLToPath } from 'node:url'",
    "const root = fileURLToPath(new URL('.', import.meta.url))",
    "const dist = join(root, 'dist')",
    "const functionPort = Number(process.env.ROADSHOW_FUNCTION_PORT || 18081)",
    "const fn = spawn(process.execPath, [join(root, 'dev', 'server.mjs')], { cwd: root, stdio: 'inherit', env: { ...process.env, FUNCTION_PORT: String(functionPort) } })",
    "const MIME = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.css': 'text/css; charset=utf-8', '.png': 'image/png', '.svg': 'image/svg+xml', '.webp': 'image/webp', '.json': 'application/json', '.woff2': 'font/woff2' }",
    'const server = createServer((req, res) => {',
    "  const url = new URL(req.url, 'http://127.0.0.1')",
    "  if (url.pathname.startsWith('/functions/')) {",
    "    const proxy = httpRequest({ host: '127.0.0.1', port: functionPort, path: req.url, method: req.method, headers: req.headers }, (up) => { res.writeHead(up.statusCode, up.headers); up.pipe(res) })",
    "    proxy.on('error', () => { res.writeHead(502); res.end('{\"error\":\"function_unavailable\"}') })",
    '    req.pipe(proxy)',
    '    return',
    '  }',
    "  let p = join(dist, normalize(url.pathname).replace(/^([/\\\\])+/, ''))",
    "  if (!existsSync(p) || statSync(p).isDirectory()) p = join(dist, 'index.html')",
    '  const body = readFileSync(p)',
    "  res.writeHead(200, { 'Content-Type': MIME[extname(p)] ?? 'application/octet-stream' })",
    '  res.end(body)',
    '})',
    "const port = Number(process.env.PORT || 18080)",
    "server.listen(port, '127.0.0.1', () => console.log('Roadshow pack: http://127.0.0.1:' + port))",
    "process.on('exit', () => fn.kill())",
  ].join('\n'))
  writeFileSync(join(out, 'README.md'), [
    '# 研伴路演离线包',
    '',
    `- 发布构建：${identity.appVersion} / ${identity.entry} / ${identity.entrySha256}`,
    `- 冻结构建：dist（stamp ${stamp}）`,
    '- 启动：双击 start.cmd（Windows）或 sh start.sh；默认前端端口 18080，Function 端口 18081',
    '- 改端口：设 PORT=<前端端口> 与 ROADSHOW_FUNCTION_PORT=<Function 端口>；两者不要相同',
    '- 离线可演：示例课题全流程（零网络）；真实检索/比较需联网',
    '- 校验：在本目录执行 sha256sum -c manifest.sha256',
    functionsSourceDir ? '- 边界：functions 来自发布前源码快照并逐字节核对；平台不回传云端 Function 源码，云端字节身份仍未验证。' : '- 边界：functions 是打包时的当前工作树源码，不是发布时 Function 源码快照；发布身份见 release-identity.json。',
    '',
  ].join('\n'))

  const entries = []
  const walk = dir => {
    for (const name of readdirSync(dir)) {
      const path = join(dir, name)
      if (statSync(path).isDirectory()) walk(path)
      else entries.push(path)
    }
  }
  walk(out)
  const lines = entries
    .filter(path => !path.endsWith('manifest.sha256'))
    .sort()
    .map(path => `${sha256(readFileSync(path))}  ./${relative(out, path).replace(/\\/g, '/')}`)
  writeFileSync(join(out, 'manifest.sha256'), `${lines.join('\n')}\n`)
  return { out, fileCount: lines.length, identity, distGate }
}

function main() {
  const argv = process.argv.slice(2)
  const value = name => {
    const position = argv.indexOf(name)
    if (position < 0 || !argv[position + 1]) throw new Error(`missing ${name}`)
    return resolve(projectRoot, argv[position + 1])
  }
  try {
    const stamp = new Date().toISOString().replace(/[-:]/g, '').replace(/\.\d+Z/, 'Z')
    const fingerprintPath = value('--release-fingerprint')
    const publishPath = value('--publish-status')
    const distDir = value('--dist')
    const functionsSource = argv.includes('--functions-source') ? value('--functions-source') : undefined
    const sourceSnapshot = argv.includes('--source-snapshot') ? value('--source-snapshot') : undefined
    const out = join(projectRoot, 'artifacts', `roadshow-pack-${stamp}`)
    const result = buildRoadshowPack({
      rootDir: projectRoot, distDir, outDir: out, stamp, fingerprintPath, publishPath,
      functionsSourceDir: functionsSource, sourceSnapshotPath: sourceSnapshot,
      fingerprint: JSON.parse(readFileSync(fingerprintPath, 'utf8')),
      publish: JSON.parse(readFileSync(publishPath, 'utf8')),
    })
    console.log(`PACK=${result.out}`)
    console.log(`ENTRY=${result.identity.entry} DIST_MATCH=true`)
    console.log(`FILES=${result.fileCount}`)
    console.log('PACK_RC=0')
  } catch (error) {
    console.error(`ROADSHOW_PACK_ERROR=${error.message}`)
    console.error('PACK_RC=2')
    process.exitCode = 2
  }
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) main()
