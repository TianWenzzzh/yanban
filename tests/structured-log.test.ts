import { afterEach, describe, expect, it, vi } from 'vitest'
import { structuredLog, setLogSink, LOG_FIELDS } from '../functions/shared/log/structured-log'
import { compareWithGlm } from '../functions/providers/glm'
import { createHandler } from '../functions/handler'
import { validCompareInput } from './compare-fixtures'

const SECRET = 'glm-secret-never-leaks'
const captured: string[] = []

afterEach(() => {
  setLogSink(null)
  captured.length = 0
})

function capture(): (line: string) => void {
  captured.length = 0
  const sink = (line: string) => { captured.push(line) }
  setLogSink(sink)
  return sink
}

function records(): Array<Record<string, unknown>> {
  return captured.map(line => JSON.parse(line) as Record<string, unknown>)
}

describe('structured log (subject-5 upgrade of glm.ts:52-54)', () => {
  it('emits exactly one single-line JSON record per call with ts/level/event', () => {
    capture()
    structuredLog('INFO', 'llm.call.start', { request_id: 'req-1', model: 'glm-4-flash' })
    expect(captured).toHaveLength(1)
    expect(captured[0]).not.toContain('\n')
    const record = records()[0]
    expect(record.level).toBe('INFO')
    expect(record.event).toBe('llm.call.start')
    expect(record.request_id).toBe('req-1')
    expect(typeof record.ts).toBe('string')
  })

  it('drops unknown field names instead of serializing them', () => {
    capture()
    structuredLog('INFO', 'request.end', {
      request_id: 'req-1',
      prompt_chars: 42,
      // @ts-expect-error: runtime guard must drop unknown keys
      api_key: 'nope',
    })
    const record = records()[0]
    expect(record.prompt_chars).toBe(42)
    expect('api_key' in record).toBe(false)
    expect(Object.keys(record).every(key => ['ts', 'level', 'event', ...LOG_FIELDS].includes(key))).toBe(true)
  })

  it('never serializes prompt text or credentials', () => {
    capture()
    structuredLog('ERROR', 'llm.call.error', {
      request_id: 'req-1', error_code: 'UPSTREAM_TIMEOUT', prompt_chars: 3120,
    })
    const line = captured[0]
    expect(line).not.toMatch(/Bearer|GLM_API_KEY|authorization/i)
    expect(line).toContain('prompt_chars')
    expect(line).not.toContain('3120 chars of prompt')
  })

  it('glm timeout leaves both probes: start before the call and error in the catch', async () => {
    capture()
    const fetchImpl = vi.fn(() => Promise.reject(new Error('upstream_timeout')))
    const message = await compareWithGlm(validCompareInput, {
      fetch: fetchImpl as unknown as typeof fetch,
      readKey: () => SECRET,
    }).then(() => null, (error: Error) => error.message)
    expect(message).toBe('upstream_timeout')
    const recs = records()
    expect(recs.map(r => r.event)).toEqual(['llm.call.start', 'llm.call.error'])
    // Probe 1: emitted before the upstream call (fetch observed exactly one start record)
    expect(fetchImpl).toHaveBeenCalledTimes(1)
    // Probe 2: the catch path carries the timeout classification and latency
    const failed = recs[1]
    expect(failed.error_code).toBe('UPSTREAM_TIMEOUT')
    expect(typeof failed.latency_ms).toBe('number')
    expect(failed.request_id).toBe(validCompareInput.requestId)
  })

  it('handler search chain is reconstructable from one request_id', async () => {
    capture()
    const handler = createHandler({
      search: () => Promise.resolve({ papers: [], failedSources: ['arxiv'], failureDetails: [{ source: 'arxiv', reason: 'upstream_rate_limited' }] }),
    })
    const response = await handler(new Request('https://app.test/functions/v1/app/search?q=learning'))
    expect(response.status).toBe(200)
    const recs = records()
    const start = recs.find(r => r.event === 'request.start')
    const end = recs.find(r => r.event === 'request.end')
    expect(start).toBeDefined()
    expect(end).toBeDefined()
    expect(end!.request_id).toBe(start!.request_id)
    expect(end!.trace_id).toBe(start!.trace_id)
    expect(end!.route).toBe('search')
    expect(end!.status).toBe('degraded')
    expect(end!.http_status).toBe(200)
    expect(end!.missing_source_count).toBe(1)
    expect(typeof end!.latency_ms).toBe('number')
  })

  it('search fan-out logs one upstream.call line per source with name + status (CRIT-04 V2c)', async () => {
    capture()
    const { searchAll } = await import('../functions/providers/search')
    await searchAll('learning', {
      fetch: (input: URL | RequestInfo) => {
        const host = String(input)
        if (host.includes('arxiv')) return Promise.resolve(new Response('Rate exceeded.', { status: 429 }))
        return Promise.resolve(new Response(JSON.stringify({ message: { items: [] } }), {
          status: 200, headers: { 'content-type': 'application/json' },
        }))
      },
    })
    const recs = records().filter(record => record.event === 'upstream.call')
    const bySource = Object.fromEntries(recs.map(record => [record.upstream, record]))
    expect(Object.keys(bySource).sort()).toEqual(['arxiv', 'crossref', 'openalex'])
    expect(bySource.arxiv.upstream_status).toBe(429)
    expect(bySource.arxiv.error_code).toBe('UPSTREAM_RATE_LIMITED')
    expect(bySource.crossref.upstream_status).toBe(200)
  })
})
