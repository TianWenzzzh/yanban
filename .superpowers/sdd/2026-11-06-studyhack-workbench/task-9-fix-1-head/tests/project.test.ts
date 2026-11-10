import { expect, it } from 'vitest'
import { createProject } from '../functions/core/project'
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
