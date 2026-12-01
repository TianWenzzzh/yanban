import { describe, expect, it } from 'vitest'
import { appendTurn, buildTurn, type ConversationTurn } from '../functions/core/conversation'
import type { Paper } from '../functions/core/paper'

function paper(id: string, overrides: Partial<Paper> = {}): Paper {
  return {
    key: `doi:${id}`, id, title: `Paper ${id}`, abstract: 'A complete abstract.',
    authors: ['A. Author'], year: 2026, doi: `10.1/${id}`, url: `https://example.test/${id}`,
    source: 'crossref', status: 'unread', exclusionReason: '', ...overrides,
  }
}

describe('buildTurn', () => {
  it('produces a mentor summary that references the top retrieved papers and three follow-up chips', () => {
    const turn = buildTurn({
      id: 't1', query: 'RSI相关论文', at: '2026-11-27T00:00:00Z',
      papers: [paper('a', { title: 'Bayesian Recursive Self-Improvement' }), paper('b'), paper('c'), paper('d')],
      failedSources: [],
    })
    expect(turn.query).toBe('RSI相关论文')
    expect(turn.paperKeys).toEqual(['doi:a', 'doi:b', 'doi:c', 'doi:d'])
    expect(turn.summary).toContain('4 篇')
    expect(turn.summary).toContain('Bayesian Recursive Self-Improvement')
    expect(turn.suggestions).toHaveLength(3)
    expect(turn.failedSources).toEqual([])
  })

  it('honestly reports an empty round and still offers refinements', () => {
    const turn = buildTurn({ id: 't0', query: 'xyz', at: '2026-11-27T00:00:00Z', papers: [], failedSources: ['openalex'] })
    expect(turn.summary).toContain('没有返回论文')
    expect(turn.paperKeys).toEqual([])
    expect(turn.suggestions).toHaveLength(3)
    expect(turn.failedSources).toEqual(['openalex'])
  })
})

describe('appendTurn', () => {
  const mk = (id: string): ConversationTurn => buildTurn({ id, query: id, at: '2026-11-27T00:00:00Z', papers: [], failedSources: [] })
  it('appends and preserves order', () => {
    const turns = appendTurn(appendTurn([], mk('a')), mk('b'))
    expect(turns.map(t => t.id)).toEqual(['a', 'b'])
  })
  it('caps the thread to the most recent 20 turns', () => {
    let turns: ConversationTurn[] = []
    for (let i = 0; i < 25; i++) turns = appendTurn(turns, mk(`t${i}`))
    expect(turns).toHaveLength(20)
    expect(turns[0].id).toBe('t5')
    expect(turns[19].id).toBe('t24')
  })
})
