import { describe, expect, it } from 'vitest'
import type { Paper } from '../functions/core/paper'
import { UNKNOWN, matrixCacheKey, validateCell, validateMatrixPayload } from '../functions/core/matrix'

const source = 'We use CLIP to embed URLs and reach 96.2% accuracy on 50000 pages.'

const papers: Paper[] = [
  {
    key: 'doi:p1', id: 'p1', title: 'First paper', abstract: source, authors: ['A. Author'],
    year: 2026, doi: '10.1/p1', url: 'https://example.test/p1', source: 'sample',
    status: 'unread', exclusionReason: '',
  },
  {
    key: 'doi:p2', id: 'p2', title: 'Second paper', abstract: 'Second abstract.', authors: ['B. Author'],
    year: 2025, doi: '10.1/p2', url: 'https://example.test/p2', source: 'sample',
    status: 'read', exclusionReason: '',
  },
]
const columns = [{ key: 'method', label: '方法' }]

describe('evidence validator', () => {
  it.each([
    ['plain string', '用 CLIP 嵌入 URL'],
    ['missing evidence', { answer: '用 CLIP 嵌入 URL', evidence: '' }],
    ['invented evidence', { answer: '50000 个页面', evidence: 'not in source' }],
    ['invented number', { answer: '准确率 99%', evidence: 'reach 96.2% accuracy' }],
    ['invented term', { answer: '用 BERT 嵌入 URL', evidence: 'We use CLIP to embed URLs' }],
    ['empty statement', { answer: '原文未提供具体数值', evidence: 'reach 96.2% accuracy' }],
  ])('%s becomes unknown', (_name, input) => {
    expect(validateCell(input, source)).toEqual({ value: UNKNOWN, evidence: '' })
  })

  it('keeps a supported answer and verbatim evidence', () => {
    expect(validateCell({ answer: '用 CLIP 嵌入 URL', evidence: 'We use CLIP to embed URLs' }, source))
      .toEqual({ value: '用 CLIP 嵌入 URL', evidence: 'We use CLIP to embed URLs' })
  })

  it('rejects a one-character evidence mutation', () => {
    const valid = { answer: '用 CLIP 嵌入 URL', evidence: 'We use CLIP to embed URLs' }
    expect(validateCell(valid, source)).toEqual({ value: valid.answer, evidence: valid.evidence })
    expect(validateCell({ ...valid, evidence: 'We use CLIP to embed URLx' }, source))
      .toEqual({ value: UNKNOWN, evidence: '' })
  })
})

describe('matrix payload alignment', () => {
  it('rejects title-only evidence while keeping abstract evidence', () => {
    const matrix = validateMatrixPayload([
      { id: 'p1', method: { answer: 'First paper', evidence: papers[0].title } },
      { id: 'p2', method: { answer: 'Second abstract', evidence: 'Second abstract.' } },
    ], papers, columns)

    expect(matrix.rows[0].cells.method).toEqual({ value: UNKNOWN, evidence: '' })
    expect(matrix.rows[1].cells.method).toEqual({ value: 'Second abstract', evidence: 'Second abstract.' })
    expect(matrix.filled).toBe(1)
    expect(matrix.unknown).toBe(1)
  })

  it('makes an omitted second paper unknown and balances the counts', () => {
    const matrix = validateMatrixPayload([
      { id: 'p1', method: { answer: '用 CLIP 嵌入 URL', evidence: 'We use CLIP to embed URLs' } },
    ], papers, columns)

    expect(matrix.rows[1]).toEqual({
      id: 'p2', title: 'Second paper', cells: { method: { value: UNKNOWN, evidence: '' } },
    })
    expect(matrix.filled).toBe(1)
    expect(matrix.total).toBe(2)
    expect(matrix.unknown).toBe(1)
    expect(matrix.filled + matrix.unknown).toBe(matrix.total)
  })

  it('merges per-column objects sharing one id (model may emit one object per column)', () => {
    const twoCols = [{ key: 'method', label: '方法' }, { key: 'data', label: '数据' }]
    const matrix = validateMatrixPayload([
      { id: 'p1', method: { answer: '用 CLIP 嵌入 URL', evidence: 'We use CLIP to embed URLs' } },
      { id: 'p1', data: { answer: 'reach 96.2% accuracy', evidence: 'reach 96.2% accuracy on 50000 pages' } },
    ], [papers[0]], twoCols)

    expect(matrix.rows[0].cells.method.value).toBe('用 CLIP 嵌入 URL')
    expect(matrix.rows[0].cells.data.value).toBe('reach 96.2% accuracy')
    expect(matrix.filled).toBe(2)
    expect(matrix.unknown).toBe(0)
  })

  it('still drops ids not in the input papers when merging', () => {
    const matrix = validateMatrixPayload([
      { id: 'p1', method: { answer: '用 CLIP 嵌入 URL', evidence: 'We use CLIP to embed URLs' } },
      { id: 'intruder', method: { answer: '用 CLIP 嵌入 URL', evidence: 'We use CLIP to embed URLs' } },
    ], papers, columns)
    expect(matrix.rows.map(r => r.id)).toEqual(['p1', 'p2'])
    expect(matrix.filled).toBe(1)
  })
})

describe('matrix cache key', () => {
  it('changes when an abstract changes', () => {
    const changed = papers.map(paper => paper.id === 'p1' ? { ...paper, abstract: `${paper.abstract} Changed.` } : paper)
    expect(matrixCacheKey(changed, columns)).not.toBe(matrixCacheKey(papers, columns))
  })

  it('changes when a column label changes', () => {
    expect(matrixCacheKey(papers, [{ ...columns[0], label: 'Method' }]))
      .not.toBe(matrixCacheKey(papers, columns))
  })

  it('changes when the validator version changes', () => {
    expect(matrixCacheKey(papers, columns, '1')).not.toBe(matrixCacheKey(papers, columns, '2'))
  })

  it('stays stable when only paper status changes', () => {
    const changed = papers.map(paper => ({ ...paper, status: 'excluded' as const }))
    expect(matrixCacheKey(changed, columns)).toBe(matrixCacheKey(papers, columns))
  })
})
