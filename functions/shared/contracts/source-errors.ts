/**
 * Single canonical home for the four-state envelope, the closed set of eight unavailable
 * reasons and the pure search classifier (contract v2.4, intro + §3/§4). Frontend, edge
 * functions and evaluation scripts import this one module; no second copy of the enums.
 *
 * Runtime dependencies: none. The Paper import is type-only and erased at emit.
 */
import { PAPER_SOURCES, type Paper, type PaperSource } from '../../core/paper.ts'

/* ------------------------------------------------------------------ types (contract §2/§3) */

/** Closed four-state vocabulary, in contract v2.4 §2 order; the single runtime source. */
export const FOUR_STATUSES = ['full', 'degraded', 'no_evidence_confirmed', 'unavailable'] as const

export type FourStatus = (typeof FOUR_STATUSES)[number]
export type DataIntegrity = 'complete' | 'partial' | 'invalid'
export type EvidenceStrength = 'strong' | 'weak' | 'none'

/** Closed top-level reasons, in the exact order written in contract v2.4 §4.1. */
export const UNAVAILABLE_REASONS = [
  'upstream_timeout',
  'upstream_rate_limited',
  'upstream_error',
  'db_unavailable',
  'extraction_failed',
  'llm_invalid_output',
  'safety_blocked',
  'local_quota_exceeded',
] as const

export type UnavailableReason = (typeof UNAVAILABLE_REASONS)[number]

export function isUnavailableReason(value: unknown): value is UnavailableReason {
  return typeof value === 'string' && (UNAVAILABLE_REASONS as readonly string[]).includes(value)
}

export const MAX_SOURCE_STRIKES = 2

/** Per-source failure with a contract reason; produced by searchAll from provider rejections. */
export type SourceFailureDetail = {
  source: PaperSource
  reason: UnavailableReason
  /** G5b: present only when the source exhausted its strike budget within this request. */
  strikes?: number
}

export function isSourceFailureDetail(value: unknown): value is SourceFailureDetail {
  if (typeof value !== 'object' || value === null || Array.isArray(value)) return false
  const detail = value as Record<string, unknown>
  return typeof detail.source === 'string' && detail.source !== 'sample'
    && (PAPER_SOURCES as readonly string[]).includes(detail.source)
    && isUnavailableReason(detail.reason)
    && (detail.strikes === undefined || (Number.isInteger(detail.strikes)
      && (detail.strikes as number) >= 1 && (detail.strikes as number) <= MAX_SOURCE_STRIKES))
}

/**
 * Closed security log subcodes (spec 06 §0.1). These live only in the observation layer;
 * the top-level unavailable reasons stay the closed eight and are never extended.
 */
export const POLICY_EVENT_CODES = [
  'POL_AGENT_ACTION_BLOCKED',
  'SAFE_CONTENT_BLOCKED',
] as const
export type PolicyEventCode = (typeof POLICY_EVENT_CODES)[number]

export function isPolicyEventCode(value: unknown): value is PolicyEventCode {
  return typeof value === 'string' && (POLICY_EVENT_CODES as readonly string[]).includes(value)
}

/** A single policy/security observation carried in the response body (spec 06 §4.6). */
export type PolicyEvent = {
  policy_id: string
  action: string
  outcome: string
  http_status: number
}

/** Structural input: assignable from providers/search.ts SearchResult without importing it. */
export type ClassifySearchInput = {
  papers: readonly Paper[]
  failedSources: readonly PaperSource[]
  /** Absent on old-shape payloads; the classifier then falls back to generic upstream_error. */
  failureDetails?: readonly SourceFailureDetail[]
  /** Observation-only; no producer exists today, so it defaults to an empty list. */
  policyEvents?: readonly PolicyEvent[]
}

export type SearchEnvelope = {
  status: FourStatus
  /** Invariant (contract §2): degraded === (status === 'degraded'). */
  degraded: boolean
  data_integrity: DataIntegrity
  evidence_strength: EvidenceStrength
  papers: Paper[]
  missing_sources: PaperSource[]
  failure_details: SourceFailureDetail[]
  /** Null for every status except unavailable (contract §4). */
  unavailable_reason: UnavailableReason | null
  /** Deduplicated independent work count (contract §4); equals the merged papers length. */
  unique_works_total: number
  /** True when all returned papers originate from a single source (contract §4). */
  single_source_evidence: boolean
  /** Security observations for audit/security dashboard; never enters degraded or SLO buckets. */
  policy_events: PolicyEvent[]
}

/** Strength from deduplicated work count (contract §4.3): >=2 works strong, one weak, none none. */
function strengthOf(papers: readonly Paper[]): EvidenceStrength {
  if (papers.length >= 2) return 'strong'
  return papers.length === 1 ? 'weak' : 'none'
}

/** Provenance breadth: exactly one distinct source among the returned papers. */
function singleSourceEvidence(papers: readonly Paper[]): boolean {
  return new Set(papers.map(paper => paper.source)).size === 1
}

/**
 * All-failed reason: one shared reason wins; mixed reasons or missing details fall back to
 * generic upstream_error (contract §3.1 distinguishes 502 extraction from 503 upstream).
 */
function reasonForAllFailed(details: readonly SourceFailureDetail[]): UnavailableReason {
  if (details.length === 0) return 'upstream_error'
  const first = details[0].reason
  return details.every(detail => detail.reason === first) ? first : 'upstream_error'
}

/**
 * Classifies a search result into the four-state envelope. Priority: all-failed first, then
 * partial, then confirmed-empty, then full. Without failureDetails an all-failed envelope
 * uses the generic upstream_error (old-shape compatibility).
 */
export function classifySearch(
  result: ClassifySearchInput,
  liveSources: readonly PaperSource[],
): SearchEnvelope {
  const failed = [...result.failedSources]
  const papers = [...result.papers]
  const details = [...(result.failureDetails ?? [])]
  const policy_events = [...(result.policyEvents ?? [])]
  const allFailed = failed.length > 0 && liveSources.every(source => failed.includes(source))

  if (allFailed) {
    return {
      status: 'unavailable',
      degraded: false,
      data_integrity: 'invalid',
      evidence_strength: 'none',
      papers: [],
      missing_sources: failed,
      failure_details: details,
      unavailable_reason: reasonForAllFailed(details),
      unique_works_total: 0,
      single_source_evidence: false,
      policy_events,
    }
  }

  if (failed.length > 0 && papers.length > 0) {
    return {
      status: 'degraded',
      degraded: true,
      data_integrity: 'partial',
      evidence_strength: strengthOf(papers),
      papers,
      missing_sources: failed,
      failure_details: details,
      unavailable_reason: null,
      unique_works_total: papers.length,
      single_source_evidence: singleSourceEvidence(papers),
      policy_events,
    }
  }

  if (failed.length > 0) {
    // Contract §3.1: a rejected source may hold the evidence, so zero hits elsewhere is
    // degraded — "no evidence" is legal only when every source was reachable (see below).
    return {
      status: 'degraded',
      degraded: true,
      data_integrity: 'partial',
      evidence_strength: 'none',
      papers,
      missing_sources: failed,
      failure_details: details,
      unavailable_reason: null,
      unique_works_total: 0,
      single_source_evidence: false,
      policy_events,
    }
  }

  if (papers.length > 0) {
    return {
      status: 'full',
      degraded: false,
      data_integrity: 'complete',
      evidence_strength: strengthOf(papers),
      papers,
      missing_sources: [],
      failure_details: [],
      unavailable_reason: null,
      unique_works_total: papers.length,
      single_source_evidence: singleSourceEvidence(papers),
      policy_events,
    }
  }

  return {
    status: 'no_evidence_confirmed',
    degraded: false,
    data_integrity: 'complete',
    evidence_strength: 'none',
    papers,
    missing_sources: [],
    failure_details: [],
    unavailable_reason: null,
    unique_works_total: 0,
    single_source_evidence: false,
    policy_events,
  }
}
