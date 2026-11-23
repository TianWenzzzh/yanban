import { describe, expect, it } from 'vitest'
import { bm25Rank, expandQuery, recallAtK, relevanceScore } from '../functions/core/rank'

type Doc = { id: string; title: string; abstract: string; authors: string[]; year: number | null }

const doc = (id: string, title: string, abstract: string): Doc => ({ id, title, abstract, authors: [], year: 2024 })

// A retrieval fixture with known relevance. The baseline field-weighted score is fooled by D1's
// title (all query words, zero abstract evidence); BM25's term-frequency saturation must prefer R1.
const FIXTURE: Doc[] = [
  doc('D1', 'Reasoning agents tool use overview', 'We discuss emissions trading and carbon taxes across regions.'),
  doc('R2', 'Reasoning agents', 'A short note on tools.'),
  doc('D2', 'Protein folding benchmarks', 'AlphaFold accuracy on CASP targets is reported.'),
  doc('R1', 'A dense abstract study', 'reasoning agents reasoning agents reasoning agents with tool use; reasoning agents improve tool use.'),
  doc('D3', 'Survey of surveys', 'A meta review of review papers in unrelated fields.'),
]
const RELEVANT = ['R1', 'R2']
const QUERY = 'reasoning agents tool use'

describe('T13 G8 BM25 lexical rerank', () => {
  it('ranks the term-dense relevant document above a title-only match and distractors', () => {
    const ranked = bm25Rank(FIXTURE, QUERY)
    expect(ranked[0].id).toBe('R1')
    expect(ranked.indexOf(ranked.find(d => d.id === 'R1')!)).toBeLessThan(ranked.findIndex(d => d.id === 'D1'))
  })

  it('is deterministic and does not mutate the input', () => {
    const before = FIXTURE.map(d => d.id)
    const a = bm25Rank(FIXTURE, QUERY).map(d => d.id)
    const b = bm25Rank(FIXTURE, QUERY).map(d => d.id)
    expect(a).toEqual(b)
    expect(FIXTURE.map(d => d.id)).toEqual(before)
  })

  it('negative control: removing the BM25 rerank falls back to a order that misses the dense doc', () => {
    // The baseline field-weighted score puts the title-only distractor D1 first; BM25 must beat it.
    const baseline = [...FIXTURE].sort((x, y) => relevanceScore(y, QUERY) - relevanceScore(x, QUERY))
    const bm25 = bm25Rank(FIXTURE, QUERY)
    expect(baseline[0].id).toBe('D1')
    expect(recallAtK(baseline, RELEVANT, 1)).toBe(0)
    expect(recallAtK(bm25, RELEVANT, 1)).toBe(0.5)
    expect(recallAtK(bm25, RELEVANT, 2)).toBeGreaterThanOrEqual(recallAtK(baseline, RELEVANT, 2))
  })

  it('recallAtK counts relevant ids in the top k', () => {
    const ranked = bm25Rank(FIXTURE, QUERY)
    // Two relevant ids; BM25 top-1 = R1, top-2 = R1,D1, top-4 = R1,D1,R2,D2.
    expect(recallAtK(ranked, RELEVANT, 1)).toBe(0.5)
    expect(recallAtK(ranked, RELEVANT, 2)).toBe(0.5)
    expect(recallAtK(ranked, RELEVANT, 4)).toBe(1)
    expect(recallAtK(ranked, RELEVANT, 0)).toBe(0)
    expect(recallAtK([], RELEVANT, 4)).toBe(0)
  })

  it('an empty query returns the input order unchanged', () => {
    expect(bm25Rank(FIXTURE, '   ').map(d => d.id)).toEqual(FIXTURE.map(d => d.id))
  })
})

describe('T13 G8 dual-query expansion', () => {
  it('expands known abbreviations and keeps the original query first', () => {
    const expanded = expandQuery('llm agents')
    expect(expanded[0]).toBe('llm agents')
    expect(expanded.join(' ')).toContain('large language model')
    expect(expanded.join(' ')).toContain('autonomous agent')
  })

  it('deduplicates expansions and never returns empty strings', () => {
    const expanded = expandQuery('llm llm rag')
    expect(new Set(expanded).size).toBe(expanded.length)
    expect(expanded.every(q => q.trim().length > 0)).toBe(true)
  })

  it('leaves an unknown query unchanged (single element)', () => {
    expect(expandQuery('phishing detection TLS certificates')).toEqual(['phishing detection TLS certificates'])
  })

  it('negative control: expansion must actually add a synonym for a known term', () => {
    expect(expandQuery('rag').length).toBeGreaterThan(1)
    expect(expandQuery('zzz-not-a-term').length).toBe(1)
  })
})