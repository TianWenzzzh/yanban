import { createHash } from 'node:crypto'

const VOID_TAGS = new Set(['area', 'base', 'br', 'col', 'embed', 'hr', 'img', 'input', 'link', 'meta', 'param', 'source', 'track', 'wbr'])
const NAMED_ENTITIES = { amp: '&', lt: '<', gt: '>', quot: '"', apos: "'", nbsp: '\u00a0' }

function decodeEntities(value) {
  return value.replace(/&(#x[0-9a-f]+|#\d+|[a-z]+);/gi, (whole, entity) => {
    if (entity[0] === '#') {
      const hex = entity[1].toLowerCase() === 'x'
      const point = Number.parseInt(entity.slice(hex ? 2 : 1), hex ? 16 : 10)
      if (!Number.isFinite(point) || point <= 0 || point > 0x10ffff) throw new Error(`invalid HTML entity: ${whole}`)
      return String.fromCodePoint(point)
    }
    const decoded = NAMED_ENTITIES[entity.toLowerCase()]
    if (decoded === undefined) throw new Error(`unsupported HTML entity: ${whole}`)
    return decoded
  })
}

function parseStartTag(source) {
  const match = /^<([a-z][\w:-]*)([\s\S]*?)\s*(\/?)>$/i.exec(source)
  if (!match) throw new Error(`invalid HTML start tag: ${source.slice(0, 120)}`)
  const name = match[1].toLowerCase()
  const selfClosing = /\/\s*>$/.test(source)
  const attrSource = selfClosing ? match[2].replace(/\/\s*$/, '') : match[2]
  const attrs = {}
  let offset = 0
  const attrRe = /([^\s=/>]+)(?:\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s>]+)))?/gy
  while (offset < attrSource.length) {
    const leading = /^\s*/.exec(attrSource.slice(offset))[0].length
    offset += leading
    if (offset >= attrSource.length) break
    const rest = attrSource.slice(offset)
    attrRe.lastIndex = 0
    const attr = attrRe.exec(rest)
    if (!attr || attr.index !== 0) throw new Error(`invalid HTML attributes: ${source.slice(0, 120)}`)
    const name = attr[1].toLowerCase()
    if (Object.hasOwn(attrs, name)) throw new Error(`duplicate HTML attribute: ${name}`)
    attrs[name] = decodeEntities(attr[2] ?? attr[3] ?? attr[4] ?? '')
    offset += attr[0].length
  }
  return { kind: 'start', name, attrs, selfClosing: selfClosing && !VOID_TAGS.has(name) }
}

function tagEnd(source, start) {
  let quote = null
  for (let i = start; i < source.length; i++) {
    const char = source[i]
    if (quote) {
      if (char === quote) quote = null
    } else if (char === '"' || char === "'") quote = char
    else if (char === '>') return i
  }
  throw new Error('unterminated HTML tag')
}

function tokenize(html) {
  const tokens = []
  let offset = 0
  while (offset < html.length) {
    const start = html.indexOf('<', offset)
    if (start < 0) {
      tokens.push({ kind: 'text', value: html.slice(offset) })
      break
    }
    if (start > offset) tokens.push({ kind: 'text', value: html.slice(offset, start) })
    if (html.startsWith('<!--', start)) {
      const end = html.indexOf('-->', start + 4)
      if (end < 0) throw new Error('unterminated HTML comment')
      tokens.push({ kind: 'comment', value: html.slice(start + 4, end) })
      offset = end + 3
      continue
    }
    if (/^<!doctype\b/i.test(html.slice(start))) {
      const end = tagEnd(html, start + 2)
      tokens.push({ kind: 'doctype', value: html.slice(start, end + 1).toLowerCase() })
      offset = end + 1
      continue
    }
    const end = tagEnd(html, start + 1)
    const tag = html.slice(start, end + 1)
    if (/^<\//.test(tag)) {
      const close = /^<\/([a-z][\w:-]*)\s*>$/i.exec(tag)
      if (!close) throw new Error(`invalid HTML end tag: ${tag}`)
      tokens.push({ kind: 'end', name: close[1].toLowerCase() })
    } else {
      const token = parseStartTag(tag)
      tokens.push(token)
      if (token.name === 'script' && !token.selfClosing) {
        const closeRe = /<\/script\s*>/ig
        closeRe.lastIndex = end + 1
        const close = closeRe.exec(html)
        if (!close) throw new Error('unterminated inline script')
        if (close.index > end + 1) tokens.push({ kind: 'raw', value: html.slice(end + 1, close.index) })
        tokens.push({ kind: 'end', name: 'script' })
        offset = closeRe.lastIndex
        continue
      }
    }
    offset = end + 1
  }
  return tokens
}

function cspDirectives(value) {
  const directives = new Map()
  for (const part of value.split(';')) {
    if (!part.trim()) continue
    const [name, ...sources] = part.trim().split(/\s+/)
    const key = name.toLowerCase()
    if (directives.has(key)) throw new Error(`duplicate CSP directive: ${key}`)
    directives.set(key, sources)
  }
  return directives
}

function canonicalTokens(tokens, { dropWatermarkCsp = false } = {}) {
  return tokens.map(token => {
    if (token.kind === 'text') {
      const value = decodeEntities(token.value).replace(/\s+/g, ' ').trim()
      return value ? { kind: 'text', value } : null
    }
    if (token.kind === 'start') {
      const attrs = {}
      for (const name of Object.keys(token.attrs).sort()) {
        if (name === 'content' && token.name === 'meta' && token.attrs['http-equiv']?.toLowerCase() === 'content-security-policy') {
          const directives = cspDirectives(token.attrs[name])
          if (dropWatermarkCsp) directives.delete('script-src-elem')
          attrs[name] = [...directives].map(([directive, sources]) => [directive, sources]).sort(([a], [b]) => a.localeCompare(b))
        } else attrs[name] = token.attrs[name]
      }
      return { kind: 'start', name: token.name, attrs, selfClosing: token.selfClosing }
    }
    return token
  }).filter(Boolean)
}

function sameJson(a, b) {
  return JSON.stringify(a) === JSON.stringify(b)
}

export function verifyPublicHtml(localHtml, publicHtml) {
  if (typeof localHtml !== 'string' || typeof publicHtml !== 'string') throw new Error('HTML inputs must be strings')
  const localTokens = tokenize(localHtml)
  const publicTokens = tokenize(publicHtml)
  const watermarkIndexes = []
  for (let i = 0; i < publicTokens.length - 2; i++) {
    const start = publicTokens[i]
    if (start.kind !== 'start' || start.name !== 'script') continue
    const attrs = start.attrs
    if (attrs['data-qoder-watermark'] !== 'v1') continue
    if (!sameJson(Object.keys(attrs).sort(), ['data-qoder-watermark', 'data-url'])) throw new Error('platform watermark script has unexpected attributes')
    if (attrs['data-url'] !== 'https://qoder.cn') throw new Error('platform watermark script has an unexpected URL')
    if (publicTokens[i + 1]?.kind !== 'raw' || publicTokens[i + 2]?.kind !== 'end' || publicTokens[i + 2].name !== 'script') {
      throw new Error('platform watermark script is malformed')
    }
    watermarkIndexes.push(i)
  }
  if (watermarkIndexes.length > 1) throw new Error('duplicate platform watermark scripts')
  let watermark = null
  let strippedPublicTokens = publicTokens
  if (watermarkIndexes.length === 1) {
    const index = watermarkIndexes[0]
    const code = publicTokens[index + 1].value
    const hash = createHash('sha256').update(code).digest('base64')
    const cspValues = publicTokens.filter(token => token.kind === 'start' && token.name === 'meta'
      && token.attrs['http-equiv']?.toLowerCase() === 'content-security-policy').map(token => token.attrs.content)
    if (cspValues.length !== 1) throw new Error('public HTML must have exactly one CSP meta tag')
    const directives = cspDirectives(cspValues[0])
    const elementSources = directives.get('script-src-elem')
    if (!elementSources || !sameJson(elementSources, ["'self'", `'sha256-${hash}'`])) {
      throw new Error('platform watermark CSP hash does not match its script bytes')
    }
    watermark = { watermarkScripts: 1, hashVerified: true, sha256Base64: hash, bytes: Buffer.byteLength(code) }
    strippedPublicTokens = publicTokens.filter((_token, position) => position < index || position > index + 2)
  }
  const localCanonical = canonicalTokens(localTokens)
  const publicCanonical = canonicalTokens(strippedPublicTokens, { dropWatermarkCsp: Boolean(watermark) })
  if (!sameJson(localCanonical, publicCanonical)) throw new Error('product HTML differs beyond the hash-bound platform watermark')
  return {
    ok: true,
    localSha256: createHash('sha256').update(localHtml).digest('hex'),
    publicSha256: createHash('sha256').update(publicHtml).digest('hex'),
    platformInjection: watermark ?? { watermarkScripts: 0, hashVerified: false },
  }
}
