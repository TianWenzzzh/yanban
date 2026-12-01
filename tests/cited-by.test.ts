import { describe, expect, it } from 'vitest'
import { parseCrossref, parseOpenAlex } from '../functions/providers/parsers'
import { isPaper, mergePapers, type Paper } from '../functions/core/paper'

function paper(id: string, overrides: Partial<Paper> = {}): Paper {
  return {
    key: `doi:${id}`, id, title: 'T', abstract: 'a', authors: [], year: 2026, doi: `10.1/${id}`,
    url: `https://example.test/${id}`, source: 'crossref', status: 'unread', exclusionReason: '', ...overrides,
  }
}

describe('cited-by capture', () => {
  it('reads Crossref is-referenced-by-count', () => {
    const [p] = parseCrossref({ message: { items: [{ DOI: '10.1/x', title: ['X'], 'is-referenced-by-count': 7 }] } })
    expect(p.citedBy).toBe(7)
  })
  it('reads OpenAlex cited_by_count', () => {
    const [p] = parseOpenAlex({ results: [{ id: 'https://openalex.org/W1', title: 'X', cited_by_count: 42 }] })
    expect(p.citedBy).toBe(42)
  })
  it('leaves citedBy undefined when the source is silent', () => {
    const [p] = parseCrossref({ message: { items: [{ DOI: '10.1/y', title: ['Y'] }] } })
    expect(p.citedBy).toBeUndefined()
  })
  it('rejects negative citedBy in the stored-shape gate', () => {
    expect(isPaper(paper('a', { citedBy: -1 }))).toBe(false)
    expect(isPaper(paper('a', { citedBy: 3 }))).toBe(true)
  })
  it('merge keeps a reported citedBy when the winner is silent', () => {
    const merged = mergePapers([paper('a', { abstract: 'long abstract here' }), paper('a', { abstract: '', citedBy: 9 })])
    expect(merged[0].citedBy).toBe(9)
  })
})
