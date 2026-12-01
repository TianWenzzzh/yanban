import { expect, it } from 'vitest'

import { compareItems, reducer } from '../src/App'
import { createProject, DEFAULT_COLUMNS, type Project } from '../functions/core/project'
import { matrixCacheKey, type ComparisonMatrix } from '../functions/core/matrix'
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
    failure: null, lastQuery: 'newer query', pending: null, origin: 'search', failedSources: [], saveWarning: false, storageWarning: null,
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

const SEARCH_AT = '2026-11-23T00:00:00.000Z'

function finishSearch(state: State, query: string, papers: Paper[]) {
  const pending = reducer(state, { type: 'search/submit', query })
  return reducer(pending, { type: 'search/success', id: pending.request!.id, query, papers, failedSources: [], at: SEARCH_AT })
}

it('refreshes matched paper metadata without replacing local screening decisions', () => {
  const state = runningState()
  const favorite = { ...PAPER_OLD, status: 'favorite' as const }
  const excluded = { ...PAPER_NEW, status: 'excluded' as const, exclusionReason: '不属于研究范围' }
  state.project = { ...state.project, papers: [favorite, excluded] }
  const correction = { ...PAPER_NEW, id: 'updated-new', abstract: 'Updated abstract.', year: 2025 }
  const newcomer = { ...PAPER_NEW, key: 'doi:10.1/other', doi: '10.1/other', id: 'other' }

  const next = finishSearch(state, 'newer query', [correction, PAPER_OLD, newcomer])

  expect(next.project.papers).toEqual([
    { ...correction, status: 'excluded', exclusionReason: '不属于研究范围' },
    favorite,
    newcomer,
  ])
  expect(state.project.papers).toEqual([favorite, excluded])
})

it('remembers a screening decision when a later search returns a previously absent paper', () => {
  const state = runningState()
  state.project = { ...state.project, papers: [{ ...PAPER_NEW, status: 'excluded', exclusionReason: '超出年份' }] }
  const narrow = finishSearch(state, 'query with no results', [])
  expect(narrow.project.papers).toEqual([])
  const returned = finishSearch(narrow, 'newer query', [PAPER_NEW])
  expect(returned.project.papers[0]).toMatchObject({ status: 'excluded', exclusionReason: '超出年份' })
})

it('keeps a previously absent decision when the paper is found by manual follow-up', () => {
  const state = runningState()
  state.project = { ...state.project, papers: [{ ...PAPER_NEW, status: 'excluded', exclusionReason: '超出年份' }], seenKeys: [PAPER_NEW.key] }
  const narrow = finishSearch(state, 'narrower query', [PAPER_OLD])
  const checking = reducer(narrow, { type: 'followup/submit' })
  const returned = reducer(checking, { type: 'followup/success', id: checking.followUp!.request!.id, papers: [PAPER_NEW], failedSources: [], at: SEARCH_AT })
  expect(returned.project.papers.find(paper => paper.id === 'new')).toMatchObject({ status: 'excluded', exclusionReason: '超出年份' })
  expect(returned.followUp?.result?.fresh).toEqual([])
})

it('does not resurrect a screening decision the user explicitly removed', () => {
  const state = runningState()
  state.project = { ...state.project, papers: [{ ...PAPER_NEW, status: 'excluded', exclusionReason: '不相关' }] }
  const absent = finishSearch(state, 'narrower query', [PAPER_OLD])
  const present = finishSearch(absent, 'newer query', [PAPER_NEW])
  const restored = reducer(present, { type: 'paper/restore', key: PAPER_NEW.key, at: SEARCH_AT })
  const narrow = finishSearch(restored, 'narrower query', [PAPER_OLD])
  expect(finishSearch(narrow, 'newer query', [PAPER_NEW]).project.papers[0]).toEqual(PAPER_NEW)
})

it('never imports screening decisions from another project or a frozen sample', () => {
  const excluded = { ...PAPER_NEW, status: 'excluded' as const, exclusionReason: '仅该课题' }
  const state = runningState()
  state.project = { ...state.project, papers: [excluded], mode: 'sample' }
  state.projects = [{ ...createProject('another project'), papers: [excluded] }]
  expect(finishSearch(state, 'newer query', [PAPER_NEW]).project.papers).toEqual([PAPER_NEW])
  const fresh = reducer(state, { type: 'project/create' })
  expect(finishSearch(fresh, 'newer query', [PAPER_NEW]).project.papers).toEqual([PAPER_NEW])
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
      request: { id: 'req-current', query: 'compare probe', cacheKey: 'cache-key', papers: [PAPER_NEW], columns: DEFAULT_COLUMNS },
      failure: null, privacyAccepted: true, noticeOpen: false, presetActive: false, draftLabel: null, columnFailure: null,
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

it('ignores a second standard compare for the same in-flight or cached result', () => {
  const state = compareRunningState()
  const papers = [PAPER_OLD, PAPER_NEW]
  const cacheKey = matrixCacheKey(papers, DEFAULT_COLUMNS)
  state.project.papers = papers
  state.compare = { ...state.compare!, selection: papers.map(paper => paper.key), request: null }
  const action = {
    type: 'compare/submit' as const, projectId: state.project.id,
    request: { id: 'first', query: state.project.query, cacheKey, papers, columns: DEFAULT_COLUMNS },
  }
  const inFlight = reducer(state, action)
  expect(inFlight.compare?.request?.id).toBe('first')
  const repeated = { ...action, request: { ...action.request, id: 'repeat' } }
  expect(reducer(inFlight, repeated)).toBe(inFlight)
  const completed = reducer(inFlight, { type: 'compare/success', id: 'first', cacheKey, matrix: EMPTY_MATRIX, at: SEARCH_AT })
  expect(completed.compare?.request).toBeNull()
  expect(reducer(completed, repeated)).toBe(completed)
})

it('frees comparison slots when a search removes or retracts selected papers', () => {
  const state = compareRunningState()
  const removed = { ...PAPER_NEW, key: 'doi:10.1/gone', doi: '10.1/gone', id: 'gone' }
  state.project.papers = [PAPER_OLD, PAPER_NEW, removed]
  state.compare = { ...state.compare!, request: null, selection: [PAPER_OLD.key, PAPER_NEW.key, removed.key] }
  const next = finishSearch(state, state.project.query, [PAPER_OLD, { ...PAPER_NEW, retracted: true }])
  expect(next.compare?.selection).toEqual([PAPER_OLD.key])
})

it('refuses to select a whitespace-only abstract that the compare pre-filter would drop', () => {
  const state = compareRunningState()
  const blank = { ...PAPER_NEW, key: 'doi:10.1/blank', id: 'blank', doi: '10.1/blank', abstract: ' \n\t ' }
  state.project.papers = [PAPER_OLD, blank]
  state.compare = { ...state.compare!, selection: [PAPER_OLD.key], request: null }
  const next = reducer(state, { type: 'selection/toggle', key: blank.key })
  expect(next).toBe(state)
  expect(next.compare?.selection).toEqual([PAPER_OLD.key])
})

it('starts a live cache when a search leaves a frozen sample', () => {
  const state = compareRunningState()
  state.project = { ...state.project, mode: 'sample', matrixCache: { snapshot: EMPTY_MATRIX } }
  const next = finishSearch(state, 'a live query', [PAPER_NEW])
  expect(next.project.mode).toBe('live')
  expect(next.project.matrixCache).toEqual({})
  expect(next.compare?.selection).toEqual([])
})

function interruptedComparison(): State {
  const state = compareRunningState()
  return {
    ...state,
    project: {
      ...state.project, papers: [PAPER_OLD, PAPER_NEW],
      draft: { query: state.project.query, selection: [PAPER_OLD.key, PAPER_NEW.key], columnKeys: ['method', 'dataset', 'metric', 'limitation'], at: SEARCH_AT },
    },
    compare: { ...state.compare!, request: null, privacyAccepted: false, selection: [] },
  }
}

it('prepares the exact draft for review without sending a comparison', () => {
  const state = interruptedComparison()
  const next = reducer(state, { type: 'draft/resume' })
  expect(next.compare?.request).toBeNull()
  expect(next.compare?.selection).toEqual([PAPER_OLD.key, PAPER_NEW.key])
  expect(next.project.draft).toEqual(state.project.draft)
})

it.each([
  ['retracted', { ...PAPER_NEW, retracted: true }],
  ['empty abstract', { ...PAPER_NEW, abstract: '  ' }],
  ['duplicate identity', { ...PAPER_NEW, id: PAPER_OLD.id }],
] as const)('cannot resume a draft with a %s paper', (_label, paper) => {
  const state = interruptedComparison()
  state.project.papers = [PAPER_OLD, paper]
  expect(reducer(state, { type: 'draft/resume' })).toBe(state)
})

it('cannot resume after changing the query or removing a draft column', () => {
  const state = interruptedComparison()
  const changedQuery = { ...state, project: { ...state.project, query: 'different topic' } }
  expect(reducer(changedQuery, { type: 'draft/resume' })).toBe(changedQuery)
  const changedColumns = { ...state, project: { ...state.project, columns: DEFAULT_COLUMNS.slice(0, 3) } }
  expect(reducer(changedColumns, { type: 'draft/resume' })).toBe(changedColumns)
})

it('confirms only the draft that is still on screen', () => {
  const prepared = reducer(interruptedComparison(), { type: 'draft/resume' })
  const confirmed = reducer(prepared, { type: 'draft/confirm' })
  expect(confirmed.compare?.request?.papers.map(paper => paper.id)).toEqual(['old', 'new'])
  expect(confirmed.compare?.noticeOpen).toBe(false)
  expect(reducer(confirmed, { type: 'draft/confirm' })).toBe(confirmed)

  const changed = reducer(prepared, { type: 'selection/toggle', key: PAPER_NEW.key })
  const refused = reducer(changed, { type: 'draft/confirm' })
  expect(refused.compare?.request).toBeNull()
  expect(refused.project.draft).toEqual(prepared.project.draft)
})

it('keeps a screening decision when a returning source record gains a DOI', () => {
  const preprint: Paper = { ...PAPER_NEW, doi: null, key: 'title:newpaper', status: 'excluded', exclusionReason: '偏离课题' }
  const state = runningState()
  state.project = { ...state.project, papers: [preprint] }
  const absent = finishSearch(state, 'narrower query', [PAPER_OLD])
  const updated = finishSearch(absent, 'newer query', [PAPER_NEW])
  expect(updated.project.papers[0]).toMatchObject({ doi: '10.1/new', status: 'excluded', exclusionReason: '偏离课题' })

  const restored = reducer(updated, { type: 'paper/restore', key: PAPER_NEW.key, at: SEARCH_AT })
  const absentAgain = finishSearch(restored, 'narrower query', [PAPER_OLD])
  const { status: _status, exclusionReason: _reason, ...original } = preprint
  const returning: Paper = { ...original, status: 'unread', exclusionReason: '' }
  expect(finishSearch(absentAgain, 'newer query', [returning]).project.papers[0]).toEqual(returning)
})

it('does not transfer a decision to a different source record with the same title and no DOI', () => {
  const first: Paper = { ...PAPER_NEW, doi: null, key: 'title:newpaper', status: 'excluded', exclusionReason: '早期研究' }
  const state = runningState()
  state.project = { ...state.project, papers: [first] }
  const different: Paper = { ...first, id: 'other-id', year: 2026, status: 'unread', exclusionReason: '' }
  expect(finishSearch(state, 'newer query', [different]).project.papers[0]).toEqual(different)
})

it('keeps a usable draft when a comparison loses a paper before receiving a 429', () => {
  const state = interruptedComparison()
  const replacement = { ...PAPER_NEW, key: 'doi:10.1/replacement', doi: '10.1/replacement', id: 'replacement' }
  const draft = { ...state.project.draft!, selection: [PAPER_OLD.key, replacement.key] }
  state.project = { ...state.project, papers: [PAPER_OLD, PAPER_NEW, replacement], draft }
  const papers = [PAPER_OLD, PAPER_NEW]
  const selected = { ...state, compare: { ...state.compare!, selection: papers.map(paper => paper.key) } }
  const sent = reducer(selected, {
    type: 'compare/submit', projectId: state.project.id,
    request: { id: 'about-to-expire', query: state.project.query, papers, columns: DEFAULT_COLUMNS, cacheKey: matrixCacheKey(papers, DEFAULT_COLUMNS) },
  })
  expect(sent.compare?.request?.id).toBe('about-to-expire')
  const searched = finishSearch(sent, state.project.query, [PAPER_OLD, replacement])
  const late = reducer(searched, { type: 'compare/failure', id: 'about-to-expire', code: 'quota_exhausted' })
  expect(late.compare?.request).toBeNull()
  expect(late.project.draft).toEqual(draft)
})

it('retains verified cells when resuming against reordered search results', () => {
  const state = interruptedComparison()
  const oldOrder = [PAPER_OLD, PAPER_NEW]
  const key = matrixCacheKey(oldOrder, DEFAULT_COLUMNS)
  const emptyCells = Object.fromEntries(DEFAULT_COLUMNS.map(({ key }) => [key, { value: '未知', evidence: '' }]))
  const verified = { value: '旧摘要的研究方法', evidence: 'Old abstract.' }
  const prior: ComparisonMatrix = {
    ...EMPTY_MATRIX, filled: 1, total: 8, unknown: 7,
    rows: oldOrder.map(paper => ({
      id: paper.id, title: paper.title,
      cells: paper.id === PAPER_OLD.id ? { ...emptyCells, method: verified } : emptyCells,
    })),
  }
  const reordered = [...oldOrder].reverse()
  state.project = { ...state.project, papers: reordered, matrixCache: { [key]: prior } }
  const prepared = reducer(state, { type: 'draft/resume' })
  const confirmed = reducer(prepared, { type: 'draft/confirm' })
  const request = confirmed.compare!.request!
  const incoming: ComparisonMatrix = {
    ...EMPTY_MATRIX, total: 8, unknown: 8,
    rows: reordered.map(paper => ({ id: paper.id, title: paper.title, cells: emptyCells })),
  }
  const done = reducer(confirmed, {
    type: 'compare/success', id: request.id, cacheKey: request.cacheKey,
    resumeFrom: request.resumeFrom, matrix: incoming, at: SEARCH_AT,
  })
  expect(done.project.matrixCache[request.cacheKey].rows.find(row => row.id === PAPER_OLD.id)?.cells.method).toEqual(verified)
  expect(done.project.draft).toBeUndefined()
})

it('preserves the real project when reopening the frozen preset it started from', () => {
  const frozen = reducer(runningState(), { type: 'preset/open', id: 'reasoning' })
  const searched = finishSearch(frozen, 'a live query', [PAPER_NEW])
  expect(searched.project.id).not.toBe(frozen.project.id)
  expect(searched.project.title).toBe('a live query')
  expect(searched.project.seenKeys).toEqual([PAPER_NEW.key])
  const again = reducer(searched, { type: 'preset/open', id: 'reasoning' })
  expect(again.projects?.find(project => project.id === searched.project.id)).toEqual(searched.project)
})

it('keeps legacy real projects already using a preset identifier', () => {
  const frozen = reducer(runningState(), { type: 'preset/open', id: 'reasoning' })
  const state = { ...runningState(), projects: [{ ...frozen.project, mode: 'live' as const, title: '旧版真实课题', papers: [PAPER_NEW] }] }
  const again = reducer(state, { type: 'preset/open', id: 'reasoning' })
  const preserved = again.projects?.find(project => project.title === '旧版真实课题')
  expect(preserved?.papers).toEqual([PAPER_NEW])
  expect(preserved?.id).not.toBe(again.project.id)
})

/* ---------------------------------------------------- Task 11 N3: sample column guard */

function sampleColumnState(): State {
  return {
    ...runningState(),
    request: null,
    project: { ...createProject('冻结示例'), mode: 'sample' },
    compare: {
      selection: [], request: null, failure: null, privacyAccepted: false, noticeOpen: false, presetActive: false,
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
