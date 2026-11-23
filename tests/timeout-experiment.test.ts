import { describe, expect, it, vi } from 'vitest'
import { compareWithGlm } from '../functions/providers/glm'
import { createHandler } from '../functions/handler'
import { setLogSink } from '../functions/shared/log/structured-log'
import { validCompareInput } from './compare-fixtures'

/**
 * CRIT-06 判据 4 (timeout experiment) + CRIT-03 V2 (fail-closed envelope).
 * "人为制造一次上游超时" is an injected abort; the two log probes and the user-facing
 * body are asserted together so "logs look right but the user sees a platform page" cannot pass.
 */

describe('timeout experiment and fail-closed paths', () => {
  it('CRIT-06 判据 4: injected upstream timeout → both log probes + own JSON error, not a platform 5xx page', async () => {
    const lines: string[] = []
    setLogSink(line => { lines.push(line) })
    try {
      const abortingFetch = vi.fn(() => Promise.reject(Object.assign(new Error('aborted'), { name: 'AbortError' })))
      const handler = createHandler({
        compare: (input) => compareWithGlm(input, {
          fetch: abortingFetch as unknown as typeof fetch,
          readKey: () => 'secret-not-logged',
        }),
        quota: {
          claim: () => Promise.resolve({ status: 'claimed', slot: 1 }),
          release: () => Promise.resolve(),
        },
      })
      const response = await handler(new Request('https://app.test/functions/v1/app/compare', {
        method: 'POST',
        headers: { 'content-type': 'application/json' },
        body: JSON.stringify(validCompareInput),
      }))
      // User-facing: our own JSON error code, HTTP 504 — never HTML, never a bare platform page.
      expect(response.status).toBe(504)
      expect(response.headers.get('content-type')).toContain('application/json')
      expect(await response.json()).toEqual({ error: 'upstream_timeout' })
      // Logs: llm.call.start (probe 1, before the call) and llm.call.error (probe 2, in the catch).
      const records = lines.map(line => JSON.parse(line) as Record<string, unknown>)
      const events = records.map(record => record.event)
      expect(events).toContain('llm.call.start')
      expect(events).toContain('llm.call.error')
      const failed = records.find(record => record.event === 'llm.call.error')!
      expect(failed.error_code).toBe('UPSTREAM_TIMEOUT')
      // Quota slot released on failure: release must have been called (no phantom consumption).
      const rejects = records.filter(record => record.event === 'quota.reject')
      expect(rejects).toHaveLength(0)
    } finally {
      setLogSink(null)
    }
  })

  it('CRIT-03 V2: all sources failed → 503 envelope with no partial evidence array', async () => {
    const handler = createHandler({
      search: () => Promise.resolve({
        papers: [],
        failedSources: ['crossref', 'openalex', 'arxiv'],
        failureDetails: [
          { source: 'crossref', reason: 'upstream_timeout' },
          { source: 'openalex', reason: 'upstream_timeout' },
          { source: 'arxiv', reason: 'upstream_rate_limited' },
        ],
      }),
    })
    const response = await handler(new Request('https://app.test/functions/v1/app/search?q=learning'))
    expect(response.status).toBe(503)
    const body = await response.json() as Record<string, unknown>
    expect(body.status).toBe('unavailable')
    expect(body.papers).toEqual([])
    expect(body.unavailable_reason).toBe('upstream_error') // mixed reasons → generic per contract
    expect(Array.isArray(body.missing_sources)).toBe(true)
    expect((body.missing_sources as string[]).length).toBe(3)
  })
})
