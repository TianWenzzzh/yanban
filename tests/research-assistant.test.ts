import { describe, expect, test } from 'vitest'
import { packDirections, type RawDirection } from '../functions/core/directions.ts'
import { buildSurveyClaims } from '../functions/core/survey.ts'
import { orderKnowledge, validateTopicGraph, type KnowledgeNode, type TopicEdge } from '../functions/core/learning-path.ts'
import { UNKNOWN, type ComparisonMatrix } from '../functions/core/matrix.ts'
import type { Paper } from '../functions/core/paper.ts'

const paper = (id: string, title: string, abstract: string): Paper => ({
  key: `doi:10.x/${id}`, id, title, abstract, authors: [], year: 2024,
  doi: `10.x/${id}`, url: `https://doi.org/10.x/${id}`, source: 'crossref',
  status: 'unread', exclusionReason: '',
})

const p1 = paper('p1', 'Title one', 'We use Method A on 1000 samples and report 25% accuracy.')
const p2 = paper('p2', 'Title two', 'Method B is evaluated on two datasets without a baseline.')

describe('directions: evidence-or-speculation invariant', () => {
  test('a direction whose support span is a contiguous abstract substring is evidence', () => {
    const raw: RawDirection[] = [{ id: 'd1', title: '方向一', gap: '缺少基准', support: [{ paperId: 'p1', span: 'Method A on 1000 samples' }] }]
    const [d] = packDirections(raw, [p1, p2])
    expect(d.status).toBe('evidence')
    expect(d.support).toEqual([{ paperId: 'p1', span: 'Method A on 1000 samples' }])
  })

  test('a direction whose span is NOT in the abstract is demoted to speculation and the span is dropped', () => {
    const raw: RawDirection[] = [{ id: 'd1', title: '方向一', gap: 'x', support: [{ paperId: 'p1', span: 'Method Z on 9999 samples' }] }]
    const [d] = packDirections(raw, [p1, p2])
    expect(d.status).toBe('speculation')
    expect(d.support).toEqual([])
  })

  test('a direction with no support is speculation', () => {
    const [d] = packDirections([{ id: 'd1', title: '方向一', gap: 'x', support: [] }], [p1])
    expect(d.status).toBe('speculation')
  })

  test('a title-only span (not in abstract) cannot make a direction evidence', () => {
    const raw: RawDirection[] = [{ id: 'd1', title: '方向一', gap: 'x', support: [{ paperId: 'p1', span: 'Title one' }] }]
    const [d] = packDirections(raw, [p1])
    expect(d.status).toBe('speculation')
  })
})

const matrix = (cells: Record<string, { value: string; evidence: string }>): ComparisonMatrix => ({
  columns: [{ key: 'method', label: '方法' }],
  rows: [{ id: 'p1', title: 'Title one', cells }],
  filled: 1, total: 1, unknown: 0,
})

describe('survey: every evidence claim re-validated against the abstract', () => {
  test('a cell with contiguous evidence becomes an evidence claim', () => {
    const claims = buildSurveyClaims(matrix({ method: { value: 'Method A', evidence: 'We use Method A' } }), [p1])
    expect(claims).toHaveLength(1)
    expect(claims[0].status).toBe('evidence')
    expect(claims[0].value).toBe('Method A')
  })

  test('a cell whose evidence is fabricated (not in abstract) is forced to unknown', () => {
    const claims = buildSurveyClaims(matrix({ method: { value: 'Method B', evidence: 'totally fabricated evidence' } }), [p1])
    expect(claims[0].status).toBe('unknown')
    expect(claims[0].value).toBe(UNKNOWN)
    expect(claims[0].evidence).toBe('')
  })

  test('an unknown cell stays unknown', () => {
    const claims = buildSurveyClaims(matrix({ method: { value: UNKNOWN, evidence: '' } }), [p1])
    expect(claims[0].status).toBe('unknown')
  })
})

describe('learning-path: knowledge DAG and topic progression', () => {
  test('orderKnowledge places prerequisites before dependents', () => {
    const nodes: KnowledgeNode[] = [
      { id: 'b', domain: 'B', prereq: ['a'] },
      { id: 'a', domain: 'A', prereq: [] },
    ]
    const order = orderKnowledge(nodes).map(n => n.id)
    expect(order.indexOf('a')).toBeLessThan(order.indexOf('b'))
  })

  test('orderKnowledge throws on a prerequisite cycle', () => {
    const nodes: KnowledgeNode[] = [
      { id: 'a', domain: 'A', prereq: ['b'] },
      { id: 'b', domain: 'B', prereq: ['a'] },
    ]
    expect(() => orderKnowledge(nodes)).toThrow(/cycle/i)
  })

  test('validateTopicGraph accepts an acyclic progression', () => {
    const edges: TopicEdge[] = [{ from: 'a', to: 'b', kind: '递进' }, { from: 'b', to: 'c', kind: '依赖' }]
    expect(validateTopicGraph(edges)).toHaveLength(2)
  })

  test('validateTopicGraph throws on a progression cycle', () => {
    const edges: TopicEdge[] = [{ from: 'a', to: 'b', kind: '递进' }, { from: 'b', to: 'a', kind: '递进' }]
    expect(() => validateTopicGraph(edges)).toThrow(/cycle/i)
  })

  test('validateTopicGraph rejects an unknown edge kind', () => {
    expect(() => validateTopicGraph([{ from: 'a', to: 'b', kind: 'foo' as TopicEdge['kind'] }])).toThrow(/kind/i)
  })
})