import { describe, expect, it, vi } from 'vitest'
import { readFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import {
  COMPARE_MERGE_WINDOW_MS, MAX_COMPARE_PAPERS, MIN_COMPARE_PAPERS,
  createCompareBatcher, filterCompareCandidates,
} from '../functions/core/compare-input'
import type { Paper } from '../functions/core/paper'

const read = (relative: string) => readFileSync(fileURLToPath(new URL(relative, import.meta.url)), 'utf8')

function paper(overrides: Partial<Paper> = {}): Paper {
  return {
    key: 'doi:10.1/a', id: 'p1', title: 'ReAct', abstract: 'We present ReAct.',
    authors: [], year: 2023, doi: '10.1/a', url: 'https://example.org/a',
    source: 'openalex', status: 'unread', exclusionReason: '', ...overrides,
  }
}

/** Four distinct candidates, the legal maximum for one comparison. */
function four(): Paper[] {
  return [1, 2, 3, 4].map(n => paper({ key: `doi:10.1/${n}`, id: `p${n}`, title: `Paper ${n}` }))
}

describe('T01 G2 deterministic candidate pre-filter', () => {
  it('keeps a legal set untouched and in order', () => {
    const input = four()
    const result = filterCompareCandidates(input)
    expect(result.papers.map(p => p.id)).toEqual(['p1', 'p2', 'p3', 'p4'])
    expect(result.dropped).toEqual([])
  })

  it('drops a paper whose abstract is empty or whitespace only', () => {
    const result = filterCompareCandidates([
      paper({ key: 'doi:10.1/empty', id: 'empty', abstract: '' }),
      paper({ key: 'doi:10.1/space', id: 'space', abstract: '   \n\t ' }),
      ...four().slice(0, 2),
    ])
    expect(result.papers.map(p => p.id)).toEqual(['p1', 'p2'])
    expect(result.dropped).toEqual([
      { key: 'doi:10.1/empty', reason: 'empty_abstract' },
      { key: 'doi:10.1/space', reason: 'empty_abstract' },
    ])
  })

  it('drops a repeated key and a repeated id, keeping the first occurrence', () => {
    const result = filterCompareCandidates([
      paper({ key: 'doi:10.1/a', id: 'p1', title: 'first' }),
      paper({ key: 'doi:10.1/a', id: 'p1', title: 'duplicate key' }),
      paper({ key: 'doi:10.1/b', id: 'p1', title: 'duplicate id' }),
      paper({ key: 'doi:10.1/c', id: 'p2', title: 'second' }),
    ])
    expect(result.papers.map(p => p.title)).toEqual(['first', 'second'])
    expect(result.dropped).toEqual([
      { key: 'doi:10.1/a', reason: 'duplicate' },
      { key: 'doi:10.1/b', reason: 'duplicate' },
    ])
  })

  it('caps the batch at the contract maximum and reports the overflow', () => {
    const fifth = paper({ key: 'doi:10.1/5', id: 'p5', title: 'Paper 5' })
    const result = filterCompareCandidates([...four(), fifth])
    expect(result.papers).toHaveLength(MAX_COMPARE_PAPERS)
    expect(result.dropped).toEqual([{ key: 'doi:10.1/5', reason: 'over_limit' }])
  })

  it('negative control: a planted empty-abstract paper can never reach the prompt', () => {
    // The plant is the third candidate. If the filter is removed, `papers` keeps it and both
    // assertions below fire — this is the mutation arm for the empty-abstract rule.
    const planted = paper({ key: 'doi:10.1/plant', id: 'plant', abstract: '' })
    const result = filterCompareCandidates([paper(), planted, paper({ key: 'doi:10.1/b', id: 'p2' })])
    expect(result.papers.some(p => p.id === 'plant')).toBe(false)
    expect(result.papers.every(p => p.abstract.trim() !== '')).toBe(true)
    expect(result.dropped.some(d => d.key === 'doi:10.1/plant' && d.reason === 'empty_abstract')).toBe(true)
  })

  it('negative control: a planted duplicate can never reach the prompt twice', () => {
    const result = filterCompareCandidates([paper(), paper(), paper({ key: 'doi:10.1/b', id: 'p2' })])
    expect(result.papers.filter(p => p.key === 'doi:10.1/a')).toHaveLength(1)
    expect(result.dropped.filter(d => d.reason === 'duplicate')).toHaveLength(1)
  })

  it('exposes the contract bounds and no second copy of them', () => {
    expect(MIN_COMPARE_PAPERS).toBe(2)
    expect(MAX_COMPARE_PAPERS).toBe(4)
    const limits = read('../functions/shared/config/limits.ts')
    expect(limits).toMatch(/export const MIN_COMPARE_PAPERS = 2/)
    expect(limits).toMatch(/export const MAX_COMPARE_PAPERS = 4/)
    // Negative control fires if a consumer redeclares the number instead of importing it.
    for (const file of ['../functions/handler.ts', '../functions/core/compare-input.ts', '../src/components/ComparisonMatrix.tsx']) {
      expect(read(file)).not.toMatch(/const (MIN|MAX)_COMPARE_PAPERS\s*=\s*\d/)
      expect(read(file)).not.toMatch(/const (MIN|MAX)_SELECTED\s*=\s*\d/)
    }
  })
})

describe('T01 G2 batching: one request per merge window', () => {
  it('merges every offer inside the window into a single emission carrying the latest set', () => {
    vi.useFakeTimers()
    try {
      const emitted: Paper[][] = []
      const batcher = createCompareBatcher(batch => { emitted.push(batch) })
      const sets = [four().slice(0, 2), four().slice(0, 3), four(), four().slice(1, 3)]
      // All four offers land inside one 250 ms window (4 × 60 ms = 240 ms).
      for (const set of sets) {
        batcher.offer(set)
        vi.advanceTimersByTime(60)
      }
      expect(emitted).toHaveLength(0)
      vi.advanceTimersByTime(COMPARE_MERGE_WINDOW_MS)
      expect(emitted).toHaveLength(1)
      expect(emitted[0].map(p => p.id)).toEqual(sets[sets.length - 1].map(p => p.id))
    } finally {
      vi.useRealTimers()
    }
  })

  it('starts a new window once the previous one closed', () => {
    vi.useFakeTimers()
    try {
      const emitted: Paper[][] = []
      const batcher = createCompareBatcher(batch => { emitted.push(batch) })
      batcher.offer(four().slice(0, 2))
      vi.advanceTimersByTime(COMPARE_MERGE_WINDOW_MS)
      batcher.offer(four())
      vi.advanceTimersByTime(COMPARE_MERGE_WINDOW_MS)
      expect(emitted).toHaveLength(2)
      expect(emitted[0]).toHaveLength(2)
      expect(emitted[1]).toHaveLength(4)
    } finally {
      vi.useRealTimers()
    }
  })

  it('pins the merge window at 250 ms', () => {
    expect(COMPARE_MERGE_WINDOW_MS).toBe(250)
  })

  it('flush emits the pending batch once and cancel drops it', () => {
    vi.useFakeTimers()
    try {
      const emitted: Paper[][] = []
      const batcher = createCompareBatcher(batch => { emitted.push(batch) })
      batcher.offer(four())
      batcher.flush()
      expect(emitted).toHaveLength(1)
      vi.advanceTimersByTime(COMPARE_MERGE_WINDOW_MS * 2)
      expect(emitted).toHaveLength(1)
      batcher.offer(four().slice(0, 2))
      batcher.cancel()
      vi.advanceTimersByTime(COMPARE_MERGE_WINDOW_MS * 2)
      expect(emitted).toHaveLength(1)
    } finally {
      vi.useRealTimers()
    }
  })

  it('negative control: without merging each offer would emit, so the count assertion fires', () => {
    vi.useFakeTimers()
    try {
      const emitted: Paper[][] = []
      // The unmerged arm is the product behaviour with the window disabled: every offer emits.
      const batcher = createCompareBatcher(batch => { emitted.push(batch) }, 0)
      for (let i = 0; i < 4; i += 1) {
        batcher.offer(four())
        vi.advanceTimersByTime(1)
      }
      expect(emitted).toHaveLength(4)
    } finally {
      vi.useRealTimers()
    }
  })

  it('filters the batch it emits, so an empty abstract never reaches a request', () => {
    vi.useFakeTimers()
    try {
      const emitted: Paper[][] = []
      const batcher = createCompareBatcher(batch => { emitted.push(batch) })
      batcher.offer([paper(), paper({ key: 'doi:10.1/x', id: 'x', abstract: '' }), paper({ key: 'doi:10.1/b', id: 'p2' })])
      vi.advanceTimersByTime(COMPARE_MERGE_WINDOW_MS)
      expect(emitted).toHaveLength(1)
      expect(emitted[0].map(p => p.id)).toEqual(['p1', 'p2'])
    } finally {
      vi.useRealTimers()
    }
  })
})

describe('T01 wiring: the compare request is built from the filtered batch', () => {
  it('App builds its request through filterCompareCandidates and the merge batcher', () => {
    const app = read('../src/App.tsx')
    expect(app).toMatch(/filterCompareCandidates/)
    expect(app).toMatch(/createCompareBatcher/)
    // Negative control fires if the raw selection is sent again without the deterministic filter.
    expect(app).not.toMatch(/papers: selectedPapers, columns: viewColumns/)
  })
})