import { describe, expect, it, vi } from 'vitest'
import { parseSearchEnvelope, searchPapers } from '../src/lib/api'

const paperPayload = {
  key: 'k1', id: 'p1', title: 'A title', abstract: 'An abstract', authors: ['X'],
  year: 2026, doi: null, url: 'https://example.test/p1', source: 'crossref',
  status: 'unread', exclusionReason: '',
}

describe('parseSearchEnvelope', () => {
  it('parses a full envelope into a success-shaped result', () => {
    const parsed = parseSearchEnvelope({
      status: 'full', degraded: false, data_integrity: 'complete', evidence_strength: 'strong',
      papers: [paperPayload, { ...paperPayload, id: 'p2', title: 'Another title', url: 'https://example.test/p2' }],
      missing_sources: [], unavailable_reason: null,
      unique_works_total: 2, single_source_evidence: true,
    })
    expect(parsed?.status).toBe('full')
    expect(parsed?.papers).toHaveLength(2)
    expect(parsed?.missing).toEqual([])
    expect(parsed?.unique_works_total).toBe(2)
    expect(parsed?.single_source_evidence).toBe(true)
  })

  it('retains the live retraction flag for comparison eligibility', () => {
    const parsed = parseSearchEnvelope({
      status: 'full', papers: [{ ...paperPayload, retracted: true }], missing_sources: [],
      unique_works_total: 1, single_source_evidence: false,
    })
    expect(parsed?.status).toBe('full')
    expect(parsed?.papers[0].retracted).toBe(true)
  })

  it('parses a degraded envelope and keeps the missing sources', () => {
    const parsed = parseSearchEnvelope({
      status: 'degraded', degraded: true, data_integrity: 'partial', evidence_strength: 'weak',
      papers: [paperPayload], missing_sources: ['arxiv'], unavailable_reason: null,
      unique_works_total: 1, single_source_evidence: true,
    })
    expect(parsed?.status).toBe('degraded')
    expect(parsed?.missing).toEqual(['arxiv'])
  })

  it('parses an unavailable envelope and preserves its reason', () => {
    const parsed = parseSearchEnvelope({
      status: 'unavailable', degraded: false, data_integrity: 'invalid', evidence_strength: 'none',
      papers: [], missing_sources: ['crossref', 'openalex', 'arxiv'],
      unavailable_reason: 'upstream_timeout',
      unique_works_total: 0, single_source_evidence: false,
    })
    expect(parsed?.status).toBe('unavailable')
    if (parsed?.status === 'unavailable') expect(parsed.reason).toBe('upstream_timeout')
  })

  it('rejects an unavailable envelope with a reason outside the closed set', () => {
    const parsed = parseSearchEnvelope({
      status: 'unavailable', papers: [], missing_sources: [], unavailable_reason: 'made_up',
    })
    expect(parsed).toBeNull()
  })

  it('rejects an envelope with an unknown missing source', () => {
    const parsed = parseSearchEnvelope({
      status: 'degraded', papers: [paperPayload], missing_sources: ['google'],
    })
    expect(parsed).toBeNull()
  })

  it('parses valid failure details and rejects malformed ones', () => {
    const ok = parseSearchEnvelope({
      status: 'degraded', papers: [paperPayload], missing_sources: ['arxiv'],
      failure_details: [{ source: 'arxiv', reason: 'upstream_timeout' }],
      unique_works_total: 1, single_source_evidence: true,
    })
    expect(ok?.details).toEqual([{ source: 'arxiv', reason: 'upstream_timeout' }])

    expect(parseSearchEnvelope({
      status: 'degraded', papers: [paperPayload], missing_sources: ['arxiv'],
      failure_details: [{ source: 'arxiv', reason: 'made_up' }],
    })).toBeNull()
    expect(parseSearchEnvelope({
      status: 'degraded', papers: [paperPayload], missing_sources: ['arxiv'],
      failure_details: 'not-an-array',
    })).toBeNull()
  })

  it('retains real source strikes and rejects fabricated strike counts', () => {
    const base = {
      status: 'unavailable', papers: [], missing_sources: ['crossref', 'openalex', 'arxiv'],
      unavailable_reason: 'upstream_timeout', unique_works_total: 0, single_source_evidence: false,
    }
    const parsed = parseSearchEnvelope({
      ...base,
      failure_details: [
        { source: 'crossref', reason: 'upstream_timeout', strikes: 2 },
        { source: 'arxiv', reason: 'upstream_rate_limited' },
      ],
    })
    expect(parsed?.details).toEqual([
      { source: 'crossref', reason: 'upstream_timeout', strikes: 2 },
      { source: 'arxiv', reason: 'upstream_rate_limited' },
    ])
    for (const strikes of [0, 3, -1, 1.5, '2']) {
      expect(parseSearchEnvelope({
        ...base, failure_details: [{ source: 'crossref', reason: 'upstream_timeout', strikes }],
      })).toBeNull()
    }
  })

  it('rejects malformed provenance fields', () => {
    const base = {
      status: 'full', papers: [paperPayload], missing_sources: [],
      unique_works_total: 1, single_source_evidence: true,
    }
    expect(parseSearchEnvelope({ ...base, unique_works_total: '1' })).toBeNull()
    expect(parseSearchEnvelope({ ...base, unique_works_total: -1 })).toBeNull()
    expect(parseSearchEnvelope({ ...base, single_source_evidence: 'yes' })).toBeNull()
  })

  it('serializes constructed policy events and rejects malformed ones', () => {
    const event = {
      policy_id: 'gate-llm05', action: 'non-whitelist-domain',
      outcome: 'POL_AGENT_ACTION_BLOCKED', http_status: 403,
    }
    const parsed = parseSearchEnvelope({
      status: 'full', papers: [paperPayload], missing_sources: [],
      unique_works_total: 1, single_source_evidence: true, policy_events: [event],
    })
    expect(parsed?.policy_events).toEqual([event])

    const base = {
      status: 'full', papers: [paperPayload], missing_sources: [],
      unique_works_total: 1, single_source_evidence: true, policy_events: [event],
    }
    expect(parseSearchEnvelope({ ...base, policy_events: 'nope' })).toBeNull()
    expect(parseSearchEnvelope({
      ...base, policy_events: [{ ...event, policy_id: '' }],
    })).toBeNull()
    expect(parseSearchEnvelope({
      ...base, policy_events: [{ ...event, http_status: 20 }],
    })).toBeNull()
    expect(parseSearchEnvelope({
      ...base, policy_events: [{ ...event, outcome: '' }],
    })).toBeNull()
  })

  it('returns null for the old-shape payload and malformed input', () => {
    expect(parseSearchEnvelope({ papers: [], failedSources: [] })).toBeNull()
    expect(parseSearchEnvelope(null)).toBeNull()
    expect(parseSearchEnvelope({ status: 'full' })).toBeNull()
  })

  it('accepts a legal degraded-empty envelope with missing sources', () => {
    const parsed = parseSearchEnvelope({
      status: 'degraded', degraded: true, data_integrity: 'partial', evidence_strength: 'none',
      papers: [], missing_sources: ['openalex'], unavailable_reason: null,
      failure_details: [{ source: 'openalex', reason: 'upstream_rate_limited' }],
      unique_works_total: 0, single_source_evidence: false,
    })
    expect(parsed?.status).toBe('degraded')
    expect(parsed?.papers).toEqual([])
    expect(parsed?.missing).toEqual(['openalex'])
    expect(parsed?.details).toEqual([{ source: 'openalex', reason: 'upstream_rate_limited' }])
  })

  it('still rejects status/paper invariants that are not legal empty successes', () => {
    const base = { unique_works_total: 0, single_source_evidence: false }
    expect(parseSearchEnvelope({ ...base, status: 'degraded', papers: [], missing_sources: [] })).toBeNull()
    expect(parseSearchEnvelope({ ...base, status: 'full', papers: [], missing_sources: [] })).toBeNull()
    expect(parseSearchEnvelope({ ...base, status: 'no_evidence_confirmed', papers: [paperPayload], missing_sources: [] })).toBeNull()
  })
})

describe('searchPapers failure observations', () => {
  it('carries unavailable source details into the client error outcome', async () => {
    const failureDetails = [{ source: 'crossref', reason: 'upstream_timeout', strikes: 2 }]
    vi.stubGlobal('fetch', vi.fn(async () => new Response(JSON.stringify({
      status: 'unavailable', papers: [], missing_sources: ['crossref', 'openalex', 'arxiv'],
      unavailable_reason: 'upstream_timeout', failure_details: failureDetails,
      unique_works_total: 0, single_source_evidence: false,
    }), { status: 200, headers: { 'content-type': 'application/json' } })))
    try {
      expect(await searchPapers('reasoning agents')).toEqual({
        kind: 'error', code: 'upstream_timeout', failureDetails,
      })
    } finally {
      vi.unstubAllGlobals()
    }
  })

  it('surfaces a legal degraded-empty envelope as an empty ok result, not invalid_response', async () => {
    const failureDetails = [{ source: 'openalex', reason: 'upstream_rate_limited' }]
    vi.stubGlobal('fetch', vi.fn(async () => new Response(JSON.stringify({
      status: 'degraded', degraded: true, data_integrity: 'partial', evidence_strength: 'none',
      papers: [], missing_sources: ['openalex'], unavailable_reason: null,
      failure_details: failureDetails, unique_works_total: 0, single_source_evidence: false,
    }), { status: 200, headers: { 'content-type': 'application/json' } })))
    try {
      expect(await searchPapers('reasoning agents')).toEqual({
        kind: 'ok', result: { papers: [], failedSources: ['openalex'], failureDetails },
      })
    } finally {
      vi.unstubAllGlobals()
    }
  })
})
