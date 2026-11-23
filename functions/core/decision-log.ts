/** G6: an append-only decision ring that lives inside the project, so storage stays one entry. */
export const DECISION_RING_CAP = 50

export const DECISION_KINDS = [
  'search', 'screen', 'compare', 'verify', 'followup', 'quota', 'export', 'abort', 'failure',
] as const
export type DecisionKind = (typeof DECISION_KINDS)[number]

export type DecisionEntry = { at: string; kind: DecisionKind; requestId: string; detail: string }

export function isDecisionEntry(value: unknown): value is DecisionEntry {
  if (typeof value !== 'object' || value === null) return false
  const entry = value as Record<string, unknown>
  return typeof entry.at === 'string'
    && typeof entry.kind === 'string' && (DECISION_KINDS as readonly string[]).includes(entry.kind)
    && typeof entry.requestId === 'string'
    && typeof entry.detail === 'string'
}

/**
 * Idempotent by (requestId, kind): replaying the same decision never duplicates it. The ring keeps
 * the newest DECISION_RING_CAP entries and never mutates the list it was given.
 */
export function appendDecision(list: readonly DecisionEntry[], entry: DecisionEntry): DecisionEntry[] {
  if (list.some(existing => existing.requestId === entry.requestId && existing.kind === entry.kind)) {
    return [...list]
  }
  const next = [...list, entry]
  return next.length > DECISION_RING_CAP ? next.slice(next.length - DECISION_RING_CAP) : next
}