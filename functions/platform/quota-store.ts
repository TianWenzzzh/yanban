/**
 * Database-backed daily compare quota. The platform injects a Supabase-shaped client at deploy
 * time; this module declares only the structural slice it uses, so it stays locally testable and
 * imports no platform module and no npm package. The unique (day, slot) constraint — not a
 * transaction — bounds successful claims to `limit` per UTC day.
 */

import type { QuotaClaim } from '../handler.ts'

/** A query settles to rows plus an error; a unique-key conflict is empty rows with no error. */
export type QuotaResult = {
  data: Array<Record<string, unknown>> | null
  error: { message?: string } | null
}

/** Chainable thenable query: the read, insertIfAbsent and delete shapes the quota store relies on. */
export type QuotaQuery = PromiseLike<QuotaResult> & {
  select(columns: string): QuotaQuery
  eq(key: string, value: unknown): QuotaQuery
  limit(count: number): QuotaQuery
  insertIfAbsent(row: Record<string, unknown>, options: { onConflict: string }): QuotaQuery
  delete(): QuotaQuery
}

/** Minimal structural view of the injected database client. */
export type QuotaDb = {
  from(table: string): QuotaQuery
}

export type QuotaStore = {
  listClaimed(day: string, limit: number): Promise<number[]>
  claim(day: string, slot: number): Promise<boolean>
  release(day: string, slot: number): Promise<void>
}

export async function claimDailyQuota(
  store: QuotaStore,
  day: string,
  limit = 60,
): Promise<QuotaClaim> {
  // Budget is `limit`, not a fixed 3: each attempt races for one distinct slot, so losing
  // `limit` races proves the table is full (deterministic under contention) while a fixed
  // budget could be exhausted by contention before the quota actually filled.
  for (let attempt = 0; attempt < limit; attempt += 1) {
    let claimedSlots: number[]
    try { claimedSlots = await store.listClaimed(day, limit) }
    catch { return { status: 'unavailable', slot: null } }
    const used = new Set(claimedSlots)
    const slot = Array.from({ length: limit }, (_, i) => i + 1).find(value => !used.has(value))
    if (!slot) return { status: 'exhausted', slot: null }
    let claimed: boolean
    try { claimed = await store.claim(day, slot) }
    catch { return { status: 'unavailable', slot: null } }
    if (claimed) return { status: 'claimed', slot }
  }
  // Every attempt lost a slot race. Distinguish "the quota itself is full" (429 exhausted)
  // from "the store could not settle us" (503 unavailable): one last look at the table.
  try {
    const again = await store.listClaimed(day, limit)
    if (new Set(again).size >= limit) return { status: 'exhausted', slot: null }
  } catch { /* store still unreachable → unavailable below */ }
  return { status: 'unavailable', slot: null }
}

/**
 * G5: reads today's remaining budget. A missing or corrupt baseline is `null` (unknown), never 0
 * and never the full limit — the same discipline the evidence gate applies to an unverifiable cell.
 */
export async function readQuotaRemaining(
  store: QuotaStore,
  day: string,
  limit = 60,
): Promise<number | null> {
  let slots: number[]
  try { slots = await store.listClaimed(day, limit) } catch { return null }
  if (!Array.isArray(slots)) return null
  const used = new Set<number>()
  for (const slot of slots) {
    if (typeof slot !== 'number' || !Number.isInteger(slot) || slot < 1 || slot > limit) return null
    used.add(slot)
  }
  return Math.max(0, limit - used.size)
}

/**
 * Adapts the injected client to the slot algorithm. A returned row means the slot was claimed;
 * empty rows mean a unique-key conflict (false). Any error or transport rejection throws, which
 * claimDailyQuota maps to `{ status: 'unavailable', slot: null }` — an error is never treated
 * as a conflict to retry past.
 */
export function createQuotaStore(db: QuotaDb): QuotaStore {
  return {
    async listClaimed(day, limit) {
      const result = await db.from('compare_quota').select('slot').eq('day', day).limit(limit)
      if (result.error) throw new Error('quota read failed')
      if (result.data === null) throw new Error('quota read returned no result')
      return result.data.map(row => row.slot as number)
    },
    async claim(day, slot) {
      const result = await db.from('compare_quota')
        .insertIfAbsent({ day, slot }, { onConflict: 'day,slot' }).select('id')
      if (result.error) throw new Error('quota write failed')
      if (result.data === null) throw new Error('quota claim returned no result')
      return result.data.length > 0
    },
    async release(day, slot) {
      const result = await db.from('compare_quota').delete().eq('day', day).eq('slot', slot)
      if (result.error) throw new Error('quota release failed')
    },
  }
}