import { MAX_SOURCE_STRIKES } from '../shared/contracts/source-errors.ts'

/** G5b: a source that keeps timing out is marked unavailable instead of being retried forever. */
export { MAX_SOURCE_STRIKES }

export type SourceStrikes = {
  /** Records one failed attempt (a timeout) for this source within the current request. */
  record(source: string): void
  strikesOf(source: string): number
  /** False once the cap is reached: the next attempt must not be made. */
  allow(source: string): boolean
  exhausted(source: string): boolean
}

/** Per-request registry. It is created fresh for every search, so no state crosses requests. */
export function createSourceStrikes(max: number = MAX_SOURCE_STRIKES): SourceStrikes {
  const counts = new Map<string, number>()
  const of = (source: string) => counts.get(source) ?? 0
  return {
    record(source) { counts.set(source, of(source) + 1) },
    strikesOf: of,
    allow(source) { return of(source) < max },
    exhausted(source) { return of(source) >= max },
  }
}