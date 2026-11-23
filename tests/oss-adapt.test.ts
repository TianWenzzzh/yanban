import { describe, expect, it } from 'vitest'

import { rankPapers, relevanceScore } from '../functions/core/rank'
import { screeningCounts } from '../functions/core/screening'
import { assembleStoryline, storylineText } from '../functions/core/storyline'
import type { ComparisonMatrix } from '../functions/core/matrix'
import type { Paper } from '../functions/core/paper'

const paper = (over: Partial<Paper>): Paper => ({
  id: over.id ?? 'p', title: over.title ?? 'T', abstract: over.abstract ?? '', authors: over.authors ?? [],
  year: over.year ?? 2024, doi: over.doi ?? null, url: over.url ?? 'https://example.test', source: over.source ?? 'crossref',
  status: over.status ?? 'unread', exclusionReason: over.exclusionReason ?? '', key: over.key ?? over.id ?? 'p',
})

describe('R1 relevance ranking (arxiv-sanity search_rank port)', () => {
  const old = paper({ id: 'old', title: 'Lessons of a First-Year Use of the Automated Reasoning Tool', abstract: '', year: 1992 })
  const hit = paper({ id: 'hit', title: 'Tool use agents with reasoning traces', abstract: 'reasoning agents tool use benchmark', year: 2024 })
  it('scores title hits above abstract-only hits and penalises pre-2015 work', () => {
    expect(relevanceScore(hit, 'reasoning agents tool use')).toBeGreaterThan(relevanceScore(old, 'reasoning agents tool use'))
  })
  it('reorders without dropping papers', () => {
    const ranked = rankPapers([old, hit], 'reasoning agents tool use')
    expect(ranked.map(p => p.id)).toEqual(['hit', 'old'])
    expect(ranked).toHaveLength(2)
  })
  it('caps abstract term contribution at three occurrences', () => {
    const spam = paper({ id: 'spam', title: 'Unrelated', abstract: 'agent agent agent agent agent', year: 2024 })
    const once = paper({ id: 'once', title: 'Unrelated', abstract: 'agent', year: 2024 })
    expect(relevanceScore(spam, 'agent')).toBe(relevanceScore(once, 'agent') + 2)
  })
})

describe('R3 screening counts (PRISMA boxes + asreview unlabeled arithmetic)', () => {
  it('groups exclusions by reason and derives unlabeled by subtraction', () => {
    const papers = [
      paper({ id: 'a', status: 'read' }),
      paper({ id: 'b', status: 'favorite' }),
      paper({ id: 'c', status: 'excluded', exclusionReason: '不相关' }),
      paper({ id: 'd', status: 'excluded', exclusionReason: '不相关' }),
      paper({ id: 'e', status: 'excluded', exclusionReason: '无摘要' }),
      paper({ id: 'f' }),
    ]
    const c = screeningCounts(papers)
    expect(c.identified).toBe(6)
    expect(c.included).toBe(2)
    expect(c.excluded).toEqual([{ reason: '不相关', n: 2 }, { reason: '无摘要', n: 1 }])
    expect(c.unlabeled).toBe(6 - 2 - 3)
    expect(c.screened).toBe(5)
  })
  it('reports zero boxes honestly for an empty library', () => {
    const c = screeningCounts([])
    expect(c).toEqual({ identified: 0, screened: 0, included: 0, excluded: [], unlabeled: 0 })
  })
})

describe('R4 storyline (argdown role chain, zero connectives)', () => {
  const matrix: ComparisonMatrix = {
    columns: [{ key: 'method', label: '方法' }, { key: 'dataset', label: '数据' }, { key: 'custom', label: '侧枝列' }],
    rows: [{
      id: 'p1', title: 'P1',
      cells: {
        method: { value: 'v1', evidence: 'We search over branches.' },
        dataset: { value: '未知', evidence: '' },
        custom: { value: 'v3', evidence: 'A side observation.' },
      },
    }],
    filled: 2, total: 3, unknown: 1,
  }
  it('orders main line by default columns and keeps unknown nodes empty', () => {
    const lines = assembleStoryline(matrix)
    expect(lines[0].main.map(n => n.role)).toEqual(['方法', '数据'])
    expect(lines[0].main[1].status).toBe('unknown')
    expect(lines[0].main[1].span).toBe('')
    expect(lines[0].side.map(n => n.role)).toEqual(['侧枝列'])
  })
  it('assembles verbatim spans with no causal connectives', () => {
    const text = storylineText(assembleStoryline(matrix))
    expect(text).toContain('We search over branches.')
    for (const word of ['因此', '所以', '导致', '从而']) expect(text).not.toContain(word)
  })
})