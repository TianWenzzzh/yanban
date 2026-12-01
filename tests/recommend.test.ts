import { describe, expect, it } from 'vitest'
import type { Paper } from '../functions/core/paper'
import { recommendPapers } from '../functions/core/recommend'

function paper(id: string, overrides: Partial<Paper> = {}): Paper {
  return {
    key: `doi:${id}`, id, title: 'Research methods', abstract: 'A general research abstract.',
    authors: ['A. Author'], year: 2026, doi: `10.1/${id}`, url: `https://example.test/${id}`,
    source: 'sample', status: 'unread', exclusionReason: '', ...overrides,
  }
}

describe('recommendPapers', () => {
  it('excludes ineligible papers and sorts eligible papers by relevance', () => {
    const excluded = paper('excluded', { title: 'Agent tools', status: 'excluded' })
    const retracted = paper('retracted', { title: 'Agent tools', retracted: true })
    const noAbstract = paper('no-abstract', { title: 'Agent tools', abstract: '' })
    const lowRelevance = paper('low', { title: 'Research methods', abstract: 'A study of agents.' })
    const highRelevance = paper('high', {
      title: 'Agent tools for research', abstract: 'Agent tools coordinate research work.',
    })

    const recommendations = recommendPapers(
      [excluded, retracted, noAbstract, lowRelevance, highRelevance],
      'agent tools',
    )

    expect(recommendations.map(p => p.id)).toEqual(['high', 'low'])
    expect(recommendations).toHaveLength(2)
  })

  it('excludes papers whose abstract is only whitespace', () => {
    const whitespace = paper('whitespace', { title: 'Agent tools', abstract: ' \n\t ' })
    const eligible = paper('eligible', { title: 'Agent tools', abstract: 'Agent tools support research.' })

    expect(recommendPapers([whitespace, eligible], 'agent tools').map(p => p.id)).toEqual(['eligible'])
  })

  it('returns at most four papers in relevance order', () => {
    const papers = ['p1', 'p2', 'p3', 'p4', 'p5', 'p6'].map((id, index) => paper(id, {
      title: index === 0 ? 'Agent tools for research' : 'Research methods',
      abstract: 'Agent tools support research.',
    }))

    expect(recommendPapers(papers, 'agent tools').map(p => p.id)).toEqual(['p1', 'p2', 'p3', 'p4'])
  })

  it('returns an empty array when there are no papers', () => {
    expect(recommendPapers([], 'agent tools')).toEqual([])
  })
})
