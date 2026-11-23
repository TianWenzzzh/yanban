/**
 * D3 roadshow offline pack: freeze the validated dist + local server + one-click start + sha256 manifest.
 * The pack serves the frozen build locally; the sample flow needs zero network (real sources need net).
 * Run: node dev/roadshow-pack.mjs
 */
import { createHash } from 'node:crypto'
import { cpSync, existsSync, mkdirSync, readFileSync, readdirSync, statSync, writeFileSync } from 'node:fs'
import { join, relative, resolve, dirname } from 'node:path'
import { fileURLToPath } from 'node:url'

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..')
const stamp = new Date().toISOString().replace(/[-:]/g, '').replace(/\.\d+Z/, 'Z')
const out = join(root, 'artifacts', `roadshow-pack-${stamp}`)
mkdirSync(out, { recursive: true })

cpSync(join(root, 'dist'), join(out, 'dist'), { recursive: true })
mkdirSync(join(out, 'dev'), { recursive: true })
cpSync(join(root, 'dev', 'server.mjs'), join(out, 'dev', 'server.mjs'))
cpSync(join(root, 'functions'), join(out, 'functions'), { recursive: true })
cpSync(join(root, 'package.json'), join(out, 'package.json'))

writeFileSync(join(out, 'start.cmd'), '@echo off\r\ncd /d "%~dp0"\r\nnode serve.mjs\r\npause\r\n')
writeFileSync(join(out, 'start.sh'), '#!/bin/sh\ncd "$(dirname "$0")"\nexec node serve.mjs\n')
writeFileSync(join(out, 'serve.mjs'), [
  '// Roadshow pack server: static dist (SPA fallback) + /functions proxy to the local Function dev server.',
  "import { createServer, request as httpRequest } from 'node:http'",
  "import { spawn } from 'node:child_process'",
  "import { readFileSync, existsSync, statSync } from 'node:fs'",
  "import { join, extname, normalize } from 'node:path'",
  "import { fileURLToPath } from 'node:url'",
  "const root = fileURLToPath(new URL('.', import.meta.url))",
  "const dist = join(root, 'dist')",
  "const fn = spawn(process.execPath, [join(root, 'dev', 'server.mjs')], { cwd: root, stdio: 'inherit' })",
  "const MIME = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.css': 'text/css; charset=utf-8', '.png': 'image/png', '.svg': 'image/svg+xml', '.webp': 'image/webp', '.json': 'application/json', '.woff2': 'font/woff2' }",
  'const server = createServer((req, res) => {',
  "  const url = new URL(req.url, 'http://127.0.0.1')",
  "  if (url.pathname.startsWith('/functions/')) {",
  "    const proxy = httpRequest({ host: '127.0.0.1', port: 8000, path: req.url, method: req.method, headers: req.headers }, (up) => { res.writeHead(up.statusCode, up.headers); up.pipe(res) })",
  "    proxy.on('error', () => { res.writeHead(502); res.end('{\"error\":\"function_unavailable\"}') })",
  '    req.pipe(proxy)',
  '    return',
  '  }',
  "  let p = join(dist, normalize(url.pathname).replace(/^([/\\\\])+/, ''))",
  "  if (!existsSync(p) || statSync(p).isDirectory()) p = join(dist, 'index.html')",
  "  const body = readFileSync(p)",
  "  res.writeHead(200, { 'Content-Type': MIME[extname(p)] ?? 'application/octet-stream' })",
  '  res.end(body)',
  '})',
  "server.listen(Number(process.env.PORT || 8080), '127.0.0.1', () => console.log('Roadshow pack: http://127.0.0.1:' + (process.env.PORT || 8080)))",
  "process.on('exit', () => fn.kill())",
].join('\n'))
writeFileSync(join(out, 'README.md'), [
  '# 研伴路演离线包',
  '',
  `- 冻结构建：dist（stamp ${stamp}）`,
  '- 启动：双击 start.cmd（Windows）或 sh start.sh；默认端口 8080（被占用时设 PORT=8090 再启动）',
  '- 离线可演：示例课题全流程（零网络）；真实检索/比较需联网',
  '- 校验：在本目录执行 sha256sum -c manifest.sha256',
  '',
].join('\n'))

const entries = []
const walk = (dir) => {
  for (const name of readdirSync(dir)) {
    const p = join(dir, name)
    if (statSync(p).isDirectory()) walk(p)
    else entries.push(p)
  }
}
walk(out)
const lines = entries
  .filter(p => !p.endsWith('manifest.sha256'))
  .sort()
  .map(p => `${createHash('sha256').update(readFileSync(p)).digest('hex')}  ./${relative(out, p).replace(/\\/g, '/')}`)
writeFileSync(join(out, 'manifest.sha256'), lines.join('\n') + '\n')
console.log('PACK=' + out)
console.log('FILES=' + lines.length)
console.log('PACK_RC=0')