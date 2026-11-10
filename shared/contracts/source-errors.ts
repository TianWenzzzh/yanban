/**
 * Single canonical home for the four-state envelope, the closed set of eight unavailable
 * reasons and the pure search classifier (contract v2.4, intro + §3/§4). Frontend, edge
 * functions and evaluation scripts import this one module; no second copy of the enums.
 *
 * Runtime dependencies: none. The Paper import is type-only and erased at emit.
 */
import type { Paper, PaperSource } from '../../functions/core/paper.ts'

/* ------------------------------------------------------------------ types (contract §2/§3) */

export type FourStatus = 'full' | 'degraded' | 'no_evidence_confirmed' | 'unavailable'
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

/** Structural input: assignable from providers/search.ts SearchResult without importing it. */
export type ClassifySearchInput = {
  papers: readonly Paper[]
  failedSources: readonly PaperSource[]
}

export type SearchEnvelope = {
  status: FourStatus
  /** Invariant (contract §2): degraded === (status === 'degraded'). */
  degraded: boolean
  data_integrity: DataIntegrity
  evidence_strength: EvidenceStrength
  papers: Paper[]
  missing_sources: PaperSource[]
  /** Null for every status except unavailable (contract §4). */
  unavailable_reason: UnavailableReason | null
}

/** Strength from deduplicated work count (contract §4.3): >=2 works strong, one weak, none none. */
function strengthOf(papers: readonly Paper[]): EvidenceStrength {
  if (papers.length >= 2) return 'strong'
  return papers.length === 1 ? 'weak' : 'none'
}

/**
 * Classifies a search result into the four-state envelope. Priority: all-failed first, then
 * partial, then confirmed-empty, then full. failedSources carries no per-source reason yet,
 * so an all-failed envelope uses the generic upstream_error (design card known limitation 1).
 */
export function classifySearch(
  result: ClassifySearchInput,
  liveSources: readonly PaperSource[],
): SearchEnvelope {
  const failed = [...result.failedSources]
  const papers = [...result.papers]
  const allFailed = failed.length > 0 && liveSources.every(source => failed.includes(source))

  if (allFailed) {
    return {
      status: 'unavailable',
      degraded: false,
      data_integrity: 'invalid',
      evidence_strength: 'none',
      papers: [],
      missing_sources: failed,
      unavailable_reason: 'upstream_error',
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
      unavailable_reason: null,
    }
  }

  if (failed.length > 0) {
    // At least one source succeeded with zero hits: the absence is confirmed, not degraded.
    return {
      status: 'no_evidence_confirmed',
      degraded: false,
      data_integrity: 'complete',
      evidence_strength: 'none',
      papers,
      missing_sources: failed,
      unavailable_reason: null,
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
      unavailable_reason: null,
    }
  }

  return {
    status: 'no_evidence_confirmed',
    degraded: false,
    data_integrity: 'complete',
    evidence_strength: 'none',
    papers,
    missing_sources: [],
    unavailable_reason: null,
  }
}
