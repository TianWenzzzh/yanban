import { describe, expect, it, vi } from 'vitest'
import { MAX_SOURCE_STRIKES, createSourceStrikes } from '../functions/core/source-strikes'
import { searchAll } from '../functions/providers/search'
import { backfillAbstracts } from '../functions/providers/backfill'

const crossrefPayload = {
  message: {
    'total-results': 1,
    items: [{
      DOI: '10.1/empty', title: ['Needs a backfill'],
      // No abstract: this paper is a backfill target, so the backfill attempt really happens.
      author: [{ given: 'A', family: 'B' }], issued: { 'date-parts': [[2024]] },
      URL: 'https://doi.org/10.1/empty', type: 'journal-article',
    }],
  },
}

const openAlexPayload = {
  meta: { count: 1, db_response_time_ms: 1, page: 1, per_page: 12 },
  results: [{
    id: 'https://openalex.org/W1', doi: 'https://doi.org/10.1/oa', title: 'OpenAlex work',
    display_name: 'OpenAlex work', publication_year: 2024, publication_date: '2024-01-01',
    authorships: [{ author: { id: 'https://openalex.org/A1', display_name: 'A B' } }],
    abstract_inverted_index: { Hello: [0], world: [1] },
    primary_location: { landing_page_url: 'https://example.org/oa' },
  }],
}

/** crossref answers with an abstract-less paper; openalex hangs until its per-source budget. */
function hangingOpenAlex() {
  return vi.fn((input: RequestInfo | URL, init?: RequestInit) => {
    const url = new URL(String(input))
    if (url.hostname === 'api.crossref.org') return Promise.resolve(Response.json(crossrefPayload))
    if (url.hostname === 'api.openalex.org') {
      return new Promise<Response>((_resolve, reject) => {
        init?.signal?.addEventListener('abort', () => reject(new DOMException('Aborted', 'AbortError')), { once: true })
      })
    }
    return Promise.resolve(new Response('<feed xmlns="http://www.w3.org/2005/Atom"></feed>', { status: 200 }))
  })
}

describe('T05 G5b source strike registry', () => {
  it('pins the cap at two strikes', () => {
    expect(MAX_SOURCE_STRIKES).toBe(2)
  })

  it('allows the first two attempts and refuses the third', () => {
    const strikes = createSourceStrikes()
    expect(strikes.allow('openalex')).toBe(true)
    strikes.record('openalex')
    expect(strikes.strikesOf('openalex')).toBe(1)
    expect(strikes.allow('openalex')).toBe(true)
    strikes.record('openalex')
    expect(strikes.strikesOf('openalex')).toBe(2)
    expect(strikes.exhausted('openalex')).toBe(true)
    // The third attempt is refused: no further retry is permitted for this source.
    expect(strikes.allow('openalex')).toBe(false)
  })

  it('counts each source independently and starts every request empty', () => {
    const strikes = createSourceStrikes()
    strikes.record('openalex')
    strikes.record('openalex')
    expect(strikes.allow('crossref')).toBe(true)
    expect(strikes.strikesOf('arxiv')).toBe(0)
    expect(createSourceStrikes().strikesOf('openalex')).toBe(0)
  })

  it('negative control: removing the cap would let a fourth attempt through', () => {
    const strikes = createSourceStrikes()
    for (let i = 0; i < 4; i += 1) strikes.record('openalex')
    expect(strikes.allow('openalex')).toBe(false)
    expect(strikes.strikesOf('openalex')).toBe(4)
  })
})

describe('T05 G5b searchAll reports strikes and stops re-hitting an exhausted source', () => {
  it('marks the source unavailable with strikes after the search and the backfill both time out', async () => {
    vi.useFakeTimers()
    try {
      const fetchFake = hangingOpenAlex()
      const pending = searchAll('learning', { fetch: fetchFake as typeof fetch })
      // The provider budget is 8 s; the backfill attempt is then cut by the overall 12 s deadline.
      await vi.advanceTimersByTimeAsync(12_000)
      const result = await pending
      const openalex = result.failureDetails.find(detail => detail.source === 'openalex')
      expect(openalex).toBeDefined()
      expect(openalex?.reason).toBe('upstream_timeout')
      expect(openalex?.strikes).toBe(MAX_SOURCE_STRIKES)
      expect(result.failedSources).toContain('openalex')
      // Three providers once each plus one backfill attempt: the exhausted source is never re-hit.
      expect(fetchFake).toHaveBeenCalledTimes(4)
    } finally {
      vi.useRealTimers()
    }
  })

  it('does not annotate a source that only timed out once', async () => {
    vi.useFakeTimers()
    try {
      const fetchFake = vi.fn((input: RequestInfo | URL, init?: RequestInit) => {
        const url = new URL(String(input))
        if (url.hostname === 'api.crossref.org') {
          return new Promise<Response>((_resolve, reject) => {
            init?.signal?.addEventListener('abort', () => reject(new DOMException('Aborted', 'AbortError')), { once: true })
          })
        }
        if (url.hostname === 'api.openalex.org') return Promise.resolve(Response.json(openAlexPayload))
        return Promise.resolve(new Response('<feed xmlns="http://www.w3.org/2005/Atom"></feed>', { status: 200 }))
      })
      const pending = searchAll('learning', { fetch: fetchFake as typeof fetch })
      await vi.advanceTimersByTimeAsync(8_000)
      const result = await pending
      const crossref = result.failureDetails.find(detail => detail.source === 'crossref')
      expect(crossref?.reason).toBe('upstream_timeout')
      expect(crossref?.strikes).toBeUndefined()
    } finally {
      vi.useRealTimers()
    }
  })

  it('keeps a successful backfill free of strikes', async () => {
    const fetchFake = vi.fn((input: RequestInfo | URL) => {
      const url = new URL(String(input))
      if (url.hostname === 'api.crossref.org') return Promise.resolve(Response.json(crossrefPayload))
      if (url.hostname === 'api.openalex.org') {
        // The provider call and the backfill call both answer.
        return Promise.resolve(Response.json(url.searchParams.has('filter')
          ? { results: [{ doi: 'https://doi.org/10.1/empty', abstract_inverted_index: { Filled: [0], now: [1] } }] }
          : openAlexPayload))
      }
      return Promise.resolve(new Response('<feed xmlns="http://www.w3.org/2005/Atom"></feed>', { status: 200 }))
    })
    const result = await searchAll('learning', { fetch: fetchFake as typeof fetch })
    expect(result.failureDetails).toEqual([])
    expect(result.papers.some(paper => paper.abstract === 'Filled now')).toBe(true)
  })

  it('refuses a third OpenAlex attempt at the production backfill boundary', async () => {
    const strikes = createSourceStrikes()
    strikes.record('openalex')
    strikes.record('openalex')
    const fetchFake = vi.fn(() => Promise.resolve(Response.json({ results: [] })))
    const target = {
      key: 'doi:10.1/empty', id: '10.1/empty', title: 'Needs a backfill', abstract: '', authors: ['A. B'],
      year: 2024, doi: '10.1/empty', url: 'https://doi.org/10.1/empty', source: 'crossref' as const,
      status: 'unread' as const, exclusionReason: '',
    }
    const result = await backfillAbstracts([target], fetchFake as typeof fetch, undefined, strikes)
    expect(fetchFake).not.toHaveBeenCalled()
    expect(result.failed).toBe(true)
    expect(result.papers).toEqual([target])
  })
})