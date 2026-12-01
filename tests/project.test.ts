import { expect, it } from 'vitest'
import { createProject } from '../functions/core/project'
import type { Paper } from '../functions/core/paper'
import type { ComparisonMatrix } from '../functions/core/matrix'
import { createProjectStore, type StorageLike } from '../src/lib/store'

function memoryStorage(initial: Record<string, string> = {}) {
  const values = new Map(Object.entries(initial))
  return {
    getItem: (key: string) => values.get(key) ?? null,
    setItem: (key: string, value: string) => { values.set(key, value) },
    removeItem: (key: string) => { values.delete(key) },
    values,
  } satisfies StorageLike & { values: Map<string, string> }
}

function storedPaper(overrides: Partial<Paper> = {}): Paper {
  return {
    key: 'doi:10.1/x', id: 'p1', title: 'Title', abstract: 'Abstract', authors: ['Author'],
    year: 2020, doi: '10.1/x', url: 'https://example.org/p1', source: 'crossref',
    status: 'unread', exclusionReason: '', ...overrides,
  }
}

function storedMatrix(): ComparisonMatrix {
  return {
    columns: [{ key: 'method', label: '方法' }],
    rows: [{ id: 'p1', title: 'Title', cells: { method: { value: '未知', evidence: '' } } }],
    filled: 0, total: 1, unknown: 1,
  }
}

it('B2 refuses to write beyond the single-entry budget and keeps prior data', () => {
  const storage = memoryStorage({ 'yanban.projects.v1': JSON.stringify([createProject('keep')]) })
  const store = createProjectStore(storage)
  const huge = { ...createProject('huge'), papers: [{ ...storedPaper(), abstract: 'x'.repeat(4_100_000) }] }
  expect(store.saveProjects([huge])).toEqual({ ok: false, code: 'budget_exceeded' })
  expect(storage.values.get('yanban.projects.v1')).toContain('keep')
})

it('B2 measures the single-entry budget in UTF-8 bytes, not UTF-16 code units', () => {
  const storage = memoryStorage({ 'yanban.projects.v1': JSON.stringify([createProject('keep')]) })
  const store = createProjectStore(storage)
  const chinese = { ...createProject('中文'), papers: [{ ...storedPaper(), abstract: '中'.repeat(1_400_000) }] }
  const serialized = JSON.stringify([chinese])
  expect(serialized.length).toBeLessThan(4_000_000)
  expect(new TextEncoder().encode(serialized).length).toBeGreaterThan(4_000_000)
  expect(store.saveProjects([chinese])).toEqual({ ok: false, code: 'budget_exceeded' })
  expect(storage.values.get('yanban.projects.v1')).toContain('keep')
})

it('round-trips projects and never overwrites corrupt storage', () => {
  const storage = memoryStorage()
  const store = createProjectStore(storage)
  const project = createProject('topic')
  expect(store.saveProjects([project])).toEqual({ ok: true })
  expect(store.loadProjects()).toEqual([project])

  const corrupt = memoryStorage({ 'yanban.projects.v1': '{broken' })
  expect(() => createProjectStore(corrupt).loadProjects()).toThrow('corrupt_storage')
  expect(corrupt.getItem('yanban.projects.v1')).toBe('{broken')

  const oldVersion = memoryStorage({
    'yanban.projects.v1': JSON.stringify([{ ...project, schemaVersion: 0 }]),
  })
  expect(() => createProjectStore(oldVersion).loadProjects()).toThrow('corrupt_storage')
  expect(oldVersion.getItem('yanban.projects.v1')).toContain('"schemaVersion":0')
})

it('fails closed when persistence is unavailable', () => {
  const storage: StorageLike = {
    getItem: () => null,
    setItem: () => { throw new Error('quota') },
    removeItem: () => undefined,
  }
  expect(createProjectStore(storage).saveProjects([])).toEqual({ ok: false, code: 'storage_unavailable' })
})

it('rejects a parseable project whose paper is malformed instead of crashing the library later', () => {
  const paper = storedPaper()
  delete (paper as { authors?: unknown }).authors
  const payload = JSON.stringify([{ ...createProject('topic'), papers: [paper] }])
  const storage = memoryStorage({ 'yanban.projects.v1': payload })
  expect(() => createProjectStore(storage).loadProjects()).toThrow('corrupt_storage')
  expect(storage.getItem('yanban.projects.v1')).toBe(payload)
})

it('rejects a parseable project whose matrixCache value is malformed instead of crashing the matrix later', () => {
  const payload = JSON.stringify([{ ...createProject('topic'), matrixCache: { k: {} } }])
  const storage = memoryStorage({ 'yanban.projects.v1': payload })
  expect(() => createProjectStore(storage).loadProjects()).toThrow('corrupt_storage')
  expect(storage.getItem('yanban.projects.v1')).toBe(payload)
})

it('preserves unreadable screening history instead of opening and potentially overwriting it', () => {
  const payload = JSON.stringify([{
    ...createProject('topic'),
    screeningHistory: [{ id: 'p1', source: 'crossref', doi: '10.1/x', status: 'unrecognized', exclusionReason: '' }],
  }])
  const storage = memoryStorage({ 'yanban.projects.v1': payload })
  expect(() => createProjectStore(storage).loadProjects()).toThrow('corrupt_storage')
  expect(storage.getItem('yanban.projects.v1')).toBe(payload)
})

it('round-trips a fully valid stored project carrying papers and a cached matrix', () => {
  const project = {
    ...createProject('topic'), papers: [storedPaper()], matrixCache: { k: storedMatrix() },
    seenKeys: ['doi:10.1/x'], lastCheckFailedSources: ['arxiv' as const],
    screeningHistory: [{ id: 'p2', source: 'crossref' as const, doi: '10.1/y', status: 'excluded' as const, exclusionReason: '缺少对照组' }],
  }
  const storage = memoryStorage()
  const store = createProjectStore(storage)
  expect(store.saveProjects([project])).toEqual({ ok: true })
  expect(store.loadProjects()).toEqual([project])
})
