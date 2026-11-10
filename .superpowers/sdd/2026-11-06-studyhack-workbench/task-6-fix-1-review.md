# Task 6 fix round 1 scoped review package

Plan: D:/AIC智能体互联/code/yanban-studyhack/docs/superpowers/plans/2026-11-06-studyhack-workbench.md
Base: .superpowers\sdd\2026-11-06-studyhack-workbench\task-6-head
Head: .superpowers\sdd\2026-11-06-studyhack-workbench\task-6-fix-1-head
Head manifest: .superpowers\sdd\2026-11-06-studyhack-workbench\task-6-fix-1-head.sha256

Standalone no-Git snapshots; diff exit 1 means differences.

## Diff stat

```text
 .../functions/providers/parsers.ts"                |  25 ++-
 .../functions/providers/search.ts"                 |   9 +-
 .../tests/handler-search.test.ts"                  |  15 ++
 .../tests/search.test.ts"                          | 193 +++++++++++++++++++++
 4 files changed, 237 insertions(+), 5 deletions(-)
```

## Full diff

```diff
diff --git "a/.superpowers\\sdd\\2026-11-06-studyhack-workbench\\task-6-head/functions/providers/parsers.ts" "b/.superpowers\\sdd\\2026-11-06-studyhack-workbench\\task-6-fix-1-head/functions/providers/parsers.ts"
index 9ec82fc..038b8de 100644
--- "a/.superpowers\\sdd\\2026-11-06-studyhack-workbench\\task-6-head/functions/providers/parsers.ts"
+++ "b/.superpowers\\sdd\\2026-11-06-studyhack-workbench\\task-6-fix-1-head/functions/providers/parsers.ts"
@@ -55,21 +55,21 @@ function authorsFromCrossref(value: unknown): string[] {
   })
 }
 
 export function parseCrossref(payload: unknown): Paper[] {
   const message = object(object(payload).message)
   if (!Array.isArray(message.items)) throw new Error('invalid_provider_response')
   return message.items.slice(0, MAX_RESULTS).flatMap(value => {
     if (!value || typeof value !== 'object') return []
     const item = value as ObjectValue
     const titleValue = Array.isArray(item.title) ? item.title[0] : item.title
-    const title = normalizedText(decodeEntities(text(titleValue, MAX_TITLE)), MAX_TITLE)
+    const title = cleanMarkup(titleValue, MAX_TITLE)
     if (!title) return []
     const doi = text(item.DOI, 500) || null
     const url = text(item.URL) || (doi ? `https://doi.org/${doi}` : '')
     const dateParts = item.issued && typeof item.issued === 'object'
       ? (item.issued as ObjectValue)['date-parts'] : null
     const issuedYear = Array.isArray(dateParts) && Array.isArray(dateParts[0]) ? dateParts[0][0] : null
     return [makePaper('crossref', {
       id: text(doi || url), title,
       abstract: cleanMarkup(item.abstract, MAX_ABSTRACT),
       authors: authorsFromCrossref(item.author), year: year(issuedYear), doi, url,
@@ -116,25 +116,48 @@ export function parseOpenAlex(payload: unknown): Paper[] {
       url: text(location.landing_page_url) || id,
     })]
   })
 }
 
 function xmlTag(entry: string, name: string): string {
   const match = entry.match(new RegExp(`<(?:[\\w.-]+:)?${name}(?:\\s[^>]*)?>([\\s\\S]*?)<\\/(?:[\\w.-]+:)?${name}\\s*>`))
   return match ? decodeEntities(match[1]).trim() : ''
 }
 
+// Minimal balanced-tag check for the Atom shape arXiv returns: strip the XML declaration,
+// comments and CDATA, then require every start tag to be closed by its matching end tag.
+// Namespaced and self-closing tags are supported; this is deliberately not a full XML
+// parser and never resolves external entities, so anything unrecognised fails closed.
+function assertBalancedAtom(xml: string): void {
+  const body = xml
+    .replace(/<!--[\s\S]*?-->/g, ' ')
+    .replace(/<!\[CDATA\[[\s\S]*?\]\]>/g, ' ')
+    .replace(/<\?[\s\S]*?\?>/g, ' ')
+  const tags = /<(\/?)([A-Za-z_][^\s<>]*)([^<>]*)>/g
+  const open: string[] = []
+  const rest = body.replace(tags, (_tag, closing: string, name: string, attributes: string) => {
+    if (closing) {
+      if (open.pop() !== name) throw new Error('invalid_arxiv_atom')
+    } else if (!attributes.trimEnd().endsWith('/')) {
+      open.push(name)
+    }
+    return ''
+  })
+  if (open.length || rest.includes('<')) throw new Error('invalid_arxiv_atom')
+}
+
 export function parseArxiv(xml: string): Paper[] {
   const feed = xml.match(/<feed(?:\s[^>]*)?>/)
   if (!feed || !/xmlns=(["'])http:\/\/www\.w3\.org\/2005\/Atom\1/.test(feed[0]) || !xml.includes('</feed>')) {
     throw new Error('invalid_arxiv_atom')
   }
+  assertBalancedAtom(xml)
   const starts = xml.match(/<entry(?:\s[^>]*)?>/g) ?? []
   const entries = [...xml.matchAll(/<entry(?:\s[^>]*)?>([\s\S]*?)<\/entry>/g)]
   if (starts.length !== entries.length) throw new Error('invalid_arxiv_atom')
   return entries.slice(0, MAX_RESULTS).map(match => {
     const entry = match[1]
     const url = text(xmlTag(entry, 'id')).replace(/^http:/, 'https:')
     const trusted = /^https:\/\/arxiv\.org\/abs\/([A-Za-z0-9._/-]+)$/.exec(url)
     if (!trusted) throw new Error('invalid_arxiv_entry')
     const title = normalizedText(xmlTag(entry, 'title'), MAX_TITLE)
     if (!title) throw new Error('invalid_arxiv_entry')
diff --git "a/.superpowers\\sdd\\2026-11-06-studyhack-workbench\\task-6-head/functions/providers/search.ts" "b/.superpowers\\sdd\\2026-11-06-studyhack-workbench\\task-6-fix-1-head/functions/providers/search.ts"
index b1375a4..76e5e90 100644
--- "a/.superpowers\\sdd\\2026-11-06-studyhack-workbench\\task-6-head/functions/providers/search.ts"
+++ "b/.superpowers\\sdd\\2026-11-06-studyhack-workbench\\task-6-fix-1-head/functions/providers/search.ts"
@@ -37,40 +37,41 @@ const providers: Provider[] = [
     async parse(response) { return parseArxiv(await response.text()) },
   },
 ]
 
 export async function searchAll(query: string, deps: SearchDeps = {}): Promise<SearchResult> {
   const normalized = query.trim()
   if (!normalized || normalized.length > 120) throw new Error('invalid_input')
   const fetchImpl = deps.fetch ?? globalThis.fetch
   const overall = new AbortController()
   let timer: ReturnType<typeof setTimeout>
-  const deadline = new Promise<null>(resolve => {
-    timer = setTimeout(() => { overall.abort(); resolve(null) }, 12_000)
+  const deadline = new Promise<never>((_resolve, reject) => {
+    timer = setTimeout(() => { overall.abort(); reject(new Error('upstream_timeout')) }, 12_000)
   })
   const requests = providers.map(async provider => {
     const controller = new AbortController()
     const abort = () => controller.abort()
     const sourceTimer = setTimeout(abort, 8_000)
     overall.signal.addEventListener('abort', abort, { once: true })
     try {
       const response = await fetchImpl(provider.url(normalized), { signal: controller.signal })
       if (!response.ok) throw new Error(`upstream_http_${response.status}`)
       return (await provider.parse(response)).slice(0, 12)
     } finally {
       clearTimeout(sourceTimer)
       overall.signal.removeEventListener('abort', abort)
     }
   })
   try {
-    const settled = await Promise.race([Promise.allSettled(requests), deadline])
-    if (settled === null) return { papers: [], failedSources: providers.map(provider => provider.source) }
+    // Each provider races the shared deadline individually, so a provider that already
+    // fulfilled keeps its papers when the deadline fires; only pending ones settle failed.
+    const settled = await Promise.allSettled(requests.map(request => Promise.race([request, deadline])))
     const failedSources: PaperSource[] = []
     const papers: Paper[] = []
     settled.forEach((result, index) => {
       if (result.status === 'fulfilled') papers.push(...result.value)
       else failedSources.push(providers[index].source)
     })
     return { papers: mergePapers(papers).slice(0, 12), failedSources }
   } finally {
     clearTimeout(timer!)
   }
diff --git "a/.superpowers\\sdd\\2026-11-06-studyhack-workbench\\task-6-head/tests/handler-search.test.ts" "b/.superpowers\\sdd\\2026-11-06-studyhack-workbench\\task-6-fix-1-head/tests/handler-search.test.ts"
index 0eae3a6..9664de0 100644
--- "a/.superpowers\\sdd\\2026-11-06-studyhack-workbench\\task-6-head/tests/handler-search.test.ts"
+++ "b/.superpowers\\sdd\\2026-11-06-studyhack-workbench\\task-6-fix-1-head/tests/handler-search.test.ts"
@@ -95,17 +95,32 @@ describe('search and health routes', () => {
   })
 
   it('returns 404 for unknown deep paths', async () => {
     const search = vi.fn()
     const response = await createHandler({ search })(request('/functions/v1/app/search/unknown?q=learning'))
     expect(response.status).toBe(404)
     expect(await response.json()).toEqual({ error: 'not_found' })
     expect(search).not.toHaveBeenCalled()
   })
 
+  it('rejects a 121 character query with 400 before invoking search', async () => {
+    const search = vi.fn()
+    const response = await createHandler({ search })(request(`/search?q=${'x'.repeat(121)}`))
+    expect(response.status).toBe(400)
+    expect(await response.json()).toEqual({ error: 'invalid_input' })
+    expect(search).not.toHaveBeenCalled()
+  })
+
+  it('accepts a 120 character query at the upper bound', async () => {
+    const search = vi.fn().mockResolvedValue(emptyResult)
+    const response = await createHandler({ search })(request(`/search?q=${'x'.repeat(120)}`))
+    expect(response.status).toBe(200)
+    expect(search).toHaveBeenCalledWith('x'.repeat(120))
+  })
+
   it('does not expose an upstream error body to the browser', async () => {
     const search = vi.fn().mockRejectedValue(new Error('secret upstream response'))
     const response = await createHandler({ search })(request('/search?q=learning'))
     expect(response.status).toBe(500)
     expect(await response.json()).toEqual({ error: 'internal_error' })
   })
 })
diff --git "a/.superpowers\\sdd\\2026-11-06-studyhack-workbench\\task-6-head/tests/search.test.ts" "b/.superpowers\\sdd\\2026-11-06-studyhack-workbench\\task-6-fix-1-head/tests/search.test.ts"
index 6c450bd..7c514f0 100644
--- "a/.superpowers\\sdd\\2026-11-06-studyhack-workbench\\task-6-head/tests/search.test.ts"
+++ "b/.superpowers\\sdd\\2026-11-06-studyhack-workbench\\task-6-fix-1-head/tests/search.test.ts"
@@ -46,20 +46,55 @@ const arxivFixture = `<?xml version="1.0" encoding="UTF-8"?>
     <summary>Agents learn from &lt;feedback&gt;.</summary>
     <author><name>Alice Example</name></author>
     <arxiv:doi>10.1000/reflexion</arxiv:doi>
   </entry>
 </feed>`
 
 const emptyCrossref = { message: { items: [] } }
 const emptyOpenAlex = { results: [] }
 const emptyArxiv = '<feed xmlns="http://www.w3.org/2005/Atom"></feed>'
 
+// Trusted Atom namespace, but `<broken>` is never closed and `</feed>` mismatches it.
+const brokenAtomFeed = '<feed xmlns="http://www.w3.org/2005/Atom"><broken></feed>'
+// One complete entry followed by an unclosed mismatching element.
+const entryThenBrokenAtomFeed = `<?xml version="1.0" encoding="UTF-8"?>
+<feed xmlns="http://www.w3.org/2005/Atom">
+  <title>ArXiv Query</title>
+  <entry>
+    <id>http://arxiv.org/abs/2303.11366v1</id>
+    <title>Reflexion &amp; Learning</title>
+  </entry>
+  <broken>
+</feed>`
+// The document shape arXiv actually returns: declaration, comment, prefixed and
+// self-closing tags, quoted attributes and encoded entities inside text.
+const realisticAtomFeed = `<?xml version="1.0" encoding="UTF-8"?>
+<!-- generated by arxiv.org -->
+<feed xmlns:os="http://a9.com/-/spec/opensearch/1.1/" xmlns:arxiv="http://arxiv.org/schemas/atom" xmlns="http://www.w3.org/2005/Atom">
+  <title type="html">arXiv Query: search_query=all:learning</title>
+  <id>https://arxiv.org/api/query</id>
+  <updated>2026-11-06T00:00:00Z</updated>
+  <os:totalResults>1</os:totalResults>
+  <entry>
+    <id>http://arxiv.org/abs/2401.00001v2</id>
+    <published>2026-01-15T00:00:00Z</published>
+    <updated>2026-02-01T00:00:00Z</updated>
+    <title type="html">A &lt;Grounded&gt; Study of &amp; Learning</title>
+    <summary>Abstract with &#169; and &amp; symbols.</summary>
+    <arxiv:comment>12 pages, 3 figures</arxiv:comment>
+    <link href="https://arxiv.org/abs/2401.00001v2" rel="primary" type="text/html"/>
+    <link href="http://arxiv.org/pdf/2401.00001v2" rel="related" type="application/pdf"/>
+    <author><name>Ada Lovelace</name></author>
+    <arxiv:doi>10.1000/grounded</arxiv:doi>
+  </entry>
+</feed>`
+
 function emptySourceResponse(url: URL): Response {
   if (url.hostname === 'api.crossref.org') return Response.json(emptyCrossref)
   if (url.hostname === 'api.openalex.org') return Response.json(emptyOpenAlex)
   return new Response(emptyArxiv, { status: 200 })
 }
 
 afterEach(() => {
   vi.useRealTimers()
 })
 
@@ -69,20 +104,36 @@ describe('fixed literature parsers', () => {
     expect(parseCrossref(crossrefFixture)[0]).toMatchObject({
       title: 'A & B of Learning',
       abstract: 'Evidence <inside> & © 2026.',
       doi: '10.1000/StudyHack',
       year: 2024,
       url: 'https://doi.org/10.1000/StudyHack',
       source: 'crossref',
     })
   })
 
+  it('removes JATS markup from Crossref titles while decoding entities', () => {
+    const payload = {
+      message: {
+        items: [{
+          DOI: '10.1000/jats-title',
+          title: ['Deep <jats:italic>  Reinforcement  </jats:italic> &amp;   Planning'],
+          author: [{ given: 'Ada', family: 'Lovelace' }],
+          issued: { 'date-parts': [[2025, 1, 1]] },
+          URL: 'https://doi.org/10.1000/jats-title',
+        }],
+      },
+    }
+    expect(parseCrossref(payload)).toHaveLength(1)
+    expect(parseCrossref(payload)[0].title).toBe('Deep Reinforcement & Planning')
+  })
+
   it('reconstructs an OpenAlex abstract from its inverted index', () => {
     expect(parseOpenAlex(openAlexFixture)[0]).toMatchObject({
       title: 'Open Learning',
       abstract: 'We reconstruct abstracts faithfully',
       doi: 'https://doi.org/10.1000/openalex',
       year: 2023,
       url: 'https://example.edu/open-learning',
       source: 'openalex',
     })
   })
@@ -92,20 +143,79 @@ describe('fixed literature parsers', () => {
       id: '2303.11366',
       title: 'Reflexion & Learning',
       abstract: 'Agents learn from <feedback>.',
       doi: '10.1000/reflexion',
       year: 2023,
       url: 'https://arxiv.org/abs/2303.11366v1',
       source: 'arxiv',
     })
     expect(() => parseArxiv('<html><entry>not an Atom feed</entry></html>')).toThrow('invalid_arxiv_atom')
   })
+
+  it('rejects structurally malformed Atom instead of an empty or partial success', () => {
+    expect(() => parseArxiv(brokenAtomFeed)).toThrow('invalid_arxiv_atom')
+    expect(() => parseArxiv(entryThenBrokenAtomFeed)).toThrow('invalid_arxiv_atom')
+  })
+
+  it('still accepts the Atom shapes arXiv really returns', () => {
+    const papers = parseArxiv(realisticAtomFeed)
+    expect(papers).toHaveLength(1)
+    expect(papers[0]).toMatchObject({
+      id: '2401.00001',
+      title: 'A <Grounded> Study of & Learning',
+      abstract: 'Abstract with © and & symbols.',
+      authors: ['Ada Lovelace'],
+      year: 2026,
+      doi: '10.1000/grounded',
+      url: 'https://arxiv.org/abs/2401.00001v2',
+      source: 'arxiv',
+    })
+  })
+
+  it('caps response fields and authors and rejects an untrusted arXiv entry URL', () => {
+    const [crossref] = parseCrossref({
+      message: { items: [{
+        DOI: '10.1000/limits',
+        title: [`T${'x'.repeat(2_000)}`],
+        abstract: `<jats:p>${'a'.repeat(20_000)}</jats:p>`,
+        author: Array.from({ length: 60 }, (_, index) => ({ given: `Given${index}`, family: `Family${index}` })),
+        URL: `https://doi.org/10.1000/limits${'y'.repeat(5_000)}`,
+        issued: { 'date-parts': [[2026]] },
+      }] },
+    })
+    expect(crossref.title).toHaveLength(1_000)
+    expect(crossref.abstract).toHaveLength(12_000)
+    expect(crossref.authors).toHaveLength(50)
+    expect(crossref.url).toHaveLength(2_048)
+    expect(crossref.doi).toBe('10.1000/limits')
+
+    const [openAlex] = parseOpenAlex({ results: [{
+      id: 'https://openalex.org/W-limits',
+      title: 'Limits',
+      publication_year: 2026,
+      authorships: Array.from({ length: 60 }, (_, index) => ({ author: { display_name: `Author ${index}` } })),
+      abstract_inverted_index: Object.fromEntries(
+        Array.from({ length: 20_000 }, (_, index) => [`word${index}`, [index]]),
+      ),
+    }] })
+    expect(openAlex.authors).toHaveLength(50)
+    expect(openAlex.abstract).toHaveLength(12_000)
+    expect(openAlex.url).toBe('https://openalex.org/W-limits')
+    expect(openAlex.doi).toBeNull()
+
+    const manyAuthors = Array.from({ length: 60 }, (_, index) => `<author><name>Author ${index}</name></author>`).join('')
+    const feed = (entryId: string) =>
+      `<feed xmlns="http://www.w3.org/2005/Atom"><entry><id>${entryId}</id><title>Trusted</title>${manyAuthors}</entry></feed>`
+    expect(parseArxiv(feed('http://arxiv.org/abs/2303.11366v1'))[0].authors).toHaveLength(50)
+    expect(() => parseArxiv(feed('https://evil.example/abs/2303.11366'))).toThrow('invalid_arxiv_entry')
+    expect(() => parseArxiv(feed('https://arxiv.org/abs'))).toThrow('invalid_arxiv_entry')
+  })
 })
 
 describe('searchAll', () => {
   it('returns successful papers and exact failed sources after a timeout and a 429', async () => {
     vi.useFakeTimers()
     const fetchFake = vi.fn((input: RequestInfo | URL, init?: RequestInit) => {
       const url = new URL(String(input))
       if (url.hostname === 'api.crossref.org') {
         return new Promise<Response>((_resolve, reject) => {
           init?.signal?.addEventListener('abort', () => reject(new DOMException('Aborted', 'AbortError')), { once: true })
@@ -130,20 +240,54 @@ describe('searchAll', () => {
     const pending = searchAll('learning', { fetch: fetchFake as typeof fetch })
     await vi.advanceTimersByTimeAsync(12_000)
 
     await expect(pending).resolves.toEqual({
       papers: [],
       failedSources: ['crossref', 'openalex', 'arxiv'],
     })
     expect(fetchFake).toHaveBeenCalledTimes(3)
   })
 
+  it('keeps already fulfilled providers when the overall 12 second deadline expires', async () => {
+    vi.useFakeTimers()
+    const unhandled: unknown[] = []
+    const capture = (reason: unknown) => unhandled.push(reason)
+    process.on('unhandledRejection', capture)
+    try {
+      const fetchFake = vi.fn((input: RequestInfo | URL) => {
+        const url = new URL(String(input))
+        // Crossref never settles and never registers an abort listener.
+        if (url.hostname === 'api.crossref.org') return new Promise<Response>(() => undefined)
+        if (url.hostname === 'api.openalex.org') return Promise.resolve(Response.json(openAlexFixture))
+        return Promise.resolve(new Response(emptyArxiv, { status: 200 }))
+      })
+
+      const pending = searchAll('learning', { fetch: fetchFake as typeof fetch })
+      let settledEarly = false
+      void pending.then(() => { settledEarly = true })
+      await vi.advanceTimersByTimeAsync(11_999)
+      expect(settledEarly).toBe(false)
+      await vi.advanceTimersByTimeAsync(1)
+      const result = await pending
+      await vi.advanceTimersByTimeAsync(1_000)
+
+      expect(result.papers).toHaveLength(1)
+      expect(result.papers[0].source).toBe('openalex')
+      expect(result.papers[0].title).toBe('Open Learning')
+      expect(result.failedSources).toEqual(['crossref'])
+      expect(fetchFake).toHaveBeenCalledTimes(3)
+      expect(unhandled).toEqual([])
+    } finally {
+      process.off('unhandledRejection', capture)
+    }
+  })
+
   it('rejects empty and overlong queries without fetching', async () => {
     const fetchFake = vi.fn()
     await expect(searchAll('   ', { fetch: fetchFake })).rejects.toThrow('invalid_input')
     await expect(searchAll('x'.repeat(121), { fetch: fetchFake })).rejects.toThrow('invalid_input')
     expect(fetchFake).not.toHaveBeenCalled()
   })
 
   it('uses only fixed endpoints and returns at most 12 merged papers', async () => {
     const requests: URL[] = []
     const fetchFake = vi.fn((input: RequestInfo | URL) => {
@@ -182,11 +326,60 @@ describe('searchAll', () => {
       const url = new URL(String(input))
       if (url.hostname === 'export.arxiv.org') return Promise.resolve(new Response('<feed>broken'))
       return Promise.resolve(emptySourceResponse(url))
     })
 
     await expect(searchAll('learning', { fetch: fetchFake as typeof fetch })).resolves.toEqual({
       papers: [],
       failedSources: ['arxiv'],
     })
   })
+
+  it('marks namespaced but structurally malformed arXiv documents as a failed source', async () => {
+    for (const malformed of [brokenAtomFeed, entryThenBrokenAtomFeed]) {
+      const fetchFake = vi.fn((input: RequestInfo | URL) => {
+        const url = new URL(String(input))
+        if (url.hostname === 'export.arxiv.org') return Promise.resolve(new Response(malformed, { status: 200 }))
+        return Promise.resolve(emptySourceResponse(url))
+      })
+
+      await expect(searchAll('learning', { fetch: fetchFake as typeof fetch })).resolves.toEqual({
+        papers: [],
+        failedSources: ['arxiv'],
+      })
+    }
+  })
+
+  it('assigns canonical keys and deduplicates one DOI across providers', async () => {
+    const fetchFake = vi.fn((input: RequestInfo | URL) => {
+      const url = new URL(String(input))
+      if (url.hostname === 'api.crossref.org') {
+        return Promise.resolve(Response.json({
+          message: { items: [{
+            DOI: '10.1000/Shared', title: ['Shared Paper'],
+            issued: { 'date-parts': [[2024]] }, URL: 'https://doi.org/10.1000/Shared',
+          }] },
+        }))
+      }
+      if (url.hostname === 'api.openalex.org') {
+        return Promise.resolve(Response.json({
+          results: [{
+            id: 'https://openalex.org/W-shared', doi: 'https://doi.org/10.1000/shared',
+            title: 'Shared Paper', publication_year: 2024,
+            authorships: [{ author: { display_name: 'Grace Hopper' } }],
+            abstract_inverted_index: { Longest: [0], abstract: [1], wins: [2] },
+            primary_location: { landing_page_url: 'https://openalex.org/W-shared' },
+          }],
+        }))
+      }
+      return Promise.resolve(new Response(emptyArxiv, { status: 200 }))
+    })
+
+    const result = await searchAll('learning', { fetch: fetchFake as typeof fetch })
+    expect(result.failedSources).toEqual([])
+    expect(result.papers).toHaveLength(1)
+    expect(result.papers[0]).toMatchObject({
+      key: 'doi:10.1000/shared', source: 'openalex',
+      title: 'Shared Paper', abstract: 'Longest abstract wins',
+    })
+  })
 })
```
