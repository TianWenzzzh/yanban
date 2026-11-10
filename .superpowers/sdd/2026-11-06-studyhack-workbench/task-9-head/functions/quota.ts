import type { HandlerDeps } from './handler.ts'

/** The only quota dependency the compare route uses. */
export type Quota = HandlerDeps['quota']

/**
 * Local test/development quota: it always grants the slot and touches no database.
 * The online entry must never wire this — Task 12 supplies the database-backed slot.
 */
export const localUnlimitedQuota: Quota = {
  claim: () => Promise.resolve('claimed'),
}
