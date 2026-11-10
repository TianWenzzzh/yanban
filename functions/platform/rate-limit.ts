/**
 * Per-subject per-minute sliding-window rate limit (contract §4.2 `local_quota_exceeded`).
 *
 * In-memory on purpose: this guards one process's expensive paths (LLM compare, search fan-out)
 * against bursts. The daily compare quota remains the database-backed total budget; the two
 * answer different questions and must not share a counter.
 */

export type RateLimitDecision = {
  allowed: boolean
  /** Requests observed in the window including the current attempt. */
  observed: number
  limit: number
  windowMs: number
}

export type RateLimiter = {
  check(subject: string, limit: number): RateLimitDecision
}

export function createRateLimiter(windowMs = 60_000, clock: () => number = Date.now): RateLimiter {
  const hits = new Map<string, number[]>()
  return {
    check(subject, limit) {
      const now = clock()
      const cutoff = now - windowMs
      const kept = (hits.get(subject) ?? []).filter(at => at > cutoff)
      const observed = kept.length + 1
      if (kept.length >= limit) {
        hits.set(subject, kept)
        return { allowed: false, observed, limit, windowMs }
      }
      kept.push(now)
      hits.set(subject, kept)
      return { allowed: true, observed, limit, windowMs }
    },
  }
}
