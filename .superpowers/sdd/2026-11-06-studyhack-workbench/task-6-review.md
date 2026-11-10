# Task 6 review package

Plan: D:/AIC智能体互联/code/yanban-studyhack/docs/superpowers/plans/2026-11-06-studyhack-workbench.md
Base: .superpowers\sdd\2026-11-06-studyhack-workbench\task-5-fix-1-head
Head: .superpowers\sdd\2026-11-06-studyhack-workbench\task-6-head
Base manifest: .superpowers\sdd\2026-11-06-studyhack-workbench\task-5-fix-1-head.sha256
Head manifest: .superpowers\sdd\2026-11-06-studyhack-workbench\task-6-head.sha256

Standalone no-Git snapshots; diff exit 1 means differences.

## Diff stat

```text
 .../dev/server.mjs"                                |  32 ++++
 .../functions/config.ts"                           |   1 +
 .../functions/handler.ts"                          |  55 ++++++
 .../functions/index.ts"                            |   4 +
 .../functions/providers/parsers.ts"                | 150 ++++++++++++++++
 .../functions/providers/search.ts"                 |  77 +++++++++
 .../package.json"                                  |   1 +
 .../tests/handler-search.test.ts"                  | 111 ++++++++++++
 .../tests/search.test.ts"                          | 192 +++++++++++++++++++++
 .../tsconfig.json"                                 |   1 +
 10 files changed, 624 insertions(+)
```

## Full diff

```diff
diff --git "a/.superpowers\\sdd\\2026-11-06-studyhack-workbench\\task-6-head/dev/server.mjs" "b/.superpowers\\sdd\\2026-11-06-studyhack-workbench\\task-6-head/dev/server.mjs"
new file mode 100644
index 0000000..676c696
--- /dev/null
+++ "b/.superpowers\\sdd\\2026-11-06-studyhack-workbench\\task-6-head/dev/server.mjs"
@@ -0,0 +1,32 @@
+import { createServer } from 'node:http'
+import { Readable } from 'node:stream'
+import { createHandler } from '../functions/handler.ts'
+import { searchAll } from '../functions/providers/search.ts'
+
+const handler = createHandler({ search: query => searchAll(query) })
+
+const server = createServer(async (incoming, outgoing) => {
+  try {
+    const method = incoming.method ?? 'GET'
+    const headers = new Headers()
+    for (const [name, value] of Object.entries(incoming.headers)) {
+      if (Array.isArray(value)) for (const item of value) headers.append(name, item)
+      else if (value !== undefined) headers.set(name, value)
+    }
+    const body = method === 'GET' || method === 'HEAD' ? undefined : Readable.toWeb(incoming)
+    const request = new Request(new URL(incoming.url ?? '/', 'http://127.0.0.1:8000'), {
+      method, headers, body, duplex: 'half',
+    })
+    const response = await handler(request)
+    outgoing.writeHead(response.status, Object.fromEntries(response.headers))
+    if (response.body) Readable.fromWeb(response.body).pipe(outgoing)
+    else outgoing.end()
+  } catch {
+    outgoing.writeHead(500, { 'content-type': 'application/json; charset=utf-8' })
+    outgoing.end(JSON.stringify({ error: 'internal_error' }))
+  }
+})
+
+server.listen(8000, '127.0.0.1', () => {
+  console.log('StudyHack function development server: http://127.0.0.1:8000')
+})
diff --git "a/.superpowers\\sdd\\2026-11-06-studyhack-workbench\\task-6-head/functions/config.ts" "b/.superpowers\\sdd\\2026-11-06-studyhack-workbench\\task-6-head/functions/config.ts"
new file mode 100644
index 0000000..8d09e5c
--- /dev/null
+++ "b/.superpowers\\sdd\\2026-11-06-studyhack-workbench\\task-6-head/functions/config.ts"
@@ -0,0 +1 @@
+export const APP_VERSION = '0.1.0'
diff --git "a/.superpowers\\sdd\\2026-11-06-studyhack-workbench\\task-6-head/functions/handler.ts" "b/.superpowers\\sdd\\2026-11-06-studyhack-workbench\\task-6-head/functions/handler.ts"
new file mode 100644
index 0000000..e84c0f0
--- /dev/null
+++ "b/.superpowers\\sdd\\2026-11-06-studyhack-workbench\\task-6-head/functions/handler.ts"
@@ -0,0 +1,55 @@
+import type { ComparisonColumn } from './core/matrix.ts'
+import type { Paper } from './core/paper.ts'
+import type { SearchResult } from './providers/search.ts'
+import { APP_VERSION } from './config.ts'
+
+export type CompareInput = {
+  requestId: string
+  papers: Array<Pick<Paper, 'id' | 'title' | 'abstract'>>
+  columns: ComparisonColumn[]
+}
+export type QuotaStatus = 'claimed' | 'exhausted' | 'unavailable'
+export type HandlerDeps = {
+  search(query: string): Promise<SearchResult>
+  compare(input: CompareInput): Promise<unknown>
+  quota: { claim(day: string, limit: number): Promise<QuotaStatus> }
+  now(): Date
+}
+export type Handler = (request: Request) => Promise<Response>
+export type CreateHandler = (deps?: Partial<HandlerDeps>) => Handler
+
+function json(body: unknown, status = 200): Response {
+  return new Response(JSON.stringify(body), {
+    status, headers: { 'content-type': 'application/json; charset=utf-8' },
+  })
+}
+
+function matchesRoute(pathname: string, route: 'search' | 'health'): boolean {
+  return pathname === `/${route}` || new RegExp(`^/functions/v1/[^/]+/${route}$`).test(pathname)
+}
+
+export const createHandler: CreateHandler = (deps = {}) => async request => {
+  const pathname = new URL(request.url).pathname
+  if (matchesRoute(pathname, 'health')) {
+    if (request.method !== 'GET') return json({ error: 'method_not_allowed' }, 405)
+    return json({
+      ok: true,
+      version: APP_VERSION,
+      search: deps.search ? 'configured' : 'not_configured',
+      compare: deps.compare && deps.quota ? 'configured' : 'not_configured',
+    })
+  }
+  if (!matchesRoute(pathname, 'search')) return json({ error: 'not_found' }, 404)
+  if (request.method !== 'GET') return json({ error: 'method_not_allowed' }, 405)
+  const query = (new URL(request.url).searchParams.get('q') ?? '').trim()
+  if (!query || query.length > 120) return json({ error: 'invalid_input' }, 400)
+  if (!deps.search) return json({ error: 'service_not_configured' }, 503)
+  try {
+    return json(await deps.search(query))
+  } catch (error) {
+    if (error instanceof Error && (error.name === 'AbortError' || error.message === 'upstream_timeout')) {
+      return json({ error: 'upstream_timeout' }, 504)
+    }
+    return json({ error: 'internal_error' }, 500)
+  }
+}
diff --git "a/.superpowers\\sdd\\2026-11-06-studyhack-workbench\\task-6-head/functions/index.ts" "b/.superpowers\\sdd\\2026-11-06-studyhack-workbench\\task-6-head/functions/index.ts"
new file mode 100644
index 0000000..c8cd1bb
--- /dev/null
+++ "b/.superpowers\\sdd\\2026-11-06-studyhack-workbench\\task-6-head/functions/index.ts"
@@ -0,0 +1,4 @@
+import { createHandler } from './handler.ts'
+import { searchAll } from './providers/search.ts'
+
+Deno.serve(createHandler({ search: query => searchAll(query) }))
diff --git "a/.superpowers\\sdd\\2026-11-06-studyhack-workbench\\task-6-head/functions/providers/parsers.ts" "b/.superpowers\\sdd\\2026-11-06-studyhack-workbench\\task-6-head/functions/providers/parsers.ts"
new file mode 100644
index 0000000..9ec82fc
--- /dev/null
+++ "b/.superpowers\\sdd\\2026-11-06-studyhack-workbench\\task-6-head/functions/providers/parsers.ts"
@@ -0,0 +1,150 @@
+import { paperKey, type Paper, type PaperSource } from '../core/paper.ts'
+
+const MAX_TITLE = 1_000
+const MAX_ABSTRACT = 12_000
+const MAX_FIELD = 2_048
+const MAX_RESULTS = 12
+
+type ObjectValue = Record<string, unknown>
+
+function object(value: unknown): ObjectValue {
+  if (!value || typeof value !== 'object' || Array.isArray(value)) throw new Error('invalid_provider_response')
+  return value as ObjectValue
+}
+
+function text(value: unknown, limit = MAX_FIELD): string {
+  return typeof value === 'string' ? value.trim().slice(0, limit) : ''
+}
+
+function normalizedText(value: unknown, limit = MAX_FIELD): string {
+  return text(value, limit).replace(/\s+/g, ' ').trim().slice(0, limit)
+}
+
+function decodeEntities(value: string): string {
+  return value.replace(/&(?:#(\d+)|#x([\da-f]+)|amp|lt|gt|quot|apos|nbsp);/gi, (entity, decimal, hex) => {
+    if (decimal) return String.fromCodePoint(Number(decimal))
+    if (hex) return String.fromCodePoint(Number.parseInt(hex, 16))
+    return {
+      '&amp;': '&', '&lt;': '<', '&gt;': '>', '&quot;': '"', '&apos;': "'", '&nbsp;': ' ',
+    }[entity.toLowerCase()] ?? entity
+  })
+}
+
+function cleanMarkup(value: unknown, limit: number): string {
+  return normalizedText(decodeEntities(text(value, 100_000).replace(/<[^>]*>/g, ' ')), limit)
+}
+
+function year(value: unknown): number | null {
+  const parsed = Number(value)
+  return Number.isInteger(parsed) && parsed >= 1000 && parsed <= 9999 ? parsed : null
+}
+
+function makePaper(source: PaperSource, input: Omit<Paper, 'key' | 'source' | 'status' | 'exclusionReason'>): Paper {
+  const paper: Paper = { ...input, key: '', source, status: 'unread', exclusionReason: '' }
+  return { ...paper, key: paperKey(paper) }
+}
+
+function authorsFromCrossref(value: unknown): string[] {
+  if (!Array.isArray(value)) return []
+  return value.slice(0, 50).flatMap(item => {
+    if (!item || typeof item !== 'object') return []
+    const author = item as ObjectValue
+    const name = normalizedText(`${text(author.given, 300)} ${text(author.family, 300)}`, 600)
+      || normalizedText(author.name, 600)
+    return name ? [name] : []
+  })
+}
+
+export function parseCrossref(payload: unknown): Paper[] {
+  const message = object(object(payload).message)
+  if (!Array.isArray(message.items)) throw new Error('invalid_provider_response')
+  return message.items.slice(0, MAX_RESULTS).flatMap(value => {
+    if (!value || typeof value !== 'object') return []
+    const item = value as ObjectValue
+    const titleValue = Array.isArray(item.title) ? item.title[0] : item.title
+    const title = normalizedText(decodeEntities(text(titleValue, MAX_TITLE)), MAX_TITLE)
+    if (!title) return []
+    const doi = text(item.DOI, 500) || null
+    const url = text(item.URL) || (doi ? `https://doi.org/${doi}` : '')
+    const dateParts = item.issued && typeof item.issued === 'object'
+      ? (item.issued as ObjectValue)['date-parts'] : null
+    const issuedYear = Array.isArray(dateParts) && Array.isArray(dateParts[0]) ? dateParts[0][0] : null
+    return [makePaper('crossref', {
+      id: text(doi || url), title,
+      abstract: cleanMarkup(item.abstract, MAX_ABSTRACT),
+      authors: authorsFromCrossref(item.author), year: year(issuedYear), doi, url,
+    })]
+  })
+}
+
+function openAlexAbstract(value: unknown): string {
+  if (!value || typeof value !== 'object' || Array.isArray(value)) return ''
+  const words: string[] = []
+  for (const [word, positions] of Object.entries(value as ObjectValue)) {
+    if (!Array.isArray(positions)) continue
+    for (const position of positions.slice(0, MAX_ABSTRACT)) {
+      if (Number.isInteger(position) && Number(position) >= 0 && Number(position) < MAX_ABSTRACT) {
+        words[Number(position)] = text(word, 500)
+      }
+    }
+  }
+  return normalizedText(words.join(' '), MAX_ABSTRACT)
+}
+
+export function parseOpenAlex(payload: unknown): Paper[] {
+  const results = object(payload).results
+  if (!Array.isArray(results)) throw new Error('invalid_provider_response')
+  return results.slice(0, MAX_RESULTS).flatMap(value => {
+    if (!value || typeof value !== 'object') return []
+    const item = value as ObjectValue
+    const title = normalizedText(item.title || item.display_name, MAX_TITLE)
+    const id = text(item.id)
+    if (!title || !id) return []
+    const location = item.primary_location && typeof item.primary_location === 'object'
+      ? item.primary_location as ObjectValue : {}
+    const authorships = Array.isArray(item.authorships) ? item.authorships : []
+    const authors = authorships.slice(0, 50).flatMap(authorship => {
+      if (!authorship || typeof authorship !== 'object') return []
+      const author = (authorship as ObjectValue).author
+      if (!author || typeof author !== 'object') return []
+      const name = normalizedText((author as ObjectValue).display_name, 600)
+      return name ? [name] : []
+    })
+    return [makePaper('openalex', {
+      id, title, abstract: openAlexAbstract(item.abstract_inverted_index), authors,
+      year: year(item.publication_year), doi: text(item.doi, 500) || null,
+      url: text(location.landing_page_url) || id,
+    })]
+  })
+}
+
+function xmlTag(entry: string, name: string): string {
+  const match = entry.match(new RegExp(`<(?:[\\w.-]+:)?${name}(?:\\s[^>]*)?>([\\s\\S]*?)<\\/(?:[\\w.-]+:)?${name}\\s*>`))
+  return match ? decodeEntities(match[1]).trim() : ''
+}
+
+export function parseArxiv(xml: string): Paper[] {
+  const feed = xml.match(/<feed(?:\s[^>]*)?>/)
+  if (!feed || !/xmlns=(["'])http:\/\/www\.w3\.org\/2005\/Atom\1/.test(feed[0]) || !xml.includes('</feed>')) {
+    throw new Error('invalid_arxiv_atom')
+  }
+  const starts = xml.match(/<entry(?:\s[^>]*)?>/g) ?? []
+  const entries = [...xml.matchAll(/<entry(?:\s[^>]*)?>([\s\S]*?)<\/entry>/g)]
+  if (starts.length !== entries.length) throw new Error('invalid_arxiv_atom')
+  return entries.slice(0, MAX_RESULTS).map(match => {
+    const entry = match[1]
+    const url = text(xmlTag(entry, 'id')).replace(/^http:/, 'https:')
+    const trusted = /^https:\/\/arxiv\.org\/abs\/([A-Za-z0-9._/-]+)$/.exec(url)
+    if (!trusted) throw new Error('invalid_arxiv_entry')
+    const title = normalizedText(xmlTag(entry, 'title'), MAX_TITLE)
+    if (!title) throw new Error('invalid_arxiv_entry')
+    const authors = [...entry.matchAll(/<author(?:\s[^>]*)?>([\s\S]*?)<\/author>/g)]
+      .slice(0, 50).map(author => normalizedText(xmlTag(author[1], 'name'), 600)).filter(Boolean)
+    return makePaper('arxiv', {
+      id: text(trusted[1].replace(/v\d+$/, ''), 500), title,
+      abstract: normalizedText(xmlTag(entry, 'summary'), MAX_ABSTRACT), authors,
+      year: year(xmlTag(entry, 'published').slice(0, 4)),
+      doi: text(xmlTag(entry, 'doi'), 500) || null, url,
+    })
+  })
+}
diff --git "a/.superpowers\\sdd\\2026-11-06-studyhack-workbench\\task-6-head/functions/providers/search.ts" "b/.superpowers\\sdd\\2026-11-06-studyhack-workbench\\task-6-head/functions/providers/search.ts"
new file mode 100644
index 0000000..b1375a4
--- /dev/null
+++ "b/.superpowers\\sdd\\2026-11-06-studyhack-workbench\\task-6-head/functions/providers/search.ts"
@@ -0,0 +1,77 @@
+import { mergePapers, type Paper, type PaperSource } from '../core/paper.ts'
+import { parseArxiv, parseCrossref, parseOpenAlex } from './parsers.ts'
+
+export type SearchResult = { papers: Paper[]; failedSources: PaperSource[] }
+export type SearchDeps = { fetch?: typeof fetch }
+
+type SearchSource = Exclude<PaperSource, 'sample'>
+type Provider = {
+  source: SearchSource
+  url(query: string): string
+  parse(response: Response): Promise<Paper[]>
+}
+
+const providers: Provider[] = [
+  {
+    source: 'crossref',
+    url(query) {
+      const params = new URLSearchParams({ 'query.bibliographic': query, rows: '12' })
+      return `https://api.crossref.org/works?${params}`
+    },
+    async parse(response) { return parseCrossref(await response.json()) },
+  },
+  {
+    source: 'openalex',
+    url(query) {
+      const params = new URLSearchParams({ search: query, 'per-page': '12' })
+      return `https://api.openalex.org/works?${params}`
+    },
+    async parse(response) { return parseOpenAlex(await response.json()) },
+  },
+  {
+    source: 'arxiv',
+    url(query) {
+      const params = new URLSearchParams({ search_query: `all:${query}`, start: '0', max_results: '12' })
+      return `https://export.arxiv.org/api/query?${params}`
+    },
+    async parse(response) { return parseArxiv(await response.text()) },
+  },
+]
+
+export async function searchAll(query: string, deps: SearchDeps = {}): Promise<SearchResult> {
+  const normalized = query.trim()
+  if (!normalized || normalized.length > 120) throw new Error('invalid_input')
+  const fetchImpl = deps.fetch ?? globalThis.fetch
+  const overall = new AbortController()
+  let timer: ReturnType<typeof setTimeout>
+  const deadline = new Promise<null>(resolve => {
+    timer = setTimeout(() => { overall.abort(); resolve(null) }, 12_000)
+  })
+  const requests = providers.map(async provider => {
+    const controller = new AbortController()
+    const abort = () => controller.abort()
+    const sourceTimer = setTimeout(abort, 8_000)
+    overall.signal.addEventListener('abort', abort, { once: true })
+    try {
+      const response = await fetchImpl(provider.url(normalized), { signal: controller.signal })
+      if (!response.ok) throw new Error(`upstream_http_${response.status}`)
+      return (await provider.parse(response)).slice(0, 12)
+    } finally {
+      clearTimeout(sourceTimer)
+      overall.signal.removeEventListener('abort', abort)
+    }
+  })
+  try {
+    const settled = await Promise.race([Promise.allSettled(requests), deadline])
+    if (settled === null) return { papers: [], failedSources: providers.map(provider => provider.source) }
+    const failedSources: PaperSource[] = []
+    const papers: Paper[] = []
+    settled.forEach((result, index) => {
+      if (result.status === 'fulfilled') papers.push(...result.value)
+      else failedSources.push(providers[index].source)
+    })
+    return { papers: mergePapers(papers).slice(0, 12), failedSources }
+  } finally {
+    clearTimeout(timer!)
+  }
+}
diff --git "a/.superpowers\\sdd\\2026-11-06-studyhack-workbench\\task-5-fix-1-head/package.json" "b/.superpowers\\sdd\\2026-11-06-studyhack-workbench\\task-6-head/package.json"
index 91e6c75..744a662 100644
--- "a/.superpowers\\sdd\\2026-11-06-studyhack-workbench\\task-5-fix-1-head/package.json"
+++ "b/.superpowers\\sdd\\2026-11-06-studyhack-workbench\\task-6-head/package.json"
@@ -1,18 +1,19 @@
 {
   "name": "yanban-studyhack",
   "version": "0.1.0",
   "private": true,
   "type": "module",
   "engines": { "node": ">=24.0.0" },
   "scripts": {
     "dev": "vite --host 127.0.0.1",
+    "dev:function": "node dev/server.mjs",
     "build": "node scripts/build.mjs",
     "preview": "vite preview --host 127.0.0.1",
     "test": "vitest run",
     "test:watch": "vitest",
     "typecheck": "tsc --noEmit"
   },
   "dependencies": {
     "react": "19.2.6",
     "react-dom": "19.2.6"
   },
diff --git "a/.superpowers\\sdd\\2026-11-06-studyhack-workbench\\task-6-head/tests/handler-search.test.ts" "b/.superpowers\\sdd\\2026-11-06-studyhack-workbench\\task-6-head/tests/handler-search.test.ts"
new file mode 100644
index 0000000..0eae3a6
--- /dev/null
+++ "b/.superpowers\\sdd\\2026-11-06-studyhack-workbench\\task-6-head/tests/handler-search.test.ts"
@@ -0,0 +1,111 @@
+import { describe, expect, it, vi } from 'vitest'
+import { APP_VERSION as browserVersion } from '../src/config'
+import { APP_VERSION } from '../functions/config'
+import { createHandler, type HandlerDeps } from '../functions/handler'
+import type { SearchResult } from '../functions/providers/search'
+
+const emptyResult: SearchResult = { papers: [], failedSources: [] }
+
+function request(path: string, method = 'GET'): Request {
+  return new Request(`https://site.example${path}`, { method })
+}
+
+describe('search and health routes', () => {
+  it('keeps server and browser application versions equal', () => {
+    expect(APP_VERSION).toBe(browserVersion)
+  })
+
+  it('returns the exact default health payload without configured dependencies', async () => {
+    const response = await createHandler()(request('/functions/v1/app/health'))
+    expect(response.status).toBe(200)
+    expect(await response.json()).toEqual({
+      ok: true,
+      version: '0.1.0',
+      search: 'not_configured',
+      compare: 'not_configured',
+    })
+  })
+
+  it('reports configured dependencies without calling any provider', async () => {
+    const deps: HandlerDeps = {
+      search: vi.fn().mockResolvedValue(emptyResult),
+      compare: vi.fn(),
+      quota: { claim: vi.fn().mockResolvedValue('claimed') },
+      now: vi.fn(() => new Date('2026-11-06T00:00:00Z')),
+    }
+    const response = await createHandler(deps)(request('/health'))
+
+    expect(response.status).toBe(200)
+    expect(await response.json()).toEqual({
+      ok: true,
+      version: APP_VERSION,
+      search: 'configured',
+      compare: 'configured',
+    })
+    expect(deps.search).not.toHaveBeenCalled()
+    expect(deps.compare).not.toHaveBeenCalled()
+    expect(deps.quota.claim).not.toHaveBeenCalled()
+    expect(deps.now).not.toHaveBeenCalled()
+  })
+
+  it('returns service_not_configured only when the unconfigured search route is used', async () => {
+    const response = await createHandler()(request('/search?q=learning'))
+    expect(response.status).toBe(503)
+    expect(await response.json()).toEqual({ error: 'service_not_configured' })
+  })
+
+  it.each([
+    '/search?q=learning',
+    '/functions/v1/app/search?q=learning',
+    '/functions/v1/physical-function-name/search?q=learning',
+  ])('serves GET search at %s through the injected dependency', async path => {
+    const search = vi.fn().mockResolvedValue(emptyResult)
+    const compare = vi.fn()
+    const claim = vi.fn()
+    const response = await createHandler({ search, compare, quota: { claim } })(request(path))
+
+    expect(response.status).toBe(200)
+    expect(await response.json()).toEqual(emptyResult)
+    expect(search).toHaveBeenCalledWith('learning')
+    expect(compare).not.toHaveBeenCalled()
+    expect(claim).not.toHaveBeenCalled()
+  })
+
+  it('trims a valid query before searching', async () => {
+    const search = vi.fn().mockResolvedValue(emptyResult)
+    const response = await createHandler({ search })(request('/search?q=%20learning%20'))
+    expect(response.status).toBe(200)
+    expect(search).toHaveBeenCalledWith('learning')
+  })
+
+  it('rejects an empty query before reading route dependencies', async () => {
+    const search = vi.fn()
+    const response = await createHandler({ search })(request('/functions/v1/app/search?q=%20%20'))
+    expect(response.status).toBe(400)
+    expect(await response.json()).toEqual({ error: 'invalid_input' })
+    expect(search).not.toHaveBeenCalled()
+  })
+
+  it('rejects POST search without invoking search', async () => {
+    const search = vi.fn()
+    const response = await createHandler({ search })(request('/functions/v1/app/search?q=learning', 'POST'))
+    expect(response.status).toBe(405)
+    expect(await response.json()).toEqual({ error: 'method_not_allowed' })
+    expect(search).not.toHaveBeenCalled()
+  })
+
+  it('returns 404 for unknown deep paths', async () => {
+    const search = vi.fn()
+    const response = await createHandler({ search })(request('/functions/v1/app/search/unknown?q=learning'))
+    expect(response.status).toBe(404)
+    expect(await response.json()).toEqual({ error: 'not_found' })
+    expect(search).not.toHaveBeenCalled()
+  })
+
+  it('does not expose an upstream error body to the browser', async () => {
+    const search = vi.fn().mockRejectedValue(new Error('secret upstream response'))
+    const response = await createHandler({ search })(request('/search?q=learning'))
+    expect(response.status).toBe(500)
+    expect(await response.json()).toEqual({ error: 'internal_error' })
+  })
+})
diff --git "a/.superpowers\\sdd\\2026-11-06-studyhack-workbench\\task-6-head/tests/search.test.ts" "b/.superpowers\\sdd\\2026-11-06-studyhack-workbench\\task-6-head/tests/search.test.ts"
new file mode 100644
index 0000000..6c450bd
--- /dev/null
+++ "b/.superpowers\\sdd\\2026-11-06-studyhack-workbench\\task-6-head/tests/search.test.ts"
@@ -0,0 +1,192 @@
+import { afterEach, describe, expect, it, vi } from 'vitest'
+import { parseArxiv, parseCrossref, parseOpenAlex } from '../functions/providers/parsers'
+import { searchAll } from '../functions/providers/search'
+
+const crossrefFixture = {
+  status: 'ok',
+  'message-type': 'work-list',
+  'message-version': '1.0.0',
+  message: {
+    'total-results': 1,
+    items: [{
+      DOI: '10.1000/StudyHack',
+      title: ['A &amp; B of Learning'],
+      abstract: '<jats:p>Evidence &lt;inside&gt; &amp; &#169; 2026.</jats:p>',
+      author: [{ given: 'Ada', family: 'Lovelace' }],
+      issued: { 'date-parts': [[2024, 5, 1]] },
+      URL: 'https://doi.org/10.1000/StudyHack',
+      type: 'journal-article',
+    }],
+  },
+}
+
+const openAlexFixture = {
+  meta: { count: 1, db_response_time_ms: 1, page: 1, per_page: 12 },
+  results: [{
+    id: 'https://openalex.org/W123',
+    doi: 'https://doi.org/10.1000/openalex',
+    title: 'Open Learning',
+    display_name: 'Open Learning',
+    publication_year: 2023,
+    publication_date: '2023-04-01',
+    abstract_inverted_index: { We: [0], reconstruct: [1], abstracts: [2], faithfully: [3] },
+    authorships: [{ author: { id: 'https://openalex.org/A1', display_name: 'Grace Hopper' } }],
+    primary_location: { landing_page_url: 'https://example.edu/open-learning' },
+  }],
+}
+
+const arxivFixture = `<?xml version="1.0" encoding="UTF-8"?>
+<feed xmlns="http://www.w3.org/2005/Atom" xmlns:arxiv="http://arxiv.org/schemas/atom">
+  <title>ArXiv Query</title>
+  <entry>
+    <id>http://arxiv.org/abs/2303.11366v1</id>
+    <published>2023-03-20T00:00:00Z</published>
+    <updated>2023-03-20T00:00:00Z</updated>
+    <title>Reflexion &amp; Learning</title>
+    <summary>Agents learn from &lt;feedback&gt;.</summary>
+    <author><name>Alice Example</name></author>
+    <arxiv:doi>10.1000/reflexion</arxiv:doi>
+  </entry>
+</feed>`
+
+const emptyCrossref = { message: { items: [] } }
+const emptyOpenAlex = { results: [] }
+const emptyArxiv = '<feed xmlns="http://www.w3.org/2005/Atom"></feed>'
+
+function emptySourceResponse(url: URL): Response {
+  if (url.hostname === 'api.crossref.org') return Response.json(emptyCrossref)
+  if (url.hostname === 'api.openalex.org') return Response.json(emptyOpenAlex)
+  return new Response(emptyArxiv, { status: 200 })
+}
+
+afterEach(() => {
+  vi.useRealTimers()
+})
+
+describe('fixed literature parsers', () => {
+  it('parses Crossref metadata and removes JATS markup while decoding entities', () => {
+    expect(parseCrossref(crossrefFixture)).toHaveLength(1)
+    expect(parseCrossref(crossrefFixture)[0]).toMatchObject({
+      title: 'A & B of Learning',
+      abstract: 'Evidence <inside> & © 2026.',
+      doi: '10.1000/StudyHack',
+      year: 2024,
+      url: 'https://doi.org/10.1000/StudyHack',
+      source: 'crossref',
+    })
+  })
+
+  it('reconstructs an OpenAlex abstract from its inverted index', () => {
+    expect(parseOpenAlex(openAlexFixture)[0]).toMatchObject({
+      title: 'Open Learning',
+      abstract: 'We reconstruct abstracts faithfully',
+      doi: 'https://doi.org/10.1000/openalex',
+      year: 2023,
+      url: 'https://example.edu/open-learning',
+      source: 'openalex',
+    })
+  })
+
+  it('parses only trusted arXiv Atom entries', () => {
+    expect(parseArxiv(arxivFixture)[0]).toMatchObject({
+      id: '2303.11366',
+      title: 'Reflexion & Learning',
+      abstract: 'Agents learn from <feedback>.',
+      doi: '10.1000/reflexion',
+      year: 2023,
+      url: 'https://arxiv.org/abs/2303.11366v1',
+      source: 'arxiv',
+    })
+    expect(() => parseArxiv('<html><entry>not an Atom feed</entry></html>')).toThrow('invalid_arxiv_atom')
+  })
+})
+
+describe('searchAll', () => {
+  it('returns successful papers and exact failed sources after a timeout and a 429', async () => {
+    vi.useFakeTimers()
+    const fetchFake = vi.fn((input: RequestInfo | URL, init?: RequestInit) => {
+      const url = new URL(String(input))
+      if (url.hostname === 'api.crossref.org') {
+        return new Promise<Response>((_resolve, reject) => {
+          init?.signal?.addEventListener('abort', () => reject(new DOMException('Aborted', 'AbortError')), { once: true })
+        })
+      }
+      if (url.hostname === 'export.arxiv.org') return Promise.resolve(new Response('limited', { status: 429 }))
+      return Promise.resolve(Response.json(openAlexFixture))
+    })
+
+    const pending = searchAll('learning', { fetch: fetchFake as typeof fetch })
+    await vi.advanceTimersByTimeAsync(8_000)
+    const result = await pending
+
+    expect(result.papers).toHaveLength(1)
+    expect(result.papers[0].source).toBe('openalex')
+    expect(result.failedSources).toEqual(['crossref', 'arxiv'])
+  })
+
+  it('enforces the overall 12 second deadline when fetches ignore abort signals', async () => {
+    vi.useFakeTimers()
+    const fetchFake = vi.fn(() => new Promise<Response>(() => undefined))
+    const pending = searchAll('learning', { fetch: fetchFake as typeof fetch })
+    await vi.advanceTimersByTimeAsync(12_000)
+
+    await expect(pending).resolves.toEqual({
+      papers: [],
+      failedSources: ['crossref', 'openalex', 'arxiv'],
+    })
+    expect(fetchFake).toHaveBeenCalledTimes(3)
+  })
+
+  it('rejects empty and overlong queries without fetching', async () => {
+    const fetchFake = vi.fn()
+    await expect(searchAll('   ', { fetch: fetchFake })).rejects.toThrow('invalid_input')
+    await expect(searchAll('x'.repeat(121), { fetch: fetchFake })).rejects.toThrow('invalid_input')
+    expect(fetchFake).not.toHaveBeenCalled()
+  })
+
+  it('uses only fixed endpoints and returns at most 12 merged papers', async () => {
+    const requests: URL[] = []
+    const fetchFake = vi.fn((input: RequestInfo | URL) => {
+      const url = new URL(String(input))
+      requests.push(url)
+      if (url.hostname === 'api.crossref.org') {
+        return Promise.resolve(Response.json({
+          message: {
+            items: Array.from({ length: 13 }, (_, index) => ({
+              DOI: `10.1000/${index}`,
+              title: [`Paper ${index}`],
+              issued: { 'date-parts': [[2026]] },
+              URL: `https://doi.org/10.1000/${index}`,
+            })),
+          },
+        }))
+      }
+      return Promise.resolve(emptySourceResponse(url))
+    })
+
+    const result = await searchAll('  learning  ', { fetch: fetchFake as typeof fetch })
+    expect(result.papers).toHaveLength(12)
+    expect(requests.map(url => `${url.origin}${url.pathname}`)).toEqual([
+      'https://api.crossref.org/works',
+      'https://api.openalex.org/works',
+      'https://export.arxiv.org/api/query',
+    ])
+    expect(requests[0].searchParams.get('query.bibliographic')).toBe('learning')
+    expect(requests[0].searchParams.get('rows')).toBe('12')
+    expect(requests[1].searchParams.get('per-page')).toBe('12')
+    expect(requests[2].searchParams.get('max_results')).toBe('12')
+  })
+
+  it('marks malformed arXiv XML as a failed source instead of an empty success', async () => {
+    const fetchFake = vi.fn((input: RequestInfo | URL) => {
+      const url = new URL(String(input))
+      if (url.hostname === 'export.arxiv.org') return Promise.resolve(new Response('<feed>broken'))
+      return Promise.resolve(emptySourceResponse(url))
+    })
+
+    await expect(searchAll('learning', { fetch: fetchFake as typeof fetch })).resolves.toEqual({
+      papers: [],
+      failedSources: ['arxiv'],
+    })
+  })
+})
diff --git "a/.superpowers\\sdd\\2026-11-06-studyhack-workbench\\task-5-fix-1-head/tsconfig.json" "b/.superpowers\\sdd\\2026-11-06-studyhack-workbench\\task-6-head/tsconfig.json"
index 6cfc675..be7b283 100644
--- "a/.superpowers\\sdd\\2026-11-06-studyhack-workbench\\task-5-fix-1-head/tsconfig.json"
+++ "b/.superpowers\\sdd\\2026-11-06-studyhack-workbench\\task-6-head/tsconfig.json"
@@ -1,17 +1,18 @@
 {
   "compilerOptions": {
     "target": "ES2022",
     "lib": ["ES2022", "DOM", "DOM.Iterable"],
     "strict": true,
     "noEmit": true,
     "module": "ESNext",
     "moduleResolution": "Bundler",
+    "allowImportingTsExtensions": true,
     "resolveJsonModule": true,
     "isolatedModules": true,
     "jsx": "react-jsx",
     "types": ["node", "vite/client"],
     "skipLibCheck": true
   },
   "include": ["src", "functions/core", "functions/providers", "functions/handler.ts", "functions/quota.ts", "tests", "vite.config.ts"],
   "exclude": ["node_modules", "dist", "functions/index.ts", "functions/platform", "dev"]
 }
```
