/**
 * Deno tests for the database-backed quota store including slot release.
 * Ran for the first time on 2026-11-10 after Deno 2.9.2 was installed.
 */
import assert from 'node:assert/strict'
import {
  claimDailyQuota,
  createQuotaStore,
  type QuotaDb,
  type QuotaQuery,
  type QuotaResult,
} from './quota-store.ts'

/**
 * In-memory Supabase-shaped client with real unique (day,slot) semantics. Actions are deferred
 * until the query is awaited (matching the builder order in production): `delete().eq().eq()`
 * must delete using the filters supplied by `eq`, and a read must return the rows already stored.
 */
function memoryDb(): QuotaDb {
  const rows = new Map<string, Record<string, unknown>>()
  const keyOf = (day: string, slot: number) => `${day}:${slot}`

  function chain(): QuotaQuery {
    let day: string | null = null
    let slot: number | null = null
    let maxRows: number | null = null
    let pending: 'read' | 'insert' | 'delete' = 'read'
    let insertRow: Record<string, unknown> | null = null

    const settle = (): QuotaResult => {
      if (pending === 'insert' && insertRow) {
        const key = keyOf(String(insertRow.day), Number(insertRow.slot))
        if (rows.has(key)) return { data: [], error: null }
        rows.set(key, { ...insertRow })
        return { data: [{ id: `row-${key}` }], error: null }
      }
      if (pending === 'delete') {
        if (day !== null && slot !== null) rows.delete(keyOf(day, slot))
        return { data: [], error: null }
      }
      let matched = [...rows.values()]
      if (day !== null) matched = matched.filter(r => String(r.day) === day)
      if (slot !== null) matched = matched.filter(r => Number(r.slot) === slot)
      const data = matched.map(r => ({ slot: r.slot }))
      return { data: maxRows !== null ? data.slice(0, maxRows) : data, error: null }
    }

    const query: Partial<QuotaQuery> = {
      select: () => query as QuotaQuery,
      eq: (key: string, value: unknown) => {
        if (key === 'day') day = String(value)
        if (key === 'slot') slot = Number(value)
        return query as QuotaQuery
      },
      limit: (count: number) => { maxRows = count; return query as QuotaQuery },
      insertIfAbsent: (row: Record<string, unknown>) => {
        pending = 'insert'; insertRow = row; return query as QuotaQuery
      },
      delete: () => { pending = 'delete'; return query as QuotaQuery },
    }
    const thenable = query as QuotaQuery
    Object.assign(thenable, {
      then: (onFulfilled?: (v: QuotaResult) => unknown, onRejected?: (e: unknown) => unknown) =>
        Promise.resolve(settle()).then(onFulfilled, onRejected),
    })
    return thenable
  }

  return {
    from: (table: string) => {
      assert.equal(table, 'compare_quota')
      return chain()
    },
  }
}

Deno.test('concurrent claims beyond the limit: exactly limit claimed, rest exhausted', async () => {
  const store = createQuotaStore(memoryDb())
  const results = await Promise.all([
    claimDailyQuota(store, '2026-11-10', 2),
    claimDailyQuota(store, '2026-11-10', 2),
    claimDailyQuota(store, '2026-11-10', 2),
    claimDailyQuota(store, '2026-11-10', 2),
  ])
  const claimed = results.filter(r => r.status === 'claimed')
  assert.equal(claimed.length, 2)
  assert.equal(new Set(claimed.map(r => r.slot)).size, 2)
  assert.equal(results.filter(r => r.status === 'exhausted').length, 2)
})

Deno.test('release returns the slot so a later claim reuses it', async () => {
  const store = createQuotaStore(memoryDb())
  const first = await claimDailyQuota(store, '2026-11-10', 1)
  assert.deepEqual(first, { status: 'claimed', slot: 1 })
  await store.release('2026-11-10', 1)
  const second = await claimDailyQuota(store, '2026-11-10', 1)
  assert.deepEqual(second, { status: 'claimed', slot: 1 })
})
