import { expect, it } from 'vitest'
import { reducer } from '../src/App'
import { createProject } from '../functions/core/project'

type State = Parameters<typeof reducer>[0]
const state = (): State => ({
  project: createProject(''), projects: [], filter: 'all', request: null, nextRequestId: 0,
  failure: null, lastQuery: '', pending: null, origin: 'none', failedSources: [], saveWarning: false, storageWarning: null,
})

it('keeps an unfinished query with the project when switching away and back', () => {
  const initial = state()
  const running = reducer(initial, { type: 'search/submit', query: 'unfinished agent search' })
  const other = reducer(running, { type: 'project/create' })
  const restored = reducer(other, { type: 'project/switch', id: initial.project.id })
  expect(restored.project.pendingQuery).toBe('unfinished agent search')
  expect(restored.lastQuery).toBe('unfinished agent search')
  expect(restored.request).toBeNull()
  expect(restored.project.title).toBe('unfinished agent search')
})

it('clears the pending marker only after its own search succeeds', () => {
  const running = reducer(state(), { type: 'search/submit', query: 'done query' })
  const finished = reducer(running, {
    type: 'search/success', id: running.request!.id, query: 'done query', papers: [], failedSources: [], at: '2026-11-24T00:00:00.000Z',
  })
  expect(finished.project.pendingQuery).toBeUndefined()
})
