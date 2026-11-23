import { describe, expect, it } from 'vitest'
import { APP_VERSION } from '../functions/config'
import { createHandler } from '../functions/handler'
import { createDailyQuota, localUnlimitedQuota } from '../functions/quota'
import { createQuotaStore, readQuotaRemaining, type QuotaStore } from '../functions/platform/quota-store'
import { quotaRemainingText } from '../src/components/InspectorRail'

const DAY = '2026-11-14'
const LIMIT = 60

function storeWith(overrides: Partial<QuotaStore> = {}): QuotaStore {
  return {
    listClaimed: () => Promise.resolve([]),
    claim: () => Promise.resolve(true),
    release: () => Promise.resolve(),
    ...overrides,
  }
}

function healthHandler(quota?: NonNullable<Parameters<typeof createHandler>[0]>['quota']) {
  return createHandler({ now: () => new Date(`${DAY}T00:00:00Z`), quota })
}

const healthRequest = () => new Request('https://site.example/functions/v1/app/health')

describe('T04 G5 quota baseline: missing or corrupt means unknown, never zero', () => {
  it('reports the real remaining count from a healthy baseline', async () => {
    expect(await readQuotaRemaining(storeWith({ listClaimed: () => Promise.resolve([1, 2, 3]) }), DAY, LIMIT))
      .toBe(LIMIT - 3)
  })

  it('deduplicates repeated slots before counting', async () => {
    expect(await readQuotaRemaining(storeWith({ listClaimed: () => Promise.resolve([1, 1, 2]) }), DAY, LIMIT))
      .toBe(LIMIT - 2)
  })

  it('returns null when the baseline read fails', async () => {
    expect(await readQuotaRemaining(storeWith({
      listClaimed: () => Promise.reject(new Error('quota read failed')),
    }), DAY, LIMIT)).toBeNull()
  })

  it('returns null when the baseline rows are corrupt', async () => {
    for (const rows of [[1, 'x'], [0], [LIMIT + 1], [1.5], [null], [NaN]]) {
      expect(await readQuotaRemaining(storeWith({
        listClaimed: () => Promise.resolve(rows as number[]),
      }), DAY, LIMIT)).toBeNull()
    }
  })

  it('never reports a negative remaining count', async () => {
    const all = Array.from({ length: LIMIT }, (_, i) => i + 1)
    expect(await readQuotaRemaining(storeWith({ listClaimed: () => Promise.resolve(all) }), DAY, LIMIT)).toBe(0)
  })

  it('negative control: a corrupt baseline must not collapse to a full quota', async () => {
    // The mutation arm is `catch { return limit }` or a Number() coercion of bad rows: either would
    // report 60 remaining while the store is unreadable. Both assertions below fire in that case.
    const remaining = await readQuotaRemaining(storeWith({
      listClaimed: () => Promise.resolve(['bad'] as unknown as number[]),
    }), DAY, LIMIT)
    expect(remaining).toBeNull()
    expect(remaining).not.toBe(0)
    expect(remaining).not.toBe(LIMIT)
  })

  it('createDailyQuota passes the reading through and localUnlimitedQuota stays unknown', async () => {
    const quota = createDailyQuota(storeWith({ listClaimed: () => Promise.resolve([1]) }))
    expect(await quota.remaining?.(DAY, LIMIT)).toBe(LIMIT - 1)
    // No database behind the local development quota: its baseline is genuinely unknown.
    expect(await localUnlimitedQuota.remaining?.(DAY, LIMIT)).toBeNull()
  })

  it('createQuotaStore surfaces a read error instead of an empty baseline', async () => {
    const store = createQuotaStore({
      from: () => ({
        select: () => ({ eq: () => ({ limit: () => Promise.resolve({ data: null, error: { message: 'down' } }) }) }),
      }) as never,
    })
    expect(await readQuotaRemaining(store, DAY, LIMIT)).toBeNull()
  })
})

describe('T04 health exposes the reading without inventing one', () => {
  it('reports null when no quota dependency is wired', async () => {
    const body = await (await healthHandler()(healthRequest())).json()
    expect(body.quotaRemaining).toBeNull()
  })

  it('reports null when the quota cannot read its baseline', async () => {
    const body = await (await healthHandler({
      claim: () => Promise.resolve({ status: 'claimed', slot: 1 }),
      release: () => Promise.resolve(),
      remaining: () => Promise.resolve(null),
    })(healthRequest())).json()
    expect(body.quotaRemaining).toBeNull()
  })

  it('reports null when the reading itself throws', async () => {
    const body = await (await healthHandler({
      claim: () => Promise.resolve({ status: 'claimed', slot: 1 }),
      release: () => Promise.resolve(),
      remaining: () => Promise.reject(new Error('boom')),
    })(healthRequest())).json()
    expect(body.quotaRemaining).toBeNull()
  })

  it('reports the number when the baseline is readable', async () => {
    const body = await (await healthHandler({
      claim: () => Promise.resolve({ status: 'claimed', slot: 1 }),
      release: () => Promise.resolve(),
      remaining: () => Promise.resolve(57),
    })(healthRequest())).json()
    expect(body.quotaRemaining).toBe(57)
  })

  it('keeps the rest of the health contract unchanged', async () => {
    const body = await (await healthHandler()(healthRequest())).json()
    expect(body).toMatchObject({ ok: true, version: APP_VERSION, search: 'not_configured', compare: 'not_configured', compareKey: 'missing' })
  })
})

describe('T04 UI wording: unknown is spelled out, never rendered as 0 or as the limit', () => {
  it('says 今日剩余未知 when the reading is null', () => {
    const text = quotaRemainingText(null, LIMIT)
    expect(text).toContain('今日剩余未知')
    expect(text).toContain(`每日上限 ${LIMIT} 次`)
    expect(text).not.toContain('今日剩余 0')
    expect(text).not.toContain(`今日剩余 ${LIMIT}`)
  })

  it('says the real number when the reading is known, including a genuine zero', () => {
    expect(quotaRemainingText(0, LIMIT)).toContain('今日剩余 0 次')
    expect(quotaRemainingText(57, LIMIT)).toContain('今日剩余 57 次')
    expect(quotaRemainingText(57, LIMIT)).not.toContain('未知')
  })

  it('negative control: the null branch must not fall through to the numeric branch', () => {
    expect(quotaRemainingText(null, LIMIT)).not.toBe(quotaRemainingText(0, LIMIT))
  })
})