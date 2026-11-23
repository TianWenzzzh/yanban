import { describe, expect, it, vi } from 'vitest'
import { APP_VERSION as browserVersion } from '../src/config'
import { APP_VERSION } from '../functions/config'
import { createHandler, type HandlerDeps } from '../functions/handler'
import type { SearchResult } from '../functions/providers/search'
import type { Paper } from '../functions/core/paper'

const paperFixture: Paper = {
  key: 'k1', id: 'p1', title: 'A title', abstract: 'An abstract', authors: ['X'],
  year: 2026, doi: null, url: 'https://example.test/p1', source: 'crossref',
  status: 'unread', exclusionReason: '',
}

const emptyResult: SearchResult = { papers: [], failedSources: [], failureDetails: [] }

const emptyEnvelope = {
  status: 'no_evidence_confirmed',
  degraded: false,
  data_integrity: 'complete',
  evidence_strength: 'none',
  papers: [],
  missing_sources: [],
  failure_details: [],
  unavailable_reason: null,
  unique_works_total: 0,
  single_source_evidence: false,
  policy_events: [],
}

function request(path: string, method = 'GET'): Request {
  return new Request(`https://site.example${path}`, { method })
}

describe('search and health routes', () => {
  it('keeps server and browser application versions equal', () => {
    expect(APP_VERSION).toBe(browserVersion)
  })

  it('returns the exact default health payload without configured dependencies', async () => {
    const response = await createHandler()(request('/functions/v1/app/health'))
    expect(response.status).toBe(200)
    expect(await response.json()).toEqual({
      ok: true,
      version: APP_VERSION,
      search: 'not_configured',
      compare: 'not_configured',
      compareKey: 'missing',
      quotaRemaining: null,
    })
  })

  it('reports configured dependencies without calling any provider', async () => {
    const deps: HandlerDeps = {
      search: vi.fn().mockResolvedValue(emptyResult),
      compare: vi.fn(),
      quota: {
        claim: vi.fn().mockResolvedValue({ status: 'claimed', slot: 1 }),
        release: vi.fn(),
      },
      now: vi.fn(() => new Date('2026-11-06T00:00:00Z')),
    }
    const response = await createHandler(deps)(request('/health'))

    expect(response.status).toBe(200)
    expect(await response.json()).toEqual({
      ok: true,
      version: APP_VERSION,
      search: 'configured',
      compare: 'configured',
      compareKey: 'missing',
      quotaRemaining: null,
    })
    expect(deps.search).not.toHaveBeenCalled()
    expect(deps.compare).not.toHaveBeenCalled()
    expect(deps.quota.claim).not.toHaveBeenCalled()
    expect(deps.now).not.toHaveBeenCalled()
  })

  it('returns service_not_configured only when the unconfigured search route is used', async () => {
    const response = await createHandler()(request('/search?q=learning'))
    expect(response.status).toBe(503)
    expect(await response.json()).toEqual({ error: 'service_not_configured' })
  })

  it.each([
    '/search?q=learning',
    '/functions/v1/app/search?q=learning',
    '/functions/v1/physical-function-name/search?q=learning',
  ])('serves GET search at %s through the injected dependency', async path => {
    const search = vi.fn().mockResolvedValue(emptyResult)
    const compare = vi.fn()
    const claim = vi.fn()
    const release = vi.fn()
    const response = await createHandler({ search, compare, quota: { claim, release } })(request(path))

    expect(response.status).toBe(200)
    expect(await response.json()).toEqual(emptyEnvelope)
    expect(search).toHaveBeenCalledWith('learning')
    expect(compare).not.toHaveBeenCalled()
    expect(claim).not.toHaveBeenCalled()
  })

  it('trims a valid query before searching', async () => {
    const search = vi.fn().mockResolvedValue(emptyResult)
    const response = await createHandler({ search })(request('/search?q=%20learning%20'))
    expect(response.status).toBe(200)
    expect(search).toHaveBeenCalledWith('learning')
  })

  it('rejects an empty query before reading route dependencies', async () => {
    const search = vi.fn()
    const response = await createHandler({ search })(request('/functions/v1/app/search?q=%20%20'))
    expect(response.status).toBe(400)
    expect(await response.json()).toEqual({ error: 'invalid_input' })
    expect(search).not.toHaveBeenCalled()
  })

  it('rejects POST search without invoking search', async () => {
    const search = vi.fn()
    const response = await createHandler({ search })(request('/functions/v1/app/search?q=learning', 'POST'))
    expect(response.status).toBe(405)
    expect(await response.json()).toEqual({ error: 'method_not_allowed' })
    expect(search).not.toHaveBeenCalled()
  })

  it('returns 404 for unknown deep paths', async () => {
    const search = vi.fn()
    const response = await createHandler({ search })(request('/functions/v1/app/search/unknown?q=learning'))
    expect(response.status).toBe(404)
    expect(await response.json()).toEqual({ error: 'not_found' })
    expect(search).not.toHaveBeenCalled()
  })

  it('rejects a 121 character query with 400 before invoking search', async () => {
    const search = vi.fn()
    const response = await createHandler({ search })(request(`/search?q=${'x'.repeat(121)}`))
    expect(response.status).toBe(400)
    expect(await response.json()).toEqual({ error: 'invalid_input' })
    expect(search).not.toHaveBeenCalled()
  })

  it('accepts a 120 character query at the upper bound', async () => {
    const search = vi.fn().mockResolvedValue(emptyResult)
    const response = await createHandler({ search })(request(`/search?q=${'x'.repeat(120)}`))
    expect(response.status).toBe(200)
    expect(search).toHaveBeenCalledWith('x'.repeat(120))
  })

  it('does not expose an upstream error body to the browser', async () => {
    const search = vi.fn().mockRejectedValue(new Error('secret upstream response'))
    const response = await createHandler({ search })(request('/search?q=learning'))
    expect(response.status).toBe(500)
    expect(await response.json()).toEqual({ error: 'internal_error' })
  })

  it('wraps an all-failed search as a 503 unavailable envelope', async () => {
    const search = vi.fn().mockResolvedValue({
      papers: [],
      failedSources: ['crossref', 'openalex', 'arxiv'],
    })
    const response = await createHandler({ search })(request('/search?q=learning'))
    expect(response.status).toBe(503)
    expect(await response.json()).toEqual({
      status: 'unavailable',
      degraded: false,
      data_integrity: 'invalid',
      evidence_strength: 'none',
      papers: [],
      missing_sources: ['crossref', 'openalex', 'arxiv'],
      failure_details: [],
      unavailable_reason: 'upstream_error',
      unique_works_total: 0,
      single_source_evidence: false,
      policy_events: [],
    })
  })

  it('returns 502 when every source fails at extraction with a uniform reason', async () => {
    const details = (['crossref', 'openalex', 'arxiv'] as const).map(source => ({
      source, reason: 'extraction_failed' as const,
    }))
    const search = vi.fn().mockResolvedValue({
      papers: [],
      failedSources: ['crossref', 'openalex', 'arxiv'],
      failureDetails: details,
    })
    const response = await createHandler({ search })(request('/search?q=learning'))
    expect(response.status).toBe(502)
    const body = await response.json()
    expect(body.status).toBe('unavailable')
    expect(body.unavailable_reason).toBe('extraction_failed')
  })

  it('wraps a partial failure with papers as a 200 degraded envelope', async () => {
    const search = vi.fn().mockResolvedValue({
      papers: [paperFixture],
      failedSources: ['arxiv'],
      failureDetails: [{ source: 'arxiv', reason: 'upstream_timeout' }],
    })
    const response = await createHandler({ search })(request('/search?q=learning'))
    expect(response.status).toBe(200)
    const body = await response.json()
    expect(body).toMatchObject({
      status: 'degraded',
      degraded: true,
      data_integrity: 'partial',
      missing_sources: ['arxiv'],
      failure_details: [{ source: 'arxiv', reason: 'upstream_timeout' }],
      unavailable_reason: null,
    })
    expect(body.papers).toHaveLength(1)
  })

  it('passes constructed policy events through the envelope unchanged', async () => {
    const policyEvents = [{
      policy_id: 'gate-llm05', action: 'non-whitelist-domain',
      outcome: 'POL_AGENT_ACTION_BLOCKED', http_status: 403,
    }]
    const search = vi.fn().mockResolvedValue({
      papers: [paperFixture], failedSources: [], failureDetails: [], policyEvents,
    })
    const response = await createHandler({ search })(request('/search?q=learning'))
    expect(response.status).toBe(200)
    expect((await response.json()).policy_events).toEqual(policyEvents)
  })
})
