import type { HandlerDeps } from './handler.ts'
import { claimDailyQuota, type QuotaStore } from './platform/quota-store.ts'

/** The only quota dependency the compare route uses. */
export type Quota = HandlerDeps['quota']

/**
 * Local test/development quota: it always grants the slot and touches no database.
 * The online entry must never wire this — Task 12 supplies the database-backed slot.
 */
export const localUnlimitedQuota: Quota = {
  claim: () => Promise.resolve({ status: 'claimed', slot: 1 }),
  release: () => Promise.resolve(),
}

/** Wraps the database-backed daily slot algorithm as the compare route's quota dependency. */
export function createDailyQuota(store: QuotaStore): Quota {
  return {
    claim: (day, limit) => claimDailyQuota(store, day, limit),
    release: (day, slot) => store.release(day, slot),
  }
}
