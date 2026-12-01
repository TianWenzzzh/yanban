import { describe, expect, it, vi } from 'vitest'
import { DAILY_COMPARE_LIMIT } from '../functions/config'
import { createHandler } from '../functions/handler'
import { createDailyQuota, type Quota } from '../functions/quota'
import { claimDailyQuota, type QuotaStore } from '../functions/platform/quota-store'
import { compareBodyWith, compareRequest } from './compare-fixtures'

const DAY = '2026-11-07'
const MATRIX_RESULT = {
  requestId: '7f2c2375-2e7e-4f0c-a43f-c30f6f3c816f',
  matrix: { columns: [], rows: [], filled: 0, total: 0, unknown: 0 },
}

/** In-memory store with genuine unique-key conflict semantics: a second claim of the same slot fails. */
function memoryStore(initial: number[] = []): QuotaStore & { claimed: Set<number> } {
  const claimed = new Set(initial)
  return {
    claimed,
    listClaimed: (_day, limit) =>
      Promise.resolve([...claimed].filter(slot => slot >= 1 && slot <= limit).sort((a, b) => a - b)),
    claim: (_day, slot) => {
      if (claimed.has(slot)) return Promise.resolve(false)
      claimed.add(slot)
      return Promise.resolve(true)
    },
    release: (_day, slot) => { claimed.delete(slot); return Promise.resolve() },
  }
}

function slots(from: number, to: number): number[] {
  return Array.from({ length: to - from + 1 }, (_unused, index) => from + index)
}

async function jsonOf(response: Response) {
  return await response.json() as Record<string, unknown>
}

describe('claimDailyQuota algorithm', () => {
  it('claims the first free slot', async () => {
    const store = memoryStore()
    expect(await claimDailyQuota(store, DAY, 60)).toEqual({ status: 'claimed', slot: 1 })
    expect(store.claimed.has(1)).toBe(true)
  })

  it('returns exhausted only when every slot 1..limit is used', async () => {
    const store = memoryStore([1, 2, 3])
    expect(await claimDailyQuota(store, DAY, 3)).toEqual({ status: 'exhausted', slot: null })
  })

  it('claims a free slot when usage is only partial', async () => {
    const store = memoryStore([1])
    expect(await claimDailyQuota(store, DAY, 3)).toEqual({ status: 'claimed', slot: 2 })
    expect(store.claimed.has(2)).toBe(true)
  })

  it('defaults to a limit of 60, matching DAILY_COMPARE_LIMIT', async () => {
    expect(DAILY_COMPARE_LIMIT).toBe(60)
    const partial = memoryStore(slots(1, 59))
    expect(await claimDailyQuota(partial, DAY)).toEqual({ status: 'claimed', slot: 60 })
    const full = memoryStore(slots(1, 60))
    expect(await claimDailyQuota(full, DAY)).toEqual({ status: 'exhausted', slot: null })
  })

  it('returns unavailable when listClaimed throws', async () => {
    const store: QuotaStore = {
      listClaimed: () => Promise.reject(new Error('database is unreachable')),
      claim: () => Promise.resolve(true),
      release: () => Promise.resolve(),
    }
    expect(await claimDailyQuota(store, DAY, 60)).toEqual({ status: 'unavailable', slot: null })
  })

  it('returns unavailable when the claim result is unknown (claim throws)', async () => {
    const store: QuotaStore = {
      listClaimed: () => Promise.resolve([]),
      claim: () => Promise.reject(new Error('write result unknown')),
      release: () => Promise.resolve(),
    }
    expect(await claimDailyQuota(store, DAY, 60)).toEqual({ status: 'unavailable', slot: null })
  })

  it('returns unavailable after exhausting the slot budget (bounded by limit, never beyond)', async () => {
    const claim = vi.fn().mockResolvedValue(false)
    const store: QuotaStore = {
      listClaimed: () => Promise.resolve([]), claim, release: () => Promise.resolve(),
    }
    expect(await claimDailyQuota(store, DAY, 60)).toEqual({ status: 'unavailable', slot: null })
    // Budget = limit: at most one attempt per distinct slot. Bounded work, then fail-closed —
    // the old fixed-3 budget gave up under contention before the quota was actually full.
    expect(claim).toHaveBeenCalledTimes(60)
  })

  it('concurrently grants exactly the limit and exhausts the rest (limit 2)', async () => {
    const store = memoryStore()
    const results = await Promise.all([
      claimDailyQuota(store, DAY, 2),
      claimDailyQuota(store, DAY, 2),
      claimDailyQuota(store, DAY, 2),
    ])
    expect(results.filter(result => result.status === 'claimed')).toHaveLength(2)
    expect(results.filter(result => result.status === 'exhausted')).toHaveLength(1)
    expect(store.claimed.size).toBe(2)
  })

  it('releases a claimed slot so it can be claimed again', async () => {
    const store = memoryStore()
    const first = await claimDailyQuota(store, DAY, 1)
    expect(first).toEqual({ status: 'claimed', slot: 1 })
    await store.release(DAY, 1)
    expect(store.claimed.has(1)).toBe(false)
    expect(await claimDailyQuota(store, DAY, 1)).toEqual({ status: 'claimed', slot: 1 })
  })
})

describe('daily quota through the real compare route', () => {
  const fixedNow = () => new Date('2026-11-07T12:00:00Z')

  it('runs three concurrent compares: exactly two model calls, the third is 429 quota_exhausted', async () => {
    // The handler passes DAILY_COMPARE_LIMIT (60); pre-claiming 3..60 leaves exactly two free slots,
    // an equivalent construction of a limit-2 day that still exercises the real route end to end.
    const store = memoryStore(slots(3, 60))
    const compare = vi.fn().mockResolvedValue(MATRIX_RESULT)
    const handler = createHandler({ compare, quota: createDailyQuota(store), now: fixedNow })
    const responses = await Promise.all([
      handler(compareRequest()), handler(compareRequest()), handler(compareRequest()),
    ])
    expect(compare).toHaveBeenCalledTimes(2)
    expect(responses.map(response => response.status).sort((a, b) => a - b)).toEqual([200, 200, 429])
    const exhausted = responses.find(response => response.status === 429)
    expect(await jsonOf(exhausted as Response)).toEqual({ error: 'quota_exhausted' })
    expect(store.claimed.has(1)).toBe(true)
    expect(store.claimed.has(2)).toBe(true)
  })

  it('honors an injected daily limit of 2 on the real route: two model calls, third 429', async () => {
    const store = memoryStore()
    const compare = vi.fn().mockResolvedValue(MATRIX_RESULT)
    const handler = createHandler({ compare, quota: createDailyQuota(store), now: fixedNow, dailyCompareLimit: 2 })
    const responses = await Promise.all([
      handler(compareRequest()), handler(compareRequest()), handler(compareRequest()),
    ])
    expect(compare).toHaveBeenCalledTimes(2)
    expect(responses.map(response => response.status).sort((a, b) => a - b)).toEqual([200, 200, 429])
    expect(store.claimed.size).toBe(2)
  })

  it('keeps claimed slots and returns the provider code when the compare fails', async () => {
    const store = memoryStore()
    const compare = vi.fn().mockRejectedValue(new Error('upstream_rate_limited'))
    const handler = createHandler({ compare, quota: createDailyQuota(store), now: fixedNow })
    const response = await handler(compareRequest())
    expect(response.status).toBe(503)
    expect(await jsonOf(response)).toEqual({ error: 'upstream_rate_limited' })
    expect(store.claimed.size).toBe(2)
  })

  it('fails closed with 503 and zero model calls when listClaimed throws', async () => {
    const store: QuotaStore = {
      listClaimed: () => Promise.reject(new Error('database is unreachable')),
      claim: () => Promise.resolve(true),
      release: () => Promise.resolve(),
    }
    const compare = vi.fn().mockResolvedValue(MATRIX_RESULT)
    const response = await createHandler({ compare, quota: createDailyQuota(store), now: fixedNow })(compareRequest())
    expect(response.status).toBe(503)
    expect(await jsonOf(response)).toEqual({ error: 'quota_unavailable' })
    expect(compare).not.toHaveBeenCalled()
  })

  it('fails closed with 503 and zero model calls when the insert result is unknown', async () => {
    const store: QuotaStore = {
      listClaimed: () => Promise.resolve([]),
      claim: () => Promise.reject(new Error('write result unknown')),
      release: () => Promise.resolve(),
    }
    const compare = vi.fn().mockResolvedValue(MATRIX_RESULT)
    const response = await createHandler({ compare, quota: createDailyQuota(store), now: fixedNow })(compareRequest())
    expect(response.status).toBe(503)
    expect(await jsonOf(response)).toEqual({ error: 'quota_unavailable' })
    expect(compare).not.toHaveBeenCalled()
  })

  it('fails closed with 503 and zero model calls after three consecutive conflicts', async () => {
    const store: QuotaStore = {
      listClaimed: () => Promise.resolve([]),
      claim: vi.fn().mockResolvedValue(false),
      release: () => Promise.resolve(),
    }
    const compare = vi.fn().mockResolvedValue(MATRIX_RESULT)
    const response = await createHandler({ compare, quota: createDailyQuota(store), now: fixedNow })(compareRequest())
    expect(response.status).toBe(503)
    expect(await jsonOf(response)).toEqual({ error: 'quota_unavailable' })
    expect(compare).not.toHaveBeenCalled()
  })

  it('uses the server UTC day and daily limit, ignoring client-supplied day and limit', async () => {
    const inner = memoryStore()
    const seen: Array<{ day: string; limit: number }> = []
    const store: QuotaStore = {
      listClaimed: (day, limit) => { seen.push({ day, limit }); return inner.listClaimed(day, limit) },
      claim: (day, slot) => inner.claim(day, slot),
      release: (day, slot) => inner.release(day, slot),
    }
    const compare = vi.fn().mockResolvedValue(MATRIX_RESULT)
    const handler = createHandler({
      compare, quota: createDailyQuota(store), now: () => new Date('2026-11-07T23:59:59Z'),
    })
    const response = await handler(compareRequest(compareBodyWith({ day: '1970-01-01', limit: 999999 })))
    expect(response.status).toBe(200)
    expect(seen[0]).toEqual({ day: '2026-11-07', limit: 60 })
    expect(compare).toHaveBeenCalledTimes(1)
  })
})

describe('createDailyQuota wrapper', () => {
  it('exposes the shared Quota contract and delegates claim to claimDailyQuota', async () => {
    const store = memoryStore()
    const quota: Quota = createDailyQuota(store)
    expect(await quota.claim(DAY, 2)).toEqual({ status: 'claimed', slot: 1 })
    expect(store.claimed.has(1)).toBe(true)
    expect(await quota.claim(DAY, 2)).toEqual({ status: 'claimed', slot: 2 })
    expect(await quota.claim(DAY, 2)).toEqual({ status: 'exhausted', slot: null })
  })
})
