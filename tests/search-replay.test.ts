import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'
import { describe, expect, it } from 'vitest'
import { createHandler } from '../functions/handler'
import { searchAll } from '../functions/providers/search'

type Cassette = {
  url: string
  recordedAt: string
  status: number
  ok: boolean
  headers: Record<string, string>
  body: string
}

function cassettePath(name: string): string {
  return resolve(process.cwd(), 'cassettes', `${name}.json`)
}

function loadCassette(name: string): Cassette {
  return JSON.parse(readFileSync(cassettePath(name), 'utf8')) as Cassette
}

/** Map a request URL to the source name the production providers use, by hostname. */
function sourceForUrl(url: string): 'crossref' | 'openalex' | 'arxiv' {
  const host = new URL(url).hostname
  if (host === 'api.crossref.org') return 'crossref'
  if (host === 'api.openalex.org') return 'openalex'
  return 'arxiv'
}

/** Build a Response from recorded bytes; keep only safe headers (body is already decoded). */
function replayResponse(cassette: Cassette): Response {
  const headers = new Headers()
  if (cassette.headers['content-type']) headers.set('content-type', cassette.headers['content-type'])
  return new Response(cassette.body, { status: cassette.status, headers })
}

/** Injected fetch that never touches the network; records every call for the zero-network check. */
function makeReplayFetch() {
  const calls: string[] = []
  return {
    calls,
    fetch: (url: string | URL) => {
      const u = String(url)
      calls.push(u)
      return Promise.resolve(replayResponse(loadCassette(sourceForUrl(u))))
    },
  }
}

describe('EXP-01 replay of real recorded responses (no network)', () => {
  it('searchAll resolves with the real 429 source failed, never throws', async () => {
    const replay = makeReplayFetch()
    const result = await searchAll('learning', { fetch: replay.fetch as unknown as typeof fetch })
    expect(result.failedSources).toContain('arxiv')
    expect(result.failureDetails).toContainEqual({ source: 'arxiv', reason: 'upstream_rate_limited' })
    expect(result.papers.length).toBeGreaterThan(0)
    expect(replay.calls).toHaveLength(4)
    expect(replay.calls[3]).toContain('filter=doi:')
  })

  it('wraps the replay as a degraded envelope through the real handler', async () => {
    const replay = makeReplayFetch()
    const handler = createHandler({ search: q => searchAll(q, { fetch: replay.fetch as unknown as typeof fetch }) })
    const response = await handler(new Request('https://app.test/functions/v1/app/search?q=learning'))
    expect(response.status).toBe(200)
    const body = await response.json()
    expect(body.status).toBe('degraded')
    expect(body.degraded).toBe(true)
    expect(body.missing_sources).toEqual(['arxiv'])
    expect(body.failure_details).toEqual([{ source: 'arxiv', reason: 'upstream_rate_limited' }])
  })

  it('preserves the recorded 429 status and verbatim body (not rewritten)', () => {
    const arxiv = loadCassette('arxiv')
    expect(arxiv.status).toBe(429)
    expect(arxiv.body).toBe('Rate exceeded.')
  })

  const hasControl = (() => {
    try { readFileSync(cassettePath('arxiv-200')); return true } catch { return false }
  })()
  it.skipIf(!hasControl)('control: all three 200 cassettes wrap as full', async () => {
    const replay = makeReplayFetch()
    const handler = createHandler({
      search: q => searchAll(q, {
        fetch: (url: string | URL) => {
          const u = String(url)
          replay.calls.push(u)
          const name = sourceForUrl(u) === 'arxiv' ? 'arxiv-200' : sourceForUrl(u)
          return Promise.resolve(replayResponse(loadCassette(name)))
        },
      } as unknown as Parameters<typeof searchAll>[1]),
    })
    const response = await handler(new Request('https://app.test/functions/v1/app/search?q=learning'))
    expect(response.status).toBe(200)
    expect((await response.json()).status).toBe('full')
  })
})
