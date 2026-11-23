import { describe, expect, it } from 'vitest'

import { backfillAbstracts } from '../functions/providers/backfill'
import type { Paper } from '../functions/core/paper'

const p = (over: Partial<Paper>): Paper => ({
  id: over.id ?? 'p', title: over.title ?? 'T', abstract: over.abstract ?? '', authors: over.authors ?? [],
  year: over.year ?? 2024, doi: over.doi ?? null, url: over.url ?? 'https://example.test', source: over.source ?? 'crossref',
  status: over.status ?? 'unread', exclusionReason: over.exclusionReason ?? '', key: over.key ?? over.id ?? 'p',
})

describe('R2 batch abstract backfill (LCN filter=doi pattern, pyalex decoder)', () => {
  it('rebuilds missing abstracts from one batched OpenAlex list call', async () => {
    const calls: string[] = []
    const fetchImpl = (async (url: string) => {
      calls.push(url)
      return { ok: true, json: async () => ({ results: [{ doi: 'https://doi.org/10.1/x', abstract_inverted_index: { We: [0], search: [1], branches: [2] } }] }) } as Response
    }) as typeof fetch
    const papers = [p({ id: 'a', doi: '10.1/x', abstract: '' }), p({ id: 'b', doi: null, abstract: '' }), p({ id: 'c', doi: '10.1/y', abstract: 'kept' })]
    const out = await backfillAbstracts(papers, fetchImpl)
    expect(calls).toHaveLength(1)
    expect(calls[0]).toContain('filter=doi:')
    expect(out.papers[0].abstract).toBe('We search branches')
    expect(out.papers[1].abstract).toBe('')
    expect(out.papers[2].abstract).toBe('kept')
    expect(out.failed).toBe(false)
  })
  it('degrades fail-closed when the batch call fails', async () => {
    const fetchImpl = (async () => { throw new Error('network down') }) as typeof fetch
    const out = await backfillAbstracts([p({ id: 'a', doi: '10.1/x', abstract: '' })], fetchImpl)
    expect(out.papers[0].abstract).toBe('')
    expect(out.failed).toBe(true)
  })
  it('skips the network entirely when nothing needs backfill', async () => {
    const fetchImpl = (async () => { throw new Error('must not be called') }) as typeof fetch
    const out = await backfillAbstracts([p({ id: 'c', abstract: 'kept' })], fetchImpl)
    expect(out.failed).toBe(false)
  })
})