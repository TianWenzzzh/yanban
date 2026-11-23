import { COMPARE_MERGE_WINDOW_MS, MAX_COMPARE_PAPERS, MIN_COMPARE_PAPERS } from '../shared/config/limits.ts'
import type { Paper } from './paper.ts'

export { COMPARE_MERGE_WINDOW_MS, MAX_COMPARE_PAPERS, MIN_COMPARE_PAPERS }

export type CandidateDropReason = 'empty_abstract' | 'duplicate' | 'over_limit' | 'retracted'
export type CandidateDrop = { key: string; reason: CandidateDropReason }
export type CandidateBatch = { papers: Paper[]; dropped: CandidateDrop[] }

/**
 * G2 fast path: a deterministic filter runs before any model call, so a paper that cannot carry
 * evidence never spends context. Order is the caller's order; the first occurrence of an identity
 * wins, and the overflow is reported rather than silently truncated.
 */
export function filterCompareCandidates(papers: Paper[]): CandidateBatch {
  const kept: Paper[] = []
  const dropped: CandidateDrop[] = []
  const seenKeys = new Set<string>()
  const seenIds = new Set<string>()
  for (const paper of papers) {
    if (paper.retracted === true) {
      dropped.push({ key: paper.key, reason: 'retracted' })
      continue
    }
    if (paper.abstract.trim() === '') {
      dropped.push({ key: paper.key, reason: 'empty_abstract' })
      continue
    }
    if (seenKeys.has(paper.key) || seenIds.has(paper.id)) {
      dropped.push({ key: paper.key, reason: 'duplicate' })
      continue
    }
    if (kept.length >= MAX_COMPARE_PAPERS) {
      dropped.push({ key: paper.key, reason: 'over_limit' })
      continue
    }
    seenKeys.add(paper.key)
    seenIds.add(paper.id)
    kept.push(paper)
  }
  return { papers: kept, dropped }
}

export type TimerHandle = ReturnType<typeof setTimeout>
export type BatcherTimers = {
  setTimer(callback: () => void, ms: number): TimerHandle
  clearTimer(handle: TimerHandle): void
}

const realTimers: BatcherTimers = {
  setTimer: (callback, ms) => setTimeout(callback, ms),
  clearTimer: handle => clearTimeout(handle),
}

export type CompareBatcher = {
  /** Records the latest candidate set; returns what the filter dropped from this offer. */
  offer(papers: Paper[]): CandidateDrop[]
  /** Emits the pending batch now, if any. */
  flush(): void
  /** Drops the pending batch and disarms the window. */
  cancel(): void
}

/**
 * G2 batching: the first offer arms one merge window and every later offer inside it replaces the
 * payload, so a burst of selection changes or repeated submits produces exactly one request. The
 * window is leading-edge armed / trailing-edge emitted; `windowMs = 0` disables merging.
 */
export function createCompareBatcher(
  emit: (papers: Paper[]) => void,
  windowMs: number = COMPARE_MERGE_WINDOW_MS,
  timers: BatcherTimers = realTimers,
): CompareBatcher {
  let pending: Paper[] | null = null
  let armed: TimerHandle | null = null
  const settle = () => {
    armed = null
    const batch = pending
    pending = null
    if (batch !== null) emit(batch)
  }
  return {
    offer(papers) {
      const filtered = filterCompareCandidates(papers)
      pending = filtered.papers
      if (armed === null) armed = timers.setTimer(settle, windowMs)
      return filtered.dropped
    },
    flush() {
      if (armed !== null) { timers.clearTimer(armed); armed = null }
      settle()
    },
    cancel() {
      if (armed !== null) { timers.clearTimer(armed); armed = null }
      pending = null
    },
  }
}