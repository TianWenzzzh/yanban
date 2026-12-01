import { describe, expect, it } from 'vitest'
import {
  auditCost,
  auditMatrix,
  expectedModelCalls,
  summarizeRounds,
  validateFrozenInput,
} from '../dev/g1-v3-ab-core.mjs'

const papers = [
  { id: 'p1', title: 'Title one', abstract: 'We use Method A on 1,000 samples and report 25%.' },
  { id: 'p2', title: 'Title two', abstract: 'Method B is evaluated on two datasets.' },
]
const columns = [
  { key: 'method', label: '方法' },
  { key: 'dataset', label: '数据' },
  { key: 'metric', label: '指标' },
  { key: 'limitation', label: '局限' },
]

type AbCell = { value: string; evidence: string }
type AbRow = { id: string; title: string; cells: Record<string, AbCell> }
function matrix(rows: AbRow[]) {
  const cells = rows.flatMap(row => Object.values(row.cells))
  return {
    columns,
    rows,
    filled: cells.filter(cell => cell.value !== '未知').length,
    total: cells.length,
    unknown: cells.filter(cell => cell.value === '未知').length,
  }
}

describe('v3 G1 fixed-input A/B core', () => {
  it('accepts contiguous abstract evidence and exact unknown semantics', () => {
    const result = auditMatrix(matrix([
      { id: 'p1', title: 'Title one', cells: {
        method: { value: 'Method A', evidence: 'We use Method A' },
        dataset: { value: '1,000 samples', evidence: 'on 1,000 samples' },
        metric: { value: '未知', evidence: '' },
        limitation: { value: '未知', evidence: '' },
      } },
      { id: 'p2', title: 'Title two', cells: {
        method: { value: 'Method B', evidence: 'Method B is evaluated' },
        dataset: { value: 'two datasets', evidence: 'on two datasets' },
        metric: { value: '未知', evidence: '' },
        limitation: { value: '未知', evidence: '' },
      } },
    ]), papers, columns)

    expect(result.pass).toBe(true)
    expect(result.filled).toBe(4)
    expect(result.unknown).toBe(4)
    expect(result.macroPSpan).toBe(1)
    expect(result.extendedMissing).toBe(0)
  })

  it('rejects title-only evidence even when the title contains the answer', () => {
    const result = auditMatrix(matrix([
      { id: 'p1', title: 'Title one', cells: {
        method: { value: 'Title one', evidence: 'Title one' },
        dataset: { value: '未知', evidence: '' },
        metric: { value: '未知', evidence: '' },
        limitation: { value: '未知', evidence: '' },
      } },
      { id: 'p2', title: 'Title two', cells: {
        method: { value: '未知', evidence: '' },
        dataset: { value: '未知', evidence: '' },
        metric: { value: '未知', evidence: '' },
        limitation: { value: '未知', evidence: '' },
      } },
    ]), papers, columns)

    expect(result.pass).toBe(false)
    expect(result.errors.some(error => error.includes('evidence is not a contiguous abstract substring'))).toBe(true)
  })

  it('rejects unknown cells with evidence and numbers missing from the cited span', () => {
    const unknownWithEvidence = auditMatrix(matrix([
      { id: 'p1', title: 'Title one', cells: {
        method: { value: '未知', evidence: 'We use Method A' },
        dataset: { value: '未知', evidence: '' },
        metric: { value: '未知', evidence: '' },
        limitation: { value: '未知', evidence: '' },
      } },
      { id: 'p2', title: 'Title two', cells: {
        method: { value: '未知', evidence: '' },
        dataset: { value: '未知', evidence: '' },
        metric: { value: '未知', evidence: '' },
        limitation: { value: '未知', evidence: '' },
      } },
    ]), papers, columns)
    expect(unknownWithEvidence.pass).toBe(false)

    const missingNumber = auditMatrix(matrix([
      { id: 'p1', title: 'Title one', cells: {
        method: { value: 'Method A on 2,000 samples', evidence: 'We use Method A on 1,000 samples' },
        dataset: { value: '未知', evidence: '' },
        metric: { value: '未知', evidence: '' },
        limitation: { value: '未知', evidence: '' },
      } },
      { id: 'p2', title: 'Title two', cells: {
        method: { value: '未知', evidence: '' },
        dataset: { value: '未知', evidence: '' },
        metric: { value: '未知', evidence: '' },
        limitation: { value: '未知', evidence: '' },
      } },
    ]), papers, columns)
    expect(missingNumber.pass).toBe(false)
    expect(missingNumber.macroPSpan).toBeLessThan(1)
  })

  it('requires the pre-registered one-cell macro improvement', () => {
    const pass = summarizeRounds([
      { arm: 'A', round: 1, filled: 4, total: 16 },
      { arm: 'A', round: 2, filled: 4, total: 16 },
      { arm: 'B', round: 1, filled: 5, total: 16 },
      { arm: 'B', round: 2, filled: 5, total: 16 },
    ])
    expect(pass.complete).toBe(true)
    expect(pass.delta).toBe(1 / 16)
    expect(pass.p2).toBe(true)

    const fail = summarizeRounds([
      { arm: 'A', round: 1, filled: 4, total: 16 },
      { arm: 'A', round: 2, filled: 4, total: 16 },
      { arm: 'B', round: 1, filled: 4, total: 16 },
      { arm: 'B', round: 2, filled: 5, total: 16 },
    ])
    expect(fail.delta).toBeLessThan(1 / 16)
    expect(fail.p2).toBe(false)
    expect(summarizeRounds(fail.rounds.slice(0, 3)).complete).toBe(false)
  })

  it('pins expected model calls and quota decrements per arm', () => {
    expect(expectedModelCalls('A', 12)).toBe(1)
    expect(expectedModelCalls('B', 12)).toBe(2)
    expect(expectedModelCalls('B', 0)).toBe(1)

    const pass = auditCost([
      { arm: 'A', round: 1, unknown: 12, modelCalls: 1, quotaBefore: 50, quotaAfter: 49 },
      { arm: 'A', round: 2, unknown: 12, modelCalls: 1, quotaBefore: 49, quotaAfter: 48 },
      { arm: 'B', round: 1, unknown: 9, modelCalls: 2, quotaBefore: 48, quotaAfter: 46 },
      { arm: 'B', round: 2, unknown: 0, modelCalls: 1, quotaBefore: 46, quotaAfter: 45 },
    ])
    expect(pass.pass).toBe(true)

    const fail = auditCost([
      { arm: 'B', round: 1, unknown: 9, modelCalls: 3, quotaBefore: 48, quotaAfter: 45 },
    ])
    expect(fail.pass).toBe(false)
  })

  it('rejects duplicate, blank or non-default frozen inputs', () => {
    const valid = {
      query: 'reasoning agents and tool use',
      papers: Array.from({ length: 4 }, (_, index) => ({
        id: `p${index + 1}`,
        title: `Title ${index + 1}`,
        abstract: `Abstract ${index + 1} with Method ${index + 1}.`,
      })),
      columns,
    }
    expect(validateFrozenInput(valid).pass).toBe(true)
    expect(validateFrozenInput({ ...valid, papers: [valid.papers[0], valid.papers[0], ...valid.papers.slice(2)] }).pass).toBe(false)
    expect(validateFrozenInput({ ...valid, papers: valid.papers.map((paper, index) => index === 0 ? { ...paper, abstract: ' ' } : paper) }).pass).toBe(false)
    expect(validateFrozenInput({ ...valid, columns: columns.slice(0, 3) }).pass).toBe(false)
  })
})
