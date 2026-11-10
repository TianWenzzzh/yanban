import { describe, expect, it } from 'vitest'
import { matrixCacheKey } from '../functions/core/matrix'
import { loadSampleProject } from '../src/demo/loadSample'

describe('sample project', () => {
  it('has real supported cells and passes the production validator', () => {
    const project = loadSampleProject()
    const matrix = Object.values(project.matrixCache)[0]
    expect(matrix.filled).toBeGreaterThanOrEqual(4)
    expect(matrix.filled + matrix.unknown).toBe(matrix.total)
    for (const row of matrix.rows) for (const cell of Object.values(row.cells)) {
      if (cell.value !== '未知') {
        const paper = project.papers.find(item => item.id === row.id)!
        expect(`${paper.title}\n${paper.abstract}`).toContain(cell.evidence)
      }
    }
  })

  it('uses the exact production cache key and marks the frozen sample', () => {
    const project = loadSampleProject()
    expect(project.mode).toBe('sample')
    expect(project.papers.map(paper => paper.id)).toEqual(['2210.03629', '2303.11366', '2302.04761'])
    expect(project.papers.every(paper => paper.source === 'sample' && paper.abstract.length > 0)).toBe(true)
    expect(Object.keys(project.matrixCache)).toEqual([matrixCacheKey(project.papers, project.columns)])
  })
})
