import { describe, expect, it } from 'vitest'
import { createRateLimiter } from '../functions/platform/rate-limit'
import { createHandler } from '../functions/handler'
import { setLogSink } from '../functions/shared/log/structured-log'
import { randomUUID } from 'node:crypto'

function compareBody(): string {
  return JSON.stringify({
    requestId: randomUUID(),
    papers: [
      { id: 'p1', title: 'Paper one', abstract: 'Abstract one long enough to pass validation.' },
      { id: 'p2', title: 'Paper two', abstract: 'Abstract two long enough to pass validation.' },
    ],
    columns: [{ key: 'method', label: 'Method' }],
  })
}

function compareRequest(): Request {
  return new Request('https://app.test/functions/v1/app/compare', {
    method: 'POST',
    headers: { 'content-type': 'application/json' },
    body: compareBody(),
  })
}

describe('rate_limit_rpm (contract §4.2 local_quota_exceeded)', () => {
  it('allows exactly `limit` calls per window then rejects with observed = limit+1', () => {
    let now = 1_000_000
    const limiter = createRateLimiter(60_000, () => now)
    expect(limiter.check('ip-a', 2).allowed).toBe(true)
    expect(limiter.check('ip-a', 2).allowed).toBe(true)
    const third = limiter.check('ip-a', 2)
    expect(third.allowed).toBe(false)
    expect(third.observed).toBe(3)
    expect(third.limit).toBe(2)
    // Window slides: after 60s the subject gets a fresh budget.
    now += 60_001
    expect(limiter.check('ip-a', 2).allowed).toBe(true)
    // Subjects are isolated.
    expect(limiter.check('ip-b', 2).allowed).toBe(true)
  })

  it('CRIT-06 判据 3 assertion: limit=2, three hits, third rejected, exactly one quota.reject log', async () => {
    const lines: string[] = []
    setLogSink(line => { lines.push(line) })
    try {
      const handler = createHandler({
        compare: () => Promise.resolve({ requestId: 'x', matrix: { items: [] } }),
        quota: {
          claim: () => Promise.resolve({ status: 'claimed', slot: 1 }),
          release: () => Promise.resolve(),
        },
        rateLimit: createRateLimiter(),
        rateLimitRpm: 2,
      })
      const statuses: number[] = []
      for (let i = 0; i < 3; i += 1) {
        const response = await handler(compareRequest())
        statuses.push(response.status)
      }
      expect(statuses).toEqual([200, 200, 429])
      const records = lines.map(line => JSON.parse(line) as Record<string, unknown>)
      const rejects = records.filter(record => record.event === 'quota.reject')
      expect(rejects).toHaveLength(1)
      expect(rejects[0].limit_name).toBe('rate_limit_rpm')
      expect(rejects[0].limit_value).toBe(2)
      expect(rejects[0].observed_value).toBe(3)
      expect(rejects[0].error_code).toBe('RATE_LIMITED')
      expect(typeof rejects[0].window_ms).toBe('number')
    } finally {
      setLogSink(null)
    }
  })
})
