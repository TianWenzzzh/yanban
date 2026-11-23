import { describe, expect, it } from 'vitest'
import { UNKNOWN, type ComparisonMatrix } from '../functions/core/matrix'
import { mergeMatrices } from '../functions/core/draft-resume'

function matrix(values: Record<string, string>): ComparisonMatrix {
  const columns = [{ key: 'method', label: '方法' }, { key: 'dataset', label: '数据' }]
  const rows = Object.entries(values).map(([id, value]) => ({
    id, title: `Paper ${id}`,
    cells: {
      method: { value, evidence: value === UNKNOWN ? '' : `span for ${value}` },
      dataset: { value: UNKNOWN, evidence: '' },
    },
  }))
  const total = rows.length * columns.length
  const filled = rows.reduce((sum, row) => sum + Object.values(row.cells).filter(cell => cell.value !== UNKNOWN).length, 0)
  return { columns, rows, filled, total, unknown: total - filled }
}

describe('T09 U2 resume merges by cell and never drops a verified answer', () => {
  it('keeps the previously filled cell when the new run returns unknown for it', () => {
    const previous = matrix({ p1: 'ReAct', p2: UNKNOWN })
    const next = matrix({ p1: UNKNOWN, p2: 'Reflexion' })
    const merged = mergeMatrices(previous, next)
    expect(merged.rows[0].cells.method.value).toBe('ReAct')
    expect(merged.rows[1].cells.method.value).toBe('Reflexion')
    expect(merged.filled).toBe(2)
    expect(merged.unknown).toBe(2)
  })

  it('takes the new answer when the previous cell was unknown', () => {
    const merged = mergeMatrices(matrix({ p1: UNKNOWN }), matrix({ p1: 'ReAct' }))
    expect(merged.rows[0].cells.method.value).toBe('ReAct')
    expect(merged.rows[0].cells.method.evidence).toBe('span for ReAct')
  })

  it('returns the next matrix unchanged when there is nothing to resume from', () => {
    const next = matrix({ p1: 'ReAct' })
    expect(mergeMatrices(undefined, next)).toEqual(next)
  })

  it('recomputes the counters from the merged cells, not from either input', () => {
    const merged = mergeMatrices(matrix({ p1: 'ReAct', p2: 'Reflexion' }), matrix({ p1: UNKNOWN, p2: UNKNOWN }))
    expect(merged.filled).toBe(2)
    expect(merged.total).toBe(4)
    expect(merged.unknown).toBe(2)
  })

  it('negative control: a blind overwrite would lose the verified cell', () => {
    const previous = matrix({ p1: 'ReAct' })
    const next = matrix({ p1: UNKNOWN })
    expect(mergeMatrices(previous, next).rows[0].cells.method.value).not.toBe(UNKNOWN)
    expect(next.rows[0].cells.method.value).toBe(UNKNOWN)
  })

  it('ignores rows and columns that are not in the new matrix', () => {
    const previous = matrix({ p1: 'ReAct', p9: 'Ghost' })
    const next = matrix({ p1: UNKNOWN })
    const merged = mergeMatrices(previous, next)
    expect(merged.rows.map(row => row.id)).toEqual(['p1'])
    expect(merged.rows[0].cells.method.value).toBe('ReAct')
  })
})