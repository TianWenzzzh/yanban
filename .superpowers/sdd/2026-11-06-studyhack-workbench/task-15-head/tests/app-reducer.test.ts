import { expect, it } from 'vitest'

import { compareItems, reducer } from '../src/App'
import { createProject, DEFAULT_COLUMNS, type Project } from '../functions/core/project'
import type { ComparisonMatrix } from '../functions/core/matrix'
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

/* ---------------------------------------------------- Task 11 F7: compare envelope gate */

// The server contract (functions/handler.ts compare route -> providers/glm.ts CompareResult) is
// exactly `{ requestId, matrix }`. The undocumented `{ requestId, items }` shape must be refused.
it('F7: compareItems refuses the undocumented {requestId, items} shape', () => {
  const payload = { requestId: 'r1', items: [{ id: 'new', method: { answer: '方法', evidence: 'Old abstract.' } }] }
  expect(compareItems(payload, 'r1')).toBe(null)
})

it('F7: compareItems still accepts the server contract {requestId, matrix}', () => {
  const payload = {
    requestId: 'r1',
    matrix: { rows: [{ id: 'new', cells: { method: { value: '方法', evidence: 'Old abstract.' } } }] },
  }
  expect(compareItems(payload, 'r1')).toEqual([{ id: 'new', method: { answer: '方法', evidence: 'Old abstract.' } }])
})

it('F7: compareItems refuses a mismatched requestId and non-record payloads', () => {
  const payload = { requestId: 'other', matrix: { rows: [] } }
  expect(compareItems(payload, 'r1')).toBe(null)
  expect(compareItems(null, 'r1')).toBe(null)
  expect(compareItems('text', 'r1')).toBe(null)
  expect(compareItems([], 'r1')).toBe(null)
  expect(compareItems({ requestId: 'r1' }, 'r1')).toBe(null)
  expect(compareItems({ requestId: 'r1', matrix: { rows: 'no' } }, 'r1')).toBe(null)
})

/* ---------------------------------------------------- Task 11 F8: compare requestId guard */

const EMPTY_MATRIX: ComparisonMatrix = { columns: DEFAULT_COLUMNS, rows: [], filled: 0, total: 0, unknown: 0 }

function compareRunningState(): State {
  return {
    ...runningState(),
    request: null,
    project: { ...createProject('compare probe'), papers: [PAPER_NEW] },
    compare: {
      selection: [PAPER_NEW.key],
      request: { id: 'req-current', cacheKey: 'cache-key', papers: [PAPER_NEW], columns: DEFAULT_COLUMNS },
      failure: null, privacyAccepted: true, noticeOpen: false, draftLabel: null, columnFailure: null,
      lastCommittedKey: null, nextColumnIndex: 1, evidence: null,
    },
  }
}

it('F8: a compare/success with an expired requestId writes neither cache nor state', () => {
  const state = compareRunningState()
  const next = reducer(state, { type: 'compare/success', id: 'req-old', cacheKey: 'stale-key', matrix: EMPTY_MATRIX, at: '2026-11-07T00:00:00.000Z' })
  expect(next).toBe(state)
  expect(next.project.matrixCache).toEqual({})
})

it('F8: a compare/failure with an expired requestId changes nothing', () => {
  const state = compareRunningState()
  const next = reducer(state, { type: 'compare/failure', id: 'req-old', code: 'timeout' })
  expect(next).toBe(state)
})

it('F8: compare guards also refuse when no request is running', () => {
  const state = { ...compareRunningState(), compare: { ...compareRunningState().compare!, request: null } }
  expect(reducer(state, { type: 'compare/success', id: 'req-current', cacheKey: 'cache-key', matrix: EMPTY_MATRIX, at: '2026-11-07T00:00:00.000Z' })).toBe(state)
  expect(reducer(state, { type: 'compare/failure', id: 'req-current', code: 'timeout' })).toBe(state)
})

it('F8: the matching requestId still commits the matrix and clears the request', () => {
  const state = compareRunningState()
  const next = reducer(state, { type: 'compare/success', id: 'req-current', cacheKey: 'cache-key', matrix: EMPTY_MATRIX, at: '2026-11-07T00:00:00.000Z' })
  expect(next).not.toBe(state)
  expect(next.project.matrixCache['cache-key']).toBe(EMPTY_MATRIX)
  expect(next.compare?.request).toBe(null)
  expect(next.compare?.lastCommittedKey).toBe('cache-key')
  const failed = reducer(state, { type: 'compare/failure', id: 'req-current', code: 'timeout' })
  expect(failed.compare?.failure).toBe('timeout')
  expect(failed.compare?.request).toBe(null)
})

/* ---------------------------------------------------- Task 11 N3: sample column guard */

function sampleColumnState(): State {
  return {
    ...runningState(),
    request: null,
    project: { ...createProject('冻结示例'), mode: 'sample' },
    compare: {
      selection: [], request: null, failure: null, privacyAccepted: false, noticeOpen: false,
      draftLabel: '风险', columnFailure: null, lastCommittedKey: null, nextColumnIndex: 1, evidence: null,
    },
  }
}

it('N3: sample mode refuses column/draft/open by returning the same state', () => {
  const state = sampleColumnState()
  expect(reducer(state, { type: 'column/draft/open' })).toBe(state)
})

it('N3: sample mode refuses column/commit even with an open draft', () => {
  const state = sampleColumnState()
  const next = reducer(state, { type: 'column/commit', at: '2026-11-07T00:00:00.000Z' })
  expect(next).toBe(state)
  expect(next.project.columns).toEqual(DEFAULT_COLUMNS)
})

it('N3: live mode still opens and commits a custom column', () => {
  const state = { ...sampleColumnState(), project: { ...createProject('live probe') } }
  const opened = reducer({ ...state, compare: { ...state.compare!, draftLabel: null } }, { type: 'column/draft/open' })
  expect(opened).not.toBe(state)
  expect(opened.compare?.draftLabel).toBe('')
  const drafted = reducer(opened, { type: 'column/draft/change', label: '风险' })
  const committed = reducer(drafted, { type: 'column/commit', at: '2026-11-07T00:00:00.000Z' })
  expect(committed.project.columns.map(column => column.label)).toEqual([...DEFAULT_COLUMNS.map(column => column.label), '风险'])
})

/* ---------------------------------------------------- Task 11 item 11: followup/success failedSources */

function followUpRunningState(): State {
  return {
    ...runningState(),
    request: null,
    project: { ...createProject('fu probe'), query: 'fu probe' },
    failedSources: [],
    followUp: { request: { id: 1, query: 'fu probe' }, nextId: 1, result: null, failure: null },
  }
}

it('item 11: followup/success syncs state.failedSources with the action', () => {
  const state = followUpRunningState()
  const next = reducer(state, { type: 'followup/success', id: 1, papers: [PAPER_NEW], failedSources: ['openalex'], at: '2026-11-07T00:00:00.000Z' })
  expect(next.failedSources).toEqual(['openalex'])
  expect(next.project.lastCheckFailedSources).toEqual(['openalex'])
  expect(next.followUp?.result?.failedSources).toEqual(['openalex'])
})

it('item 11: a clean followup/success clears an earlier search warning', () => {
  const state = { ...followUpRunningState(), failedSources: ['arxiv'] as State['failedSources'] }
  const next = reducer(state, { type: 'followup/success', id: 1, papers: [], failedSources: [], at: '2026-11-07T00:00:00.000Z' })
  expect(next.failedSources).toEqual([])
})

it('item 11: an expired followup requestId still writes nothing', () => {
  const state = followUpRunningState()
  expect(reducer(state, { type: 'followup/success', id: 9, papers: [PAPER_NEW], failedSources: ['openalex'], at: '2026-11-07T00:00:00.000Z' })).toBe(state)
})
