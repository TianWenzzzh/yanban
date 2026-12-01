import { describe, expect, it } from 'vitest'
import { parseOpenAlex } from '../functions/providers/parsers'

const work = {
  id: 'https://openalex.org/W1',
  title: 'A metric-rich work',
  publication_year: 2024,
  doi: 'https://doi.org/10.1/x',
  abstract_inverted_index: { We: [0], study: [1], agents: [2] },
  authorships: [],
  cited_by_count: 42,
  fwci: 5.3506,
  citation_normalized_percentile: { value: 0.95920772, is_in_top_1_percent: false, is_in_top_10_percent: true },
  counts_by_year: [{ year: 2024, cited_by_count: 10 }, { year: 2025, cited_by_count: 32 }],
  study_designs: [],
  type: 'conference-paper',
  open_access: { is_oa: true },
  is_retracted: false,
  primary_location: {
    landing_page_url: 'https://example.org',
    source: { display_name: 'Workshop on Generation, Evaluation and Metrics (GEM)', issn_l: null, type: 'conference' },
  },
}

describe('OpenAlex metric retention (live shape)', () => {
  it('reads percentile from the object shape the API actually returns', () => {
    const [paper] = parseOpenAlex({ results: [work] })
    expect(paper.percentile).toBeCloseTo(0.95920772, 6)
    expect(paper.fwci).toBeCloseTo(5.3506, 4)
  })

  it('retains venue, type, OA and citation trend instead of dropping them', () => {
    const [paper] = parseOpenAlex({ results: [work] })
    expect(paper.venue).toContain('GEM')
    expect(paper.type).toBe('conference-paper')
    expect(paper.oa).toBe(true)
    expect(paper.citesByYear).toEqual([{ year: 2024, count: 10 }, { year: 2025, count: 32 }])
  })

  it('keeps unknown when the source is silent', () => {
    const [paper] = parseOpenAlex({ results: [{ ...work, fwci: null, citation_normalized_percentile: null, counts_by_year: undefined }] })
    expect(paper.fwci).toBeNull()
    expect(paper.percentile).toBeNull()
    expect(paper.citesByYear).toBeUndefined()
  })
})