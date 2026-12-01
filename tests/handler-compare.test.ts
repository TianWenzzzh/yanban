import { describe, expect, it, vi } from 'vitest'
import { APP_VERSION, DAILY_COMPARE_LIMIT } from '../functions/config'
import { createHandler, type HandlerDeps, type QuotaStatus } from '../functions/handler'
import { createDailyQuota, localUnlimitedQuota, type Quota } from '../functions/quota'
import {
  chunkedCompareRequest, compareBodyOfByteLength, compareBodyWith, compareChunksOfByteLength,
  compareRequest, failingBodyCompareRequest, validCompareBody,
} from './compare-fixtures'

const REQUEST_ID = '7f2c2375-2e7e-4f0c-a43f-c30f6f3c816f'
const MATRIX_RESULT = { requestId: REQUEST_ID, matrix: { columns: [], rows: [], filled: 0, total: 0, unknown: 0 } }

/** Builds a quota dependency with the new claim-result shape and a release mock. */
function quotaMock(claimResult: QuotaStatus = 'claimed') {
  const claim = vi.fn().mockResolvedValue(
    claimResult === 'claimed' ? { status: claimResult, slot: 1 } : { status: claimResult, slot: null },
  )
  const release = vi.fn().mockResolvedValue(undefined)
  return { claim, release, quota: { claim, release } }
}

function providerDeps(claimResult: QuotaStatus = 'claimed') {
  const compare = vi.fn().mockResolvedValue(MATRIX_RESULT)
  const { claim, release, quota } = quotaMock(claimResult)
  const now = vi.fn(() => new Date('2026-11-06T23:59:30Z'))
  return { compare, claim, release, now, deps: { compare, quota, now } }
}

async function jsonOf(response: Response) {
  return await response.json() as Record<string, unknown>
}

/**
 * Runs `work` while listening for process-level unhandled rejections, then gives Node one macrotask
 * to report any rejection that had no handler. The listener is always removed again.
 */
async function collectUnhandledRejections(work: () => Promise<void>): Promise<unknown[]> {
  const observed: unknown[] = []
  const listener = (reason: unknown) => { observed.push(reason) }
  process.on('unhandledRejection', listener)
  try {
    await work()
    await new Promise(resolve => setTimeout(resolve, 20))
  } finally {
    process.off('unhandledRejection', listener)
  }
  return observed
}

describe('compare billing boundary', () => {
  it('does not call the model when quota is unavailable', async () => {
    const compare = vi.fn()
    const { quota } = quotaMock('unavailable')
    const handler = createHandler({ compare, quota })
    const response = await handler(compareRequest())
    expect(response.status).toBe(503)
    expect(compare).not.toHaveBeenCalled()
  })

  it('rejects an oversized body before quota or model', async () => {
    const compare = vi.fn()
    const { claim, quota } = quotaMock()
    const handler = createHandler({ compare, quota })
    const response = await handler(compareRequest(new Uint8Array(65 * 1024)))
    expect(response.status).toBe(413)
    expect(claim).not.toHaveBeenCalled()
    expect(compare).not.toHaveBeenCalled()
  })

  it('does not call the model when the daily quota is exhausted', async () => {
    const { compare, claim, deps } = providerDeps('exhausted')
    const response = await createHandler(deps)(compareRequest())
    expect(response.status).toBe(429)
    expect(await jsonOf(response)).toEqual({ error: 'quota_exhausted' })
    expect(claim).toHaveBeenCalledTimes(1)
    expect(compare).not.toHaveBeenCalled()
  })

  it('fails closed when the quota claim itself throws', async () => {
    const compare = vi.fn()
    const claim = vi.fn().mockRejectedValue(new Error('database is unreachable'))
    const release = vi.fn()
    const handler = createHandler({
      compare, quota: { claim, release }, now: () => new Date('2026-11-06T00:00:00Z'),
    })
    const response = await handler(compareRequest())
    expect(response.status).toBe(503)
    expect(await jsonOf(response)).toEqual({ error: 'quota_unavailable' })
    expect(compare).not.toHaveBeenCalled()
  })

  it('answers a route whose dependency is missing with service_not_configured and never claims a slot', async () => {
    const { claim, quota } = quotaMock()
    const compare = vi.fn().mockResolvedValue(MATRIX_RESULT)
    const withoutQuota = createHandler({ compare, now: () => new Date('2026-11-06T00:00:00Z') })
    const withoutCompare = createHandler({ quota, now: () => new Date('2026-11-06T00:00:00Z') })

    const first = await withoutQuota(compareRequest())
    const second = await withoutCompare(compareRequest())
    expect(first.status).toBe(503)
    expect(second.status).toBe(503)
    expect(await jsonOf(first)).toEqual({ error: 'service_not_configured' })
    expect(await jsonOf(second)).toEqual({ error: 'service_not_configured' })
    expect(claim).not.toHaveBeenCalled()
    expect(compare).not.toHaveBeenCalled()
  })
})

describe('failed-attempt daily budget', () => {
  it('bounds total model calls across failing requests by the daily claim limit', async () => {
    const slots = new Set<number>()
    const quota = createDailyQuota({
      listClaimed: async () => [...slots],
      claim: async (_day, slot) => { if (slots.has(slot)) return false; slots.add(slot); return true },
      release: async (_day, slot) => { slots.delete(slot) },
    })
    const compare = vi.fn().mockRejectedValue(new Error('upstream_timeout'))
    const handler = createHandler({
      compare, quota, dailyCompareLimit: 2, rateLimitRpm: 1000,
      now: () => new Date('2026-11-30T00:00:00Z'),
    })
    for (let i = 0; i < 5; i += 1) await handler(compareRequest())
    expect(compare).toHaveBeenCalledTimes(2)
    expect(slots.size).toBe(2)
  })
})

describe('health dependency visibility (characterization)', () => {
  // Pins today's `deps.compare && deps.quota` arm from both sides; passes against task-7-head,
  // so it is coverage for a mutation to either half of the condition, not a behavior fix.
  const healthRequest = () => new Request('https://site.example/functions/v1/app/health')

  it('reports compare as not_configured when only compare or only quota is wired', async () => {
    const compare = vi.fn().mockResolvedValue(MATRIX_RESULT)
    const { quota } = quotaMock()
    const withoutQuota = await createHandler({ compare })(healthRequest())
    const withoutCompare = await createHandler({ quota })(healthRequest())
    expect(withoutQuota.status).toBe(200)
    expect(withoutCompare.status).toBe(200)
    expect(await jsonOf(withoutQuota)).toEqual({
      ok: true, version: APP_VERSION, search: 'not_configured', compare: 'not_configured', compareKey: 'missing', quotaRemaining: null,
    })
    expect(await jsonOf(withoutCompare)).toEqual({
      ok: true, version: APP_VERSION, search: 'not_configured', compare: 'not_configured', compareKey: 'missing', quotaRemaining: null,
    })
    expect(quota.claim).not.toHaveBeenCalled()
    expect(compare).not.toHaveBeenCalled()
  })

  it('reports compare as configured only when both compare and quota are wired', async () => {
    const compare = vi.fn().mockResolvedValue(MATRIX_RESULT)
    const { quota } = quotaMock()
    const response = await createHandler({ compare, quota })(healthRequest())
    expect(await jsonOf(response)).toEqual({
      ok: true, version: APP_VERSION, search: 'not_configured', compare: 'configured', compareKey: 'missing', quotaRemaining: null,
    })
  })
})

describe('compare body limit', () => {
  it('cancels a chunked body as soon as it passes 64 KiB', async () => {
    const { compare, claim, deps } = providerDeps()
    const source = chunkedCompareRequest([...compareChunksOfByteLength(64 * 1024, 16), 'z'])
    const response = await createHandler(deps)(source.request)
    expect(response.status).toBe(413)
    expect(await jsonOf(response)).toEqual({ error: 'payload_too_large' })
    expect(source.cancelled()).toBe(1)
    expect(claim).not.toHaveBeenCalled()
    expect(compare).not.toHaveBeenCalled()
  })

  it('accepts exactly 65536 bytes at the inclusive limit', async () => {
    const { claim, deps } = providerDeps()
    const source = chunkedCompareRequest(compareChunksOfByteLength(64 * 1024, 16))
    const response = await createHandler(deps)(source.request)
    expect(response.status).toBe(400)          // the size gate passed; the payload is not JSON
    expect(await jsonOf(response)).toEqual({ error: 'invalid_input' })
    expect(source.cancelled()).toBe(0)
    expect(claim).not.toHaveBeenCalled()
  })

  it('counts UTF-8 bytes rather than characters', async () => {
    const { compare, claim, deps } = providerDeps()
    // 22100 characters stay below 65536 but encode to over 66000 bytes: a character check would pass it.
    const body = compareBodyWith({
      papers: [
        { id: 'p1', title: 'ReAct', abstract: '论'.repeat(22100) },
        { id: 'p2', title: 'Reflexion', abstract: 'We present Reflexion.' },
      ],
    })
    expect(body.length).toBeLessThan(64 * 1024)
    expect(new TextEncoder().encode(body).length).toBeGreaterThan(64 * 1024)
    const response = await createHandler(deps)(compareRequest(body))
    expect(response.status).toBe(413)
    expect(claim).not.toHaveBeenCalled()
    expect(compare).not.toHaveBeenCalled()
  })

  it('rejects an oversized invalid payload with 413, proving the limit runs before validation', async () => {
    const { compare, claim, deps } = providerDeps()
    const body = compareBodyWith({
      requestId: 'not-a-uuid',
      papers: [
        { id: 'p1', title: 'ReAct', abstract: 'x'.repeat(33000) },
        { id: 'p2', title: 'Reflexion', abstract: 'y'.repeat(33000) },
      ],
    })
    expect(new TextEncoder().encode(body).length).toBeGreaterThan(64 * 1024)
    const response = await createHandler(deps)(compareRequest(body))
    expect(response.status).toBe(413)
    expect(claim).not.toHaveBeenCalled()
    expect(compare).not.toHaveBeenCalled()
  })

  it('rejects an absent body, undecodable UTF-8 and truncated JSON before quota', async () => {
    const { compare, claim, deps } = providerDeps()
    const handler = createHandler(deps)
    const cases = [
      new Request('https://site.example/functions/v1/app/compare', { method: 'POST' }),
      compareRequest(new Uint8Array([0xff, 0xfe, 0x00, 0x01])),
      compareRequest('{"requestId":'),
    ]
    for (const request of cases) {
      const response = await handler(request)
      expect(response.status).toBe(400)
      expect(await jsonOf(response)).toEqual({ error: 'invalid_input' })
    }
    expect(claim).not.toHaveBeenCalled()
    expect(compare).not.toHaveBeenCalled()
  })

  it('answers a body stream that fails mid-upload with invalid_input and no internals', async () => {
    const { compare, claim, deps } = providerDeps()
    const secret = 'sk-live-9f3a2b7c'
    const address = '10.24.30.71:8443'
    const request = failingBodyCompareRequest(`socket hang up towards ${address} (${secret})`)
    let status = 0
    let text = ''
    const observed = await collectUnhandledRejections(async () => {
      const response = await createHandler(deps)(request)
      status = response.status
      text = await response.text()
    })
    expect(observed).toEqual([])
    expect(status).toBe(400)
    expect(JSON.parse(text)).toEqual({ error: 'invalid_input' })
    expect(text).not.toContain(secret)
    expect(text).not.toContain(address)
    expect(text).not.toContain('socket hang up')
    expect(claim).not.toHaveBeenCalled()
    expect(compare).not.toHaveBeenCalled()
  })

  it('pads a valid contract body and keeps it inside the limit', async () => {
    const { compare, deps } = providerDeps()
    const response = await createHandler(deps)(compareRequest(compareBodyOfByteLength(4096)))
    expect(response.status).toBe(200)
    expect(compare).toHaveBeenCalledTimes(1)
  })
})

describe('compare input contract', () => {
  const sixColumns = Array.from({ length: 6 }, (_unused, index) => ({ key: `c${index}`, label: `列${index}` }))

  it.each<[string, string]>([
    ['non-uuid requestId', compareBodyWith({ requestId: 'not-a-uuid' })],
    ['empty requestId', compareBodyWith({ requestId: '' })],
    ['short requestId', compareBodyWith({ requestId: '7f2c2375-2e7e-4f0c-a43f-c30f6f3c816' })],
    ['missing papers', compareBodyWith({ papers: undefined })],
    ['one paper', compareBodyWith({ papers: [{ id: 'p1', title: 'ReAct', abstract: 'We present ReAct.' }] })],
    ['five papers', compareBodyWith({ papers: Array.from({ length: 5 }, (_u, i) => ({ id: `p${i}`, title: `T${i}`, abstract: 'We present it.' })) })],
    ['empty title', compareBodyWith({ papers: [{ id: 'p1', title: '  ', abstract: 'We present ReAct.' }, { id: 'p2', title: 'Reflexion', abstract: 'x' }] })],
    ['empty abstract', compareBodyWith({ papers: [{ id: 'p1', title: 'ReAct', abstract: '' }, { id: 'p2', title: 'Reflexion', abstract: 'x' }] })],
    ['abstract over 6000 characters', compareBodyWith({ papers: [{ id: 'p1', title: 'ReAct', abstract: 'a'.repeat(6001) }, { id: 'p2', title: 'Reflexion', abstract: 'b' }] })],
    ['title over 500 characters', compareBodyWith({ papers: [{ id: 'p1', title: 't'.repeat(501), abstract: 'a' }, { id: 'p2', title: 'Reflexion', abstract: 'b' }] })],
    ['missing paper id', compareBodyWith({ papers: [{ title: 'ReAct', abstract: 'a' }, { id: 'p2', title: 'Reflexion', abstract: 'b' }] })],
    ['non-string abstract', compareBodyWith({ papers: [{ id: 'p1', title: 'ReAct', abstract: 7 }, { id: 'p2', title: 'Reflexion', abstract: 'b' }] })],
    ['paper id over 120 characters', compareBodyWith({ papers: [{ id: 'i'.repeat(121), title: 'ReAct', abstract: 'a' }, { id: 'p2', title: 'Reflexion', abstract: 'b' }] })],
    ['no columns', compareBodyWith({ columns: [] })],
    ['seven columns', compareBodyWith({ columns: [...sixColumns, { key: 'c6', label: '列6' }] })],
    ['duplicate column keys', compareBodyWith({ columns: [{ key: 'method', label: '方法' }, { key: 'method', label: '重复' }] })],
    ['label over 40 characters', compareBodyWith({ columns: [{ key: 'method', label: '标'.repeat(41) }] })],
    ['missing column key', compareBodyWith({ columns: [{ label: '方法' }] })],
    ['array payload', '[]'],
    ['scalar payload', '"compare me"'],
    ['null payload', 'null'],
  ])('rejects %s with 400 before reading quota', async (_name, body) => {
    const { compare, claim, deps } = providerDeps()
    const response = await createHandler(deps)(compareRequest(body))
    expect(response.status).toBe(400)
    expect(await jsonOf(response)).toEqual({ error: 'invalid_input' })
    expect(claim).not.toHaveBeenCalled()
    expect(compare).not.toHaveBeenCalled()
  })

  it.each<[string, string]>([
    ['two papers', validCompareBody],
    ['four papers', compareBodyWith({ papers: Array.from({ length: 4 }, (_u, i) => ({ id: `p${i}`, title: `Title ${i}`, abstract: `We present ${i}.` })) })],
    ['abstract of exactly 6000 characters', compareBodyWith({ papers: [{ id: 'p1', title: 'ReAct', abstract: 'a'.repeat(6000) }, { id: 'p2', title: 'Reflexion', abstract: 'b' }] })],
    ['title of exactly 500 characters', compareBodyWith({ papers: [{ id: 'p1', title: 't'.repeat(500), abstract: 'a' }, { id: 'p2', title: 'Reflexion', abstract: 'b' }] })],
    ['four default plus two custom columns', compareBodyWith({ columns: sixColumns })],
    ['label of exactly 40 characters', compareBodyWith({ columns: [{ key: 'method', label: '标'.repeat(40) }] })],
    ['paper id of exactly 120 characters', compareBodyWith({ papers: [{ id: 'i'.repeat(120), title: 'ReAct', abstract: 'a' }, { id: 'p2', title: 'Reflexion', abstract: 'b' }] })],
    ['uppercase uuid requestId', compareBodyWith({ requestId: REQUEST_ID.toUpperCase() })],
  ])('accepts the upper bound of %s and reaches quota', async (_name, body) => {
    const { compare, claim, deps } = providerDeps()
    const response = await createHandler(deps)(compareRequest(body))
    expect(response.status).toBe(200)
    expect(claim).toHaveBeenCalledTimes(1)
    expect(compare).toHaveBeenCalledTimes(1)
  })

  it('trims paper fields before validating them', async () => {
    const { deps } = providerDeps()
    const response = await createHandler(deps)(compareRequest(compareBodyWith({
      papers: [
        { id: ' p1 ', title: ' ReAct ', abstract: '  We present ReAct.  ' },
        { id: 'p2', title: 'Reflexion', abstract: 'We present Reflexion.' },
      ],
    })))
    expect(response.status).toBe(200)
    expect(deps.compare.mock.calls[0][0]).toMatchObject({
      papers: [
        { id: 'p1', title: 'ReAct', abstract: 'We present ReAct.' },
        { id: 'p2', title: 'Reflexion', abstract: 'We present Reflexion.' },
      ],
    })
  })
})

describe('compare quota slot and response', () => {
  it('claims the UTC day with the server-side daily limit', async () => {
    const { compare, claim, deps } = providerDeps()
    const response = await createHandler(deps)(compareRequest(
      compareBodyWith({ limit: 100000, day: '1970-01-01', model: 'glm-4.6' }),
    ))
    expect(DAILY_COMPARE_LIMIT).toBe(60)
    expect(response.status).toBe(200)
    expect(claim).toHaveBeenCalledWith('2026-11-06', 60)
    expect(compare).toHaveBeenCalledTimes(1)
  })

  it('returns the validated provider result unchanged', async () => {
    const { deps } = providerDeps()
    const response = await createHandler(deps)(compareRequest())
    expect(response.status).toBe(200)
    expect(response.headers.get('content-type')).toBe('application/json; charset=utf-8')
    expect(await jsonOf(response)).toEqual({ ...MATRIX_RESULT, verify: 'skipped' })
  })

  it('returns the authoritative remaining quota after a successful compare', async () => {
    const { deps } = providerDeps()
    const remaining = vi.fn().mockResolvedValue(59)
    const response = await createHandler({ ...deps, quota: { ...deps.quota, remaining } })(compareRequest())
    expect(response.status).toBe(200)
    expect(await jsonOf(response)).toEqual({ ...MATRIX_RESULT, verify: 'skipped', quotaRemaining: 59 })
    expect(remaining).toHaveBeenCalledWith('2026-11-06', DAILY_COMPARE_LIMIT)
  })

  it('keeps a successful compare and reports unknown quota when the remaining read fails', async () => {
    const { deps } = providerDeps()
    const remaining = vi.fn().mockRejectedValue(new Error('database unavailable'))
    const response = await createHandler({ ...deps, quota: { ...deps.quota, remaining } })(compareRequest())
    expect(response.status).toBe(200)
    expect(await jsonOf(response)).toEqual({ ...MATRIX_RESULT, verify: 'skipped', quotaRemaining: null })
  })

  it.each([
    ['service_not_configured', 503],
    ['quota_exhausted', 429],
    ['quota_unavailable', 503],
    ['llm_invalid_output', 503],
    ['internal_error', 500],
  ])('maps a permanent provider %s failure to %i without retrying', async (code, status) => {
    const compare = vi.fn().mockRejectedValue(new Error(code))
    const { claim, release, quota } = quotaMock()
    const response = await createHandler({
      compare, quota, now: () => new Date('2026-11-06T00:00:00Z'),
    })(compareRequest())
    expect(response.status).toBe(status)
    expect(await jsonOf(response)).toEqual({ error: code })
    expect(claim).toHaveBeenCalledTimes(1)
    // Failed attempts keep their slot so the daily claim limit bounds total paid attempts.
    expect(release).not.toHaveBeenCalled()
  })

  it('hides unknown provider failures behind internal_error without leaking internals', async () => {
    const compare = vi.fn().mockRejectedValue(new Error('upstream said: GLM_API_KEY invalid for 论文'))
    const { quota } = quotaMock()
    const response = await createHandler({
      compare, quota, now: () => new Date('2026-11-06T00:00:00Z'),
    })(compareRequest())
    expect(response.status).toBe(500)
    expect(await jsonOf(response)).toEqual({ error: 'internal_error' })
  })

  it('never replays a failed provider call', async () => {
    const compare = vi.fn().mockRejectedValue(new Error('llm_invalid_output'))
    const { claim, quota } = quotaMock()
    const handler = createHandler({ compare, quota, now: () => new Date('2026-11-06T00:00:00Z') })
    await handler(compareRequest())
    await handler(compareRequest())
    expect(claim).toHaveBeenCalledTimes(2)
    expect(compare).toHaveBeenCalledTimes(2)
  })

  it('still returns the failure code when slot release itself fails', async () => {
    const compare = vi.fn().mockRejectedValue(new Error('llm_invalid_output'))
    const claim = vi.fn().mockResolvedValue({ status: 'claimed', slot: 1 })
    const release = vi.fn().mockRejectedValue(new Error('release failed'))
    const response = await createHandler({
      compare, quota: { claim, release }, now: () => new Date('2026-11-06T00:00:00Z'),
    })(compareRequest())
    expect(response.status).toBe(503)
    expect(await jsonOf(response)).toEqual({ error: 'llm_invalid_output' })
  })

  it('passes the validated contract to the provider without raw extras', async () => {
    const { compare, deps } = providerDeps()
    await createHandler(deps)(compareRequest(compareBodyWith({ temperature: 1, apiKey: 'nope', key: 'nope' })))
    expect(compare).toHaveBeenCalledTimes(1)
    expect(Object.keys(compare.mock.calls[0][0] as object).sort()).toEqual(['columns', 'papers', 'requestId', 'trace_id'])
  })

  it.each(['GET', 'PUT', 'DELETE'])('refuses %s compare with 405', async method => {
    const { compare, claim, deps } = providerDeps()
    const response = await createHandler(deps)(new Request('https://site.example/functions/v1/app/compare', { method }))
    expect(response.status).toBe(405)
    expect(await jsonOf(response)).toEqual({ error: 'method_not_allowed' })
    expect(claim).not.toHaveBeenCalled()
    expect(compare).not.toHaveBeenCalled()
  })

  it('returns 404 for a deeper compare path', async () => {
    const { compare, deps } = providerDeps()
    const response = await createHandler(deps)(new Request('https://site.example/functions/v1/app/compare/deep', { method: 'POST' }))
    expect(response.status).toBe(404)
    expect(await jsonOf(response)).toEqual({ error: 'not_found' })
    expect(compare).not.toHaveBeenCalled()
  })

  it('serves POST compare under the deployed physical function name', async () => {
    const { compare, claim, deps } = providerDeps()
    const response = await createHandler(deps)(new Request('https://site.example/functions/v1/yanban-app/compare', {
      method: 'POST', headers: { 'content-type': 'application/json' }, body: validCompareBody,
    }))
    expect(response.status).toBe(200)
    expect(claim).toHaveBeenCalledTimes(1)
    expect(compare).toHaveBeenCalledTimes(1)
  })

  it('serves POST compare at the short /compare path', async () => {
    const { compare, deps } = providerDeps()
    const response = await createHandler(deps)(new Request('https://site.example/compare', {
      method: 'POST', headers: { 'content-type': 'application/json' }, body: validCompareBody,
    }))
    expect(response.status).toBe(200)
    expect(compare).toHaveBeenCalledTimes(1)
  })
})

describe('gateway-stripped /app/<route> pathname (observed in production request logs)', () => {
  it('serves GET health at /app/health', async () => {
    const { deps } = providerDeps()
    const response = await createHandler(deps)(new Request('https://site.example/app/health'))
    expect(response.status).toBe(200)
  })

  it('serves POST compare at /app/compare', async () => {
    const { compare, deps } = providerDeps()
    const response = await createHandler(deps)(new Request('https://site.example/app/compare', {
      method: 'POST', headers: { 'content-type': 'application/json' }, body: validCompareBody,
    }))
    expect(response.status).toBe(200)
    expect(compare).toHaveBeenCalledTimes(1)
  })

  it('serves GET search at /app/search', async () => {
    const search = vi.fn().mockResolvedValue({ papers: [], failedSources: [] })
    const response = await createHandler({ search, now: () => new Date('2026-11-06T23:59:30Z') })(
      new Request('https://site.example/app/search?q=agents'),
    )
    expect(response.status).toBe(200)
    expect(search).toHaveBeenCalledTimes(1)
  })

  it('still 404s an unknown /app path', async () => {
    const { deps } = providerDeps()
    const response = await createHandler(deps)(new Request('https://site.example/app/nope'))
    expect(response.status).toBe(404)
    expect(await jsonOf(response)).toEqual({ error: 'not_found' })
  })
})

describe('local unlimited quota is an explicit local-only dependency', () => {
  it('claims every slot without a database and keeps the shared quota contract', async () => {
    const quota: Quota = localUnlimitedQuota
    const asDeps: HandlerDeps['quota'] = quota
    expect(await asDeps.claim('2026-11-06', DAILY_COMPARE_LIMIT)).toEqual({ status: 'claimed', slot: 1 })
    const compare = vi.fn().mockResolvedValue(MATRIX_RESULT)
    const response = await createHandler({
      compare, quota: localUnlimitedQuota, now: () => new Date('2026-11-06T00:00:00Z'),
    })(compareRequest())
    expect(response.status).toBe(200)
    expect(compare).toHaveBeenCalledTimes(1)
  })
})

describe('production entry compare wiring', () => {
  it('answers compare with service_not_configured when only search is wired', async () => {
    const search = vi.fn()
    const response = await createHandler({ search })(compareRequest())
    expect(response.status).toBe(503)
    expect(await jsonOf(response)).toEqual({ error: 'service_not_configured' })
  })

  it('reports compare as not configured in health while search is configured', async () => {
    const response = await createHandler({ search: vi.fn() })(
      new Request('https://site.example/functions/v1/app/health'),
    )
    expect(await jsonOf(response)).toEqual({
      ok: true, version: APP_VERSION, search: 'configured', compare: 'not_configured', compareKey: 'missing', quotaRemaining: null,
    })
  })

  it('wires the real model and database-backed daily quota in functions/index.ts (Task 16)', async () => {
    const { readFileSync } = await import('node:fs')
    const source = readFileSync(new URL('../functions/index.ts', import.meta.url), 'utf8')
    // The online entry composes search, the real GLM compare and the database-backed slot.
    for (const token of [
      'Deno.serve', 'createHandler', 'searchAll', 'compareWithGlm', './providers/glm.ts',
      'createDailyQuota', './quota.ts', 'createQuotaStore', './platform/quota-store.ts',
      'createDatabaseClient', './_qoder/backend.mjs', 'compare:', 'quota:',
    ]) expect(source).toContain(token)
    // The local unlimited quota and inline secret/limit literals must never appear online:
    // the key is read inside glm.ts and the limit inside handler.ts, not the entry.
    for (const token of ['localUnlimitedQuota', 'GLM_API_KEY', 'DAILY_COMPARE_LIMIT']) {
      expect(source).not.toContain(token)
    }
  })
})
