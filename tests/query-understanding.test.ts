import { describe, expect, it, vi } from 'vitest'
import type { Paper } from '../functions/core/paper'
import { extractTopic, expandQuery } from '../functions/core/rank'
import { recommendPapers } from '../functions/core/recommend'
import { searchAll } from '../functions/providers/search'

function paper(id: string, overrides: Partial<Paper> = {}): Paper {
  return {
    key: `doi:${id}`, id, title: 'Research methods', abstract: 'A general research abstract.',
    authors: ['A. Author'], year: 2026, doi: `10.1/${id}`, url: `https://example.test/${id}`,
    source: 'crossref', status: 'unread', exclusionReason: '', ...overrides,
  }
}

describe('extractTopic', () => {
  it('strips Chinese intent wrappers and trailing paper/literature words', () => {
    expect(extractTopic('我想研究RSI相关论文')).toBe('RSI')
    expect(extractTopic('RSI相关论文')).toBe('RSI')
    expect(extractTopic('帮我找一下递归自我改进的文献')).toBe('递归自我改进')
    expect(extractTopic('请检索大模型智能体相关研究')).toBe('大模型智能体')
  })

  it('leaves already-topical queries unchanged', () => {
    expect(extractTopic('learning')).toBe('learning')
    expect(extractTopic('llm agents')).toBe('llm agents')
    expect(extractTopic('reasoning agents and tool use')).toBe('reasoning agents and tool use')
    expect(extractTopic('recursive self-improvement')).toBe('recursive self-improvement')
  })

  it('falls back to the trimmed original when stripping would empty the query', () => {
    expect(extractTopic('研究论文')).toBe('研究论文')
    expect(extractTopic('  ')).toBe('')
  })
})

describe('RSI abbreviation expansion', () => {
  it('expands RSI to recursive self-improvement', () => {
    const expanded = expandQuery('RSI')
    expect(expanded[0]).toBe('RSI')
    expect(expanded.join(' ')).toContain('recursive self-improvement')
  })
})

describe('searchAll routes the extracted topic, not the raw intent sentence', () => {
  it('sends the semantic expansion to providers and ranks relevant RSI papers above registry distractors', async () => {
    const requests: URL[] = []
    const fetchFake = vi.fn((input: RequestInfo | URL) => {
      const url = new URL(String(input))
      requests.push(url)
      const q = url.hostname === 'api.crossref.org' ? url.searchParams.get('query.bibliographic')
        : url.hostname === 'api.openalex.org' ? url.searchParams.get('search')
          : (url.searchParams.get('search_query') ?? '').replace(/^all:/, '')
      if (url.hostname === 'api.crossref.org') {
        // The raw intent sentence or bare abbreviation yields irrelevant registry records;
        // only the semantic expansion yields genuinely relevant RSI papers.
        if (q === 'recursive self-improvement') {
          return Promise.resolve(Response.json({ message: { items: [
            { DOI: '10.1000/rsi-real', title: ['Bayesian Recursive Self-Improvement'],
              abstract: 'We study recursive self-improvement in artificial intelligence.',
              issued: { 'date-parts': [[2026]] }, URL: 'https://doi.org/10.1000/rsi-real' },
          ] } }))
        }
        return Promise.resolve(Response.json({ message: { items: [
          { DOI: '10.1000/registry', title: ['RO-C-RSI-1_2_3-ESC3-0960'],
            issued: { 'date-parts': [[2026]] }, URL: 'https://doi.org/10.1000/registry' },
        ] } }))
      }
      return Promise.resolve(Response.json({ results: [] }))
    })

    const result = await searchAll('我想研究RSI相关论文', { fetch: fetchFake as typeof fetch })

    // The raw sentence must never be sent to a provider.
    expect(requests.some(url => (url.searchParams.get('query.bibliographic') ?? '').includes('我想研究'))).toBe(false)
    expect(requests.some(url => url.searchParams.get('query.bibliographic') === 'recursive self-improvement')).toBe(true)
    expect(result.papers[0].doi).toBe('10.1000/rsi-real')
  })
})

describe('recommendPapers understands the intent sentence', () => {
  it('recommends the relevant RSI paper, not an abstract-less registry record', () => {
    const registry = paper('registry', { title: 'RO-C-RSI-1_2_3-ESC3-0960', abstract: '' })
    const relevant = paper('rsi-real', {
      title: 'Bayesian Recursive Self-Improvement',
      abstract: 'We study recursive self-improvement in artificial intelligence.',
    })
    const recommendations = recommendPapers([registry, relevant], '我想研究RSI相关论文')
    expect(recommendations.map(p => p.id)).toEqual(['rsi-real'])
  })
})
