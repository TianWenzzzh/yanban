/**
 * Deno tests for the database-backed quota store including slot release.
 * STATUS: 待运行 — Deno is not installed as of 2026-11-10; run with
 * `deno test functions/platform/quota-store.test.ts` once ready.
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
 * In-memory Supabase-shaped client with real unique (day,slot) semantics: rows live in a Map,
 * an insert of an existing key returns empty data (conflict), delete removes the row.
 */
function memoryDb(): QuotaDb {
  const rows = new Map<string, Record<string, unknown>>()
  const keyOf = (day: string, slot: number) => `${day}:${slot}`

  function chain(day: string | null, slot: number | null, mode: 'read' | 'insert' | 'delete'): QuotaQuery {
    const query: Partial<QuotaQuery> = {
      select: () => query as QuotaQuery,
      eq: (key: string, value: unknown) => {
        if (key === 'day') day = String(value)
        if (key === 'slot') slot = Number(value)
        return query as QuotaQuery
      },
      limit: () => query as QuotaQuery,
      insertIfAbsent: (row: Record<string, unknown>) => {
        const key = keyOf(String(row.day), Number(row.slot))
        const data = rows.has(key) ? [] : [{ id: `row-${key}` }]
        if (!rows.has(key)) rows.set(key, { ...row })
        const promise = Promise.resolve({ data, error: null } satisfies QuotaResult)
        return Object.assign(query, { then: promise.then.bind(promise) }) as QuotaQuery
      },
      delete: () => {
        const key = keyOf(String(day), Number(slot))
        rows.delete(key)
        const promise = Promise.resolve({ data: [], error: null } satisfies QuotaResult)
        return Object.assign(query, { then: promise.then.bind(promise) }) as QuotaQuery
      },
    }
    if (mode === 'read') {
      const promise = Promise.resolve({ data: [], error: null } satisfies QuotaResult)
      Object.assign(query, { then: promise.then.bind(promise) })
    }
    return query as QuotaQuery
  }

  return {
    from: (table: string) => {
      assert.equal(table, 'compare_quota')
      return chain(null, null, 'read')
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
