import { afterEach, describe, expect, it, vi } from 'vitest'
import { parseArxiv, parseCrossref, parseOpenAlex } from '../functions/providers/parsers'
import { searchAll } from '../functions/providers/search'

const crossrefFixture = {
  status: 'ok',
  'message-type': 'work-list',
  'message-version': '1.0.0',
  message: {
    'total-results': 1,
    items: [{
      DOI: '10.1000/StudyHack',
      title: ['A &amp; B of Learning'],
      abstract: '<jats:p>Evidence &lt;inside&gt; &amp; &#169; 2026.</jats:p>',
      author: [{ given: 'Ada', family: 'Lovelace' }],
      issued: { 'date-parts': [[2024, 5, 1]] },
      URL: 'https://doi.org/10.1000/StudyHack',
      type: 'journal-article',
    }],
  },
}

const openAlexFixture = {
  meta: { count: 1, db_response_time_ms: 1, page: 1, per_page: 12 },
  results: [{
    id: 'https://openalex.org/W123',
    doi: 'https://doi.org/10.1000/openalex',
    title: 'Open Learning',
    display_name: 'Open Learning',
    publication_year: 2023,
    publication_date: '2023-04-01',
    abstract_inverted_index: { We: [0], reconstruct: [1], abstracts: [2], faithfully: [3] },
    authorships: [{ author: { id: 'https://openalex.org/A1', display_name: 'Grace Hopper' } }],
    primary_location: { landing_page_url: 'https://example.edu/open-learning' },
  }],
}

const arxivFixture = `<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom" xmlns:arxiv="http://arxiv.org/schemas/atom">
  <title>ArXiv Query</title>
  <entry>
    <id>http://arxiv.org/abs/2303.11366v1</id>
    <published>2023-03-20T00:00:00Z</published>
    <updated>2023-03-20T00:00:00Z</updated>
    <title>Reflexion &amp; Learning</title>
    <summary>Agents learn from &lt;feedback&gt;.</summary>
    <author><name>Alice Example</name></author>
    <arxiv:doi>10.1000/reflexion</arxiv:doi>
  </entry>
</feed>`

const emptyCrossref = { message: { items: [] } }
const emptyOpenAlex = { results: [] }
const emptyArxiv = '<feed xmlns="http://www.w3.org/2005/Atom"></feed>'

function emptySourceResponse(url: URL): Response {
  if (url.hostname === 'api.crossref.org') return Response.json(emptyCrossref)
  if (url.hostname === 'api.openalex.org') return Response.json(emptyOpenAlex)
  return new Response(emptyArxiv, { status: 200 })
}

afterEach(() => {
  vi.useRealTimers()
})

describe('fixed literature parsers', () => {
  it('parses Crossref metadata and removes JATS markup while decoding entities', () => {
    expect(parseCrossref(crossrefFixture)).toHaveLength(1)
    expect(parseCrossref(crossrefFixture)[0]).toMatchObject({
      title: 'A & B of Learning',
      abstract: 'Evidence <inside> & © 2026.',
      doi: '10.1000/StudyHack',
      year: 2024,
      url: 'https://doi.org/10.1000/StudyHack',
      source: 'crossref',
    })
  })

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

  it('parses only trusted arXiv Atom entries', () => {
    expect(parseArxiv(arxivFixture)[0]).toMatchObject({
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
})

describe('searchAll', () => {
  it('returns successful papers and exact failed sources after a timeout and a 429', async () => {
    vi.useFakeTimers()
    const fetchFake = vi.fn((input: RequestInfo | URL, init?: RequestInit) => {
      const url = new URL(String(input))
      if (url.hostname === 'api.crossref.org') {
        return new Promise<Response>((_resolve, reject) => {
          init?.signal?.addEventListener('abort', () => reject(new DOMException('Aborted', 'AbortError')), { once: true })
        })
      }
      if (url.hostname === 'export.arxiv.org') return Promise.resolve(new Response('limited', { status: 429 }))
      return Promise.resolve(Response.json(openAlexFixture))
    })

    const pending = searchAll('learning', { fetch: fetchFake as typeof fetch })
    await vi.advanceTimersByTimeAsync(8_000)
    const result = await pending

    expect(result.papers).toHaveLength(1)
    expect(result.papers[0].source).toBe('openalex')
    expect(result.failedSources).toEqual(['crossref', 'arxiv'])
  })

  it('enforces the overall 12 second deadline when fetches ignore abort signals', async () => {
    vi.useFakeTimers()
    const fetchFake = vi.fn(() => new Promise<Response>(() => undefined))
    const pending = searchAll('learning', { fetch: fetchFake as typeof fetch })
    await vi.advanceTimersByTimeAsync(12_000)

    await expect(pending).resolves.toEqual({
      papers: [],
      failedSources: ['crossref', 'openalex', 'arxiv'],
    })
    expect(fetchFake).toHaveBeenCalledTimes(3)
  })

  it('rejects empty and overlong queries without fetching', async () => {
    const fetchFake = vi.fn()
    await expect(searchAll('   ', { fetch: fetchFake })).rejects.toThrow('invalid_input')
    await expect(searchAll('x'.repeat(121), { fetch: fetchFake })).rejects.toThrow('invalid_input')
    expect(fetchFake).not.toHaveBeenCalled()
  })

  it('uses only fixed endpoints and returns at most 12 merged papers', async () => {
    const requests: URL[] = []
    const fetchFake = vi.fn((input: RequestInfo | URL) => {
      const url = new URL(String(input))
      requests.push(url)
      if (url.hostname === 'api.crossref.org') {
        return Promise.resolve(Response.json({
          message: {
            items: Array.from({ length: 13 }, (_, index) => ({
              DOI: `10.1000/${index}`,
              title: [`Paper ${index}`],
              issued: { 'date-parts': [[2026]] },
              URL: `https://doi.org/10.1000/${index}`,
            })),
          },
        }))
      }
      return Promise.resolve(emptySourceResponse(url))
    })

    const result = await searchAll('  learning  ', { fetch: fetchFake as typeof fetch })
    expect(result.papers).toHaveLength(12)
    expect(requests.map(url => `${url.origin}${url.pathname}`)).toEqual([
      'https://api.crossref.org/works',
      'https://api.openalex.org/works',
      'https://export.arxiv.org/api/query',
    ])
    expect(requests[0].searchParams.get('query.bibliographic')).toBe('learning')
    expect(requests[0].searchParams.get('rows')).toBe('12')
    expect(requests[1].searchParams.get('per-page')).toBe('12')
    expect(requests[2].searchParams.get('max_results')).toBe('12')
  })

  it('marks malformed arXiv XML as a failed source instead of an empty success', async () => {
    const fetchFake = vi.fn((input: RequestInfo | URL) => {
      const url = new URL(String(input))
      if (url.hostname === 'export.arxiv.org') return Promise.resolve(new Response('<feed>broken'))
      return Promise.resolve(emptySourceResponse(url))
    })

    await expect(searchAll('learning', { fetch: fetchFake as typeof fetch })).resolves.toEqual({
      papers: [],
      failedSources: ['arxiv'],
    })
  })
})
