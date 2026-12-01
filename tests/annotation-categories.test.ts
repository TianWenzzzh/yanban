import { describe, expect, it } from 'vitest'
import { ANNOTATION_CATEGORIES, categoryLabel } from '../functions/core/deepread'
import { annotationsToJson } from '../functions/core/export'
import type { Project } from '../functions/core/project'

function project(overrides: Partial<Project> = {}): Project {
  return {
    schemaVersion: 1, id: 'p1', title: 't', query: 'q', mode: 'live',
    papers: [], seenKeys: [], columns: [], matrixCache: {}, createdAt: '2026-01-01', updatedAt: '2026-01-01',
    lastCheckedAt: null, lastCheckFailedSources: [], ...overrides,
  } as Project
}

describe('ANNOTATION_CATEGORIES', () => {
  it('offers the four SlashSci-style anchored categories', () => {
    expect(ANNOTATION_CATEGORIES.map(c => c.label)).toEqual(['观点', '方法', '数据', '疑问'])
    expect(categoryLabel('method')).toBe('方法')
    expect(categoryLabel('nope')).toBe('观点')
  })
})

describe('annotationsToJson', () => {
  it('merges notes and categories into an open, portable format', () => {
    const p = project({
      annotations: { 'doi:a': { 0: '核对数值', 1: '核心主张' } },
      annotationCats: { 'doi:a': { 0: 'data', 1: 'view' } },
    })
    const json = JSON.parse(annotationsToJson(p))
    expect(json['doi:a'][0]).toEqual({ note: '核对数值', category: 'data', spanStart: null, spanEnd: null })
    expect(json['doi:a'][1]).toEqual({ note: '核心主张', category: 'view', spanStart: null, spanEnd: null })
  })
  it('defaults missing category to view and omits empty papers', () => {
    const p = project({ annotations: { 'doi:b': { 2: '一句疑问' } } })
    const json = JSON.parse(annotationsToJson(p))
    expect(json['doi:b'][2].category).toBe('view')
    expect(Object.keys(json)).toEqual(['doi:b'])
  })
  it('returns an empty object when there are no annotations', () => {
    expect(annotationsToJson(project())).toBe('{}')
  })
})
