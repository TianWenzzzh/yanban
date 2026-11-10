import { describe, expect, it } from 'vitest'
import { DatabaseSync } from 'node:sqlite'
import { claimDailyQuota, createQuotaStore, type QuotaDb } from '../functions/platform/quota-store'

/**
 * CRIT-03 V1/V3/V4: the algorithm is only as safe as the (day, slot) unique constraint beneath it.
 * These tests run the real claimDailyQuota against a real SQLite UNIQUE constraint — a fake
 * client cannot fail the same way a real one does, so the constraint must be real.
 */

function sqliteQuotaDb(db: DatabaseSync): QuotaDb {
  db.exec('CREATE TABLE IF NOT EXISTS compare_quota (id INTEGER PRIMARY KEY AUTOINCREMENT, day TEXT NOT NULL, slot INTEGER NOT NULL, UNIQUE(day, slot))')
  type Query = ReturnType<QuotaDb['from']>
  return {
    from(table) {
      if (table !== 'compare_quota') throw new Error(`unexpected table ${table}`)
      let op: 'select' | 'insert' | 'delete' = 'select'
      let row: Record<string, unknown> = {}
      const wheres: Array<[string, string | number]> = []
      let cols = '*'
      let lim: number | null = null
      const query = {
        select(c: string) { cols = c; return query },
        eq(k: string, v: unknown) { wheres.push([k, v as string | number]); return query },
        limit(n: number) { lim = n; return query },
        insertIfAbsent(r: Record<string, unknown>) { op = 'insert'; row = r; return query },
        delete() { op = 'delete'; return query },
        then(resolve: (value: unknown) => void, reject?: (reason: unknown) => void) {
          try {
            if (op === 'insert') {
              const info = db.prepare('INSERT INTO compare_quota (day, slot) VALUES (?, ?) ON CONFLICT(day, slot) DO NOTHING')
                .run(row.day as string, row.slot as number)
              resolve({ data: info.changes > 0 ? [{ id: Number(info.lastInsertRowid) }] : [], error: null })
            } else if (op === 'delete') {
              db.prepare(`DELETE FROM compare_quota WHERE ${wheres.map(([k]) => `${k} = ?`).join(' AND ')}`)
                .run(...wheres.map(([, v]) => v))
              resolve({ data: [], error: null })
            } else {
              let sql = `SELECT ${cols} FROM compare_quota WHERE ${wheres.map(([k]) => `${k} = ?`).join(' AND ')}`
              if (lim !== null) sql += ` LIMIT ${lim}`
              resolve({ data: db.prepare(sql).all(...wheres.map(([, v]) => v)), error: null })
            }
          } catch (error) {
            if (reject) reject(error)
          }
        },
      }
      return query as unknown as Query
    },
  }
}

describe('CRIT-03 concurrency against a real UNIQUE(day,slot) constraint', () => {
  it('V1: two concurrent claims racing for one slot leave exactly one row', async () => {
    const db = new DatabaseSync(':memory:')
    const store = createQuotaStore(sqliteQuotaDb(db))
    const results = await Promise.all([
      store.claim('2026-11-11', 1),
      store.claim('2026-11-11', 1),
    ])
    expect(results.filter(Boolean)).toHaveLength(1)
    const rows = db.prepare('SELECT COUNT(*) AS n FROM compare_quota').get() as { n: number }
    expect(Number(rows.n)).toBe(1)
  })

  it('V3: limit=3 with 10 concurrent claims yields exactly 3 successes on distinct slots', async () => {
    const db = new DatabaseSync(':memory:')
    const store = createQuotaStore(sqliteQuotaDb(db))
    const claims = await Promise.all(
      Array.from({ length: 10 }, () => claimDailyQuota(store, '2026-11-11', 3)),
    )
    const claimed = claims.filter(claim => claim.status === 'claimed')
    const exhausted = claims.filter(claim => claim.status === 'exhausted')
    expect(claimed).toHaveLength(3)
    expect(exhausted).toHaveLength(7)
    const slots = new Set(claimed.map(claim => claim.slot))
    expect(slots.size).toBe(3)
    const rows = db.prepare('SELECT COUNT(*) AS n FROM compare_quota').get() as { n: number }
    expect(Number(rows.n)).toBe(3)
  })

  it('V4: persistent conflict stops at exactly 3 attempts, never a 4th', async () => {
    let attempts = 0
    const store = {
      listClaimed: () => Promise.resolve<number[]>([]),
      claim: () => { attempts += 1; return Promise.resolve(false) },
      release: () => Promise.resolve(),
    }
    const result = await claimDailyQuota(store, '2026-11-11', 3)
    expect(result.status).toBe('unavailable')
    expect(attempts).toBe(3)
  })

  it('V2: database failure maps to unavailable, never a silent empty success', async () => {
    const store = {
      listClaimed: () => Promise.reject(new Error('connection refused')),
      claim: () => Promise.resolve(true),
      release: () => Promise.resolve(),
    }
    const result = await claimDailyQuota(store, '2026-11-11', 3)
    expect(result.status).toBe('unavailable')
    expect(result.slot).toBeNull()
  })
})
