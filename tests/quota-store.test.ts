import { describe, expect, it } from 'vitest'
import {
  createQuotaStore, type QuotaDb, type QuotaQuery, type QuotaResult,
} from '../functions/platform/quota-store'

type DbCall = {
  table: string
  mode: 'read' | 'insert' | 'delete'
  columns: string | null
  filters: Array<[string, unknown]>
  limit: number | null
  row: Record<string, unknown> | null
  onConflict: string | null
}

/**
 * Recording fake of the platform-injected database client. It settles every query with the
 * programmed result (or rejects with the programmed error) and records the chained call shape,
 * so the store's read/insert contract can be proven without a real backend.
 */
function fakeDb(settlement: QuotaResult | Error) {
  const calls: DbCall[] = []
  const promise: Promise<QuotaResult> = settlement instanceof Error
    ? Promise.reject(settlement)
    : Promise.resolve(settlement)
  const db: QuotaDb = {
    from(table: string) {
      const call: DbCall = {
        table, mode: 'read', columns: null, filters: [], limit: null, row: null, onConflict: null,
      }
      calls.push(call)
      const query: QuotaQuery = {
        select(columns: string) { call.columns = columns; return query },
        eq(key: string, value: unknown) { call.filters.push([key, value]); return query },
        limit(count: number) { call.limit = count; return query },
        insertIfAbsent(row: Record<string, unknown>, options: { onConflict: string }) {
          call.mode = 'insert'; call.row = row; call.onConflict = options.onConflict; return query
        },
        delete() { call.mode = 'delete'; return query },
        then: promise.then.bind(promise),
      }
      return query
    },
  }
  return { db, calls }
}

describe('createQuotaStore.claim', () => {
  it('inserts only {day,slot} into compare_quota with onConflict day,slot and returns true on a returned row', async () => {
    const { db, calls } = fakeDb({ data: [{ id: 'row-1' }], error: null })
    const store = createQuotaStore(db)
    expect(await store.claim('2026-11-07', 5)).toBe(true)
    expect(calls).toHaveLength(1)
    expect(calls[0].table).toBe('compare_quota')
    expect(calls[0].mode).toBe('insert')
    // id and claimed_at come from the SQL defaults; the code must never supply them.
    expect(calls[0].row).toEqual({ day: '2026-11-07', slot: 5 })
    expect(calls[0].onConflict).toBe('day,slot')
    expect(calls[0].columns).toBe('id')
  })

  it('returns false on a unique-key conflict (empty data, no error)', async () => {
    const { db } = fakeDb({ data: [], error: null })
    expect(await createQuotaStore(db).claim('2026-11-07', 5)).toBe(false)
  })

  it('throws when the insert carries an error — an error is not a conflict', async () => {
    const { db } = fakeDb({ data: null, error: { message: 'permission denied' } })
    await expect(createQuotaStore(db).claim('2026-11-07', 5)).rejects.toThrow()
  })

  it('throws when the insert transport rejects', async () => {
    const { db } = fakeDb(new Error('network down'))
    await expect(createQuotaStore(db).claim('2026-11-07', 5)).rejects.toThrow('network down')
  })

  it('does not treat a missing insert result without an error as a quota conflict', async () => {
    const { db } = fakeDb({ data: null, error: null })
    await expect(createQuotaStore(db).claim('2026-11-07', 5)).rejects.toThrow('quota claim returned no result')
  })
})

describe('createQuotaStore.listClaimed', () => {
  it('reads the slot column filtered by day and bounded by limit, extracting the slot numbers', async () => {
    const { db, calls } = fakeDb({ data: [{ slot: 1 }, { slot: 4 }], error: null })
    const store = createQuotaStore(db)
    expect(await store.listClaimed('2026-11-07', 60)).toEqual([1, 4])
    expect(calls).toHaveLength(1)
    expect(calls[0].table).toBe('compare_quota')
    expect(calls[0].mode).toBe('read')
    expect(calls[0].columns).toBe('slot')
    expect(calls[0].filters).toEqual([['day', '2026-11-07']])
    expect(calls[0].limit).toBe(60)
  })

  it('throws when the read carries an error', async () => {
    const { db } = fakeDb({ data: null, error: { message: 'boom' } })
    await expect(createQuotaStore(db).listClaimed('2026-11-07', 60)).rejects.toThrow()
  })

  it('throws when the read transport rejects', async () => {
    const { db } = fakeDb(new Error('read failed'))
    await expect(createQuotaStore(db).listClaimed('2026-11-07', 60)).rejects.toThrow('read failed')
  })

  it('does not convert a missing baseline without an error into an empty quota ledger', async () => {
    const { db } = fakeDb({ data: null, error: null })
    await expect(createQuotaStore(db).listClaimed('2026-11-07', 60)).rejects.toThrow('quota read returned no result')
  })
})

describe('createQuotaStore.release', () => {
  it('deletes the row filtered by day and slot and settles on a null error', async () => {
    const { db, calls } = fakeDb({ data: [], error: null })
    await createQuotaStore(db).release('2026-11-07', 5)
    expect(calls).toHaveLength(1)
    expect(calls[0].table).toBe('compare_quota')
    expect(calls[0].mode).toBe('delete')
    expect(calls[0].filters).toEqual([['day', '2026-11-07'], ['slot', 5]])
  })

  it('throws when the delete carries an error', async () => {
    const { db } = fakeDb({ data: null, error: { message: 'denied' } })
    await expect(createQuotaStore(db).release('2026-11-07', 5)).rejects.toThrow('quota release failed')
  })
})