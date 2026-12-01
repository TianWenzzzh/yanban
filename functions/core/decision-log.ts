import { isSourceFailureDetail, type SourceFailureDetail } from '../shared/contracts/source-errors.ts'

/** G6: an append-only decision ring that lives inside the project, so storage stays one entry. */
export const DECISION_RING_CAP = 50
const MAX_SOURCE_FAILURES = 3

export const DECISION_KINDS = [
  'search', 'screen', 'compare', 'verify', 'followup', 'quota', 'export', 'abort', 'failure',
] as const
export type DecisionKind = (typeof DECISION_KINDS)[number]

export type DecisionEntry = {
  at: string
  kind: DecisionKind
  requestId: string
  detail: string
  latencyMs?: number | null
  quotaRemaining?: number | null
  sourceFailures?: SourceFailureDetail[]
}

function isReading(value: unknown): value is number | null {
  return value === null || (typeof value === 'number' && Number.isSafeInteger(value) && value >= 0)
}

export function isDecisionEntry(value: unknown): value is DecisionEntry {
  if (typeof value !== 'object' || value === null) return false
  const entry = value as Record<string, unknown>
  return typeof entry.at === 'string'
    && typeof entry.kind === 'string' && (DECISION_KINDS as readonly string[]).includes(entry.kind)
    && typeof entry.requestId === 'string'
    && typeof entry.detail === 'string'
    && (entry.latencyMs === undefined || isReading(entry.latencyMs))
    && (entry.quotaRemaining === undefined || isReading(entry.quotaRemaining))
    && (entry.sourceFailures === undefined || (Array.isArray(entry.sourceFailures)
      && entry.sourceFailures.length <= MAX_SOURCE_FAILURES
      && entry.sourceFailures.every(isSourceFailureDetail)))
}

/**
 * Idempotent by requestId: replaying a request never duplicates its decision. The ring keeps the
 * newest DECISION_RING_CAP entries and never mutates the list it was given.
 */
export function appendDecision(list: readonly DecisionEntry[], entry: DecisionEntry): DecisionEntry[] {
  if (list.some(existing => existing.requestId === entry.requestId)) {
    return [...list]
  }
  const next = [...list, entry]
  return next.length > DECISION_RING_CAP ? next.slice(next.length - DECISION_RING_CAP) : next
}