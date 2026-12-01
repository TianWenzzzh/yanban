import { describe, expect, test } from 'vitest'
import { buildAssistantDraft } from '../functions/core/assistant.ts'
import { UNKNOWN, type ComparisonMatrix } from '../functions/core/matrix.ts'
import type { Paper } from '../functions/core/paper.ts'

const paper = (id: string, title: string, abstract: string): Paper => ({
  key: `doi:10.x/${id}`, id, title, abstract, authors: [], year: 2024,
  doi: `10.x/${id}`, url: `https://doi.org/10.x/${id}`, source: 'crossref',
  status: 'unread', exclusionReason: '',
})

const p1 = paper('p1', 'Paper one', 'We use Method A. The limitation is small sample size.')
const p2 = paper('p2', 'Paper two', 'Method B is evaluated on two datasets.')

const matrix: ComparisonMatrix = {
  columns: [{ key: 'method', label: '方法' }, { key: 'limitation', label: '局限' }],
  rows: [
    { id: 'p1', title: 'Paper one', cells: {
      method: { value: 'Method A', evidence: 'We use Method A' },
      limitation: { value: 'small sample size', evidence: 'The limitation is small sample size' },
    } },
    { id: 'p2', title: 'Paper two', cells: {
      method: { value: 'Method B', evidence: 'Method B is evaluated' },
      limitation: { value: UNKNOWN, evidence: '' },
    } },
  ],
  filled: 3, total: 4, unknown: 1,
}

describe('assistant draft: evidence-grounded survey plus limitation-derived directions', () => {
  test('an evidenced limitation becomes a grounded direction; an unknown limitation becomes speculation', () => {
    const draft = buildAssistantDraft(matrix, [p1, p2])
    const grounded = draft.directions.find(d => d.id === 'p1-limitation')
    const open = draft.directions.find(d => d.id === 'p2-limitation')
    expect(grounded?.status).toBe('evidence')
    expect(grounded?.support).toEqual([{ paperId: 'p1', span: 'The limitation is small sample size' }])
    expect(open?.status).toBe('speculation')
    expect(open?.support).toEqual([])
  })

  test('counts separate evidence from unknown/speculation', () => {
    const draft = buildAssistantDraft(matrix, [p1, p2])
    expect(draft.counts.evidenceClaims).toBe(3)
    expect(draft.counts.unknownClaims).toBe(1)
    expect(draft.counts.evidenceDirections).toBe(1)
    expect(draft.counts.speculationDirections).toBe(1)
  })

  test('a limitation cell with fabricated evidence cannot produce a grounded direction', () => {
    const tampered: ComparisonMatrix = {
      ...matrix,
      rows: matrix.rows.map(row => row.id === 'p1'
        ? { ...row, cells: { ...row.cells, limitation: { value: 'small sample size', evidence: 'fabricated span not in abstract' } } }
        : row),
    }
    const draft = buildAssistantDraft(tampered, [p1, p2])
    expect(draft.directions.find(d => d.id === 'p1-limitation')?.status).toBe('speculation')
  })
})