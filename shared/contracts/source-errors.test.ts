/**
 * Deno test for the shared contract module. Pure logic, no network, no platform API.
 * Runs under Deno 2.x default-deny (no allow flags needed): `deno test shared/contracts/source-errors.test.ts`.
 * Wired into `npm run verify` as the deno-contract step so contract drift cannot hide from the gate.
 */
import assert from 'node:assert/strict'
import type { Paper } from '../../functions/core/paper.ts'
import {
  classifySearch,
  isUnavailableReason,
  SearchEnvelope,
  UNAVAILABLE_REASONS,
} from './source-errors.ts'

const LIVE_SOURCES = ['crossref', 'openalex', 'arxiv'] as const

function paper(id: string): Paper {
  return {
    key: `k-${id}`, id, title: `Title ${id}`, abstract: `Abstract ${id}`, authors: ['A'],
    year: 2026, doi: null, url: `https://example.test/${id}`, source: 'crossref',
    status: 'unread', exclusionReason: '',
  }
}

Deno.test('T1 all sources failed: unavailable envelope, generic reason, no papers', () => {
  const envelope = classifySearch(
    { papers: [], failedSources: [...LIVE_SOURCES] },
    LIVE_SOURCES,
  )
  assert.equal(envelope.status, 'unavailable')
  assert.equal(envelope.degraded, false)
  assert.equal(envelope.data_integrity, 'invalid')
  assert.equal(envelope.evidence_strength, 'none')
  assert.deepEqual(envelope.papers, [])
  assert.deepEqual(envelope.missing_sources, [...LIVE_SOURCES])
  assert.deepEqual(envelope.failure_details, [])
  assert.equal(envelope.unavailable_reason, 'upstream_error')
})

Deno.test('T1b all-failed with uniform details keeps the reason; mixed details fall back', () => {
  const uniform = classifySearch(
    {
      papers: [],
      failedSources: [...LIVE_SOURCES],
      failureDetails: LIVE_SOURCES.map(source => ({ source, reason: 'extraction_failed' })),
    },
    LIVE_SOURCES,
  )
  assert.equal(uniform.unavailable_reason, 'extraction_failed')
  assert.equal(uniform.failure_details.length, 3)

  const mixed = classifySearch(
    {
      papers: [],
      failedSources: [...LIVE_SOURCES],
      failureDetails: [
        { source: 'crossref', reason: 'extraction_failed' },
        { source: 'openalex', reason: 'upstream_timeout' },
        { source: 'arxiv', reason: 'upstream_rate_limited' },
      ],
    },
    LIVE_SOURCES,
  )
  assert.equal(mixed.unavailable_reason, 'upstream_error')
})

Deno.test('T2 partial failure with papers: degraded, partial, one missing source', () => {
  const envelope = classifySearch(
    { papers: [paper('1'), paper('2')], failedSources: ['arxiv'] },
    LIVE_SOURCES,
  )
  assert.equal(envelope.status, 'degraded')
  assert.equal(envelope.degraded, true)
  assert.equal(envelope.data_integrity, 'partial')
  assert.equal(envelope.evidence_strength, 'strong')
  assert.equal(envelope.missing_sources.length, 1)
  assert.equal(envelope.unavailable_reason, null)
})

Deno.test('T3 partial failure with zero papers: degraded, not pseudo-no-evidence (contract §3)', () => {
  const envelope = classifySearch(
    { papers: [], failedSources: ['arxiv'] },
    LIVE_SOURCES,
  )
  // Contract §3: no_evidence_confirmed is legal only when every source was reachable; a
  // rejected source may hold the evidence, so zero hits elsewhere stays degraded.
  assert.equal(envelope.status, 'degraded')
  assert.equal(envelope.degraded, true)
  assert.equal(envelope.data_integrity, 'partial')
  assert.equal(envelope.evidence_strength, 'none')
  assert.equal(envelope.unavailable_reason, null)
})

Deno.test('T4 full success with papers: full, strong, no missing sources', () => {
  const envelope = classifySearch(
    { papers: [paper('1'), paper('2')], failedSources: [] },
    LIVE_SOURCES,
  )
  assert.equal(envelope.status, 'full')
  assert.equal(envelope.evidence_strength, 'strong')
  assert.deepEqual(envelope.missing_sources, [])
})

Deno.test('T5 success with zero hits: no_evidence_confirmed, strength none', () => {
  const envelope = classifySearch({ papers: [], failedSources: [] }, LIVE_SOURCES)
  assert.equal(envelope.status, 'no_evidence_confirmed')
  assert.equal(envelope.evidence_strength, 'none')
})

Deno.test('T6 degraded invariant holds for every branch', () => {
  const cases: Array<{ papers: Paper[]; failedSources: string[] }> = [
    { papers: [], failedSources: [...LIVE_SOURCES] },
    { papers: [paper('1'), paper('2')], failedSources: ['arxiv'] },
    { papers: [], failedSources: ['arxiv'] },
    { papers: [paper('1'), paper('2')], failedSources: [] },
    { papers: [], failedSources: [] },
  ]
  for (const input of cases) {
    const envelope: SearchEnvelope = classifySearch(input as never, LIVE_SOURCES)
    assert.equal(envelope.degraded, envelope.status === 'degraded')
  }
})

Deno.test('T7 reason enum is the closed contract set of eight', () => {
  assert.equal(UNAVAILABLE_REASONS.length, 8)
  assert.deepEqual([...UNAVAILABLE_REASONS], [
    'upstream_timeout',
    'upstream_rate_limited',
    'upstream_error',
    'db_unavailable',
    'extraction_failed',
    'llm_invalid_output',
    'safety_blocked',
    'local_quota_exceeded',
  ])
  assert.equal(isUnavailableReason('upstream_error'), true)
  assert.equal(isUnavailableReason('made_up_code'), false)
  assert.equal(isUnavailableReason(null), false)
})

Deno.test('T8 policy events round-trip and default to empty', () => {
  const event = {
    policy_id: 'gate-llm05', action: 'non-whitelist-domain',
    outcome: 'POL_AGENT_ACTION_BLOCKED', http_status: 403,
  }
  const withEvent = classifySearch(
    { papers: [paper('1')], failedSources: [], policyEvents: [event] },
    LIVE_SOURCES,
  )
  assert.deepEqual(withEvent.policy_events, [event])
  const without = classifySearch({ papers: [paper('1')], failedSources: [] }, LIVE_SOURCES)
  assert.deepEqual(without.policy_events, [])
})
