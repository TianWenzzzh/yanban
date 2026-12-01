import { describe, expect, it } from 'vitest'
import { searchAll } from '../functions/providers/search'

const crossrefItem = {
  DOI: '10.1/x', title: ['A title'], author: [{ given: 'A', family: 'B' }],
  published: { 'date-parts': [[2024]] }, URL: 'https://example.test/x',
  'container-title': ['Journal'], type: 'journal-article',
}

function feed() {
  return '<?xml version="1.0" encoding="UTF-8"?><feed xmlns="http://www.w3.org/2005/Atom"></feed>'
}

describe('backfill failure attribution', () => {
  it('reports backfillFailed separately from failedSources when abstract backfill fails', async () => {
    const fetchImpl = (async (url: string | URL | Request) => {
      const href = String(url)
      if (href.includes('api.crossref.org')) {
        return new Response(JSON.stringify({ message: { items: [crossrefItem] } }), { status: 200, headers: { 'content-type': 'application/json' } })
      }
      if (href.includes('api.openalex.org/works?filter=')) {
        throw new Error('upstream_timeout')
      }
      if (href.includes('api.openalex.org')) {
        return new Response(JSON.stringify({ results: [] }), { status: 200, headers: { 'content-type': 'application/json' } })
      }
      if (href.includes('export.arxiv.org')) {
        return new Response(feed(), { status: 200, headers: { 'content-type': 'application/atom+xml' } })
      }
      throw new Error('unexpected url ' + href)
    }) as typeof fetch
    const result = await searchAll('reasoning agents', { fetch: fetchImpl })
    expect(result.failedSources).toEqual([])
    expect(result.papers.length).toBeGreaterThan(0)
    expect(result.papers[0].abstract).toBe('')
    expect((result as { backfillFailed?: boolean }).backfillFailed).toBe(true)
  })
})