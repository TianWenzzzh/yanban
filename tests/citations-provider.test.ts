import { describe, expect, it, vi } from 'vitest'
import { fetchCitations, openAlexWorkId } from '../functions/providers/citations'
import { citationToPaper } from '../functions/core/citations'

function jsonResponse(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), { status, headers: { 'content-type': 'application/json' } })
}

const WORK = { referenced_works: ['https://openalex.org/W1', 'https://openalex.org/W2', 'https://openalex.org/W3'] }
const BATCH = {
  results: [
    { id: 'https://openalex.org/W1', title: 'Low', cited_by_count: 2, publication_year: 2019, doi: null, abstract_inverted_index: { Hello: [0] } },
    { id: 'https://openalex.org/W2', title: 'High', cited_by_count: 90, publication_year: 2020, doi: 'https://doi.org/10.1/x', abstract_inverted_index: { World: [0] } },
    { id: 'https://openalex.org/W3', title: 'Retracted', cited_by_count: 999, is_retracted: true, abstract_inverted_index: { Bad: [0] } },
  ],
}

/** Routes the two OpenAlex hops: the single work, then the batch filter query. */
function mockFetch(work: unknown = WORK, batch: unknown = BATCH, workStatus = 200) {
  return vi.fn(async (url: string | URL) => {
    const href = String(url)
    return href.includes('/works?') ? jsonResponse(batch) : jsonResponse(work, workStatus)
  })
}

describe('T17 W1 openAlexWorkId normalization', () => {
  it('extracts the bare id from a landing URL, an API URL, or a bare token', () => {
    expect(openAlexWorkId('https://openalex.org/W123')).toBe('W123')
    expect(openAlexWorkId('https://api.openalex.org/works/W123')).toBe('W123')
    expect(openAlexWorkId('w123')).toBe('W123')
  })
  it('rejects anything that is not an OpenAlex work id', () => {
    expect(openAlexWorkId('garbage')).toBeNull()
    expect(openAlexWorkId('')).toBeNull()
    expect(openAlexWorkId('https://doi.org/10.1/x')).toBeNull()
  })
})

describe('T17 W1 fetchCitations: referenced_works batch + cited-count ranking', () => {
  it('batch-fetches the references and ranks them by cited_by_count, dropping retracted', async () => {
    const fetchImpl = mockFetch()
    const result = await fetchCitations('https://openalex.org/W999', { fetch: fetchImpl as unknown as typeof fetch })
    expect(result.map(w => w.id)).toEqual(['W2', 'W1'])
    expect(result[0].citedByCount).toBe(90)
    expect(result[0].abstract).toBe('World')
    expect(result.some(w => w.id === 'W3')).toBe(false)
  })

  it('negative control: the references are fetched in ONE batch query carrying every id', async () => {
    const fetchImpl = mockFetch()
    await fetchCitations('W999', { fetch: fetchImpl as unknown as typeof fetch })
    expect(fetchImpl).toHaveBeenCalledTimes(2)
    const batchUrl = String(fetchImpl.mock.calls[1][0])
    expect(batchUrl).toContain('filter=ids.openalex%3AW1%7CW2%7CW3')
    expect(batchUrl).toContain('abstract_inverted_index')
  })

  it('rejects an invalid id before any network call', async () => {
    const fetchImpl = mockFetch()
    await expect(fetchCitations('not-an-id', { fetch: fetchImpl as unknown as typeof fetch })).rejects.toThrow('invalid_input')
    expect(fetchImpl).not.toHaveBeenCalled()
  })

  it('returns an empty list with a single hop when the work cites nothing', async () => {
    const fetchImpl = mockFetch({ referenced_works: [] })
    const result = await fetchCitations('W999', { fetch: fetchImpl as unknown as typeof fetch })
    expect(result).toEqual([])
    expect(fetchImpl).toHaveBeenCalledTimes(1)
  })

  it('surfaces an upstream HTTP failure as a stable code', async () => {
    const fetchImpl = mockFetch(WORK, BATCH, 503)
    await expect(fetchCitations('W999', { fetch: fetchImpl as unknown as typeof fetch })).rejects.toThrow('upstream_http_503')
  })
})

describe('T17 W1 citationToPaper: a referenced work becomes a comparable library paper', () => {
  it('carries the abstract, assigns a stable key, and marks the source openalex', () => {
    const paper = citationToPaper({
      id: 'W2', title: 'High', citedByCount: 90, year: 2020,
      doi: '10.1/x', url: 'https://openalex.org/W2', abstract: 'World',
    })
    expect(paper.source).toBe('openalex')
    expect(paper.abstract).toBe('World')
    expect(paper.key).toBe('doi:10.1/x')
    expect(paper.status).toBe('unread')
  })
  it('defaults a missing abstract to empty so the compare pre-filter can drop it', () => {
    const paper = citationToPaper({ id: 'W1', title: 'Low', citedByCount: 2, year: null, doi: null, url: 'https://openalex.org/W1' })
    expect(paper.abstract).toBe('')
    expect(paper.key).toBe('title:low')
  })
})