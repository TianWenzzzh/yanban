import { createHash } from 'node:crypto'
import { describe, expect, it } from 'vitest'
// @ts-ignore -- dev scripts are plain Node ESM modules
import { verifyPublicHtml } from '../dev/public-html-core.mjs'

const watermark = `(() => {\n  document.documentElement.append('platform')\n})()`
const watermarkHash = createHash('sha256').update(watermark).digest('base64')
const localHtml = `<!doctype html>
<html lang="zh-CN">
  <head>
    <meta http-equiv="Content-Security-Policy" content="default-src 'self'; script-src 'self'; connect-src 'self'" />
    <title>研伴 · 课题跟踪工作台</title>
    <script type="module" crossorigin src="/assets/index-test.js"></script>
    <link rel="stylesheet" crossorigin href="/assets/index-test.css">
  </head>
  <body>
    <div id="root"></div>
  </body>
</html>`

function publicHtml({ script = watermark, url = 'https://qoder.cn', hash = watermarkHash, extraCsp = '' } = {}) {
  return `<!doctype html>
<html lang="zh-CN">
  <head>
    <meta http-equiv="Content-Security-Policy" content="default-src &#39;self&#39;; script-src &#39;self&#39;; connect-src &#39;self&#39;;script-src-elem &#39;self&#39; &#39;sha256-${hash}&#39;${extraCsp}" />
    <title>研伴 · 课题跟踪工作台</title>
    <script type="module" crossorigin src="/assets/index-test.js"></script>
    <link rel="stylesheet" crossorigin href="/assets/index-test.css">
  </head>
  <body>
    <div id="root"></div>
  <script data-qoder-watermark="v1" data-url="${url}">${script}</script></body>
</html>`
}

describe('public HTML equivalence', () => {
  it('accepts entity escaping and the hash-bound platform watermark without ignoring product bytes', () => {
    expect(verifyPublicHtml(localHtml, publicHtml())).toMatchObject({
      ok: true,
      platformInjection: { watermarkScripts: 1, hashVerified: true },
    })
    expect(verifyPublicHtml(localHtml, localHtml).ok).toBe(true)
  })

  it.each([
    ['entry script', localHtml.replace('index-test.js', 'index-other.js')],
    ['stylesheet', localHtml.replace('index-test.css', 'index-other.css')],
    ['title', localHtml.replace('课题跟踪工作台', '其他工作台')],
    ['root node', localHtml.replace('<div id="root"></div>', '<div id="root"><p>injected</p></div>')],
    ['CSP', localHtml.replace("connect-src 'self'", "connect-src 'self' https://evil.invalid")],
  ])('rejects a changed product %s', (_name, changedLocal) => {
    expect(() => verifyPublicHtml(changedLocal, publicHtml())).toThrow(/product HTML|CSP/i)
  })

  it.each([
    ['unknown inline script', publicHtml().replace('</script></body>', '</script><script>alert(1)</script></body>')],
    ['unknown CSP source', publicHtml({ extraCsp: " https://evil.invalid" })],
    ['wrong watermark hash', publicHtml({ hash: 'A'.repeat(43) + '=' })],
    ['changed watermark URL', publicHtml({ url: 'https://evil.invalid' })],
    ['changed watermark code', publicHtml({ script: watermark + '\nalert(1)' })],
    ['duplicate watermark', publicHtml().replace('</script></body>', `</script><script data-qoder-watermark="v1" data-url="https://qoder.cn">${watermark}</script></body>`)],
  ])('rejects %s', (_name, changedPublic) => {
    expect(() => verifyPublicHtml(localHtml, changedPublic)).toThrow(/watermark|CSP|script/i)
  })
})
