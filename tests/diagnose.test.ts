import { describe, expect, it } from 'vitest'
import type { Paper } from '../functions/core/paper'
import { UNKNOWN, validateCell, validateMatrixPayload } from '../functions/core/matrix'
import {
  DIAGNOSIS_GROUPS,
  diagnoseCell,
  diagnoseMatrixPayload,
  diagnosisGroup,
  evidenceSpan,
} from '../functions/core/diagnose'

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

const cellFixtures: Array<[string, unknown]> = [
  ['plain string', '用 CLIP 嵌入 URL'],
  ['missing evidence', { answer: '用 CLIP 嵌入 URL', evidence: '' }],
  ['invented evidence', { answer: '50000 个页面', evidence: 'not in source' }],
  ['invented number', { answer: '准确率 99%', evidence: 'reach 96.2% accuracy' }],
  ['invented term', { answer: '用 BERT 嵌入 URL', evidence: 'We use CLIP to embed URLs' }],
  ['empty statement', { answer: '原文未提供具体数值', evidence: 'reach 96.2% accuracy' }],
  ['one-character evidence mutation', { answer: '用 CLIP 嵌入 URL', evidence: 'We use CLIP to embed URLx' }],
  ['supported answer', { answer: '用 CLIP 嵌入 URL', evidence: 'We use CLIP to embed URLs' }],
  ['whitespace-normalized evidence', { answer: '用 CLIP 嵌入 URL', evidence: 'We   use CLIP to embed URLs' }],
]
const unknownCell = { value: UNKNOWN, evidence: '' }
const legacyCellFixtures: Array<[string, unknown, typeof unknownCell]> = [
  ['plain string', '用 CLIP 嵌入 URL', unknownCell],
  ['missing evidence', { answer: '用 CLIP 嵌入 URL', evidence: '' }, unknownCell],
  ['invented evidence', { answer: '50000 个页面', evidence: 'not in source' }, unknownCell],
  ['invented number', { answer: '准确率 99%', evidence: 'reach 96.2% accuracy' }, unknownCell],
  ['invented term', { answer: '用 BERT 嵌入 URL', evidence: 'We use CLIP to embed URLs' }, unknownCell],
  ['empty statement', { answer: '原文未提供具体数值', evidence: 'reach 96.2% accuracy' }, unknownCell],
  ['one-character evidence mutation', { answer: '用 CLIP 嵌入 URL', evidence: 'We use CLIP to embed URLx' }, unknownCell],
  ['supported answer', { answer: '用 CLIP 嵌入 URL', evidence: 'We use CLIP to embed URLs' },
    { value: '用 CLIP 嵌入 URL', evidence: 'We use CLIP to embed URLs' }],
  ['whitespace-normalized evidence', { answer: '用 CLIP 嵌入 URL', evidence: 'We   use CLIP to embed URLs' },
    { value: '用 CLIP 嵌入 URL', evidence: 'We   use CLIP to embed URLs' }],
]

describe('diagnoseCell reason contract', () => {
  it.each(cellFixtures)('%s keeps the production cell byte-for-byte', (_name, input) => {
    expect(diagnoseCell(input, source).cell).toEqual(validateCell(input, source))
  })

  it.each(legacyCellFixtures)('%s matches the frozen pre-delegation output', (_name, input, expected) => {
    expect(validateCell(input, source)).toEqual(expected)
    expect(diagnoseCell(input, source).cell).toEqual(expected)
  })

  it.each<[string, unknown, string]>([
    ['non-object', 'not a cell', 'bad_shape'],
    ['non-string answer', { answer: 1, evidence: 'We use CLIP.' }, 'bad_shape'],
    ['empty answer', { answer: '   ', evidence: 'We use CLIP.' }, 'abstained'],
    ['explicit unknown', { answer: UNKNOWN, evidence: 'We use CLIP.' }, 'abstained'],
    ['no-content phrase', { answer: '原文未提供具体数值', evidence: 'reach 96.2% accuracy' }, 'no_content_phrase'],
    ['answer length', { answer: 'x'.repeat(161), evidence: 'x' }, 'answer_too_long'],
    ['evidence length', { answer: 'CLIP', evidence: 'x'.repeat(221) }, 'evidence_too_long'],
    ['empty evidence', { answer: 'CLIP', evidence: '   ' }, 'evidence_empty'],
    ['non-contiguous evidence', { answer: 'CLIP', evidence: 'not in source' }, 'evidence_not_substring'],
    ['unsupported number', { answer: '准确率 99%', evidence: 'reach 96.2% accuracy' }, 'number_not_in_span'],
    ['unsupported quantifier', { answer: '所有方法均使用 CLIP', evidence: 'We use CLIP to embed URLs and' }, 'quantifier_not_in_span'],
    ['unsupported latin token', { answer: '用 BERT 嵌入 URL', evidence: 'We use CLIP to embed URLs' }, 'latin_not_in_source'],
  ])('classifies %s as %s', (_name, input, reason) => {
    expect(diagnoseCell(input, source).reason).toBe(reason)
    expect(diagnoseCell(input, source).cell).toEqual({ value: UNKNOWN, evidence: '' })
  })

  it('keeps the exact answer and evidence length boundaries legal', () => {
    const answer = 'a'.repeat(160)
    const evidence = 'b'.repeat(220)
    const result = diagnoseCell({ answer, evidence }, `${answer} ${evidence}`)
    expect(result.reason).toBeNull()
    expect(result.cell).toEqual({ value: answer, evidence })
  })

  it('preserves the original short-circuit order', () => {
    expect(diagnoseCell({ answer: 'x'.repeat(161), evidence: '' }, source).reason)
      .toBe('answer_too_long')
    expect(diagnoseCell({ answer: '原文未提供', evidence: 'x'.repeat(221) }, source).reason)
      .toBe('no_content_phrase')
  })
})

describe('diagnoseMatrixPayload row and column reasons', () => {
  it('reports a missing paper id for every requested column', () => {
    const result = diagnoseMatrixPayload([
      { id: 'p1', method: { answer: '用 CLIP 嵌入 URL', evidence: 'We use CLIP to embed URLs' } },
    ], papers, [{ key: 'method', label: '方法' }, { key: 'data', label: '数据' }])
    expect(result.diagnoses.find(cell => cell.paperId === 'p2' && cell.columnKey === 'method')?.reason)
      .toBe('paper_id_not_found')
    expect(result.diagnoses.find(cell => cell.paperId === 'p2' && cell.columnKey === 'data')?.reason)
      .toBe('paper_id_not_found')
  })

  it('distinguishes an absent column key from a present malformed cell', () => {
    const result = diagnoseMatrixPayload([
      { id: 'p1', method: null },
    ], [papers[0]], [{ key: 'method', label: '方法' }, { key: 'data', label: '数据' }])
    expect(result.diagnoses.find(cell => cell.columnKey === 'method')?.reason).toBe('bad_shape')
    expect(result.diagnoses.find(cell => cell.columnKey === 'data')?.reason).toBe('column_key_absent')
  })

  it('keeps title-only evidence rejected and flags the title signal without storing text', () => {
    const result = diagnoseMatrixPayload([
      { id: 'p1', method: { answer: 'First paper', evidence: papers[0].title } },
    ], [papers[0]], columns)
    expect(result.diagnoses[0]).toMatchObject({
      paperId: 'p1',
      columnKey: 'method',
      reason: 'evidence_not_substring',
      evidenceInAbstract: false,
      evidenceInTitle: true,
    })
    expect(JSON.stringify(result.diagnoses[0])).not.toContain('First paper')
  })

  it('keeps diagnostic signals safe for legacy papers with an absent title', () => {
    const legacyPapers = [{ id: 'p1', abstract: 'x' } as unknown as Paper]
    const result = diagnoseMatrixPayload([
      { id: 'p1', method: { answer: 'x', evidence: 'x' } },
    ], legacyPapers, columns)
    expect(result.matrix.filled).toBe(1)
    expect(result.diagnoses[0]).toMatchObject({
      reason: null, evidenceInAbstract: true, evidenceInTitle: false,
    })
  })

  it.each<[string, unknown]>([
    ['array', [{ id: 'p1', method: { answer: '用 CLIP 嵌入 URL', evidence: 'We use CLIP to embed URLs' } }]],
    ['items envelope', { items: [{ id: 'p1', method: { answer: '用 CLIP 嵌入 URL', evidence: 'We use CLIP to embed URLs' } }] }],
    ['invalid envelope', {}],
  ])('keeps the production matrix equal for a %s payload', (_name, raw) => {
    expect(diagnoseMatrixPayload(raw, papers, columns).matrix)
      .toEqual(validateMatrixPayload(raw, papers, columns))
  })

  it('keeps same-id merging and unknown-id exclusion byte-for-byte', () => {
    const twoCols = [{ key: 'method', label: '方法' }, { key: 'data', label: '数据' }]
    const raw = [
      { id: 'p1', method: { answer: '用 CLIP 嵌入 URL', evidence: 'We use CLIP to embed URLs' } },
      { id: 'p1', data: { answer: 'reach 96.2% accuracy', evidence: 'reach 96.2% accuracy on 50000 pages' } },
      { id: 'intruder', method: { answer: '用 CLIP 嵌入 URL', evidence: 'We use CLIP to embed URLs' } },
    ]
    expect(diagnoseMatrixPayload(raw, papers, twoCols).matrix)
      .toEqual(validateMatrixPayload(raw, papers, twoCols))
  })
})

describe('diagnosis groups', () => {
  it.each([
    ['paper_id_not_found', 'format'],
    ['column_key_absent', 'format'],
    ['bad_shape', 'format'],
    ['evidence_not_substring', 'fidelity'],
    ['number_not_in_span', 'fidelity'],
    ['quantifier_not_in_span', 'fidelity'],
    ['latin_not_in_source', 'fidelity'],
    ['abstained', 'abstention'],
    ['no_content_phrase', 'abstention'],
    ['answer_too_long', 'length'],
    ['evidence_too_long', 'length'],
    ['evidence_empty', 'other'],
  ] as const)('maps %s to %s', (reason, group) => {
    expect(diagnosisGroup(reason)).toBe(group)
  })

  it('has no reason outside the declared groups', () => {
    const declared = Object.values(DIAGNOSIS_GROUPS).flat()
    const reasons = cellFixtures.map(input => diagnoseCell(input, source).reason).filter(Boolean)
    for (const reason of reasons) expect(declared).toContain(reason)
  })
})

describe('B1 evidence span anchors', () => {
  it('locates supported evidence in original abstract coordinates', () => {
    expect(evidenceSpan(source, 'We use CLIP to embed URLs')).toEqual({ start: 0, end: 25 })
  })

  it('tolerates whitespace-normalized evidence but returns the original span', () => {
    expect(evidenceSpan(source, 'We   use CLIP to embed URLs')).toEqual({ start: 0, end: 25 })
  })

  it('returns null for empty or non-contiguous evidence', () => {
    expect(evidenceSpan(source, '')).toBeNull()
    expect(evidenceSpan(source, 'not in source')).toBeNull()
  })

  it('span slice reproduces the matched original text', () => {
    const span = evidenceSpan(source, 'reach 96.2% accuracy')
    expect(span).not.toBeNull()
    expect(source.slice(span!.start, span!.end)).toBe('reach 96.2% accuracy')
  })

  it('carries span on accepted diagnoses and null on rejected', () => {
    const ok = diagnoseMatrixPayload([
      { id: 'p1', method: { answer: '用 CLIP 嵌入 URL', evidence: 'We use CLIP to embed URLs' } },
    ], [papers[0]], columns)
    expect(ok.diagnoses[0]).toMatchObject({ reason: null, spanStart: 0, spanEnd: 25 })
    const bad = diagnoseMatrixPayload([
      { id: 'p1', method: { answer: 'x', evidence: 'not in source' } },
    ], [papers[0]], columns)
    expect(bad.diagnoses[0].spanStart).toBeNull()
    expect(bad.diagnoses[0].spanEnd).toBeNull()
  })

  it('keeps the frozen production cell shape unchanged (no span inside cell)', () => {
    expect(validateCell({ answer: '用 CLIP 嵌入 URL', evidence: 'We use CLIP to embed URLs' }, source))
      .toEqual({ value: '用 CLIP 嵌入 URL', evidence: 'We use CLIP to embed URLs' })
  })
})
