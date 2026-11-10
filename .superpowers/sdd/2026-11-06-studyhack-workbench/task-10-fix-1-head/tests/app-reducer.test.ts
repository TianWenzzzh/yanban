import { expect, it } from 'vitest'

import { reducer } from '../src/App'
import { createProject, type Project } from '../functions/core/project'
import type { Paper } from '../functions/core/paper'

// The task-8 requestId guard is invisible to the browser e2e (abort prevents the stale
// response from ever being delivered), so it is pinned directly at the reducer layer.
type State = Parameters<typeof reducer>[0]

const PAPER_OLD: Paper = {
  key: 'doi:10.1/old', id: 'old', title: 'Old paper', abstract: 'Old abstract.',
  authors: ['A. Author'], year: 2023, doi: '10.1/old', url: 'https://example.test/old',
  source: 'crossref', status: 'unread', exclusionReason: '',
}
const PAPER_NEW: Paper = {
  ...PAPER_OLD, key: 'doi:10.1/new', id: 'new', title: 'New paper',
  doi: '10.1/new', url: 'https://example.test/new',
}

function runningState(): State {
  const project: Project = { ...createProject('newer query'), papers: [PAPER_NEW] }
  return {
    project, filter: 'all', request: { id: 2, query: 'newer query' }, nextRequestId: 2,
    failure: null, pending: null, origin: 'search', failedSources: [], saveWarning: false, storageWarning: null,
  }
}

it('drops a search/success whose requestId is older than the running request', () => {
  const state = runningState()
  const next = reducer(state, {
    type: 'search/success', id: 1, query: 'slow old query',
    papers: [PAPER_OLD], failedSources: [], at: '2026-11-06T00:00:00.000Z',
  })
  expect(next).toBe(state)
})

it('applies a search/success whose requestId matches the running request', () => {
  const state = runningState()
  const next = reducer(state, {
    type: 'search/success', id: 2, query: 'newer query',
    papers: [PAPER_NEW], failedSources: [], at: '2026-11-06T00:00:01.000Z',
  })
  expect(next).not.toBe(state)
  expect(next.request).toBe(null)
  expect(next.project.papers.map(paper => paper.id)).toEqual(['new'])
})
