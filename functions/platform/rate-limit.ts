/**
 * Single-instance per-subject sliding-window rate limit (contract §4.2 `local_quota_exceeded`).
 * Public handlers use one shared subject because the platform provides no verified client identity.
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
  scope: 'subject' | 'global'
}

export type RateLimiter = {
  check(subject: string, limit: number): RateLimitDecision
}

export function createRateLimiter(
  windowMs = 60_000,
  clock: () => number = Date.now,
  globalLimit = Number.POSITIVE_INFINITY,
): RateLimiter {
  let events: Array<{ at: number; subject: string }> = []
  return {
    check(subject, limit) {
      const now = clock()
      const cutoff = now - windowMs
      events = events.filter(event => event.at > cutoff)
      if (events.length >= globalLimit) {
        return { allowed: false, observed: events.length + 1, limit: globalLimit, windowMs, scope: 'global' }
      }
      const subjectCount = events.reduce((count, event) => count + (event.subject === subject ? 1 : 0), 0)
      if (subjectCount >= limit) {
        return { allowed: false, observed: subjectCount + 1, limit, windowMs, scope: 'subject' }
      }
      events.push({ at: now, subject })
      return { allowed: true, observed: subjectCount + 1, limit, windowMs, scope: 'subject' }
    },
  }
}
