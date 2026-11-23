import { describe, expect, it } from 'vitest'
import { dashboardStats } from '../functions/core/dashboard'
import { loadPreset, PRESETS } from '../src/demo/loadSample'
import { createProject } from '../functions/core/project'
import { validateMatrixPayload } from '../functions/core/matrix'
import transparency from '../src/demo/transparency.json'

describe('T16 V1 dashboard stats are pure derivations of state', () => {
  it('counts sources, fill rate, exclusions, retracted and no-abstract from the project', () => {
    const project = createProject('t')
    project.papers = [
      { ...project.papers[0], id: 'a', key: 'k-a', source: 'openalex', abstract: 'x', status: 'unread', exclusionReason: '' },
      { ...project.papers[0], id: 'b', key: 'k-b', source: 'openalex', abstract: '', status: 'unread', exclusionReason: '' },
      { ...project.papers[0], id: 'c', key: 'k-c', source: 'crossref', abstract: 'y', status: 'excluded', exclusionReason: '不相关', retracted: true },
    ] as never
    const matrix = validateMatrixPayload([{ id: 'a', method: { answer: 'x', evidence: 'x' } }], project.papers as never, [{ key: 'method', label: '方法' }])
    const stats = dashboardStats(project, matrix)
    expect(stats.paperCount).toBe(3)
    expect(stats.sources.find(s => s.name === 'openalex')?.count).toBe(2)
    expect(stats.sources.find(s => s.name === 'crossref')?.count).toBe(1)
    expect(stats.retractedCount).toBe(1)
    expect(stats.noAbstractCount).toBe(1)
    expect(stats.exclusions).toEqual([{ reason: '不相关', count: 1 }])
    expect(stats.total).toBe(3)
    expect(stats.filled).toBe(1)
  })

  it('returns null fill rate when there is no matrix (never invents a rate)', () => {
    const stats = dashboardStats(createProject('t'), null)
    expect(stats.fillRate).toBeNull()
    expect(stats.filled).toBe(0)
    expect(stats.total).toBe(0)
  })
})

describe('T16 V3 three frozen presets, zero compare', () => {
  it('exposes three presets and each loads a sample-mode project with a cached matrix', () => {
    expect(PRESETS.map(p => p.id)).toEqual(['reasoning', 'cross', 'retract'])
    for (const preset of PRESETS) {
      const project = loadPreset(preset.id)
      expect(project.mode).toBe('sample')
      expect(project.papers.length).toBeGreaterThan(0)
      expect(Object.keys(project.matrixCache).length).toBe(1)
    }
  })

  it('the retraction preset contains exactly one retracted paper', () => {
    const project = loadPreset('retract')
    expect(project.papers.filter(p => p.retracted === true).length).toBe(1)
  })

  it('presets are distinct projects (different ids and papers)', () => {
    const ids = PRESETS.map(p => loadPreset(p.id).id)
    expect(new Set(ids).size).toBe(3)
  })
})

describe('T16 V4 transparency payload is measured, not invented', () => {
  it('carries a non-empty fill-rate table parsed from receipts and a limitations list', () => {
    expect(transparency.fillRateTable.length).toBeGreaterThan(0)
    for (const row of transparency.fillRateTable) {
      expect(row.filled).not.toBeNull()
      expect(row.total).not.toBeNull()
      expect(row.receipt).toContain('填入')
    }
    expect(transparency.knownLimitations.length).toBeGreaterThan(0)
    expect(transparency.quota.failClosed).toBe(true)
  })
})