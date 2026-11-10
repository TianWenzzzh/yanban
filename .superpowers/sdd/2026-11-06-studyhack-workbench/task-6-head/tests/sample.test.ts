import { describe, expect, it } from 'vitest'
import { matrixCacheKey } from '../functions/core/matrix'
import { loadSampleProject } from '../src/demo/loadSample'
import payload from '../src/demo/sample-matrix.json'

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

  it('states ReAct success rates as improvements over baselines', () => {
    const react = payload.items.find(item => item.id === '2210.03629')
    expect(react?.metric.answer).toBe('相对模仿学习和强化学习基线，ALFWorld 和 WebShop 的绝对成功率提升分别为 34% 和 10%')
  })

  it('keeps Toolformer evaluation data unknown', () => {
    const toolformer = payload.items.find(item => item.id === '2302.04761')
    expect(toolformer?.dataset).toEqual({ answer: '未知', evidence: '' })

    const matrix = Object.values(loadSampleProject().matrixCache)[0]
    expect({ filled: matrix.filled, unknown: matrix.unknown, total: matrix.total })
      .toEqual({ filled: 8, unknown: 4, total: 12 })
  })

  it('uses the exact production cache key and marks the frozen sample', () => {
    const project = loadSampleProject()
    expect(project.mode).toBe('sample')
    expect(project.papers.map(paper => paper.id)).toEqual(['2210.03629', '2303.11366', '2302.04761'])
    expect(project.papers.every(paper => paper.source === 'sample' && paper.abstract.length > 0)).toBe(true)
    expect(Object.keys(project.matrixCache)).toEqual([matrixCacheKey(project.papers, project.columns)])
  })
})
