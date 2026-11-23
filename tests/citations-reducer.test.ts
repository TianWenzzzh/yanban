import { describe, expect, it } from 'vitest'
import { reducer } from '../src/App'
import { createProject, type Project } from '../functions/core/project'
import { MAX_COMPARE_PAPERS } from '../functions/shared/config/limits'
import type { CitationWork } from '../functions/core/citations'

type State = Parameters<typeof reducer>[0]

function baseState(): State {
  const project: Project = { ...createProject('query'), papers: [] }
  return {
    project, filter: 'all', request: null, nextRequestId: 1,
    failure: null, lastQuery: 'query', pending: null, origin: 'search', failedSources: [], saveWarning: false, storageWarning: null,
  }
}

function work(n: number, overrides: Partial<CitationWork> = {}): CitationWork {
  return {
    id: `W${n}`, title: `Reference ${n}`, citedByCount: 100 - n, year: 2020,
    doi: `10.1/ref${n}`, url: `https://openalex.org/W${n}`, abstract: `Abstract ${n}.`, ...overrides,
  }
}

const six = [1, 2, 3, 4, 5, 6].map(n => work(n))
const at = '2026-11-14T00:00:00.000Z'

describe('T17 W1 citation/add reducer: library merge + compare cap', () => {
  it('stores every referenced work but selects at most the compare cap', () => {
    const next = reducer(baseState(), { type: 'citation/add', works: six, at })
    expect(next.project.papers).toHaveLength(6)
    expect(next.compare?.selection ?? []).toHaveLength(MAX_COMPARE_PAPERS)
  })

  it('negative control: a sixth citation can never push the selection past the cap', () => {
    let state = reducer(baseState(), { type: 'citation/add', works: six.slice(0, 4), at })
    expect(state.compare?.selection ?? []).toHaveLength(4)
    state = reducer(state, { type: 'citation/add', works: six.slice(4), at })
    expect(state.project.papers).toHaveLength(6)
    expect(state.compare?.selection ?? []).toHaveLength(4)
  })

  it('stores a retracted work but never selects it', () => {
    const next = reducer(baseState(), { type: 'citation/add', works: [work(1, { retracted: true }), work(2)], at })
    expect(next.project.papers).toHaveLength(2)
    const selected = next.compare?.selection ?? []
    expect(selected).toHaveLength(1)
    expect(next.project.papers.find(p => p.id === 'W2')?.key).toBe(selected[0])
  })

  it('stores a work with no abstract but never selects it (the compare pre-filter would drop it)', () => {
    const next = reducer(baseState(), { type: 'citation/add', works: [work(1, { abstract: '' }), work(2)], at })
    expect(next.project.papers).toHaveLength(2)
    expect(next.compare?.selection ?? []).toHaveLength(1)
  })

  it('keeps an exclusion when citation exploration returns the paper with fresh metadata', () => {
    const initial = reducer(baseState(), { type: 'citation/add', works: [work(1)], at })
    const paper = initial.project.papers[0]
    const editing = reducer(initial, { type: 'exclude/open', key: paper.key, reason: '偏离课题' })
    const excluded = reducer(editing, { type: 'exclude/commit', key: paper.key, reason: '偏离课题', at })
    const freshAbstract = 'This record has a substantially longer abstract with corrected metadata.'
    const next = reducer(excluded, { type: 'citation/add', works: [work(1, { abstract: freshAbstract })], at })
    expect(next.project.papers).toHaveLength(1)
    expect(next.project.papers[0]).toMatchObject({ abstract: freshAbstract, status: 'excluded', exclusionReason: '偏离课题' })
  })

  it('does not duplicate a work already in the library', () => {
    let state = reducer(baseState(), { type: 'citation/add', works: [work(1)], at })
    state = reducer(state, { type: 'citation/add', works: [work(1)], at })
    expect(state.project.papers).toHaveLength(1)
    expect(state.compare?.selection ?? []).toHaveLength(1)
  })
})